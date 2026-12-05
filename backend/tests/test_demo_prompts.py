"""Every prompt in docs/DEMO_TEST_PROMPTS.md must reach the right tool in the offline engine."""
import pytest

CASES = [
    ("Give me today's operations briefing", "get_morning_briefing"),
    ("60 दिन से ज़्यादा बकाया ग्राहक दिखाओ", "get_overdue_ar"),          # "show" must not prepare reminders
    ("Which customers are above 80% of their credit limit?", "get_credit_utilisation"),
    ("Show receivables aging summary", "get_ar_aging_summary"),
    ("Which customers have not ordered in the last 90 days?", "get_dormant_customers"),
    ("TDS payment schedule", "get_compliance_deadlines"),
    ("MSME vendor payment breaches", "get_vendor_payment_breach"),
    ("Which vendor rate contracts are expiring soon?", "get_contract_expiry"),
    ("Which batches are expiring in the next 30 days?", "get_expiry_items"),
    ("Godown mein 90 din se purana stock dikhao", "get_aging_inventory"),
    ("Kaunse customers ka payment 90 din se zyada pending hai?", "get_overdue_ar"),
    ("Send reminder to vendors with delayed POs", "prepare_vendor_reminder"),
]


@pytest.mark.parametrize("prompt,tool", CASES)
def test_prompt_routes_to_tool(client, owner, prompt, tool):
    d = client.post("/api/chat", json={"message": prompt}, headers=owner).json()
    tools = [s.get("tool") for s in d["steps"] if s.get("tool")]
    assert tools and tools[0] == tool, (prompt, tools)
