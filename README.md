# CAMEL — Seminar Demo (Teacher + Game Designer)

A short Streamlit app demonstrating [CAMEL: Communicative Agents for "Mind" Exploration of Large Language Model Society](https://arxiv.org/abs/2303.17760) (NeurIPS 2023).

Two LLM agents collaborate with minimal human input: a **Teacher** (AI User) and a **Game Designer** (AI Assistant). You enter one initial idea; the app refines it into a focused task and runs a live dialogue to design an educational game.

## What the app shows

| In the paper | In this app |
|--------------|-------------|
| AI User | **Teacher** (right, dark bubble) — learning goals, correctness |
| AI Assistant | **Game Designer** (left, light bubble) — mechanics, UX |
| Task Specifier | **Focused task** (center) — automatic |
| Role-playing | Plain-language prompts in `camel/prompts.py` |
| Human input | Single idea field on the setup screen only |

The idea does **not** appear in the chat feed (only in the top bar). Completion uses `TASK_DONE`; the UI shows **Task completed.**

## Install and run

### Requirements

- Python 3.10+
- OpenAI API key

```powershell
cd "c:\Study Codes\CAMEL"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### API key

```powershell
copy .env.example .env
```

Set `OPENAI_API_KEY` in `.env`, or enter the key in the sidebar.

### Start

```powershell
streamlit run app.py
```

Opens at `http://localhost:8501` by default.

### Flow

1. **Setup** — API key, model, max Teacher turns (2–8). Enter an idea → **Start collaboration**.
2. **Chat** — Focused task → Teacher ↔ Game Designer (streaming, Markdown).

After editing prompts, save and start a **new** collaboration.

## Suggested presentation (2–4 minutes)

1. Show the idea field: “This is all the human provides.”
2. Start collaboration — Focused task, then Teacher ↔ Game Designer.
3. Highlight role separation: pedagogy vs. game design.

## Project structure

```
app.py                 # Streamlit entry (streamlit run app.py)
camel/
  types.py             # Role (teacher | game_designer | system), Turn, RunConfig
  constants.py         # TASK_DONE, fallback messages
  display.py           # Teacher text for the chat UI
  prompts.py           # System prompts
  llm.py               # OpenAI client
  session.py           # Task specifier + agent loop
  ui/
    setup.py           # Setup page + sidebar
    chat_page.py       # Full-screen chat
    collaboration.py   # Live feed + session runner
    bubbles.py         # HTML/CSS + Markdown bubbles
.streamlit/config.toml
```

## Estimated cost

With `gpt-4o-mini`: roughly **5–15** API calls per run (task specifier + up to N Teacher turns, each with a Game Designer reply).
