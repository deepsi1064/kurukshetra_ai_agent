"""
core/story.py — Branching events, timeline conditions, war day progression.
"""
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from config import DATA_DIR


def _load(f: str) -> List[Dict]:
    p = DATA_DIR / f
    return json.loads(p.read_text("utf-8")) if p.exists() else []


class StoryEngine:
    def __init__(self):
        self.events    = _load("story_events.json")
        self.timelines = _load("timelines.json")

    # ── Events ────────────────────────────────────────────────────────────────
    def get_event(self, eid: str) -> Optional[Dict]:
        return next((e for e in self.events if e["id"] == eid), None)

    def available_events(self, gs) -> List[Dict]:
        seen = set(gs.decisions_made)
        return [e for e in self.events if e["id"] not in seen]

    def apply_choice(self, event_id: str, choice_id: str, gs) -> Tuple[str, Dict]:
        event  = self.get_event(event_id)
        if not event: return "Event not found.", {}
        choice = next((c for c in event["choices"] if c["id"] == choice_id), None)
        if not choice: return "Choice not found.", {}
        effects = choice.get("effects", {})
        for key, val in effects.items():
            parts = key.rsplit("_", 1)
            if len(parts) == 2:
                gs.update_relationship(parts[0], {parts[1]: val})
        gs.add_decision(event_id, f"At '{event['title']}': {choice['text'][:60]}")
        return f"Choice applied: {choice['text'][:60]}", effects

    # ── Timelines ─────────────────────────────────────────────────────────────
    def get_timeline(self, tid: str) -> Optional[Dict]:
        return next((t for t in self.timelines if t["id"] == tid), None)

    def check_unlock(self, tl: Dict, gs) -> bool:
        cond = tl.get("trigger_condition", "")
        char = tl.get("trigger_character", "")
        if not cond or not char: return False
        rel = gs.get_relationship(char)
        ns  = {"trust": rel.trust, "respect": rel.respect, "loyalty": rel.loyalty, "anger": rel.anger}
        try:    return bool(eval(cond, {"__builtins__": {}}, ns))
        except: return False

    def available_timelines(self, gs) -> List[Dict]:
        seen = set(gs.unlocked_timelines)
        return [t for t in self.timelines if t["id"] not in seen and self.check_unlock(t, gs)]

    def activate_timeline(self, tid: str, gs) -> Optional[Dict]:
        tl = self.get_timeline(tid)
        if not tl: return None
        gs.unlock_timeline(tid)
        gs.active_timeline = tid
        gs.add_decision(f"tl_{tid}", f"Timeline: {tl['title']}")
        for char, delta in tl.get("consequences", {}).items():
            gs.update_relationship(char, delta)
        return tl

    # ── War day ───────────────────────────────────────────────────────────────
    def advance_war_day(self, gs):
        if gs.turn_count > 0 and gs.turn_count % 5 == 0 and gs.war_day < 18:
            gs.war_day += 1
            if gs.war_day == 1:
                gs.current_arc = "war"
                gs.story_log.append("⚔️ The Kurukshetra War has begun. Day 1.")
            elif gs.war_day == 10:
                gs.story_log.append("💀 Bhishma has fallen on a bed of arrows.")
            elif gs.war_day == 15:
                gs.story_log.append("💀 Drona has fallen. Ashwatthama burns with revenge.")
            elif gs.war_day == 18:
                gs.story_log.append("💀 Karna has fallen. The war ends. At what cost.")

    def arc_description(self, gs) -> str:
        if gs.active_timeline:
            return "🌀 You walk an alternate thread of fate."
        return {
            "pre_war": "⚔️ The armies gather. Every conversation shapes Kurukshetra.",
            "war":     f"🔥 Day {gs.war_day}/18. The battlefield is soaked in blood and dharma.",
        }.get(gs.current_arc, "The story unfolds...")


_story: Optional[StoryEngine] = None


def get_story() -> StoryEngine:
    global _story
    if not _story: _story = StoryEngine()
    return _story
