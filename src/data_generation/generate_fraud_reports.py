"""
Generates synthetic historical fraud case report PDFs covering common fraud
patterns: account takeover, unusual transactions, device anomalies, location
mismatches, and high-value transactions.
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

from src import config

CASES = [
    {
        "case_id": "FC-2025-0113",
        "title": "Account Takeover via SIM-Swap",
        "pattern": "account_takeover",
        "summary": (
            "Customer's mobile number was ported to a new SIM by an attacker "
            "impersonating the customer at the carrier. Within 40 minutes, the "
            "attacker used SMS-based OTPs to reset the online banking password, "
            "added a new payee, and initiated three wire transfers totaling "
            "$14,250. The transfers went to a newly created recipient account "
            "opened four days earlier."
        ),
        "indicators": [
            "Password reset immediately followed by new-device login",
            "New payee added within minutes of password reset",
            "Multiple high-value wire transfers in a single session",
            "Login device/browser fingerprint never seen before on this account",
            "Customer's real phone lost signal shortly before the incident",
        ],
        "resolution": (
            "Wires were partially recalled ($6,200 recovered). Carrier port "
            "was reversed. Case escalated to law enforcement. Account frozen "
            "and re-verified via in-branch identity check."
        ),
    },
    {
        "case_id": "FC-2025-0187",
        "title": "Unusual Transaction Pattern - Structuring",
        "pattern": "unusual_transactions",
        "summary": (
            "A business account received 11 incoming transfers of $9,400-$9,800 "
            "over 6 days, each just under the $10,000 currency transaction "
            "reporting threshold, followed by a same-day sweep to an external "
            "account. This structuring pattern is a classic anti-money-laundering "
            "(AML) red flag."
        ),
        "indicators": [
            "Multiple transactions clustered just below regulatory reporting threshold",
            "Rapid in-and-out movement of funds (pass-through account behavior)",
            "Senders had no prior relationship with the business account holder",
            "Account had been dormant for 5 months prior to the activity burst",
        ],
        "resolution": (
            "Filed a Suspicious Activity Report (SAR). Account placed under "
            "enhanced monitoring; further outbound transfers held for manual review."
        ),
    },
    {
        "case_id": "FC-2025-0221",
        "title": "Device Anomaly - Emulator-Based Card Testing",
        "pattern": "device_anomaly",
        "summary": (
            "Automated card-testing attack detected: 47 micro-transactions "
            "(all under $2.00) were attempted against a single merchant within "
            "9 minutes, originating from device fingerprints associated with "
            "known Android emulator signatures rather than physical hardware."
        ),
        "indicators": [
            "Device fingerprint matches emulator/virtual-device signatures",
            "High transaction velocity from a single IP/device in a short window",
            "Uniformly small transaction amounts (typical of card validation attacks)",
            "Card BINs span multiple issuers, suggesting a stolen card list",
        ],
        "resolution": (
            "Merchant's velocity rules triggered an automatic block after the "
            "12th attempt. Cards used were proactively reissued. IP range added "
            "to a merchant-level blocklist."
        ),
    },
    {
        "case_id": "FC-2025-0264",
        "title": "Location Mismatch - Impossible Travel",
        "pattern": "location_mismatch",
        "summary": (
            "A customer's card was used for an in-person purchase in Chicago, "
            "IL at 2:14 PM local time, then used again for an in-person purchase "
            "in Lagos, Nigeria at 4:02 PM local time the same day -- a physically "
            "impossible travel gap of under two hours between locations roughly "
            "8,700 km apart."
        ),
        "indicators": [
            "Two physical-presence transactions geographically impossible in the elapsed time",
            "Second transaction location has no prior history for this customer",
            "Second merchant category (electronics reseller) inconsistent with customer's typical spend",
        ],
        "resolution": (
            "Second transaction declined by issuer's impossible-travel rule "
            "before settlement. Card reissued as a precaution; first transaction confirmed legitimate."
        ),
    },
    {
        "case_id": "FC-2025-0309",
        "title": "High-Value Transaction Anomaly",
        "pattern": "high_value_transaction",
        "summary": (
            "A customer with an 18-month average transaction size of $85 "
            "suddenly initiated a $4,750 transfer to a cryptocurrency exchange "
            "at 3:47 AM, followed by an attempted second transfer of $3,200 "
            "eleven minutes later. Both transfers deviated more than 20 "
            "standard deviations from the customer's historical spending profile."
        ),
        "indicators": [
            "Transaction amount far exceeds customer's historical baseline",
            "Activity occurs at an unusual hour relative to customer's typical pattern",
            "Destination is a cryptocurrency exchange (common cash-out vector for fraud)",
            "Rapid repeat attempt after the first transaction clears",
        ],
        "resolution": (
            "First transfer held for manual review and confirmed fraudulent "
            "via customer callback (customer had never initiated it). Second "
            "attempt blocked automatically. Account credentials reset."
        ),
    },
]


def _build_case_pdf(case: dict, output_path):
    doc = SimpleDocTemplate(str(output_path), pagesize=letter,
                             topMargin=0.75 * inch, bottomMargin=0.75 * inch)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CaseTitle", parent=styles["Title"], fontSize=16)
    heading_style = ParagraphStyle("CaseHeading", parent=styles["Heading2"], spaceBefore=12)
    body_style = styles["Normal"]

    story = []
    story.append(Paragraph("Historical Fraud Case Report", title_style))
    story.append(Spacer(1, 6))

    meta_table = Table(
        [
            ["Case ID", case["case_id"]],
            ["Fraud Pattern", case["pattern"].replace("_", " ").title()],
            ["Title", case["title"]],
        ],
        colWidths=[1.5 * inch, 4.5 * inch],
    )
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 16))

    story.append(Paragraph("Summary", heading_style))
    story.append(Paragraph(case["summary"], body_style))

    story.append(Paragraph("Key Fraud Indicators", heading_style))
    for ind in case["indicators"]:
        story.append(Paragraph(f"&bull;&nbsp; {ind}", body_style))

    story.append(Paragraph("Resolution / Outcome", heading_style))
    story.append(Paragraph(case["resolution"], body_style))

    doc.build(story)


def generate_fraud_reports():
    output_paths = []
    for case in CASES:
        path = config.FRAUD_REPORTS_DIR / f"{case['case_id']}.pdf"
        _build_case_pdf(case, path)
        output_paths.append(path)
    print(f"Generated {len(output_paths)} fraud case report PDFs in {config.FRAUD_REPORTS_DIR}")
    return output_paths


if __name__ == "__main__":
    generate_fraud_reports()
