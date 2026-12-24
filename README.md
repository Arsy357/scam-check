# Verglas

*Verglas: thin, clear ice on a road. It looks safe until you step on it.*

Got a strange message, link or file? Share it to Verglas instead of opening it. It checks the message in Malay or English, opens links and files on a throwaway machine, and tells you what to do next.

## How it works

```mermaid
flowchart TD
  P[Your phone<br/>paste or share] --> W[Next.js server<br/>validates, holds the secret]
  W --> A[FastAPI service<br/>never opens links or files]
  A -->|link| B[Remote browser<br/>Cloudflare]
  A -->|file| E[Throwaway machine<br/>E2B, no internet]
  A -->|text, numbers masked| G[Gemini]
  B -->|picture and page text| S
  E -->|short report| S
  G -->|extra warning signs only| S
  S[Rules and score<br/>plain code] --> V[Verdict and fixed advice]
```

Every part except the rules is optional. If one is down or has no key, Verglas still answers and says what it could not check. It never calls something safe because a check failed.

## Accuracy

Measured on 40 made-up messages, 20 scams and 20 normal, in `apps/ai/eval/messages.json`:

| Version | Scams caught | False alarms |
| --- | --- | --- |
| Rules, first run | 10 of 20 | 0 of 20 |
| Rules, after adding 3 patterns the first run missed | 13 of 20 | 0 of 20 |
| Rules and Gemini | not measured yet | not measured yet |

The second row is flattering, because those patterns were added after seeing these messages. Most misses are stories with no obvious keyword, such as "Mum, this is my new number", which is what the model is for.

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
npm ci
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000. Add keys to `apps/ai/.env` to switch on each extra:

| Key | Switches on | Where to get it |
| --- | --- | --- |
| `GEMINI_API_KEY` | AI reading of messages, pages and screenshots | [Google AI Studio](https://aistudio.google.com) |
| `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` | Pictures of what is behind a link | Cloudflare, token permission "Browser Run - Edit" |
| `E2B_API_KEY` | Looking inside files | [E2B](https://e2b.dev) |
| `VIRUSTOTAL_API_KEY` | Known-malware lookup by fingerprint, non-commercial use only | [VirusTotal](https://www.virustotal.com) |

The Share button works on Android once the site is online: open it in Chrome and choose **Install app**.

## Test it

```bash
cd apps/ai && ruff check . && pytest && python -m eval.run      # add --ai to include Gemini
cd apps/web && npm run lint && npm run typecheck && npm test
```

Test samples are harmless files built by the tests. Never test with real malware.

## Android app

`apps/android` warns you by itself when a WhatsApp, Telegram or SMS notification looks like a scam. It runs the same rules as the server, on the phone, and **has no internet permission**, so it cannot send your messages anywhere.

GitHub builds it on every change and tests it on a virtual phone. To install a build, download **verglas-app** from the latest [Android run](https://github.com/Arsy357/scam-check/actions/workflows/android.yml), unzip it, and with your phone connected by USB run `adb install -r app-debug.apk`.

The rules are written once, in `apps/ai/app/rules.py`. After changing them, run `python -m eval.export_android` in `apps/ai`. A test fails if you forget.

It cannot see attachments, muted chats, or messages in a chat you have open.

## More

- [Product plan](docs/product.md): who it is for, what could kill it, and what has to be true at each stage
- [Privacy policy draft](docs/privacy.md)

- [Security design](docs/security.md): what could go wrong and what stops it
- [Scaling](docs/scaling.md): limits, costs and what changes with more users
