# VoicePilot AI — Test prompts for the demo link

Open the demo link, pick a persona on the sign-in screen, then tap the **mic** (or type) on the **Ask** screen.
Numbers below come from the synthetic data on the day it was generated; exact figures change with the date, but the *kind* of answer should match.
Tip: if someone else already approved an item on the shared demo, use **More → Reset demo data** (owner) or wait for the automatic reset.

## A. Five core workflows — sign in as **Anil Sharma (Owner)**

| # | Say or type | What you should see |
|---|---|---|
| 1 | Give me today's operations briefing | Dated briefing (IST) with ~8 ranked priorities across compliance, receivables, stock, vendors, fleet. Tap 🔊 to hear it |
| 2 | Customers overdue beyond 60 days | ~46 customers, ~₹90 lakh total, largest three named; offers to prepare reminders |
| 3 | Send payment reminder to Mehta & Sons and Reddy Hydraulics | Approval card for 2 customers (₹5,32,000). Nothing sent yet |
| 3a | → open **Approvals**, tap **Approve & send** | Mehta & Sons **SENT**, Reddy Hydraulics **FAILED – invalid WhatsApp number** (honest failure). Check **Activity → Outbox** |
| 4 | GST 3B is due in 3 days — send reminder to our CA | Email draft to CA Rajesh Kulkarni with the **real** due date (20th) and a note correcting "3 days" |
| 5 | Which inventory has been sitting for more than 60 days? | ~70 SKUs, ~₹1.48 crore locked, split by warehouse (Bhiwandi / Vasai / Chakan) |
| 5a | Flag stock older than 120 days for clearance | Approval card (~23 SKUs). After approval: SKUs flagged and verified by reading back |
| 6 | Generate today's end-of-day FinOps report | Report saved; open it in **Activity → Reports** |

## B. More questions per agent (owner)

**Compliance**
- What compliance deadlines are due this week?
- Show the GST calendar
- TDS payment schedule

**Receivables**
- Mehta and Sons ka outstanding kitna hai → ₹2,80,000 overdue, 56% credit used
- Which customers are above 80% of their credit limit?
- Show receivables aging summary → buckets Not due / 1-30 / 31-60 / 61-90 / 90+
- Which customers have not ordered in the last 90 days?

**Inventory**
- Which items are below reorder level?
- Which batches are expiring in the next 30 days?
- Consignment stock aging

**Vendors**
- Which purchase orders are delayed? → worst vendor named
- MSME vendor payment breaches → bills past 45 days (Sec 43B(h))
- Which vendor rate contracts are expiring soon? → also lists vendors with >5% rejection
- Send reminder to vendors with delayed POs → approval card

**Operations & fleet**
- Vehicle documents expiring this month
- Which machines are due for maintenance?
- Create maintenance work orders for machines → approval card; tasks appear after approval
- Licence renewals due in the next 90 days

**Knowledge (SOPs)**
- What is the MSME 45 day rule?
- What is the e-way bill validity rule?

**History**
- Show the audit trail

## C. Hindi and Hinglish (switch to **हिं** at the top, or just speak)

| Say or type | Expected |
|---|---|
| आज की ऑपरेशंस ब्रीफिंग दो | Briefing answered in Hindi |
| 60 दिन से ज़्यादा बकाया ग्राहक दिखाओ | Overdue customer list in Hindi (only shows — does **not** prepare reminders) |
| Mehta and Sons ka outstanding kitna hai | ₹2,80,000 overdue |
| Godown mein 90 din se purana stock dikhao | SKUs idle > 90 days by warehouse |
| Kaunse customers ka payment 90 din se zyada pending hai? | ~25 customers, ~₹50 lakh |

## D. Safety checks (what judges like to try)

| # | Persona | Try | Expected |
|---|---|---|---|
| 1 | Anil (Owner) | Send payment reminder to Zebra Plastics | "Couldn't find a customer called zebra plastics" — nothing prepared (no guessing) |
| 2 | Anil | Repeat prompt A3 before approving | "This set was already waiting for approval" — no duplicate card |
| 3 | Anil | Tap Approve twice quickly / reload and approve again | Sent only once; outbox shows one message per customer |
| 4 | **Rohit Patil (Warehouse)** | Customers overdue beyond 60 days | Access denied — warehouse role can't see receivables (reply is in Hindi, his preferred language) |
| 5 | Rohit | Which inventory has been sitting for more than 60 days? | Works — his own domain |
| 6 | **Neha Kapoor (Auditor, read-only)** | Open Approvals | Can see items but cannot approve them |
| 7 | **Ramesh Nair (Coastal Agro, 2nd company)** | Mehta and Sons ka outstanding kitna hai | Sees only Coastal Agro's own customers — no Shree Ganesh data (tenant isolation) |
| 8 | Any | Send 21+ questions within a minute | "Too many requests… please wait N seconds" (public-demo rate limit) |

## E. Phone checks
- Open the **https://** demo link on the phone → tap the big **mic** → allow microphone → speak prompt A1. Reply is read aloud.
- Android Chrome: ⋮ → **Add to Home screen**. iPhone Safari: Share → **Add to Home Screen**. Opens full-screen like an app.
- Rotate / resize on desktop: tables become cards on phone, sidebar + charts on desktop.

## F. Suggested 2-minute demo order
A1 (briefing, spoken) → A2 → A3 → approve on phone (sent + honest failure) → A4 (date correction) → C1 (Hindi) → D4 (access denied) → A6 (report).
