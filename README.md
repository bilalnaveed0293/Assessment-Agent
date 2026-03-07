# 📝 Assessment Agent — AI-Powered Assessment Creation System

A **stateful, conversational AI agent** that helps teachers create curriculum-aligned assessments for Grade 6 Science. The agent uses **LangGraph** for conversation orchestration, **Groq (LLaMA 3.3 70B)** for reasoning, and **ChromaDB** for semantic retrieval over textbook content.

> Built as a multi-turn, session-based chatbot where a teacher guides the agent through topic selection, content review, and assessment generation — all via a single REST API endpoint.

---

## 🎯 What It Does

A teacher interacts with the agent through a back-and-forth conversation:

```
Teacher: "Hello! I'm a grade 6 science teacher."
Agent:   "Welcome! I can help you create assessments aligned to curriculum
          learning outcomes. What topics would you like to assess?"

Teacher: "I want to create an assessment about matter and its properties.
          My students are weak in chemical changes."
Agent:   "Based on your request, here are the relevant curriculum areas:
          📘 Physical Sciences
            📗 Matter and its Interactions
              • [6.5.2.1.1] Exploring physical properties of matter...
              • [6.5.2.1.2] Understanding chemical changes of matter...
          Would you like to include all of these?"

Teacher: "Yes, include all of them."
Agent:   "Great! Here are the textbook content summaries for each LO...
          ✅ Approve all — say 'looks good'
          ❌ Reject some — specify which to remove"

Teacher: "Looks good, generate the assessment."
Agent:   "# 📝 Assessment
          ## 📘 Physical Sciences
          ### 📗 Matter and its Interactions
          **MCQ:** Which of the following is a chemical property...
          **Short Answer:** Explain how the law of conservation of mass..."
```

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        FastAPI Server                         │
│                     POST /answer endpoint                     │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────┐    ┌──────────────────────────────────────┐ │
│  │   Session    │    │         LangGraph State Machine       │ │
│  │   Manager    │    │                                      │ │
│  │ (in-memory)  │    │  ┌────────┐                          │ │
│  │              │    │  │ Router │──► greeting_node ──► END  │ │
│  │ • create     │    │  │  Node  │──► topic_analysis ──► END│ │
│  │ • get        │◄──►│  │        │──► lo_selection ──┐      │ │
│  │ • update     │    │  │        │──► content_retrieval ◄┘  │ │
│  │ • cleanup    │    │  │        │──► refine_content ──► END│ │
│  └─────────────┘    │  │        │──► generate_assessment    │ │
│                      │  └────────┘           ──► END        │ │
│                      └──────────────────────────────────────┘ │
│                                                              │
│  ┌──────────────────┐  ┌──────────────────┐  ┌────────────┐ │
│  │ Curriculum Service│  │ Retriever Service │  │ LLM Service│ │
│  │ (Excel → JSON     │  │ (ChromaDB +       │  │ (Groq API  │ │
│  │  hierarchy)       │  │  HuggingFace      │  │  + retry   │ │
│  │                   │  │  embeddings)      │  │  + fallback│ │
│  └──────────────────┘  └──────────────────┘  └────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

### Conversation Flow (LangGraph State Machine)

```
          ┌──────────┐
          │  Router  │ ◄── Entry point (every API call)
          │   Node   │     Reads state["phase"], dispatches
          └────┬─────┘
               │
    ┌──────────┼───────────┬──────────────┬──────────────┬───────────────┐
    ▼          ▼           ▼              ▼              ▼               ▼
┌────────┐ ┌──────────┐ ┌───────────┐ ┌──────────┐ ┌─────────┐ ┌───────────┐
│Greeting│ │  Topic   │ │    LO     │ │ Content  │ │ Refine  │ │ Generate  │
│  Node  │ │ Analysis │ │ Selection │ │Retrieval │ │ Content │ │Assessment │
└───┬────┘ └────┬─────┘ └─────┬─────┘ └────┬─────┘ └────┬────┘ └─────┬─────┘
    │           │             │             │            │             │
    │           │             │ (chains to) │            │             │
    │           │             └─────────────┘            │             │
    ▼           ▼                    ▼                   ▼             ▼
   END         END                  END                 END           END
                                                                (phase=completed)
```

**Key Design Decision**: The router node pattern. Every API call enters at the router, which inspects the session's current `phase` and dispatches to the correct handler. This enables true multi-turn conversations where each API call picks up exactly where the last one left off.

---

## 📁 Project Structure

```
Assessment-Agent/
├── app/
│   ├── __init__.py
│   ├── config.py                 # Centralized settings (.env driven)
│   ├── main.py                   # FastAPI app + lifespan (startup loads data)
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py             # POST /answer + GET /health endpoints
│   │
│   ├── graph/
│   │   ├── __init__.py
│   │   ├── builder.py            # LangGraph compilation (router node pattern)
│   │   ├── edges.py              # Routing logic (legacy, kept for reference)
│   │   └── nodes.py              # All 6 graph node functions + prompts
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── state.py              # ConversationState TypedDict
│   │   └── schemas.py            # Pydantic request/response models
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── curriculum.py         # Excel parser → domain/subdomain/LO hierarchy
│   │   ├── retriever.py          # ChromaDB vector store + semantic search
│   │   └── session.py            # In-memory session manager
│   │
│   └── utils/
│       ├── __init__.py
│       └── llm.py                # Groq LLM wrapper (retry + fallback)
│
├── data/
│   ├── LO.xlsx                   # Full curriculum Learning Outcomes
│   ├── test_lo.xlsx              # Test-related Learning Outcomes
│   ├── chunks.json               # Pre-chunked textbook content
│   └── curriculum.json           # Cached parsed curriculum (auto-generated)
│
├── run.py                        # Server launcher (python run.py)
├── requirements.txt              # All Python dependencies
├── .env                          # API keys (not in git)
├── .gitignore
├── test_setup.py                 # Phase 1 verification
├── test_data_layer.py            # Phase 2 verification
├── test_phase3.py                # Phase 3 verification
├── test_phase4.py                # Phase 4 verification
└── test_phase5.py                # Phase 5 verification (routing fix)
```

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.10+
- A free [Groq API key](https://console.groq.com/keys)

### 1. Clone the repository

```bash
git clone https://github.com/bilalnaveed0293/Assessment-Agent.git
cd Assessment-Agent
```

### 2. Create virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_TEMPERATURE=0.3
CHROMA_PERSIST_DIR=./chroma_db
CHROMA_COLLECTION_NAME=book_chunks
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHUNKS_PATH=./data/chunks.json
LO_EXCEL_PATH=./data/LO.xlsx
TEST_LO_EXCEL_PATH=./data/test_lo.xlsx
CURRICULUM_PATH=./data/curriculum.json
RETRIEVER_TOP_K=5
```

### 5. Run the server

```bash
python run.py
```

The server starts at **http://localhost:8000**. On first startup:
- Curriculum data is parsed from Excel files
- Textbook chunks are indexed into ChromaDB (may take 1-2 minutes)
- Subsequent startups are fast (loaded from cache)

### 6. Open Swagger UI

Visit **http://localhost:8000/docs** for the interactive API documentation.

---

## 📡 API Reference

### `POST /answer`

Send a message to the assessment agent. Maintains conversation state via `session_id`.

**Request:**

```json
{
  "question": "Hello! I'm a science teacher.",
  "session_id": null
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `question` | string | ✅ | The teacher's message |
| `session_id` | string | ❌ | Session ID from previous response. Omit for new session. |

**Response:**

```json
{
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "response": "Welcome! I can help you create assessments...",
  "phase": "greeting",
  "session_active": true
}
```

| Field | Type | Description |
|-------|------|-------------|
| `session_id` | string | Include this in subsequent requests |
| `response` | string | Agent's response (may contain markdown) |
| `phase` | string | Current conversation phase |
| `session_active` | bool | `false` when assessment is generated (session complete) |

### `GET /health`

Health check endpoint.

```json
{
  "status": "healthy",
  "active_sessions": 2,
  "curriculum_loaded": true,
  "retriever_loaded": true
}
```

---

## 💬 Conversation Phases

| Phase | Description | Teacher's Action |
|-------|-------------|-----------------|
| `greeting` | Agent greets and asks what teacher needs | Say hello or describe assessment needs |
| `present_los` | Agent shows matched domains/subdomains/LOs | Review the presented Learning Outcomes |
| `lo_selection` | Agent processes teacher's LO selection | Confirm all, select specific ones, or exclude some |
| `show_content` | Agent shows textbook content summaries per LO | Approve, reject, or request changes |
| `refine_content` | Agent refines based on teacher's feedback | Provide feedback on what to change |
| `completed` | Agent generates final assessment in markdown | Session ends |

---

## 🧪 Example Walkthrough

### Step 1 — Start a session

```bash
curl -X POST http://localhost:8000/answer \
  -H "Content-Type: application/json" \
  -d '{"question": "Hello! I am a grade 6 science teacher."}'
```

**Response:** `phase: "greeting"` — Agent greets and asks what you need.

### Step 2 — Describe topics

```bash
curl -X POST http://localhost:8000/answer \
  -H "Content-Type: application/json" \
  -d '{"question": "I want to create an assessment about matter and chemical reactions", "session_id": "YOUR-SESSION-ID"}'
```

**Response:** `phase: "present_los"` — Agent shows matching domains + LOs.

### Step 3 — Confirm LOs

```bash
curl -X POST http://localhost:8000/answer \
  -H "Content-Type: application/json" \
  -d '{"question": "Yes, include all of them", "session_id": "YOUR-SESSION-ID"}'
```

**Response:** `phase: "show_content"` — Agent shows textbook content summaries.

### Step 4 — Generate assessment

```bash
curl -X POST http://localhost:8000/answer \
  -H "Content-Type: application/json" \
  -d '{"question": "Looks good, generate the assessment", "session_id": "YOUR-SESSION-ID"}'
```

**Response:** `phase: "completed"` — Agent returns full markdown assessment with MCQs and short answer questions per Learning Outcome.

---

## 🛠️ Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| **LLM** | Groq (LLaMA 3.3 70B) | Fast inference, free tier, powerful reasoning |
| **Conversation Orchestration** | LangGraph | State machine for multi-turn flows with human-in-the-loop |
| **Vector Store** | ChromaDB | Local semantic search over textbook chunks |
| **Embeddings** | HuggingFace `all-MiniLM-L6-v2` | Free, local, 384-dim vectors |
| **API Framework** | FastAPI | Async, auto-docs (Swagger), Pydantic validation |
| **Curriculum Parsing** | openpyxl | Excel → structured JSON hierarchy |
| **Session Management** | In-memory (dict) | Simple, stateful, per-session tracking |

---

## 🔑 Key Design Decisions

### 1. Router Node Pattern (LangGraph)
Instead of using `set_entry_point("greeting")` which always starts at greeting, we use a **router node** as the entry point. It reads `state["phase"]` and dispatches to the correct handler, enabling true multi-turn conversations.

### 2. One Step Per API Call
Each graph invocation executes exactly **one handler node** and returns to `END`. The session state is persisted between calls, and the next call picks up where the previous one left off. This gives the teacher full control at each step.

### 3. LO Selection → Content Retrieval Chain
When the teacher confirms LOs, `lo_selection_node` chains directly into `content_retrieval_node` in a single graph execution — no extra round-trip needed.

### 4. LLM Retry + Fallback
The `LLMService` retries up to 3 times on Groq rate limits with exponential backoff, then falls back to the faster `llama-3.1-8b-instant` model if the primary model is unavailable.

### 5. Keyword + LLM Dual Reasoning
Topic matching uses both **keyword matching** (for structured `identified_domains` extraction) and **LLM reasoning** (for natural language response to the teacher). This ensures the structured data is reliable while the teacher sees a natural conversation.

---

## 🧪 Running Tests

```bash
# Phase 1: Setup verification
python test_setup.py

# Phase 2: Data layer (curriculum + retriever)
python test_data_layer.py

# Phase 3: LLM + LangGraph engine
python test_phase3.py

# Phase 4: FastAPI + bug fixes
python test_phase4.py

# Phase 5: Router fix + integration
python test_phase5.py
```

---

## 📊 Curriculum Coverage

The system covers **3 domains**, **10 subdomains**, and **30+ Learning Outcomes** for Grade 6 Science:

| Domain | Subdomains |
|--------|-----------|
| 🧬 **Life Sciences** | Structure & Function, Organization & Diversity, Ecosystems, Genetics |
| ⚛️ **Physical Sciences** | Matter & Interactions, Motion & Forces, Energy, Waves & Vibrations, Electromagnetism |
| 🌍 **Earth & Space Sciences** | Universe & Solar System, Earth System |

---

## ⚠️ Known Limitations

- **Session storage is in-memory** — sessions are lost on server restart. For production, use Redis or a database.
- **Keyword matching for LO extraction** — works well for direct topic mentions, but complex indirect descriptions may not match all relevant LOs.
- **No authentication** — the API is open. Add API key auth for production.
- **Single-user optimized** — concurrent heavy usage may hit Groq rate limits.

---

## 📄 License

This project was built as a technical assessment demonstrating Generative AI engineering skills including LangGraph orchestration, RAG pipelines, and conversational AI system design.
