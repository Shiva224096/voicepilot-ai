# VoicePilot AI — Prototype Brief

**Hackathon:** Build with Gemini · PS-02: Voice-Driven Agentic Workflow Automation
**One line:** A voice-first operations manager that lets an Indian SME owner speak in Hindi, English or Hinglish, get answers grounded in live business data, and approve follow-up actions from their phone.

## Problem
Indian manufacturing and trading SMEs (10–200 employees) run GST/TDS compliance, receivables, inventory, vendors and fleet across Tally, Excel, email and WhatsApp. The owner checks each one by hand, deadlines slip (a late GSTR-3B costs ₹10,000–50,000 in penalties and interest), overdue invoices turn into bad debt, and idle stock locks up working capital.

## Solution
VoicePilot turns a spoken command into a verified business action:
**Listen → Understand → Investigate → Decide → Approve → Execute → Verify → Report.**

- **Five specialist agents** (compliance, receivables, inventory, vendors/procurement, operations/fleet) with 28 tools that read live data and prepare actions.
- **Gemini 2.5 Flash function calling** picks the tools, answers only from tool results (no invented numbers) and replies in the user's language. If Gemini is unavailable, an offline Hindi/English rule engine answers from the same tools.
- **Human approval gate:** nothing is sent until a manager with the right role approves. Approval is idempotent (a repeated command never double-sends), every action is checked by reading the data back, and every step is written to an audit log.
- **Honest delivery:** WhatsApp/email reminders report real outcomes; an invalid number shows as *failed*, never as *sent*.
- **Phone-first PWA:** installs to the home screen, big mic button, Hindi/English voice input and spoken replies, lists become cards. Desktop gets a full command centre with tables and charts.
- **Security:** six roles with read/approve rights per domain, strict tenant isolation between companies, secrets only in environment variables.

## Five demo workflows
1. "Give me today's operations briefing" — ranked priorities across all five domains, dated in IST.
2. "Send payment reminder to Mehta & Sons and Reddy Hydraulics" — approval card → one sent, one honestly failed (invalid number).
3. "GST 3B is due in 3 days — send reminder to our CA" — draft email with the real due date from the statutory calendar (corrects the user if wrong).
4. "Which inventory has been sitting for more than 60 days?" → "Flag stock older than 120 days for clearance" — value locked per warehouse, flagged after approval and verified.
5. "Generate today's end-of-day FinOps report" — saved and viewable in the app.

Hindi works too: "आज की ऑपरेशंस ब्रीफिंग दो".

## Tech stack
Gemini API (google-genai, gemini-2.5-flash, function calling + audio transcription) · Python FastAPI · SQLAlchemy (SQLite / PostgreSQL) · React 18 + TypeScript + Tailwind + Recharts PWA · Web Speech API (hi-IN / en-IN) · Docker (Render or Google Cloud Run).

## Data and testing
Fully synthetic data for two fictional companies: 100 customers, 500 invoices, 300 SKUs in 3 warehouses, ~46 statutory compliance dates, 40 vendors, 120 POs, 150 bills, 42 maintenance/fleet items. 34 automated tests cover the blueprint's quality gates (grounding, approval gate, idempotency, honest failure, RBAC, tenant isolation, Hindi), the public-demo safeguards and every demo prompt.

## Prototype scope (honest notes)
- Voice uses browser speech recognition + Gemini instead of the streaming Gemini Live API.
- Sign-in is a demo persona picker, not Firebase Auth.
- Messages are simulated on the public demo; live Gmail/WhatsApp sending is built in but sends only to configured test recipients.
- Data is synthetic; Tally/Sheets/BigQuery import is a next step.

## Links
- Code: https://github.com/YOUR-USERNAME/voicepilot-ai
- Live demo: https://voicepilot-ai.onrender.com (use the exact URL Render shows)
- Demo video: ADD-LINK
