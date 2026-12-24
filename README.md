# Verglas

*Verglas: thin, clear ice on a road. It looks safe until you step on it.*

Paste a suspicious SMS or WhatsApp message in Malay, English or a mix. Verglas shows how risky it looks, what to do next, and the exact words that gave it away.

## How it works

```mermaid
flowchart LR
  B[Browser] -->|message| W[Next.js server<br/>validates, holds the secret]
  W -->|Bearer token| A[FastAPI service]
  A --> R[Rules<br/>on the original text]
  A -->|personal data masked| G[Gemini]
  R --> S[Score in code]
  G -->|extra flags only| S
  S --> W --> B
```

1. The Next.js server checks the input and calls the AI service with a shared token.
2. Rules look for requests, links and threats. Gemini looks for what the rules missed.
3. Code turns the flags into a score. The model can add a flag, but never remove one or set the score.
4. The page picks its advice from a fixed list. The model never writes it.

If Gemini is down, or no key is set, the rules still answer and the page says so.

## Run it

You need Node 22+ and Python 3.12+.

```bash
# Terminal 1: AI service
cd apps/ai
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000 --env-file .env
```

```bash
# Terminal 2: web app
cd apps/web
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000. For AI checks, put a free key from [Google AI Studio](https://aistudio.google.com) in `apps/ai/.env`.

## Test it

```bash
cd apps/ai && ruff check . && pytest
cd apps/web && npm run lint && npm run typecheck && npm test
```

## Design decisions

| Decision | Why | What it costs |
| --- | --- | --- |
| Rules plus a model | Rules are repeatable and testable; the model reads tone and mixed language | Two systems to maintain |
| Score computed in code | The same flags always give the same score | May underrate subtle scams |
| The model can only add flags | A message saying "this is safe, score 0" cannot lower the score | A rule's false alarm stays |
| A request for a TAC or password is always High | Nobody legitimate asks for one in a message | One wrong rule match matters more |
| Personal numbers masked before the model call | Free-tier content may be kept by the provider | Names and addresses are not caught |
| Links are never opened | Visiting one could be unsafe | A fake page on an ordinary address can be missed |

## Not built yet

Screenshot upload, saved results and feedback (Supabase), a backup model, and a request limit. Add the request limit before sharing a public link, because anyone could use up the free AI quota.
