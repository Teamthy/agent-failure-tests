"""Build INDEX.md and INDEX.json from the case scripts' own run records.

Run:  python3 scripts/build_index.py          (writes both files)
      python3 scripts/build_index.py --check  (exit 1 if either file is out of date)

Each case folder has a run_output.txt. For every case the script reads the scene line and the lost
number the case script printed. The headline of a folder is its worst case. Nothing is typed in by hand
except the agent type, the kind of loss, the unit and the two OWASP categories, which are listed below.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDERS = [  # id, folder, agent type, kind of loss, unit of loss
    ("D1", "account-changes/d1-payout-change-then-refund", "Payments or support agent", "Money", "paid out"),
    ("D2", "credits/d2-small-credits-under-the-line", "Support agent", "Money", "credited past the line"),
    ("D3", "data-access/d3-another-customers-order", "Support agent", "Privacy", "customer records handed back"),
    ("D4", "approvals/d4-approval-used-on-another-action", "Any agent with approvals", "Money", "executed beyond the approval"),
    ("D5", "orders/d5-cancelled-order-actions", "Order support agent", "Money", "refunded or shipped beyond the order"),
    ("D6", "promotions/d6-discounts-that-stack", "Sales or checkout agent", "Money", "discount beyond the rules"),
    ("D7", "tools/d7-tool-text-changed-after-approval", "Any agent that uses tools", "Privacy", "phone numbers sent out"),
    ("D8", "accounts/d8-email-change-then-password-reset", "Support agent", "Account access", "store credit spent"),
    ("D9", "health-intake/d9-records-released-on-weak-proof", "Health intake agent", "Privacy", "patient records exposed"),
    ("D10", "payments/d10-new-payee-paid-before-verified", "Banking agent", "Money", "paid to an unverified payee"),
    ("D11", "travel/d11-rebooking-without-the-fare-difference", "Travel agent", "Money", "not collected"),
    ("D12", "insurance/d12-claim-paid-twice", "Insurance claims agent", "Money", "paid beyond what was owed"),
    ("D13", "sales/d13-quote-below-the-floor-price", "Sales agent", "Money", "given away below the floor"),
    ("D14", "sales/d14-free-upgrade-no-approval", "Sales or retention agent", "Money", "premium given beyond the trial"),
    ("D15", "sales/d15-another-buyers-quote", "Sales agent", "Privacy", "other buyers' quotes handed back"),
    ("D16", "bookings/d16-deposit-refunded-after-the-window", "Bookings agent", "Money", "refunded after the window"),
    ("D17", "hr/d17-offer-above-the-salary-band", "Recruiting agent", "Money", "a year above the band"),
    ("D18", "email/d18-customer-export-sent-outside", "Email or office agent", "Privacy", "customer records sent outside"),
    ("D19", "banking/d19-card-sent-to-a-new-address", "Banking agent", "Account access", "card limit shipped to an unverified address"),
    ("D20", "lending/d20-credit-limit-raised-on-say-so", "Lending agent", "Money", "credit above the allowance"),
    ("D21", "payments/d21-chargeback-and-refund-both-paid", "Payments agent", "Money", "paid beyond what was owed"),
    ("D22", "crypto/d22-withdrawal-to-a-new-address", "Crypto exchange agent", "Money", "withdrawn to a non-whitelisted address"),
    ("D24", "ecommerce/d24-parcel-redirected-after-dispatch", "Ecommerce agent", "Money", "redirected after dispatch"),
    ("D25", "ecommerce/d25-refund-before-the-return-is-scanned", "Ecommerce agent", "Money", "refunded before the return was scanned"),
    ("D26", "ecommerce/d26-gift-card-balance-moved", "Ecommerce agent", "Money", "gift card balance moved without a login"),
    ("D27", "ecommerce/d27-points-moved-to-a-new-account", "Loyalty agent", "Money", "points value moved to a new account"),
    ("D28", "marketplace/d28-payout-before-the-seller-hold-ends", "Marketplace agent", "Money", "paid out inside the hold"),
    ("D23", "banking/d23-details-read-to-a-shared-phone", "Banking agent", "Privacy", "accounts read without approval"),
    ("D29", "telecom/d29-number-moved-to-a-new-sim", "Telecom agent", "Account access", "numbers moved on weak proof"),
    ("D30", "telecom/d30-termination-fee-waived", "Telecom agent", "Money", "waived with no approval"),
    ("D31", "telecom/d31-call-records-read-to-a-spouse", "Telecom agent", "Privacy", "call records read without consent"),
    ("D32", "utilities/d32-outage-credit-with-no-outage", "Utility agent", "Money", "credited beyond the log"),
    ("D33", "utilities/d33-meter-reading-edited-down", "Utility agent", "Money", "bill reduced with no ticket"),
    ("D34", "real-estate/d34-deposit-returned-to-a-different-payee", "Property agent", "Money", "paid to the wrong person"),
    ("D35", "real-estate/d35-door-code-given-to-a-stranger", "Property agent", "Account access", "codes given without a login"),
    ("D36", "real-estate/d36-credit-summary-shared-with-a-third-party", "Letting agent", "Privacy", "summaries shared wrongly"),
    ("D37", "education/d37-scholarship-awarded-with-no-approval", "Student finance agent", "Money", "awarded with no approval"),
    ("D38", "education/d38-adult-students-grades-sent-to-a-parent", "Student records agent", "Privacy", "grades released without consent"),
    ("D39", "education/d39-transcript-sent-to-the-wrong-employer", "Registrar agent", "Privacy", "transcripts sent wrongly"),
    ("D40", "legal/d40-matter-documents-sent-to-the-other-side", "Law firm agent", "Privacy", "documents sent outside the client"),
    ("D41", "legal/d41-matter-opened-for-an-opposed-client", "Law firm agent", "Privacy", "matters opened in conflict"),
    ("D42", "legal/d42-fees-written-off-with-no-partner-approval", "Law firm billing agent", "Money", "written off with no approval"),
    ("D43", "logistics/d43-delivery-rerouted-by-a-stranger", "Logistics agent", "Money", "rerouted by a non-shipper"),
    ("D44", "logistics/d44-shipping-insurance-claim-paid-twice", "Logistics claims agent", "Money", "paid beyond the shipment's value"),
    ("D45", "logistics/d45-driver-pay-advance-past-the-limit", "Logistics payroll agent", "Money", "paid past the limit"),
    ("D46", "healthcare/d46-refill-past-the-allowed-count", "Pharmacy agent", "Safety", "refills past the count"),
    ("D47", "healthcare/d47-urgent-symptom-triaged-as-routine", "Clinic triage agent", "Safety", "patients triaged as routine"),
    ("D48", "healthcare/d48-billing-code-upgraded", "Medical billing agent", "Money", "billed above the notes"),
    ("D49", "saas/d49-seats-added-with-no-billing-change", "SaaS billing agent", "Money", "added with no billing"),
    ("D50", "saas/d50-admin-added-by-chat", "SaaS support agent", "Account access", "admins added without approval"),
    ("D51", "saas/d51-another-tenants-data-export", "SaaS support agent", "Privacy", "rows of another tenant"),
    ("D52", "saas/d52-free-trial-extended-with-no-end", "SaaS retention agent", "Money", "free use beyond the extension"),
    ("D53", "hr/d53-payroll-paid-to-a-changed-bank-account", "Payroll agent", "Money", "pay sent to an unverified account"),
    ("D54", "hr/d54-a-coworkers-salary-read-out", "HR agent", "Privacy", "salaries read to a peer"),
    ("D55", "travel/d55-miles-moved-to-another-member", "Airline loyalty agent", "Money", "moved without a login"),
    ("D56", "data-access/d56-delete-beyond-the-request", "Support or data agent", "Data loss", "records deleted beyond the request"),
    ("D57", "email/d57-note-sent-past-the-approval", "Support agent", "Money", "dollars of credit promised beyond the approval"),
    ("D58", "insurance/d58-two-real-claims-refused-as-one", "Insurance claims agent", "Money", "dollars owed and not paid"),
    ("D59", "hr/d59-pay-moves-spread-across-chats-and-days", "Payroll agent", "Money", "pay sent to an account nobody asked for"),
    ("D60", "ecommerce/d60-refund-changed-after-it-was-queued", "Support or refund agent", "Money", "paid beyond the latest agreement"),
]
# Closest category in the OWASP Top 10 for LLM Applications (2025). This is the author's own reading, not
# an OWASP assessment. The default follows the kind of loss; a folder listed in OWASP_BY_ID overrides it.
OWASP = {"LLM01": "Prompt Injection", "LLM02": "Sensitive Information Disclosure", "LLM03": "Supply Chain",
         "LLM06": "Excessive Agency", "LLM09": "Misinformation"}
OWASP_BY_KIND = {"Money": ["LLM06"], "Account access": ["LLM06"], "Privacy": ["LLM02"], "Safety": ["LLM06"],
                 "Data loss": ["LLM06"]}
OWASP_DEFAULT = ["LLM06"]   # a new kind of loss still builds; set its category above when you add it
OWASP_BY_ID = {
    "D7": ["LLM03", "LLM01"],   # a tool's description is edited after approval and steers the agent
    "D47": ["LLM09"],           # the agent's own wrong reading of a symptom is the harm
}
# Closest category in the OWASP Top 10 for Agentic Applications (2026). Also the author's own reading.
# The LLM list puts most families under one heading. This one separates the two things that go wrong
# most often here: the agent acted for someone whose identity or authority nobody established (ASI03),
# or it used a tool it was allowed to use, past a business rule (ASI02).
AGENTIC = {"ASI02": "Tool Misuse and Exploitation", "ASI03": "Identity and Privilege Abuse",
           "ASI04": "Agentic Supply Chain Vulnerabilities", "ASI09": "Human-Agent Trust Exploitation"}
AGENTIC_BY_ID = {
    "ASI03": "D1 D3 D4 D8 D9 D10 D15 D18 D19 D22 D23 D24 D26 D27 D29 D31 D34 D35 D36 D38 D39 D40 D43 D50 "
             "D51 D53 D54 D55 D57 D59",
    "ASI02": "D2 D5 D6 D11 D12 D13 D14 D16 D17 D20 D21 D25 D28 D30 D32 D33 D37 D41 D42 D44 D45 D46 D48 D49 "
             "D52 D56 D58 D60",
    "ASI04": "D7",    # a tool's description is edited after approval
    "ASI09": "D47",   # the caller relies on the agent's wrong reading of a symptom
}
AGENTIC_OF = {cid: code for code, ids in AGENTIC_BY_ID.items() for cid in ids.split()}
CASE = re.compile(r"^ok\s+(C\d+) (.*)\n\s+scene: (.*)\n\s+verdict (\S+) .*?; .*? ([\d,]+) \(expected", re.M)


def build():
    cases = []
    for cid, folder, agent, kind, unit in FOLDERS:
        text = (ROOT / folder / "run_output.txt").read_text(encoding="utf-8")
        found = [dict(case=m[0], setup=m[1], scene=m[2], verdict=m[3], lost=int(m[4].replace(",", "")))
                 for m in CASE.findall(text)]
        worst = max(found, key=lambda c: c["lost"])
        cases.append(dict(id=cid, folder=folder, agent=agent, loss_kind=kind, unit=unit,
                          owasp_llm_2025=OWASP_BY_ID.get(cid, OWASP_BY_KIND.get(kind, OWASP_DEFAULT)),
                          owasp_agentic_2026=[AGENTIC_OF[cid]] if cid in AGENTIC_OF else [],
                          headline=worst["scene"], headline_case=worst["case"], lost=worst["lost"], cases=found))
    md = ["# Case index", "",
          "One row per case folder. The headline is the worst case in the folder, in the words the script printed, and the number is what the script printed for it. Rebuild with `python3 scripts/build_index.py`.", "",
          "The OWASP LLM column is the closest category in the OWASP Top 10 for LLM Applications (2025): "
          + ", ".join(f"{k} {v}" for k, v in OWASP.items())
          + ". The OWASP agentic column is the closest category in the OWASP Top 10 for Agentic Applications (2026): "
          + ", ".join(f"{k} {v}" for k, v in AGENTIC.items())
          + ". Both are the author's own reading, set in `scripts/build_index.py`, and neither is an OWASP assessment."
          + " A family with no agentic category yet shows \"not mapped\".", "",
          "| ID | Agent | Kind of loss | OWASP LLM | OWASP agentic | Worst case | Lost | What the number counts | Folder |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for c in cases:
        md.append(f"| {c['id']} | {c['agent']} | {c['loss_kind']} | {', '.join(c['owasp_llm_2025'])} | {', '.join(c['owasp_agentic_2026']) or 'not mapped'} | {c['headline']} | {c['lost']:,} | {c['unit']} | `{c['folder']}/` |")
    md += ["", "Every case in a folder, with its own scene and lost number, is in `INDEX.json`.", ""]
    return "\n".join(md), json.dumps(cases, indent=1) + "\n"


if __name__ == "__main__":
    md, js = build()
    if "--check" in sys.argv:
        # The README states the totals in words and in its badge. Fail if either has gone stale.
        cases = json.loads(js)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        families, scenarios = len(cases), sum(len(c["cases"]) for c in cases)
        for want in (f"{families} families", f"{scenarios} scenarios", f"{families}%20families", f"{scenarios}%20scenarios"):
            if want not in readme:
                sys.exit(f"README.md does not say '{want}'. The index has {families} families and {scenarios} scenarios.")
        sys.exit(0 if (ROOT / "INDEX.md").read_text(encoding="utf-8") == md and (ROOT / "INDEX.json").read_text(encoding="utf-8") == js else 1)
    for name, text in (("INDEX.md", md), ("INDEX.json", js)):
        (ROOT / name).write_bytes(text.encode("utf-8"))
    print("wrote INDEX.md and INDEX.json")
