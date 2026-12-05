# VoicePilot AI

A voice-first operations manager for Indian manufacturing and trading SMEs. Built for the "Build with Gemini" hackathon, PS-02: Voice-Driven Agentic Workflow Automation.

You speak or type a question in English, Hindi or Hinglish. VoicePilot answers from live data, prepares the follow-up action, waits for your approval, then sends it. It checks that the action actually happened and writes every step to an audit log.

The app is built mainly for phones: it installs as a PWA, has a bottom tab bar with a large mic button, and lays tables out as cards. On a desktop it switches to a sidebar, full tables and charts.

## Quick start (Windows, no Node.js needed)

```powershell
./start.ps1
```

Then open **http://localhost:8000** and pick a demo persona. The UI is already built into `frontend/dist`. To use it from your phone, see **docs/VoicePilot_Implementation_Guide.pdf**, section 6. The microphone only works over HTTPS.

## Put it online for free (public link)

Any visitor can open the link on a phone or a desktop, no install. The public build runs in **public demo mode** (`PUBLIC_DEMO=true`): messages are always simulated, each visitor is rate-limited, Gemini answers have a daily budget (after that the offline engine answers), and the fictional data resets every 6 hours. A banner tells visitors all this.

| Option | Cost | Link | Notes |
|---|---|---|---|
| **Render** (recommended) | Free plan | `https://voicepilot-ai.onrender.com` | HTTPS, so the phone mic works. Needs the code on GitHub. Sleeps after 15 min idle; first visit then takes ~1 min |
| **Cloudflare quick tunnel** from your PC | Free | `https://<random>.trycloudflare.com` | Only works while your PC and `./start.ps1 -Public` are running; the link changes each time |

**Render:** push this folder to a public GitHub repo, then Render → New → Blueprint → pick the repo. `render.yaml` does the rest; paste your `GEMINI_API_KEY` when asked (optional).

Full step-by-step instructions are in the guide PDF, section 12.

## What's inside

| Folder | Contents |
|---|---|
| `backend/app` | FastAPI gateway, five specialist agents (tools), Gemini orchestrator plus an offline rule engine, approvals/idempotency/audit, delivery (simulated or live Gmail and WhatsApp), end-of-day reports |
| `backend/tests` | 34 tests covering the blueprint's §14 quality gates (grounding, approval gate, idempotency, honest delivery failure, RBAC, tenant isolation, Hindi), the public-demo safeguards and the demo prompts |
| `frontend/src` | React + TypeScript + Tailwind + Recharts PWA |
| `dummy-data` | The synthetic dataset as CSV files and an Excel workbook, plus a voice-command test set |
| `docs` | Step-by-step implementation guide (PDF) and screenshots |
| `Dockerfile` | One container (UI and API on a single HTTPS URL) for Render or Google Cloud Run |
| `render.yaml` | Free public hosting on Render (Blueprint) |

## Five workflows (blueprint §6)
1. **Morning FinOps briefing**: "Give me today's operations briefing"
2. **AR follow-up**: "Find customers overdue beyond 60 days and prepare follow-up reminders"
3. **GST reminder to the CA**: "GST 3B is due in 3 days — send reminder to our CA" (the due date comes from the compliance calendar, and the reply corrects you if the date you said is wrong)
4. **Inventory aging**: "Which inventory has been sitting for more than 60 days?", then "Flag stock older than 90 days for clearance"
5. **End-of-day report**: "Generate today's end-of-day FinOps report"

## Enable Gemini
Set `GEMINI_API_KEY` in `backend/.env` (from https://aistudio.google.com/apikey) and restart the server. Without a key, the app runs a deterministic offline engine against the same tools and data. That engine is also the automatic fallback if a Gemini call fails.

## Prototype brief
See [docs/PROTOTYPE_BRIEF.md](docs/PROTOTYPE_BRIEF.md) for the problem, solution, demo workflows and scope notes. All data in this repository is synthetic and fictional.

## Try it
[docs/DEMO_TEST_PROMPTS.md](docs/DEMO_TEST_PROMPTS.md) lists tested prompts for every agent, in English, Hindi and Hinglish, plus safety checks and a 2-minute demo order.

## License
MIT, see [LICENSE](LICENSE).

## Tests
```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -q
```
