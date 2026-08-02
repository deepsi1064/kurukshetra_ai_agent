# ⚔️ KURUKSHETRA: THE COGNITIVE MAHABHARATA
### Agentic AI Narrative Engine · Powered by Groq (Free) · No Local Model Download

> *An AI-powered interactive story engine built on the ancient Indian epic Mahabharata.*  
> Talk to legendary characters, make decisions that reshape alliances, and watch AI agents reason, use tools, and message each other — all for free, no GPU needed.

---

## 🚀 How to Run — Complete Steps From Zero

### STEP 1 — Get a Free Groq API Key

Groq provides free access to open-source LLMs (Llama 3, Mixtral, Gemma).  
No credit card. No waitlist. Takes 2 minutes.

1. Go to **https://console.groq.com**
2. Click **"Sign Up"** (use Google or GitHub for instant signup)
3. After logging in, click **"API Keys"** in the left sidebar
4. Click **"Create API Key"**
5. Give it a name (e.g., `kurukshetra`) and click **Create**
6. **Copy the key** — it starts with `gsk_...` — you won't see it again

---

### STEP 2 — Set Your API Key

In the project folder, find the file `.env.example`.  
**Rename it to `.env`** (remove the `.example` part).

Open `.env` and replace the placeholder:

```
GROQ_API_KEY=gsk_your_actual_key_here
```

With your real key:

```
GROQ_API_KEY=gsk_abc123xyz...your_real_key
```

Save the file. That's it. Your key is now set.

---

### STEP 3 — Install Python

You need Python 3.10 or newer.

**Check if you have it:**
```bash
python --version
# or
python3 --version
```

If not installed, download from: https://www.python.org/downloads/

---

### STEP 4 — Create a Virtual Environment (Recommended)

This keeps project dependencies isolated.

**Mac / Linux:**
```bash
cd kurukshetra
python3 -m venv venv
source venv/bin/activate
```

**Windows (Command Prompt):**
```bash
cd kurukshetra
python -m venv venv
venv\Scripts\activate
```

**Windows (PowerShell):**
```bash
cd kurukshetra
python -m venv venv
venv\Scripts\Activate.ps1
```

You'll see `(venv)` in your terminal — that means it's active.

---

### STEP 5 — Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `groq` + `langchain-groq` — connects to Groq API
- `sentence-transformers` — downloads the ~80MB embedding model (one time only, for RAG)
- `chromadb` — local vector database
- `streamlit` — the web UI
- Everything else

**This may take 3–5 minutes on the first run.** The sentence-transformer model downloads once and is cached.

---

### STEP 6 — Run Setup (One Time Only)

```bash
python scripts/setup.py
```

This will:
1. ✓ Check your Groq API key
2. ✓ Download and cache the embedding model (~80MB, CPU only, one time)
3. ✓ Embed the Mahabharata corpus into ChromaDB (local vector database)
4. ✓ Test a live Groq API call to confirm everything works

**Expected output:**
```
✓ Groq API key found. Model: llama3-8b-8192
✓ Data directories ready
✓ Corpus found (18KB)
Embedding corpus into ChromaDB... (CPU, ~20s first time)
✓ 42 chunks stored in ChromaDB
✓ RAG retrieval working
✓ Groq API working. Response: Jai Shri Krishna
✓ All checks passed!
Launch the app: streamlit run ui/app.py
```

---

### STEP 7 — Launch the App

```bash
streamlit run ui/app.py
```

Your browser will open automatically at **http://localhost:8501**

If it doesn't open, go to that URL manually.

---

## 🎮 How to Use

### Tab 1: 🗣️ Counsel — Talk to Characters

Pick a character from the sidebar. Start typing in the chat box.

Each time you send a message, the AI agent will:
1. **Reason** about what your question needs
2. **Call tools** (search lore, check relationships, send messages to other characters)
3. **Respond** in character, grounded in Mahabharata lore

**Good first questions:**

| Character | Try asking |
|---|---|
| 🔵 **Krishna** | *"What is dharma? Why must this war be fought?"* |
| 🔴 **Karna** | *"Would you ever betray Duryodhana?"* — watch him warn Duryodhana |
| ⚪ **Arjuna** | *"How did you feel the morning before battle?"* |
| 🟡 **Duryodhana** | *"Why did you refuse Krishna's peace offer?"* |

After each response, you'll see which **tools the agent called** and what they returned.

### Tab 2: 📨 Agent Network

See every inter-character message and tool call in real time.  
When Karna warns Duryodhana, the message shows here.  
This is the **multi-agent coordination** system in action.

### Tab 3: ⚔️ Decisions

Story events from the Mahabharata appear here.  
Your choices change trust, respect, and anger with each character.

### Tab 4: 🌀 Timelines

