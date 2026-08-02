"""
core/tools.py — Agent tools using Groq's native tool-use format.
No langchain @tool decorators needed — plain functions + JSON schema definitions.

execute_tool() dispatches calls from the engine.
TOOL_DEFINITIONS is the schema list sent to Groq API.
"""
import json
from typing import Any, Dict, List, Optional

# ── Injected per-turn by engine ───────────────────────────────────────────────
_game_state = None
_session_id: Optional[str] = None
_db         = None
_rag        = None


def inject_context(game_state, session_id: str, db, rag):
    global _game_state, _session_id, _db, _rag
    _game_state = game_state
    _session_id = session_id
    _db         = db
    _rag        = rag


# ── War status data ───────────────────────────────────────────────────────────
WAR_EVENTS = {
    0:  "Pre-war: The armies are gathering at Kurukshetra. No battle has begun yet.",
    1:  "Day 1: Bhishma commands Kauravas. Arjuna is overcome with grief. Krishna begins the Bhagavad Gita.",
    5:  "Day 5: Fierce combat. Thousands die. Neither side has a clear advantage.",
    10: "Day 10: BHISHMA FALLS on a bed of arrows. Arjuna used Shikhandi as a shield.",
    11: "Day 11: Drona takes Kaurava command. The most tactical phase begins.",
    13: "Day 13: ABHIMANYU DIES trapped in the Chakravyuha. Arjuna's grief turns to terrible resolve.",
    15: "Day 15: DRONA FALLS after false news of Ashwatthama's death. Ashwatthama swears revenge.",
    16: "Day 16: Karna takes command. The most personal battles begin.",
    17: "Day 17: Karna wastes his Vasavi Shakti on Ghatotkacha — now has nothing against Arjuna.",
    18: "Day 18: KARNA FALLS. Chariot wheel stuck, unarmed, killed by Arjuna. The war is over.",
}


def _war_text(day: int) -> str:
    days    = sorted(WAR_EVENTS.keys())
    closest = max((d for d in days if d <= day), default=0)
    return WAR_EVENTS.get(closest, WAR_EVENTS[0])


# ── Tool implementations ──────────────────────────────────────────────────────

def _search_lore(query: str) -> str:
    if not _rag:
        return "RAG system not available."
    result = _rag.retrieve(query)
    if _db and _session_id and _game_state:
        _db.log_tool_call(_session_id, _game_state.active_character,
                          "search_lore", query, result[:200])
    return result or "No relevant lore found for this query."


def _check_relationship(character: str) -> str:
    if not _game_state:
        return "Game state not available."
    char = character.lower().strip()
    valid = {"krishna", "karna", "arjuna", "duryodhana", "player"}
    if char not in valid:
        return f"Unknown character '{char}'. Valid: {', '.join(valid)}"
    rel = _game_state.get_relationship(char)
    result = (f"Relationship with {char}: Trust={rel.trust}/100, "
              f"Respect={rel.respect}/100, Loyalty={rel.loyalty}/100, "
              f"Anger={rel.anger}/100. Mood: {rel.dominant_emotion()}.")
    if _db and _session_id:
        _db.log_tool_call(_session_id, _game_state.active_character,
                          "check_relationship", char, result)
    return result


def _recall_decisions() -> str:
    if not _game_state:
        return "Game state not available."
    if not _game_state.story_log:
        return "The seeker has made no major decisions yet."
    result = "Decisions made: " + "; ".join(_game_state.story_log[-8:])
    if _db and _session_id:
        _db.log_tool_call(_session_id, _game_state.active_character,
                          "recall_decisions", "", result[:200])
    return result


def _send_message_to(recipient: str, message: str) -> str:
    if not _db or not _session_id or not _game_state:
        return "Message bus not available."
    recipient = recipient.lower().strip()
    valid = {"krishna", "karna", "arjuna", "duryodhana"}
    if recipient not in valid:
        return f"Unknown character '{recipient}'."
    sender = _game_state.active_character
    if recipient == sender:
        return "Cannot send a message to yourself."
    _db.post_agent_message(_session_id, sender, recipient, message)
    _db.log_tool_call(_session_id, sender, "send_message_to",
                      recipient, f"Sent: {message[:100]}")
    _game_state.story_log.append(
        f"📨 {sender.capitalize()} → {recipient.capitalize()}: \"{message[:70]}\""
    )
    return f"Message sent to {recipient.capitalize()}: \"{message[:80]}\""


def _get_war_status() -> str:
    if not _game_state:
        return "Game state not available."
    day    = _game_state.war_day
    result = f"War Day {day}/18: {_war_text(day)}"
    if _db and _session_id:
        _db.log_tool_call(_session_id, _game_state.active_character,
                          "get_war_status", "", result[:200])
    return result


# ── Dispatcher ────────────────────────────────────────────────────────────────

def execute_tool(tool_name: str, args: Dict[str, Any]) -> str:
    """Called by the engine when Groq returns a tool_call."""
    try:
        if tool_name == "search_lore":
            return _search_lore(args.get("query", ""))
        elif tool_name == "check_relationship":
            return _check_relationship(args.get("character", ""))
        elif tool_name == "recall_decisions":
            return _recall_decisions()
        elif tool_name == "send_message_to":
            return _send_message_to(args.get("recipient", ""), args.get("message", ""))
        elif tool_name == "get_war_status":
            return _get_war_status()
        else:
            return f"Unknown tool: {tool_name}"
    except Exception as e:
        return f"Tool error: {e}"


# ── Groq tool definitions (JSON schema) ───────────────────────────────────────
# These are sent to the Groq API so the model knows what tools exist.

TOOL_DEFINITIONS: List[Dict] = [
    {
        "type": "function",
        "function": {
            "name": "search_lore",
            "description": (
                "Search the Mahabharata corpus for relevant lore, events, or character info. "
                "Use before making specific claims about events, weapons, or relationships."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural language query, e.g. 'Karna divine armor Kavach'"
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_relationship",
            "description": (
                "Check relationship stats with another character or with the seeker (player). "
                "Returns trust, respect, loyalty, anger, and dominant mood."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "character": {
                        "type": "string",
                        "description": "Character name: krishna, karna, arjuna, duryodhana, or player"
                    }
                },
                "required": ["character"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_decisions",
            "description": (
                "Recall major decisions the seeker has already made this session. "
                "Use to understand player history and adjust your response."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_message_to",
            "description": (
                "Send a private message to another character. They will receive it before "
                "their next response — enabling multi-agent coordination. "
                "Use when you want to warn, inform, or influence another character."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "recipient": {
                        "type": "string",
                        "description": "Character to message: krishna, karna, arjuna, or duryodhana"
                    },
                    "message": {
                        "type": "string",
                        "description": "The message to send, e.g. 'The seeker is asking about your loyalty.'"
                    },
                },
                "required": ["recipient", "message"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_war_status",
            "description": (
                "Get the current status of the Kurukshetra War — which day it is and key events. "
                "Use to ground your response in current battlefield reality."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]
