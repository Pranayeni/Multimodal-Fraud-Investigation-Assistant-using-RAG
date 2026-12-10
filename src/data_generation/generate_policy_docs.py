"""
Generates synthetic fraud-policy and investigation-guideline PDF documents.
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.units import inch

from src import config

POLICIES = [
    {
        "doc_id": "POLICY-001",
        "title": "Transaction Risk Scoring Policy",
        "sections": [
            ("Purpose", "This policy defines how transactions are scored for "
                        "fraud risk and the thresholds that trigger manual "
                        "investigation versus automatic action."),
            ("Risk Score Bands",
                "0-30 (Low): No action required, transaction processes normally.\n"
                "31-60 (Medium): Transaction is flagged for post-hoc review within 24 hours.\n"
                "61-85 (High): Transaction is held pending manual investigator review "
                "before settlement.\n"
                "86-100 (Critical): Transaction is automatically declined and the "
                "account is placed under temporary restriction pending investigation."),
            ("Contributing Risk Factors",
                "Risk score inputs include: deviation from customer's historical "
                "spend baseline, device fingerprint novelty, geolocation distance "
                "from last known transaction within an implausible time window, "
                "merchant category risk tier, payment method risk tier (wire "
                "transfers and gift cards score higher than in-network debit), "
                "and velocity of transactions in the trailing 1-hour and 24-hour windows."),
            ("Escalation", "Any transaction scoring in the Critical band must be "
                          "assigned to an investigator within 15 minutes during "
                          "business hours, or immediately queued for the next shift "
                          "otherwise."),
        ],
    },
    {
        "doc_id": "POLICY-002",
        "title": "Account Takeover (ATO) Investigation Guideline",
        "sections": [
            ("Purpose", "Provides a standard investigative checklist for "
                        "suspected account takeover cases."),
            ("Initial Triage Checklist",
                "1. Confirm whether a password reset, email change, or phone "
                "number change occurred in the prior 24 hours.\n"
                "2. Compare the device/browser fingerprint of the suspicious "
                "session against the account's historical device history.\n"
                "3. Check for new payees, beneficiaries, or linked accounts "
                "added immediately before the suspicious transaction(s).\n"
                "4. Review IP geolocation against the customer's established "
                "home and travel locations.\n"
                "5. Determine transaction velocity - ATO fraud typically shows "
                "multiple rapid transactions within a single session."),
            ("Containment Actions",
                "If two or more ATO indicators are confirmed, the investigator "
                "must: freeze outbound transfers, force a credential reset via "
                "an out-of-band channel (not the compromised email/phone), and "
                "notify the customer through a verified alternate contact method."),
            ("Documentation Requirements",
                "Every ATO investigation must produce a case file including: "
                "timeline of events, list of confirmed indicators, evidence "
                "artifacts (screenshots, logs), and final disposition "
                "(confirmed fraud / false positive / inconclusive)."),
        ],
    },
    {
        "doc_id": "POLICY-003",
        "title": "Device and Location Anomaly Detection Guideline",
        "sections": [
            ("Purpose", "Defines how device anomalies and location mismatches "
                        "should be evaluated during investigation."),
            ("Device Anomaly Criteria",
                "A device is considered anomalous if any of the following are "
                "true: it has never been associated with the account before, "
                "it matches known emulator/virtual-machine fingerprint patterns, "
                "or it appears in a shared fraud-device blocklist maintained "
                "by the risk team."),
            ("Impossible Travel Rule",
                "A location mismatch is classified as 'impossible travel' when "
                "two transactions requiring physical presence occur at "
                "locations whose distance could not plausibly be covered by "
                "any commercial transportation method in the elapsed time "
                "between the transactions. Investigators should use a "
                "conservative maximum speed assumption of 900 km/h (commercial "
                "flight) when evaluating plausibility, and flag anything that "
                "would require faster travel."),
            ("Investigator Action",
                "Confirmed impossible-travel or blocklisted-device cases must "
                "be escalated to Critical risk regardless of transaction "
                "amount, and the second (later, anomalous) transaction should "
                "be treated as the higher-confidence fraud indicator."),
        ],
    },
    {
        "doc_id": "POLICY-004",
        "title": "High-Value and Structuring Transaction Guideline",
        "sections": [
            ("Purpose", "Guidance for investigating unusually large "
                        "transactions and potential structuring/smurfing behavior."),
            ("High-Value Anomaly Definition",
                "A transaction is a high-value anomaly if its amount exceeds "
                "the customer's trailing 12-month average single-transaction "
                "amount by more than 10 standard deviations, OR exceeds "
                "$3,000 for an account with no prior transaction history above $500."),
            ("Structuring Indicators",
                "Investigators should watch for multiple transactions just "
                "below regulatory reporting thresholds (e.g. repeatedly "
                "$9,000-$9,999 when the threshold is $10,000), rapid "
                "pass-through of funds shortly after receipt, and sudden "
                "activity on previously dormant accounts."),
            ("Regulatory Note",
                "Confirmed structuring patterns require a Suspicious Activity "
                "Report (SAR) filing in accordance with applicable AML "
                "regulations. This is a compliance requirement, not optional guidance."),
        ],
    },
]


def _build_policy_pdf(policy: dict, output_path):
    doc = SimpleDocTemplate(str(output_path), pagesize=letter,
                             topMargin=0.75 * inch, bottomMargin=0.75 * inch)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("PolicyTitle", parent=styles["Title"], fontSize=16)
    heading_style = ParagraphStyle("PolicyHeading", parent=styles["Heading2"], spaceBefore=12)
    body_style = ParagraphStyle("PolicyBody", parent=styles["Normal"], spaceAfter=6)

    story = [Paragraph(f"{policy['doc_id']}: {policy['title']}", title_style), Spacer(1, 10)]
    for heading, text in policy["sections"]:
        story.append(Paragraph(heading, heading_style))
        for line in text.split("\n"):
            story.append(Paragraph(line, body_style))
    doc.build(story)


def generate_policy_docs():
    output_paths = []
    for policy in POLICIES:
        path = config.POLICIES_DIR / f"{policy['doc_id']}.pdf"
        _build_policy_pdf(policy, path)
        output_paths.append(path)
    print(f"Generated {len(output_paths)} policy/guideline PDFs in {config.POLICIES_DIR}")
    return output_paths


if __name__ == "__main__":
    generate_policy_docs()
