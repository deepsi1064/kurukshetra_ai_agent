"""
memory/state.py
SQLite-backed game state + inter-agent message bus + tool call audit log.
No external dependencies beyond Python stdlib.
"""
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from config import DB_PATH


@dataclass
class RelationshipState:
    character: str
    trust: int = 50
    respect: int = 50
    loyalty: int = 50
    anger: int = 20

    def apply_delta(self, delta: Dict[str, int]):
        for stat, val in delta.items():
            cur = getattr(self, stat, None)
            if cur is not None:
                setattr(self, stat, max(0, min(100, cur + val)))

    def to_dict(self) -> Dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict) -> "RelationshipState":
        return cls(**d)

    def dominant_emotion(self) -> str:
        if self.anger > 70:   return "hostile"
        if self.trust > 70 and self.respect > 70: return "deeply trusted"
        if self.trust > 60:   return "trusted"
        if self.respect > 60: return "respected"
        if self.anger > 40:   return "wary"
        return "neutral"


@dataclass
class GameState:
    session_id: str
    active_character: str = "krishna"
    current_arc: str = "pre_war"
    war_day: int = 0
    active_timeline: Optional[str] = None
    decisions_made: List[str] = field(default_factory=list)
    unlocked_timelines: List[str] = field(default_factory=list)
    story_log: List[str] = field(default_factory=list)
    relationships: Dict[str, Dict] = field(default_factory=dict)
    turn_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def get_relationship(self, character: str) -> RelationshipState:
        from characters.profiles import CHARACTERS
        if character not in self.relationships:
            defaults = CHARACTERS[character].stat_defaults if character in CHARACTERS else {}
            self.relationships[character] = RelationshipState(character=character, **defaults).to_dict()
        return RelationshipState.from_dict(self.relationships[character])

    def update_relationship(self, character: str, delta: Dict[str, int]):
        rel = self.get_relationship(character)
        rel.apply_delta(delta)
        self.relationships[character] = rel.to_dict()

    def add_decision(self, did: str, note: str = ""):
        self.decisions_made.append(did)
        if note:
            self.story_log.append(f"[{datetime.now().strftime('%H:%M')}] {note}")

    def unlock_timeline(self, tid: str):
        if tid not in self.unlocked_timelines:
            self.unlocked_timelines.append(tid)


class GameStateDB:
    def __init__(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.path = str(DB_PATH)
        self._init()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init(self):
        with self._conn() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS game_sessions(
                    session_id TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS conversations(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT, character TEXT,
                    role TEXT, content TEXT, timestamp TEXT
                );
                CREATE TABLE IF NOT EXISTS agent_messages(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT, from_character TEXT,
                    to_character TEXT, message TEXT,
                    read INTEGER DEFAULT 0, timestamp TEXT
                );
                CREATE TABLE IF NOT EXISTS tool_calls(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT, character TEXT,
                    tool_name TEXT, tool_input TEXT,
                    tool_output TEXT, timestamp TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_conv ON conversations(session_id, character);
                CREATE INDEX IF NOT EXISTS idx_msgs ON agent_messages(session_id, to_character, read);
            """)

    # ── Game state ────────────────────────────────────────────────────────────
    def save_state(self, gs: GameState):
        with self._conn() as c:
            c.execute(
                "INSERT OR REPLACE INTO game_sessions VALUES(?,?,?)",
                (gs.session_id, json.dumps(asdict(gs)), datetime.now().isoformat()),
            )

    def load_state(self, sid: str) -> Optional[GameState]:
        with self._conn() as c:
            row = c.execute(
                "SELECT state_json FROM game_sessions WHERE session_id=?", (sid,)
            ).fetchone()
        return GameState(**json.loads(row["state_json"])) if row else None

    # ── Conversations ─────────────────────────────────────────────────────────
    def add_message(self, sid: str, char: str, role: str, content: str):
        with self._conn() as c:
            c.execute(
                "INSERT INTO conversations(session_id,character,role,content,timestamp) VALUES(?,?,?,?,?)",
                (sid, char, role, content, datetime.now().isoformat()),
            )

    def get_history(self, sid: str, char: str, limit: int = 8) -> List[Dict]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT role,content FROM conversations "
                "WHERE session_id=? AND character=? ORDER BY id DESC LIMIT ?",
                (sid, char, limit),
            ).fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    # ── Agent message bus ─────────────────────────────────────────────────────
    def post_agent_message(self, sid: str, frm: str, to: str, msg: str):
        with self._conn() as c:
            c.execute(
                "INSERT INTO agent_messages(session_id,from_character,to_character,message,read,timestamp) VALUES(?,?,?,?,0,?)",
                (sid, frm, to, msg, datetime.now().isoformat()),
            )

    def get_unread_messages(self, sid: str, to_char: str) -> List[Dict]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT id,from_character,message FROM agent_messages "
                "WHERE session_id=? AND to_character=? AND read=0",
                (sid, to_char),
            ).fetchall()
            if rows:
                ids = [r["id"] for r in rows]
                c.execute(
                    f"UPDATE agent_messages SET read=1 WHERE id IN ({','.join('?'*len(ids))})", ids
                )
        return [{"from": r["from_character"], "message": r["message"]} for r in rows]

    def get_all_messages(self, sid: str) -> List[Dict]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT from_character,to_character,message,timestamp FROM agent_messages "
                "WHERE session_id=? ORDER BY id DESC LIMIT 30",
                (sid,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ── Tool call audit ───────────────────────────────────────────────────────
    def log_tool_call(self, sid: str, char: str, tool: str, inp: str, out: str):
        with self._conn() as c:
            c.execute(
                "INSERT INTO tool_calls(session_id,character,tool_name,tool_input,tool_output,timestamp) VALUES(?,?,?,?,?,?)",
                (sid, char, tool, inp, out, datetime.now().isoformat()),
            )

    def get_tool_calls(self, sid: str, limit: int = 40) -> List[Dict]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT character,tool_name,tool_input,tool_output,timestamp FROM tool_calls "
                "WHERE session_id=? ORDER BY id DESC LIMIT ?",
                (sid, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def clear_session(self, sid: str):
        with self._conn() as c:
            for tbl in ("conversations", "agent_messages", "tool_calls", "game_sessions"):
                c.execute(f"DELETE FROM {tbl} WHERE session_id=?", (sid,))


_db: Optional[GameStateDB] = None


def get_db() -> GameStateDB:
    global _db
    if not _db:
        _db = GameStateDB()
    return _db
