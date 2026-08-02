"""
core/engine.py — Agentic engine using Groq Python client directly.
No langchain-groq wrapper = zero version conflicts.

Flow per turn:
  1. Inject live context into tools
  2. Load history + pending agent messages
  3. Build system prompt (character + goal + pending msgs + lore context)
  4. Call Groq API with tool-use loop (ReAct style)
  5. Parse tool calls, execute them, feed results back
  6. Return final response + tool call log for UI
"""
import json
from typing import Dict, List, Optional, Tuple

import groq as groq_sdk

from config import GROQ_API_KEY, GROQ_MODEL, MAX_TOKENS, TEMPERATURE, MAX_HISTORY
from characters.profiles import get_character
from rag.retriever import get_rag
from memory.state import GameState, get_db
from core.tools import inject_context, execute_tool, TOOL_DEFINITIONS


def _build_client() -> groq_sdk.Groq:
    return groq_sdk.Groq(api_key=GROQ_API_KEY)


def _format_history(history: List[Dict]) -> List[Dict]:
    """Convert DB history to Groq message format."""
    msgs = []
    for m in history[-(MAX_HISTORY):]:
        role = "user" if m["role"] == "user" else "assistant"
        msgs.append({"role": role, "content": m["content"]})
    return msgs


def _format_pending(messages: List[Dict]) -> str:
    if not messages:
        return ""
    lines = [f"- {m['from'].capitalize()} says: \"{m['message']}\"" for m in messages]
    return "\n\nMESSAGES FROM OTHER CHARACTERS (react naturally if relevant):\n" + "\n".join(lines)


class CharacterAgent:
    """One agent per character. Uses Groq tool-use API directly."""

    def __init__(self, character_name: str, model: str = GROQ_MODEL):
        self.name    = character_name
        self.profile = get_character(character_name)
        self.model   = model
        self.client  = _build_client()

    def _build_system_prompt(self, pending_msgs: List[Dict]) -> str:
        profile    = self.profile
        goal_block = f"\nYOUR AGENT GOAL: {profile.agent_goal}"
        pending    = _format_pending(pending_msgs)
        return profile.system_prompt.replace("{agent_goal}", profile.agent_goal) + goal_block + pending

    def run(
        self,
        user_message: str,
        game_state: GameState,
        session_id: str,
        db,
        rag,
    ) -> Tuple[str, List[Dict]]:
        """Run one agentic turn. Returns (response_text, tool_calls_list)."""

        # 1. Inject context into tools
        inject_context(game_state, session_id, db, rag)

        # 2. Load history and pending messages
        history = _format_history(db.get_history(session_id, self.name, MAX_HISTORY))
        pending = db.get_unread_messages(session_id, self.name)

        # 3. Build messages list for Groq
        system_prompt = self._build_system_prompt(pending)
        messages = [{"role": "system", "content": system_prompt}]
        messages += history
        messages.append({"role": "user", "content": user_message})

        # 4. Agentic tool-use loop (max 4 iterations)
        tool_calls_log = []
        max_iterations = 4

        for _ in range(max_iterations):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=TOOL_DEFINITIONS,
                    tool_choice="auto",
                    max_tokens=MAX_TOKENS,
                    temperature=TEMPERATURE,
                )
            except Exception as e:
                err = str(e)
                if "api_key" in err.lower() or "auth" in err.lower():
                    final = ("⚠️ **Groq API key error.**\n\n"
                             "Check your `.env` file — `GROQ_API_KEY=gsk_...`\n"
                             "Get a free key at https://console.groq.com")
                elif "rate_limit" in err.lower():
                    final = "⚠️ **Rate limit hit.** Wait 30 seconds and try again."
                else:
                    final = f"*{self.profile.name} pauses...*\n\n(Error: {err[:200]})"
                db.add_message(session_id, self.name, "user",      user_message)
                db.add_message(session_id, self.name, "assistant", final)
                return final, tool_calls_log

            choice  = response.choices[0]
            message = choice.message

            # If model made tool calls — execute them and loop
            if choice.finish_reason == "tool_calls" and message.tool_calls:
                # Add assistant's tool-call message
                messages.append({
                    "role":       "assistant",
                    "content":    message.content or "",
                    "tool_calls": [
                        {
                            "id":       tc.id,
                            "type":     "function",
                            "function": {
                                "name":      tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in message.tool_calls
                    ],
                })

                # Execute each tool and add results
                for tc in message.tool_calls:
                    tool_name = tc.function.name
                    try:
                        tool_args = json.loads(tc.function.arguments)
                    except Exception:
                        tool_args = {}

                    tool_output = execute_tool(tool_name, tool_args)

                    # Log for UI
                    tool_calls_log.append({
                        "tool":   tool_name,
                        "input":  tc.function.arguments[:150],
                        "output": str(tool_output)[:200],
                    })

                    # Add tool result to messages
                    messages.append({
                        "role":         "tool",
                        "tool_call_id": tc.id,
                        "content":      str(tool_output),
                    })

            else:
                # Model gave a final answer
                final = (message.content or "").strip()
                break
        else:
            final = f"*{self.profile.name} is lost in contemplation...*"

        # 5. Persist
        db.add_message(session_id, self.name, "user",      user_message)
        db.add_message(session_id, self.name, "assistant", final)
        game_state.turn_count += 1
        game_state.update_relationship(self.name, {"trust": 2, "respect": 1})

        return final, tool_calls_log


class KurukshetraEngine:
    """Orchestrator: one CharacterAgent per character."""

    def __init__(self, model: str = GROQ_MODEL):
        self.model   = model
        self.db      = get_db()
        self.rag     = get_rag()
        self._agents: Dict[str, CharacterAgent] = {}
        if not self.rag.is_populated():
            self.rag.ingest()

    def _agent(self, char: str) -> CharacterAgent:
        if char not in self._agents or self._agents[char].model != self.model:
            self._agents[char] = CharacterAgent(char, self.model)
        return self._agents[char]

    def chat(
        self,
        session_id: str,
        character_name: str,
        user_message: str,
        game_state: GameState,
    ) -> Tuple[str, List[Dict]]:
        game_state.active_character = character_name
        return self._agent(character_name).run(
            user_message, game_state, session_id, self.db, self.rag
        )

    def get_all_agent_messages(self, sid: str) -> List[Dict]:
        return self.db.get_all_messages(sid)

    def get_tool_log(self, sid: str) -> List[Dict]:
        return self.db.get_tool_calls(sid, limit=50)


_engine: Optional[KurukshetraEngine] = None


def get_engine(model: str = GROQ_MODEL) -> KurukshetraEngine:
    global _engine
    if not _engine or _engine.model != model:
        _engine = KurukshetraEngine(model)
    return _engine
