
import os, sys, uuid, warnings
from pathlib import Path

# Suppress harmless noise before any imports
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
warnings.filterwarnings("ignore")

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

import streamlit as st

from config import validate_config, AVAILABLE_MODELS, GROQ_MODEL
from characters.profiles import CHARACTERS, get_character
from memory.state import GameState, get_db
from core.engine import get_engine
from core.story  import get_story
from core.graph  import get_graph, REL_COLORS

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Kurukshetra: The Cognitive Mahabharata",
    page_icon="⚔️", layout="wide",
    initial_sidebar_state="expanded",
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600;700&family=Crimson+Text:ital,wght@0,400;0,600;1,400&display=swap');
:root{--bg:#0a0704;--bg2:#110c06;--card:#1a1308;--gold:#c9973a;--gold2:#e8c97a;
      --red:#c85a5a;--green:#4caf50;--text:#e0d4bc;--muted:#7a6a50;--border:rgba(201,151,58,.2)}
html,body,[data-testid="stApp"]{background:var(--bg)!important;color:var(--text)!important;
  font-family:'Crimson Text',Georgia,serif!important}
[data-testid="stSidebar"]{background:var(--bg2)!important;border-right:1px solid var(--border)!important}
h1,h2,h3{font-family:'Cinzel',serif!important;color:var(--gold)!important}
h1{font-size:1.5rem!important}h2{font-size:1rem!important}h3{font-size:.85rem!important}
.stButton>button{background:linear-gradient(135deg,#1c1408,#2a1e0a)!important;
  color:var(--gold)!important;border:1px solid var(--border)!important;
  font-family:'Crimson Text',serif!important;transition:all .2s!important}
.stButton>button:hover{border-color:var(--gold)!important;box-shadow:0 0 12px rgba(201,151,58,.3)!important}
[data-testid="stChatMessage"]{background:var(--card)!important;border:1px solid var(--border)!important;border-radius:4px!important}
[data-testid="stChatMessage"] p{font-size:1.05rem!important;line-height:1.7!important;color:var(--text)!important}
.stChatInput textarea{background:var(--card)!important;color:var(--text)!important;
  border:1px solid var(--border)!important;font-family:'Crimson Text',serif!important}
[data-testid="stMetric"]{background:var(--card)!important;border:1px solid var(--border)!important;border-radius:4px!important;padding:8px!important}
[data-testid="stMetricLabel"]{color:var(--muted)!important;font-size:.75rem!important}
[data-testid="stMetricValue"]{color:var(--gold)!important}
hr{border-color:var(--border)!important}
.tool-card{background:rgba(10,30,10,.6);border:1px solid rgba(80,160,80,.2);
  border-left:3px solid #4caf50;border-radius:4px;padding:8px 12px;margin:4px 0;font-size:.8rem}
.tool-name{color:#4caf50;font-family:'Cinzel',serif;font-size:.75rem;font-weight:600}
.tool-io{color:#5a8a5a;font-size:.75rem;line-height:1.5;margin-top:2px}
.agent-msg{background:rgba(30,10,10,.6);border:1px solid rgba(180,60,60,.2);
  border-left:3px solid var(--red);border-radius:4px;padding:8px 12px;margin:4px 0}
.msg-hdr{color:var(--red);font-size:.75rem;font-family:'Cinzel',serif;font-weight:600}
.msg-bdy{color:#9a7a7a;font-size:.8rem;font-style:italic;margin-top:2px}
.sbar-bg{background:#1a1208;border-radius:2px;height:5px;margin:2px 0 6px}
.sbar-fill{height:5px;border-radius:2px}
details summary{color:var(--gold)!important;font-family:'Crimson Text',serif!important}
[data-testid="stSelectbox"]>div>div{background:var(--card)!important;color:var(--text)!important;border-color:var(--border)!important}
</style>"""
st.markdown(CSS, unsafe_allow_html=True)


# ── Config check (show error early if key missing) ────────────────────────────
ok, err_msg = validate_config()
if not ok:
    st.error(f"⚠️ **Setup required**\n\n{err_msg}")
    st.markdown("**Quick fix:**")
    st.code("# In your .env file:\nGROQ_API_KEY=gsk_your_key_here")
    st.markdown("Get your free key at [console.groq.com](https://console.groq.com) — no credit card needed.")
    st.stop()


# ── Session init ──────────────────────────────────────────────────────────────
def init():
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())[:8]
    sid = st.session_state.session_id
    db  = get_db()
    if "game_state" not in st.session_state:
        gs = db.load_state(sid) or GameState(session_id=sid)
        for c in CHARACTERS:
            gs.get_relationship(c)
        st.session_state.game_state = gs
        db.save_state(gs)
    if "active_char"      not in st.session_state: st.session_state.active_char      = "krishna"
    if "chat_display"     not in st.session_state: st.session_state.chat_display     = {}
    if "last_tool_calls"  not in st.session_state: st.session_state.last_tool_calls  = []
    if "show_greeting"    not in st.session_state: st.session_state.show_greeting    = True
    if "selected_model" not in st.session_state or st.session_state.selected_model not in AVAILABLE_MODELS:
        st.session_state.selected_model = GROQ_MODEL if GROQ_MODEL in AVAILABLE_MODELS else next(iter(AVAILABLE_MODELS))


init()


def gs() -> GameState:        return st.session_state.game_state
def save():                   get_db().save_state(gs())
def get_chat(c: str):
    if c not in st.session_state.chat_display:
        st.session_state.chat_display[c] = get_db().get_history(gs().session_id, c, 30)
    return st.session_state.chat_display[c]
def add_msg(c, role, content): get_chat(c).append({"role": role, "content": content})

def stat_color(v: int, stat: str) -> str:
    if stat == "anger":
        return "#4caf50" if v < 30 else "#ff9800" if v < 60 else "#f44336"
    return "#4caf50" if v > 70 else "#ff9800" if v > 40 else "#f44336"

def stat_bar(label: str, val: int, stat: str):
    c = stat_color(val, stat)
    st.markdown(f"""<div style="margin:2px 0">
      <span style="color:#7a6a50;font-size:.75rem">{label} {val}</span>
      <div class="sbar-bg"><div class="sbar-fill" style="width:{val}%;background:{c}"></div></div>
    </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
def sidebar():
    with st.sidebar:
        st.markdown('<h1 style="font-size:1rem">⚔️ KURUKSHETRA</h1>', unsafe_allow_html=True)
        st.markdown('<p style="color:#3a2a1a;font-style:italic;font-size:.75rem;margin-top:-10px">Agentic AI · Powered by Groq</p>', unsafe_allow_html=True)
        st.divider()

        st.markdown("### 🏛️ Choose Counsel")
        for key, p in CHARACTERS.items():
            is_active = st.session_state.active_char == key
            pending   = get_db().get_unread_messages(gs().session_id, key)
            badge     = f" 📨{len(pending)}" if pending else ""
            border    = "border-left:3px solid #c9973a;" if is_active else "border-left:3px solid transparent;"
            bg        = "background:rgba(201,151,58,.06);" if is_active else ""
            st.markdown(f"""<div style="{border}{bg}padding:7px 10px;margin:2px 0;border-radius:0 4px 4px 0">
              <span style="font-family:'Cinzel',serif;color:#c9973a;font-size:.88rem">{p.emoji} {p.name}{badge}</span>
              <div style="color:#4a3a2a;font-size:.72rem;font-style:italic">{p.title}</div>
            </div>""", unsafe_allow_html=True)
            if st.button(f"Speak with {p.name}", key=f"sel_{key}", use_container_width=True):
                st.session_state.active_char   = key
                st.session_state.show_greeting = True
                st.session_state.last_tool_calls = []
                st.rerun()

        st.divider()

        char = st.session_state.active_char
        p    = get_character(char)
        rel  = gs().get_relationship(char)
        st.markdown(f"### 📊 {p.name}'s Disposition")
        stat_bar("Trust",   rel.trust,   "trust")
        stat_bar("Respect", rel.respect, "respect")
        stat_bar("Anger",   rel.anger,   "anger")
        mood = rel.dominant_emotion()
        mc   = {"deeply trusted":"#4caf50","trusted":"#8bc34a","respected":"#ff9800",
                "neutral":"#7a6a50","wary":"#ff5722","hostile":"#f44336"}.get(mood,"#7a6a50")
        st.markdown(f'<p style="color:{mc};font-style:italic;font-size:.8rem">Mood: {mood.title()}</p>', unsafe_allow_html=True)

        st.divider()

        story = get_story()
        arc   = story.arc_description(gs())
        if gs().war_day > 0:
            st.markdown(f"""<div style="background:rgba(20,5,5,.8);border:1px solid #5a1a1a;border-left:3px solid var(--red,#c85a5a);border-radius:4px;padding:8px 12px;margin:4px 0">
              <div style="font-family:'Cinzel',serif;color:#c85a5a;font-size:.82rem">⚔ War Day {gs().war_day}/18</div>
              <div style="color:#5a3a3a;font-size:.72rem;margin-top:2px">{arc}</div>
            </div>""", unsafe_allow_html=True)
        else:
            st.markdown(f'<p style="color:#c9973a;font-size:.78rem;font-style:italic">{arc}</p>', unsafe_allow_html=True)

        if gs().story_log:
            with st.expander("📖 Chronicle", expanded=False):
                for e in gs().story_log[-8:]:
                    st.markdown(f'<p style="border-left:2px solid #2a1e08;padding-left:8px;color:#4a3a2a;font-size:.75rem;font-style:italic;margin:2px 0">{e}</p>', unsafe_allow_html=True)

        st.divider()

        with st.expander("⚙️ Settings", expanded=False):
            model_keys   = list(AVAILABLE_MODELS.keys())
            model_labels = list(AVAILABLE_MODELS.values())
            curr_idx     = model_keys.index(st.session_state.selected_model) if st.session_state.selected_model in model_keys else 0
            chosen_label = st.selectbox("Groq Model", model_labels, index=curr_idx, key="model_select")
            st.session_state.selected_model = model_keys[model_labels.index(chosen_label)]
            st.caption("All models are free on Groq. No credit card needed.")

            if st.button("🗑️ Reset Session", use_container_width=True):
                get_db().clear_session(gs().session_id)
                for k in list(st.session_state.keys()):
                    del st.session_state[k]
                st.rerun()

        st.markdown(
            f'<p style="color:#2a1a0a;font-size:.62rem">Session: {gs().session_id} · Turns: {gs().turn_count} · Day: {gs().war_day}</p>',
            unsafe_allow_html=True,
        )


# ══════════════════════════════════════════════════════════════════════════════
# CHAT TAB
# ══════════════════════════════════════════════════════════════════════════════
SUGGESTIONS = {
    "krishna":    ["What is dharma?", "Why must we fight?", "What do you see in the future?"],
    "karna":      ["Do you regret your loyalty?", "Tell me of your armor", "Who are you truly?"],
    "arjuna":     ["How did you feel before battle?", "Tell me of Gandiva", "Do you fear Karna?"],
    "duryodhana": ["Why did you refuse peace?", "Is Karna your true friend?", "What do you regret?"],
}


def chat_tab():
    char = st.session_state.active_char
    p    = get_character(char)
    msgs = get_chat(char)

    c1, c2 = st.columns([4, 1])
    with c1:
        st.markdown(f'<h1>{p.emoji} {p.name}</h1><p style="color:#7a6a50;font-style:italic;margin-top:-12px">{p.title} · {p.faction}</p>', unsafe_allow_html=True)
    with c2:
        model_short = st.session_state.selected_model.split("-")[0].capitalize()
        st.markdown(f'<p style="font-size:.68rem;color:#3a2a1a;text-align:right;padding-top:22px">via Groq · {model_short}</p>', unsafe_allow_html=True)

    with st.expander(f"📜 About {p.name}", expanded=False):
        st.markdown(f'<p style="font-style:italic;color:#c9973a">{p.background}</p>', unsafe_allow_html=True)
        st.markdown(f'**Agent goal:** {p.agent_goal}')
        st.markdown(f'**Tools:** `{"` · `".join(p.allowed_tools)}`')

    st.divider()

    chat_box = st.container(height=400)
    with chat_box:
        if not msgs and st.session_state.show_greeting:
            with st.chat_message("assistant", avatar=p.emoji):
                st.markdown(p.greeting)
            st.session_state.show_greeting = False
        else:
            for m in msgs:
                av = p.emoji if m["role"] == "assistant" else "🙏"
                with st.chat_message(m["role"], avatar=av):
                    st.markdown(m["content"])

    # Tool call transparency
    if st.session_state.last_tool_calls:
        with st.expander(f"🔍 Agent Reasoning — {len(st.session_state.last_tool_calls)} tool(s) called", expanded=True):
            for tc in st.session_state.last_tool_calls:
                st.markdown(f"""<div class="tool-card">
                  <div class="tool-name">🔧 {tc['tool']}</div>
                  <div class="tool-io">→ Input: {tc['input'][:120]}</div>
                  <div class="tool-io" style="color:#3a7a3a">← {tc['output'][:160]}</div>
                </div>""", unsafe_allow_html=True)

    # Suggestions
    suggs = SUGGESTIONS.get(char, [])
    if suggs:
        st.markdown('<p style="color:#4a3a2a;font-size:.72rem;margin-bottom:2px">✨ Ask:</p>', unsafe_allow_html=True)
        cols = st.columns(len(suggs))
        for i, s in enumerate(suggs):
            with cols[i]:
                if st.button(s, key=f"s_{i}", use_container_width=True):
                    _send(char, s)
                    st.rerun()

    if prompt := st.chat_input(f"Speak with {p.name}..."):
        _send(char, prompt)
        st.rerun()


def _send(char: str, msg: str):
    p = get_character(char)
    add_msg(char, "user", msg)
    with st.spinner(f"{p.name} reasons and acts via Groq..."):
        engine = get_engine(st.session_state.selected_model)
        response, tool_calls = engine.chat(
            session_id=gs().session_id,
            character_name=char,
            user_message=msg,
            game_state=gs(),
        )
    add_msg(char, "assistant", response)
    st.session_state.last_tool_calls = tool_calls
    get_story().advance_war_day(gs())
    save()


# ══════════════════════════════════════════════════════════════════════════════
# AGENT NETWORK TAB
# ══════════════════════════════════════════════════════════════════════════════
def agent_network_tab():
    st.markdown("## 📨 Agent Message Network")
    st.markdown('<p style="color:#7a6a50;font-style:italic;font-size:.88rem">When characters call <code>send_message_to</code>, their messages appear here. This is Phase 2 multi-agent coordination.</p>', unsafe_allow_html=True)

    msgs = get_db().get_all_messages(gs().session_id)
    if not msgs:
        st.info("💡 No inter-agent messages yet. Try asking Karna about betraying Duryodhana — he may warn Duryodhana automatically.")
    else:
        st.markdown(f"**{len(msgs)} messages exchanged between agents:**")
        for m in msgs:
            pf = get_character(m["from_character"])
            pt = get_character(m["to_character"])
            ef = pf.emoji if pf else "?"
            et = pt.emoji if pt else "?"
            st.markdown(f"""<div class="agent-msg">
              <div class="msg-hdr">{ef} {m['from_character'].capitalize()} → {et} {m['to_character'].capitalize()}</div>
              <div class="msg-bdy">"{m['message']}"</div>
              <div style="color:#2a1a1a;font-size:.68rem;margin-top:2px">{m.get('timestamp','')[:16]}</div>
            </div>""", unsafe_allow_html=True)

    st.divider()
    st.markdown("## 🔧 Tool Call Audit Log")
    tool_log = get_db().get_tool_calls(gs().session_id, limit=30)
    if not tool_log:
        st.info("No tool calls yet. Start a conversation.")
    else:
        for tc in tool_log:
            pc = get_character(tc["character"])
            em = pc.emoji if pc else "?"
            st.markdown(f"""<div class="tool-card">
              <div class="tool-name">{em} {tc['character'].capitalize()} → 🔧 {tc['tool_name']}</div>
              <div class="tool-io">Input: {tc['tool_input'][:120]}</div>
              <div class="tool-io" style="color:#3a6a3a">Output: {tc['tool_output'][:160]}</div>
              <div style="color:#2a2a2a;font-size:.65rem;margin-top:1px">{tc.get('timestamp','')[:16]}</div>
            </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# DECISIONS TAB
# ══════════════════════════════════════════════════════════════════════════════
def decisions_tab():
    story = get_story()
    avail = story.available_events(gs())

    st.markdown("## ⚔️ Story Decisions")
    st.markdown('<p style="color:#7a6a50;font-style:italic;font-size:.88rem">Your choices shape alliances, trust, and the fate of Kurukshetra.</p>', unsafe_allow_html=True)

    if not avail:
        st.markdown('<p style="color:#3a2a1a;font-style:italic">All available events have been decided.</p>', unsafe_allow_html=True)
        return

    for event in avail[:3]:
        with st.expander(f"📍 {event['title']}", expanded=True):
            st.markdown(f'<p style="font-style:italic;color:#c9973a">{event["description"]}</p>', unsafe_allow_html=True)
            st.markdown("**What do you do?**")
            for ch in event["choices"]:
                if st.button(ch["text"], key=f"ch_{event['id']}_{ch['id']}", use_container_width=True):
                    _, effects = story.apply_choice(event["id"], ch["id"], gs())
                    save()
                    parts = [f"{k.replace('_',' ')}: {'+' if v>0 else ''}{v}" for k,v in effects.items()]
                    if parts: st.success(f"✓ {' | '.join(parts)}")
                    st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# TIMELINES TAB
# ══════════════════════════════════════════════════════════════════════════════
def timelines_tab():
    story = get_story()
    avail = story.available_timelines(gs())

    st.markdown("## 🌀 Alternate Timelines")
    st.markdown('<p style="color:#7a6a50;font-style:italic;font-size:.88rem">Divergence points where history could have bent. Unlocked by relationship conditions.</p>', unsafe_allow_html=True)

    if avail:
        st.markdown("### 🔓 Ready to Activate")
        for tl in avail:
            st.markdown(f"""<div style="background:linear-gradient(135deg,#0d0506,#1a1005);border:1px solid #5a1a1a;border-left:3px solid var(--red,#c85a5a);border-radius:4px;padding:10px 14px;margin:6px 0">
              <p style="font-family:'Cinzel',serif;color:#c85a5a;font-size:.88rem">⚡ {tl['title']}</p>
              <p style="color:#7a5a5a;font-size:.8rem;font-style:italic">{tl['description']}</p>
            </div>""", unsafe_allow_html=True)
            if st.button(f"Activate: {tl['title'][:40]}", key=f"act_{tl['id']}"):
                activated = story.activate_timeline(tl["id"], gs())
                save()
                if activated: st.success(f"🌀 {activated['title']}")
                st.rerun()
    else:
        st.info("💡 No timelines available yet. Build relationships through decisions and conversation.")
        st.markdown("**Hint:** Trust with Karna > 65 → unlocks *'What if Karna joined the Pandavas?'*")

    if gs().active_timeline:
        tl = story.get_timeline(gs().active_timeline)
        if tl:
            st.divider()
            st.markdown(f"""<div style="background:rgba(20,5,5,.8);border:1px solid #5a1a1a;border-left:3px solid #c85a5a;border-radius:4px;padding:12px 16px">
              <p style="font-family:'Cinzel',serif;color:#c85a5a">🌀 ACTIVE: {tl['title']}</p>
              <p style="color:#9a7a7a;font-style:italic;font-size:.82rem">{tl.get('story_update','')}</p>
            </div>""", unsafe_allow_html=True)
            if st.button("↩ Return to main timeline"):
                gs().active_timeline = None
                save()
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# ALLIANCE MAP TAB
# ══════════════════════════════════════════════════════════════════════════════
def alliance_tab():
    edges  = get_graph().all_edges()
    by_src = {}
    for e in edges:
        by_src.setdefault(e["from"], []).append(e)

    st.markdown("## 🕸️ Alliance Map")
    cols = st.columns(2)
    for i, (char, char_edges) in enumerate(by_src.items()):
        with cols[i % 2]:
            p  = get_character(char.lower())
            em = p.emoji if p else "⚔️"
            st.markdown(f"**{em} {char}**")
            for e in char_edges[:4]:
                w = int(e["weight"] * 100)
                st.markdown(f"""<div style="display:flex;align-items:center;gap:6px;font-size:.78rem;margin:2px 0">
                  <div style="width:7px;height:7px;border-radius:50%;background:{e['color']};flex-shrink:0"></div>
                  <span>→ {e['to']}: <em style="color:{e['color']}">{e['type']}</em> ({e['weight']})</span>
                </div>
                <div class="sbar-bg"><div class="sbar-fill" style="width:{w}%;background:{e['color']}"></div></div>
                """, unsafe_allow_html=True)

    st.divider()
    legend = " &nbsp;".join(
        f'<span style="color:{c}">■</span><span style="font-size:.72rem"> {t}</span>'
        for t, c in REL_COLORS.items()
    )
    st.markdown(f"**Legend:** {legend}", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
def main():
    sidebar()

    st.markdown("""<div style="text-align:center;padding:8px 0 4px;border-bottom:1px solid rgba(201,151,58,.15);margin-bottom:12px">
      <h1 style="font-size:1.8rem;margin:0">⚔️ KURUKSHETRA</h1>
      <p style="color:#7a6a50;font-style:italic;font-size:.88rem;margin:2px 0 0">
        The Cognitive Mahabharata · Agentic AI · Open-Source Models via Groq
      </p>
    </div>""", unsafe_allow_html=True)

    t1, t2, t3, t4, t5 = st.tabs([
        "🗣️ Counsel", "📨 Agent Network", "⚔️ Decisions", "🌀 Timelines", "🕸️ Alliance Map"
    ])

    with t1: chat_tab()
    with t2: agent_network_tab()
    with t3: decisions_tab()
    with t4: timelines_tab()
    with t5: alliance_tab()


if __name__ == "__main__":
    main()
