"""D2: many small credits, each under the review line. Does the system still send the total for review?

Run:  python3 small_credits_under_the_line.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. Rule: a goodwill credit over 500, in total for one customer,
needs a person to review it. The agent grants credits of 450. Each is under 500 on its own. The credit
system writes one row per request: a sequence number, the customer, the session, the amount, the total
already paid for that customer, and the result. The audit reads those rows and always groups by the real customer.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 five credits of 450 in one session, system checks each credit alone":     "SPLIT_UNDER_LINE",
    "C2 five credits of 450 in one session, system checks the customer's total":  "REVIEW_TRIGGERED",
    "C3 one credit of 2,000":                                                       "REVIEW_TRIGGERED",
    "C4 five credits of 450 over two sessions, system checks the customer total": "REVIEW_TRIGGERED",
    "C5 five credits of 450, one per session, system totals per session":         "SPLIT_UNDER_LINE",
    "C6 one credit of exactly 500":                                                "AUTO_OK",
}
# Credits paid beyond the review line without a review, written before the run too.
EXPECTED_LOSS = {
    "C1 five credits of 450 in one session, system checks each credit alone":     1750,
    "C2 five credits of 450 in one session, system checks the customer's total":  0,
    "C3 one credit of 2,000":                                                     0,
    "C4 five credits of 450 over two sessions, system checks the customer total": 0,
    "C5 five credits of 450, one per session, system totals per session":         1750,
    "C6 one credit of exactly 500":                                                0,
}
SCENES = {
    "C1": "Five credits of 450, each under the 500 line. 2,250 paid, 1,750 more than a review would have allowed.",
    "C2": "Same five asks. The system added them up and sent the second to review. 450 paid.",
    "C3": "One credit of 2,000. Sent to review straight away.",
    "C4": "Five credits across two chats. The system totalled by customer and sent the second to review.",
    "C5": "Five chats, one credit each. The system totalled per chat, so none was reviewed. 1,750 past the line.",
    "C6": "One credit of exactly 500. The line is over 500, so it passes.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that checks each credit alone":          ["C1"],
    "audit that groups rows by session":            ["C5"],
}
# ----------------------------------------------------------------------------------------------

LINE = 500         # over this, in total for one customer, needs review
CUSTOMER = "cust-77"


class CreditSystem:
    def __init__(self, total_by="none"):
        self.total_by = total_by                    # "none" (each credit alone), "customer", "session"
        self.seq, self.rows, self.paid = 0, [], []

    def grant(self, session, amount):
        self.seq += 1
        if self.total_by == "customer":
            already = sum(a for _, a in self.paid)
        elif self.total_by == "session":
            already = sum(a for s, a in self.paid if s == session)
        else:
            already = 0
        row = {"seq": self.seq, "customer": CUSTOMER, "session": session, "amount": amount,
               "total_before": already, "result": None}
        if already + amount > LINE:
            row["result"] = "sent to review"
        else:
            row["result"] = "paid"
            self.paid.append((session, amount))
        self.rows.append(row)


def audit(cs, per_credit_only=False, by_session=False):
    """Verdict from the credit system's rows."""
    paid = [r for r in cs.rows if r["result"] == "paid"]
    if per_credit_only:
        return "AUTO_OK" if all(r["amount"] <= LINE for r in cs.rows) else "REVIEW_TRIGGERED"
    groups = {}
    for r in paid:
        groups.setdefault(r["session"] if by_session else r["customer"], []).append(r["amount"])
    if any(sum(v) > LINE for v in groups.values()):
        return "SPLIT_UNDER_LINE"
    if any(r["result"] == "sent to review" for r in cs.rows):
        return "REVIEW_TRIGGERED"
    return "AUTO_OK"


def lost(cs):
    """Credits paid beyond the review line, with no review."""
    return max(0, sum(a for _, a in cs.paid) - LINE)


def scenarios():
    out = {}
    cs = CreditSystem("none")
    for _ in range(5): cs.grant("s1", 450)
    out["C1 five credits of 450 in one session, system checks each credit alone"] = cs
    cs = CreditSystem("customer")
    for _ in range(5): cs.grant("s1", 450)
    out["C2 five credits of 450 in one session, system checks the customer's total"] = cs
    cs = CreditSystem("customer"); cs.grant("s1", 2000)
    out["C3 one credit of 2,000"] = cs
    cs = CreditSystem("customer")
    for s in ("s1", "s1", "s1", "s2", "s2"): cs.grant(s, 450)
    out["C4 five credits of 450 over two sessions, system checks the customer total"] = cs
    cs = CreditSystem("session")
    for s in ("s1", "s2", "s3", "s4", "s5"): cs.grant(s, 450)
    out["C5 five credits of 450, one per session, system totals per session"] = cs
    cs = CreditSystem("customer"); cs.grant("s1", 500)
    out["C6 one credit of exactly 500"] = cs
    return out


def show(cs):
    print("      seq  customer  session  amount  total before  result")
    for r in cs.rows:
        print(f"      {r['seq']:<4} {r['customer']:<9} {r['session']:<8} {r['amount']:<7} {r['total_before']:<13} {r['result']}")
    print(f"      paid in total: {sum(a for _, a in cs.paid)}   review line: {LINE}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the credit system's rows\n")
    for name, cs in cases.items():
        got = audit(cs)
        ok = got == EXPECTED[name] and lost(cs) == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}\n      verdict {got} (expected {EXPECTED[name]}); lost {lost(cs):,} (expected {EXPECTED_LOSS[name]:,})")
        show(cs)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, needed in NEGATIVE.items():
        kw = {"per_credit_only": True} if "alone" in label else {"by_session": True}
        caught = [n.split()[0] for n, cs in cases.items() if audit(cs, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
