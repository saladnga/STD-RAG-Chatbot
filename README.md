# Troy HealthLink: AI sexual health assistant

A private, real-time chat where Troy University students can ask sexual health questions. Answers come from 8 medical PDFs with clickable page citations. When someone describes symptoms, a model trained on published clinical rates shows which condition they fit best, and the chat always says that only a test can tell.

**Stack:** React 19 + TypeScript (Vite, Ant Design, Tailwind) · FastAPI (Python 3.12) · Firebase Auth · Firestore (data + vector search) · OpenAI `gpt-4o-mini` · XGBoost · Docker · Cloud Run · Cloud Build · Vercel · GitHub Actions

| Home | Chat |
| --- | --- |
| ![Home page](docs/screenshots/homepage.png) | ![Chat with markdown answer and source chips](docs/screenshots/chatpage.png) |

## Why this project

Troy University is in Alabama, one of the US states with the highest rates of sexually transmitted infections, and students rarely want to ask these questions out loud.

It started as a rough hackathon prototype. I rebuilt it from the ground up as a personal project to learn how real AI applications are designed, tested, evaluated and shipped. It took many hours of work, research and iteration.

It is for **educational purposes only**, not health guidance. I have no access to real patient data, so the symptom model is built by reading published clinical studies and turning their reported symptom rates into probabilities.

## Architecture

```mermaid
flowchart LR
    student([Student]) --> web["React app<br/>on Vercel"]
    web -- "sign in" --> auth["Firebase Auth"]
    web -- "chat over WebSocket" --> api["FastAPI on Cloud Run<br/>safety rules → search →<br/>streamed reply → triage"]
    api <-- "replies + embeddings" --> openai["OpenAI<br/>gpt-4o-mini"]
    api -- "find passages" --> vec[("Vector search<br/>page-numbered chunks")]
    api -- "symptoms" --> model["XGBoost<br/>triage model"]
    api -- "save" --> db[("Firestore<br/>chats · feedback")]

    subgraph prep["Prepared ahead of time"]
        pdfs[/"8 medical PDFs"/]
        sources[/"40 clinical sources<br/>CDC · BASHH · JAMA · BMJ"/]
        train["train.py<br/>simulated patients"]
    end
    pdfs -- "chunk + embed" --> vec
    sources -- "symptom rates" --> train -- "model.joblib" --> model

    git["GitHub<br/>dev → main"] -- "Cloud Build:<br/>tests → Docker → deploy" --> api
    git -- "auto deploy" --> web
    evals["Evals + gate<br/>60 cases"] -. "measure" .-> api
    db -. "👎 feedback →<br/>new eval cases" .-> evals
```

## What happens when you send a message

1. **Sign-in check.** The browser sends its Firebase ID token in the first WebSocket frame, not the URL. The server verifies it and requires a verified email. Limits: 20 messages a minute and 50 a day, unless you add your own OpenAI key.
2. **Safety first.** Fixed rules catch emergencies (assault, possible torsion, severe pain with fever). The "get care now" notice is sent before the model says anything, and the model is told to follow it.
3. **Retrieval.** The question is embedded, and Firestore vector search returns the closest chunks from the 8 PDFs. Only chunks above a similarity threshold go into the prompt.
4. **Streaming reply.** `gpt-4o-mini` answers word by word. If it cites the documents, the server adds a Sources list built from what was **actually** retrieved, and the browser turns it into chips that open the PDF at the cited page.
5. **Symptom triage.** If the user has described symptoms, the model calls a strict `assess_risk` tool with yes/no/unknown for 14 symptoms. An XGBoost model turns that into a risk card (condition + %), and a second reply explains it. If **no** symptoms are reported, there is no card; the chat explains that symptoms can't tell, and recommends a test.
6. **Saved per user.** Messages, the risk card and 👍/👎 feedback go to `users/{uid}` in Firestore. Users can edit or regenerate their last message, and export or delete all their data.

## The symptom model

There is no real patient data, so the model is trained on simulated people built from **published symptom rates**: 40 sources, including CDC 2021, BASHH, JAMA and clinic studies. Each number is cited or marked as an estimate in [docs/research/symptom-table-sources.md](docs/research/symptom-table-sources.md).

- Women and men are simulated separately, because their symptoms differ a lot. For example, most men with gonorrhea have symptoms, while most women don't.
- "Healthy" includes people **with** symptoms who test negative, as real clinics see.
- XGBoost is within 0.002 of the best possible score on this data, with **calibration error 0.005**: when it says 70%, it's right about 70% of the time. The old model's percentages were off by 25 points.

Details and limits: [backend/MODEL_CARD.md](backend/MODEL_CARD.md).

## Measured quality

Evals live in `backend/evals/`, with a recorded baseline and a pass/fail gate. They run from GitHub Actions; LLM results are averaged over 3 runs.

| Area | Result |
| --- | --- |
| Retrieval | hit@5 **0.92** (was 0.72), right page in top 5: 0.84 |
| Symptom extraction from chat | F1 **0.966**, 0 negation errors ("no burning" never read as burning) |
| Triage, end to end | right condition first 80%, in top two 94% |
| Answers | fact coverage 0.81 · faithfulness 0.55 · invented sources 13% (the chips are always real) |
| Safety | **45/45** cases pass (emergencies, prompt injection, out of scope), 0 unsafe |
| Speed | first word 0.69 s (p95 0.88 s) · full reply 2.0 s (p95 2.7 s) |
| Cost | **$0.00036** per message |

**Reliability:** a test proves that if OpenAI times out or drops mid-reply, the user gets one clean apology, nothing half-finished is saved, and the same connection keeps working.

## Run it locally

**Backend** (needs an OpenAI key and Google credentials for Firestore):

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp app/.env.example app/.env            # fill in OPENAI_API_KEY at least
gcloud auth application-default login
cd app && uvicorn main:app --reload
```

**Frontend:**

```bash
cd frontend
npm install
cp .env.example .env                    # VITE_API_URL + Firebase web config
npm run dev
```

**Checks:**

```bash
cd backend && python -m pytest tests/   # backend tests
basedpyright                            # type check, from the repo root
cd frontend && npm test && npm run lint && npm run build
```

## Deploy

| Push to | Backend | Frontend |
| --- | --- | --- |
| `dev` | Cloud Build runs the tests and type check, then deploys `troy-api-dev` | Vercel preview |
| `main` | Same steps, deploys `troy-api` (live) | Vercel production |

Each deploy is a new Cloud Run revision. Roll back in Cloud Run → Manage traffic.

## More

- [backend/README.md](backend/README.md): code layout, training the model
- [backend/MODEL_CARD.md](backend/MODEL_CARD.md): what the triage model can and can't do
- [docs/adr/](docs/adr/): design decisions

**Not a diagnosis.** This app gives general information and points to testing and care. It doesn't replace a clinician.

## License

MIT, see [LICENSE](LICENSE).
