# ⚔️ KURUKSHETRA: THE COGNITIVE MAHABHARATA
### Agentic AI Narrative Engine 

> *An AI-powered interactive story engine built on the ancient Indian epic Mahabharata.*  
> Talk to legendary characters, make decisions that reshape alliances, and watch AI agents reason, use tools, and message each other — all for free, no GPU needed.

---

## STEPS TO RUN
### STEP 1 — Get a Free Groq API Key


---

### STEP 2 — Set Your API Key


Open `.env` and replace the placeholder:

```
GROQ_API_KEY=gsk_your_actual_key_here
```

With your real key:

```
GROQ_API_KEY=gsk_abc123xyz...your_real_key
```

---

### STEP 3 — Install Python

>=3.10



### STEP 4 — Create a Virtual Environment (Recommended)

This keeps project dependencies isolated.

**Windows (Command Prompt):**
```bash
cd kurukshetra
python -m venv venv
venv\Scripts\activate
```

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



---

### STEP 6 — Run Setup (One Time Only)

```bash
python scripts/setup.py
```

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

## 🔧 The 5 Agent Tools

| Tool | What it does | When used |
|---|---|---|
| `search_lore` | Searches Mahabharata corpus via ChromaDB | Before making specific lore claims |
| `check_relationship` | Reads trust/respect/anger stats | Adjusting tone based on rapport |
| `recall_decisions` | Lists player's past decisions | Referencing player history |
| `send_message_to` | Posts to another character's inbox | Multi-agent coordination |
| `get_war_status` | Returns current war day + events | Grounding in battlefield reality |

---

## 🌟NOTES

This project demonstrates:

- **Agentic AI** — ReAct loop (Reason → Tool → Observe → Answer), not just a chatbot
- **Multi-agent coordination** — Characters message each other autonomously via a message bus
- **RAG pipeline** — Custom chunking, sentence-transformer embeddings, ChromaDB retrieval
- **Prompt engineering** — 4 distinct character personas that stay in role
- **Persistent state** — SQLite-backed game state, conversation history, tool audit log
- **Clean architecture** — Modular, each component independently replaceable

The Mahabharata theme was chosen because it is one of humanity's greatest philosophical texts , and provides rich material for exploring concepts of duty, loyalty, and moral complexity — themes that map naturally onto AI alignment and decision-making.

---
