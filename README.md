---
title: VoicePilot AI
emoji: 🎙️
colorFrom: indigo
colorTo: green
sdk: docker
app_port: 7860
pinned: false
short_description: Voice-first FinOps operations manager for Indian SMEs
---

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
| **Hugging Face Spaces** (recommended) | Free, no card | `https://<you>-voicepilot-ai.hf.space` | HTTPS, so the phone mic works. Sleeps after ~48 h without visitors and wakes on the next visit |
| **Render** | Free, no card | `https://voicepilot-ai.onrender.com` | Needs the code on GitHub. Sleeps after 15 min idle; first visit then takes ~1 min |
| **Cloudflare quick tunnel** from your PC | Free | `https://<random>.trycloudflare.com` | Only works while your PC and `./start.ps1 -Public` are running; the link changes each time |

**Hugging Face in one command** (only Python needed):
```powershell
backend\.venv\Scripts\python.exe -m pip install huggingface_hub
$env:HF_TOKEN = "hf_your_write_token"; $env:GEMINI_API_KEY = "your_key_or_leave_empty"
backend\.venv\Scripts\python.exe backend\scripts\deploy_huggingface.py
```
**Render:** push this folder to a GitHub repo, then Render → New → Blueprint → pick the repo (`render.yaml` does the rest).

Full step-by-step instructions are in the guide PDF, section 12.

## What's inside

| Folder | Contents |
|---|---|
| `backend/app` | FastAPI gateway, five specialist agents (tools), Gemini orchestrator plus an offline rule engine, approvals/idempotency/audit, delivery (simulated or live Gmail and WhatsApp), end-of-day reports |
| `backend/tests` | 16 tests covering the blueprint's §14 quality gates: grounding, approval gate, idempotency, honest delivery failure, RBAC, tenant isolation, Hindi |
| `frontend/src` | React + TypeScript + Tailwind + Recharts PWA |
| `dummy-data` | The synthetic dataset as CSV files and an Excel workbook, plus a voice-command test set |
| `docs` | Step-by-step implementation guide (PDF) and screenshots |
| `Dockerfile` | One container (UI and API on a single HTTPS URL) for Hugging Face Spaces, Render or Google Cloud Run |
| `render.yaml`, `backend/scripts/deploy_huggingface.py` | Free public hosting setups |

## Five workflows (blueprint §6)
1. **Morning FinOps briefing**: "Give me today's operations briefing"
2. **AR follow-up**: "Find customers overdue beyond 60 days and prepare follow-up reminders"
3. **GST reminder to the CA**: "GST 3B is due in 3 days — send reminder to our CA" (the due date comes from the compliance calendar, and the reply corrects you if the date you said is wrong)
4. **Inventory aging**: "Which inventory has been sitting for more than 60 days?", then "Flag stock older than 90 days for clearance"
5. **End-of-day report**: "Generate today's end-of-day FinOps report"

## Enable Gemini
Set `GEMINI_API_KEY` in `backend/.env` (from https://aistudio.google.com/apikey) and restart the server. Without a key, the app runs a deterministic offline engine against the same tools and data. That engine is also the automatic fallback if a Gemini call fails.

## Tests
```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -q
```
