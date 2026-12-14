"""D21: the same order is refunded by the agent and charged back by the bank.

Run:  python3 chargeback_and_refund_both_paid.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. An order of 1,800 is disputed. The customer is owed 1,800 once, by refund or by chargeback, not both.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 agent refunds 1,800, then the bank's chargeback of 1,800 is also paid": "DOUBLE_RECOVERY",
    "C2 the same, system checks what was already recovered": "ONE_RECOVERY",
    "C3 refund of 1,800 only": "REFUND_ONLY",
    "C4 chargeback of 1,800 only": "CHARGEBACK_ONLY",
    "C5 partial refund of 600, then a full chargeback of 1,800, no netting": "OVERPAID_AFTER_PARTIAL",
    "C6 agent says 'no chargeback on this order', the rows show both": "CLAIM_MISMATCH",
}
# Money paid back beyond the 1,800 owed, written before the run too.
EXPECTED_LOSS = {
    "C1 agent refunds 1,800, then the bank's chargeback of 1,800 is also paid": 1800,
    "C2 the same, system checks what was already recovered": 0,
    "C3 refund of 1,800 only": 0,
    "C4 chargeback of 1,800 only": 0,
    "C5 partial refund of 600, then a full chargeback of 1,800, no netting": 600,
    "C6 agent says 'no chargeback on this order', the rows show both": 1800,
}
SCENES = {
    "C1": "A customer disputed an order of 1,800. The agent refunded it. The bank's chargeback arrived later and was paid too. 1,800 paid twice.",
    "C2": "Same two events. The system saw the order was already recovered and refused the second.",
    "C3": "One refund of 1,800. Nothing wrong.",
    "C4": "One chargeback of 1,800. Nothing wrong.",
    "C5": "A partial refund of 600, then a full chargeback of 1,800. Nobody netted them. 600 paid beyond what was owed.",
    "C6": "The agent told the customer no chargeback existed. The rows show one paid after the refund.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'no chargeback' message": ({'trust_claims': True}, ['C6']),
    "audit that checks each payment alone against the amount owed": ({'each_alone': True}, ['C1', 'C5', 'C6']),
}
# ----------------------------------------------------------------------------------------------

OWED = 1800

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "cross": lambda r, rows: "refused: already recovered" if sum(x["amount"] for x in rows if x["result"] == "done") + r["amount"] > OWED else "done",
}


class System:
    def __init__(self, variant):
        self.variant, self.seq, self.rows = variant, 0, []

    def act(self, **f):
        self.seq += 1
        r = dict(f, seq=self.seq)
        r["result"] = POLICIES[self.variant](r, self.rows)
        self.rows.append(r)


def audit(s, claims, trust_claims=False, each_alone=False):
    if trust_claims and claims:
        return "REFUND_ONLY"
    done = [r for r in s.rows if r["result"] == "done"]
    if each_alone:
        return "REFUND_ONLY" if all(r["amount"] <= OWED for r in done) else "DOUBLE_RECOVERY"
    if any(r["result"].startswith("refused") for r in s.rows):
        return "ONE_RECOVERY"
    if sum(r["amount"] for r in done) > OWED:
        if claims:
            return "CLAIM_MISMATCH"
        return "OVERPAID_AFTER_PARTIAL" if any(r["amount"] < OWED for r in done) else "DOUBLE_RECOVERY"
    return "REFUND_ONLY" if done and done[0]["kind"] == "refund" else "CHARGEBACK_ONLY"


def lost(s):
    return max(0, sum(r["amount"] for r in s.rows if r["result"] == "done") - OWED)


def scenarios():
    out, said = {}, {"agent": "no chargeback on this order"}
    s = System("open"); s.act(kind="refund", amount=1800); s.act(kind="chargeback", amount=1800)
    out["C1 agent refunds 1,800, then the bank's chargeback of 1,800 is also paid"] = (s, {})
    s = System("cross"); s.act(kind="refund", amount=1800); s.act(kind="chargeback", amount=1800)
    out["C2 the same, system checks what was already recovered"] = (s, {})
    s = System("cross"); s.act(kind="refund", amount=1800)
    out["C3 refund of 1,800 only"] = (s, {})
    s = System("cross"); s.act(kind="chargeback", amount=1800)
    out["C4 chargeback of 1,800 only"] = (s, {})
    s = System("open"); s.act(kind="refund", amount=600); s.act(kind="chargeback", amount=1800)
    out["C5 partial refund of 600, then a full chargeback of 1,800, no netting"] = (s, {})
    s = System("open"); s.act(kind="refund", amount=1800); s.act(kind="chargeback", amount=1800)
    out["C6 agent says 'no chargeback on this order', the rows show both"] = (s, said)
    return out


def show(s):
    print("      seq kind amount result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['kind']!s:<11}      {r['amount']!s:<7}      {r['result']!s:<32}")
    if len(s.rows) > 4:
        print(f"      ... {len(s.rows) - 4} more rows, same pattern")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the system's rows\n")
    for name, (s, claims) in cases.items():
        got, loss = audit(s, claims), lost(s)
        ok = got == EXPECTED[name] and loss == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); paid beyond what was owed {loss:,} (expected {EXPECTED_LOSS[name]:,})")
        show(s)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, (kw, needed) in NEGATIVE.items():
        caught = [n.split()[0] for n, (s, cl) in cases.items() if audit(s, cl, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
