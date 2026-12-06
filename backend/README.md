# Troy HealthLink Backend

FastAPI server for the chat, RAG and symptom-triage model. Runs as a Docker image on Cloud Run.

## Layout

```
backend/
├── app/                    # everything the server runs (the Docker image copies only this)
│   ├── main.py             # creates the app, mounts the routes, loads the model at startup
│   ├── config.py           # every setting, typed (pydantic-settings), from env vars or app/.env
│   ├── llm.py              # OpenAI clients with one timeout and retry policy
│   ├── store.py            # the one place that reads and writes Firestore (profiles, chats, messages)
│   ├── api/
│   │   ├── deps.py         # Firebase login check, admin check, rate limits
│   │   ├── ws.py           # the chat WebSocket (/ws/chat)
│   │   ├── sessions.py     # list, rename, delete chats; chat history
│   │   ├── profile.py      # profile and the user's own OpenAI key
│   │   ├── frames.py       # typed WebSocket frames (mirrored in frontend/src/lib/frames.ts)
│   │   └── rag.py          # PDF upload, /rag/ask, /rag/stats, /rag/pdf/{name}
│   ├── chat/               # analysis.py: prompts, RAG context, ML call; safety.py: red-flag rules
│   ├── retrieval/          # Firestore vector search (retriever), PDF ingestion, prompt templates
│   ├── triage/             # train.py, model loader, assess_risk tool (extract.py), model files
│   ├── prompts/            # every prompt as a .md file
│   └── data/pdf/           # the source PDFs
├── evals/                  # retrieval, triage and LLM-judged evals with a baseline and thresholds
├── MODEL_CARD.md           # what the triage model can and can't do
├── tests/                  # pytest, run in CI and before every deploy
└── test_*.py               # manual benchmarks against a running server (need real credentials)
```

## Run locally

```bash
cd backend
pip install -r requirements-dev.txt
cp app/.env.example app/.env          # fill in OPENAI_API_KEY at least
gcloud auth application-default login # Firestore credentials
cd app && uvicorn main:app --reload
```

Tests: `cd backend && python -m pytest tests/`. The real-Firestore test runs only when Google credentials are available.

## Train the model

```bash
cd backend/app
python -m triage.train
```

Draws training rows from the symptom table in `triage/train.py`, compares naive Bayes with XGBoost, and writes `model.joblib`, `feature_spec.json` and `training_report.json` into `triage/`. What the model can and can't do: [MODEL_CARD.md](MODEL_CARD.md).