Alternate history scenarios unlock when relationship conditions are met.  
Example: Build trust > 65 with Karna → unlock *"What if Karna joined the Pandavas?"*

### Tab 5: 🕸️ Alliance Map

Relationship graph showing all character bonds and their strength.

---

## 📁 Project Structure

```
kurukshetra/
│
├── .env.example        ← Copy to .env and add your Groq key
├── .env                ← Your actual API key (never commit this)
├── config.py           ← Central config, reads .env
├── requirements.txt    ← All Python dependencies
│
├── ui/
│   └── app.py          ← Streamlit app (entry point)
│
├── core/
│   ├── engine.py       ← AgentExecutor per character (Groq-powered)
│   ├── tools.py        ← 5 agent tools
│   ├── story.py        ← Branching events + timeline logic
│   └── graph.py        ← NetworkX relationship graph
│
├── characters/
│   └── profiles.py     ← 4 character system prompts + agent goals
│
├── rag/
│   └── retriever.py    ← ChromaDB + sentence-transformers (CPU)
│
├── memory/
│   └── state.py        ← SQLite: game state + message bus + tool log
│
├── data/
│   ├── mahabharata_corpus.txt   ← Lore for RAG
│   ├── story_events.json        ← Branching story decisions
│   ├── timelines.json           ← Alternate timeline definitions
│   ├── chroma_db/               ← Auto-created after setup
│   └── kurukshetra.db           ← Auto-created SQLite
│
└── scripts/
    └── setup.py        ← One-time initialization
```

---

## 🔧 The 5 Agent Tools

| Tool | What it does | When used |
|---|---|---|
| `search_lore` | Searches Mahabharata corpus via ChromaDB | Before making specific lore claims |
| `check_relationship` | Reads trust/respect/anger stats | Adjusting tone based on rapport |
| `recall_decisions` | Lists player's past decisions | Referencing player history |
| `send_message_to` | Posts to another character's inbox | Multi-agent coordination |
| `get_war_status` | Returns current war day + events | Grounding in battlefield reality |

---

## 💻 What Runs Where

| Component | Runs on | Size |
|---|---|---|
| LLM (Llama 3 / Mixtral) | Groq's servers (free) | Nothing on your machine |
| Embedding model | Your CPU (one time download) | ~80MB |
| ChromaDB vector store | Your local disk | ~5MB |
| SQLite database | Your local disk | <1MB |
| Streamlit UI | Your CPU | Minimal |

**Your CPU only runs the embedding model** (tiny, fast, ~20s one time).  
The actual AI responses use Groq's servers — completely free, very fast.

---

## 🆓 Groq Free Tier Limits

Groq's free tier (as of 2024) allows:
- ~30 requests per minute
- ~14,400 requests per day
- Unlimited projects

This is more than enough for this project. You will not hit limits in normal use.

If you do hit a rate limit, wait 60 seconds and try again.

---

## 🛠️ Troubleshooting

**"GROQ_API_KEY not set" error:**
- Make sure you renamed `.env.example` to `.env`
- Make sure your key starts with `gsk_`
- Make sure there are no spaces around the `=` sign

**"Authentication error" from Groq:**
- Your key may have expired or been regenerated
- Go to https://console.groq.com and create a new key

**"Rate limit" error:**
- Wait 60 seconds and try again
- Or switch to a different model in Settings

**ChromaDB error / empty responses:**
```bash
rm -rf data/chroma_db
python scripts/setup.py
```

**`sentence_transformers` install fails:**
```bash
pip install sentence-transformers --upgrade
```

**App won't start / import errors:**
```bash
# Make sure venv is activated
source venv/bin/activate          # Mac/Linux
venv\Scripts\activate             # Windows
pip install -r requirements.txt   # Re-install deps
```

---

## 🌟 Portfolio Notes

This project demonstrates:

- **Agentic AI** — ReAct loop (Reason → Tool → Observe → Answer), not just a chatbot
- **Multi-agent coordination** — Characters message each other autonomously via a message bus
- **RAG pipeline** — Custom chunking, sentence-transformer embeddings, ChromaDB retrieval
- **Prompt engineering** — 4 distinct character personas that stay in role
- **Persistent state** — SQLite-backed game state, conversation history, tool audit log
- **Clean architecture** — Modular, each component independently replaceable

The Mahabharata theme was chosen because it is one of humanity's greatest philosophical texts (the Bhagavad Gita is studied in universities worldwide), and provides rich material for exploring concepts of duty, loyalty, and moral complexity — themes that map naturally onto AI alignment and decision-making.

---

## 📝 License

MIT — free to use, modify, and showcase.

---

*"यदा यदा हि धर्मस्य..."*  
*"Whenever dharma declines, I manifest myself."* — Bhagavad Gita 4.7
