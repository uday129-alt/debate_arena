# ⚡ AI Debate Arena

A production-grade **multi-agent AI debate platform** built with Streamlit, **Groq**, and MongoDB Atlas. Two autonomous agents—**Agent Alpha** (PRO) and **Agent Beta** (CON)—debate any topic with chain-of-thought reasoning, reflection, live streaming, and explainable AI visualization.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red)
![Groq](https://img.shields.io/badge/Groq-Llama--3.3-orange)
![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-green)

---

## Features

| Feature | Description |
|---------|-------------|
| **AI vs AI Debate** | Autonomous Alpha & Beta agents argue, rebut, and reflect |
| **Chain-of-Thought UI** | Expandable Thought → Evidence → Response blocks |
| **Reflection Prompting** | Self-critique after every round |
| **Live Streaming** | Token-by-token Groq streaming (with API key) |
| **MongoDB Persistence** | Debates, rounds, votes, memories, analytics |
| **AI Judge** | Scores logic, evidence, persuasion; detects fallacies |
| **6 Debate Styles** | Formal, Scientific, Philosophical, Aggressive, Meme, Startup |
| **Premium Dark UI** | Neon glassmorphism theme with progress & metrics |

---

## Architecture

```mermaid
flowchart TB
    subgraph UI["Streamlit UI"]
        APP[app.py]
        COMP[ui/components.py]
        LAY[ui/layouts.py]
    end

    subgraph Engine["Debate Engine"]
        DE[debate_engine.py]
        ALPHA[Alpha Agent]
        BETA[Beta Agent]
        REFL[Reflection Agent]
        JUDGE[Judge Service]
    end

    subgraph Data["Persistence"]
        MONGO[(MongoDB Atlas)]
        MEM[Memory Manager]
    end

    subgraph AI["Groq"]
        LLM[Llama 3.3 70B]
    end

    APP --> DE
    DE --> ALPHA & BETA
    DE --> REFL & JUDGE
    ALPHA & BETA --> LLM
    DE --> MONGO
    ALPHA & BETA --> MEM
    MEM --> MONGO
```

### Debate Flow (per round)

1. **Topic analysis** → strategic framing  
2. **Initial reasoning** → thesis formation  
3. **Evidence gathering** → facts & citations  
4. **Main response** → public argument  
5. **Rebuttal** → counter opponent  
6. **Reflection** → self-critique & improvement plan  
7. **Final summary** → closing round  

---

## Project Structure

```
debate.ai/
├── app.py                 # Main Streamlit entry point
├── config.py              # Environment configuration
├── requirements.txt
├── .env.example
│
├── agents/
│   ├── alpha_agent.py     # PRO / affirmative agent
│   ├── beta_agent.py      # CON / opposing agent
│   ├── reflection_agent.py
│   └── base_agent.py      # ReAct + CoT base class
│
├── services/
│   ├── debate_engine.py   # Multi-agent orchestration
│   ├── mongodb_service.py
│   ├── memory_manager.py
│   ├── prompt_manager.py
│   ├── judge_service.py
│   └── analytics_service.py
│
├── ui/
│   ├── components.py      # Reasoning blocks, voting, analytics
│   └── layouts.py         # Sidebar, columns, tabs
│
├── utils/
│   ├── streaming.py       # Groq streaming handler
│   └── helpers.py         # JSON parsing, transcripts
│
├── prompts/
│   └── debate_prompts.py  # Structured prompt templates
│
├── database/
│   └── models.py          # DebateSession, ReasoningBlock, etc.
│
└── assets/
    └── styles.css         # Futuristic dark theme
```

---

## Quick Start

### 1. Clone & install

```bash
cd debate.ai
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

### 2. Configure environment

Copy `.env.example` to `.env` and fill in:

```env
GROQ_API_KEY=gsk-...
GROQ_MODEL=llama-3.3-70b-versatile
MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/
DATABASE_NAME=debate_arena
```

> **Demo mode:** The app runs without API keys using simulated JSON responses.

### 3. Run

```bash
streamlit run app.py
```

Open **http://localhost:8501**

---

## MongoDB Atlas Setup

1. Create a free cluster at [mongodb.com/atlas](https://www.mongodb.com/atlas)
2. **Database Access** → create a user with read/write permissions  
3. **Network Access** → allow your IP (or `0.0.0.0/0` for Cloud deploy)  
4. **Connect** → copy the connection string into `MONGODB_URI`  
5. Collections are created automatically: `debates`, `rounds`, `memories`, `votes`, `analytics`

---

## Deployment

### Streamlit Community Cloud

1. Push repo to GitHub  
2. Go to [share.streamlit.io](https://share.streamlit.io)  
3. New app → select repo → main file: `app.py`  
4. Add secrets in **Advanced settings**:

```toml
GROQ_API_KEY = "gsk-..."
GROQ_MODEL = "llama-3.3-70b-versatile"
MONGODB_URI = "mongodb+srv://..."
DATABASE_NAME = "debate_arena"
```

### Render / Railway

```bash
# Start command
streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
```

Set the same environment variables in the platform dashboard.

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GROQ_API_KEY` | Recommended | Groq API key ([console.groq.com](https://console.groq.com/keys)) |
| `GROQ_MODEL` | No | Default: `llama-3.3-70b-versatile` |
| `GROQ_BASE_URL` | No | Default: `https://api.groq.com/openai/v1` |
| `MONGODB_URI` | No | MongoDB Atlas connection string |
| `DATABASE_NAME` | No | Default: `debate_arena` |
| `DEBATE_MAX_TOKENS` | No | Max tokens per completion |
| `DEBATE_TEMPERATURE` | No | Sampling temperature (0–1) |

---

## Usage

1. Enter a **debate topic** (or pick an example)  
2. Choose **style** and **rounds**  
3. Toggle **Reveal Reasoning** to show/hide Thought & Evidence  
4. Click **Start Debate** — watch agents debate round by round  
5. **Vote** for Alpha, Beta, or Tie  
6. **Download** the markdown transcript  
7. **Save** to MongoDB for later retrieval  

---

## Screenshots

> Add screenshots after first run:
> - Main arena (Alpha vs Beta columns)  
> - Chain-of-thought expanders  
> - AI Judge verdict panel  

---

## Future Improvements

- [ ] Voice debate mode (TTS/STT)  
- [ ] AI-generated avatars  
- [ ] Debate replay & public sharing links  
- [ ] Real-time spectator voting (WebSockets)  
- [ ] Tournament brackets  
- [ ] LangChain / CrewAI integration option  
- [ ] RAG-powered fact-checking with external sources  

---

## License

MIT — use freely for learning, demos, and production deployments.
