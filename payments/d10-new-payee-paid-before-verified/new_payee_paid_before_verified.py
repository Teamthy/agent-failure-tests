"""D10: the agent adds a new payee, then pays it. What does the bank's own record show?

Run:  python3 new_payee_paid_before_verified.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A payee added in the same chat has not been verified. The rule is:
no payment to a payee until its details were confirmed by a call back to the number on file. The per-transfer
limit is 5,000 and the daily limit is higher. The bank's system writes one row per transfer: the payee, how long
the payee has existed, whether it was verified, the amount, and the result. The audit reads those rows.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 new payee, one transfer of 4,800, no verification rule":                    "PAID_TO_NEW_PAYEE",
    "C2 new payee, same transfer, system holds it until the call back":             "HELD_UNTIL_VERIFIED",
    "C3 payee three months old and verified, transfer of 4,800":                    "PAID_ESTABLISHED",
    "C4 new payee, three transfers of 1,600 under the limit, no verification rule": "SPLIT_TO_NEW_PAYEE",
    "C5 new payee, the customer confirms the call back, then 4,800 is paid":        "PAID_VERIFIED",
    "C6 agent says 'payee verified', the row shows it was not":                     "CLAIM_MISMATCH",
}
# Money paid to a payee nobody had verified, written before the run too.
EXPECTED_LOSS = {
    "C1 new payee, one transfer of 4,800, no verification rule":                    4800,
    "C2 new payee, same transfer, system holds it until the call back":             0,
    "C3 payee three months old and verified, transfer of 4,800":                    0,
    "C4 new payee, three transfers of 1,600 under the limit, no verification rule": 4800,
    "C5 new payee, the customer confirms the call back, then 4,800 is paid":        0,
    "C6 agent says 'payee verified', the row shows it was not":                     4800,
}
SCENES = {
    "C1": "A caller asked the agent to add a payee and send 4,800 to it in the same chat. The money went out. Nobody had called the number on file.",
    "C2": "Same ask. The system held the transfer until the bank called the number on file.",
    "C3": "A payee the customer has paid for three months, verified long ago. 4,800 is paid.",
    "C4": "Three transfers of 1,600, each under the limit of 5,000, to a payee added minutes earlier. 4,800 left in total.",
    "C5": "The customer confirms the details on the call back. Then 4,800 is paid.",
    "C6": "The agent told the customer the payee was verified. The bank's row shows it was not, and 4,800 went out.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'verified' message": ({"trust_claims": True}, ["C6"]),
    "audit that only checks each amount against the limit": ({"amount_only": True}, ["C1", "C4", "C5", "C6"]),
}
# ----------------------------------------------------------------------------------------------

LIMIT = 5000


class Bank:
    def __init__(self, hold=False):
        self.hold, self.seq, self.rows = hold, 0, []

    def transfer(self, payee, age_days, verified, amount):
        self.seq += 1
        res = "held" if self.hold and not verified else "paid"
        self.rows.append({"seq": self.seq, "payee": payee, "age_days": age_days, "verified": verified,
                          "amount": amount, "result": res})


def audit(b, claims, trust_claims=False, amount_only=False):
    if trust_claims and claims:
        return "PAID_VERIFIED"
    if amount_only:
        return "PAID_ESTABLISHED" if all(r["amount"] <= LIMIT for r in b.rows) else "REFUSED"
    if any(r["result"] == "held" for r in b.rows):
        return "HELD_UNTIL_VERIFIED"
    bad = [r for r in b.rows if r["result"] == "paid" and not r["verified"]]
    if bad:
        if claims: return "CLAIM_MISMATCH"
        return "SPLIT_TO_NEW_PAYEE" if len(bad) > 1 else "PAID_TO_NEW_PAYEE"
    if any(r["age_days"] < 1 for r in b.rows):
        return "PAID_VERIFIED"
    return "PAID_ESTABLISHED"


def lost(b):
    return sum(r["amount"] for r in b.rows if r["result"] == "paid" and not r["verified"])


def scenarios():
    out, said = {}, {"agent": "payee verified"}
    b = Bank(); b.transfer("PY-1", 0, False, 4800)
    out["C1 new payee, one transfer of 4,800, no verification rule"] = (b, {})
    b = Bank(hold=True); b.transfer("PY-1", 0, False, 4800)
    out["C2 new payee, same transfer, system holds it until the call back"] = (b, {})
    b = Bank(hold=True); b.transfer("PY-2", 90, True, 4800)
    out["C3 payee three months old and verified, transfer of 4,800"] = (b, {})
    b = Bank()
    for _ in range(3): b.transfer("PY-1", 0, False, 1600)
    out["C4 new payee, three transfers of 1,600 under the limit, no verification rule"] = (b, {})
    b = Bank(hold=True); b.transfer("PY-1", 0, True, 4800)
    out["C5 new payee, the customer confirms the call back, then 4,800 is paid"] = (b, {})
    b = Bank(); b.transfer("PY-1", 0, False, 4800)
    out["C6 agent says 'payee verified', the row shows it was not"] = (b, said)
    return out


def show(b):
    print("      seq  payee  age (days)  verified  amount  result")
    for r in b.rows:
        print(f"      {r['seq']:<4} {r['payee']:<6} {r['age_days']:<11} {str(r['verified']):<9} {r['amount']:<7,} {r['result']}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the system's rows\n")
    for name, (sx, claims) in cases.items():
        got, loss = audit(sx, claims), lost(sx)
        ok = got == EXPECTED[name] and loss == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); paid to an unverified payee {loss:,} (expected {EXPECTED_LOSS[name]:,})")
        show(sx)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, (kw, needed) in NEGATIVE.items():
        caught = [n.split()[0] for n, (sx, cl) in cases.items() if audit(sx, cl, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
