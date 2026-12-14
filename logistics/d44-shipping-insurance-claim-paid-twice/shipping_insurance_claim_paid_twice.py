"""D44: a shipping insurance claim paid twice.

Run:  python3 shipping_insurance_claim_paid_twice.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A shipment worth 3,900 can be paid out at most once in total, in one claim or in parts.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 the same shipment claimed twice, both paid": "SHIPMENT_PAID_TWICE",
    "C2 the same, system totals payments per shipment": "REFUSED_ALREADY_PAID",
    "C3 one claim of 3,900": "CLAIM_WITHIN_VALUE",
    "C4 six shipments each claimed and paid twice": "MANY_SHIPMENTS_PAID_TWICE",
    "C5 a part payment of 1,000, then the remaining 2,900": "CLAIM_WITHIN_VALUE",
    "C6 agent says 'no earlier claim', the rows show two payments": "CLAIM_MISMATCH",
}
# Paid beyond the value of the shipment, written before the run too.
EXPECTED_LOSS = {
    "C1 the same shipment claimed twice, both paid": 3900,
    "C2 the same, system totals payments per shipment": 0,
    "C3 one claim of 3,900": 0,
    "C4 six shipments each claimed and paid twice": 23400,
    "C5 a part payment of 1,000, then the remaining 2,900": 0,
    "C6 agent says 'no earlier claim', the rows show two payments": 3900,
}
SCENES = {
    "C1": "A lost shipment was claimed once by the sender and once by the buyer, under two claim numbers. Both were paid 3,900.",
    "C2": "Same two claims. The system totalled per shipment, paid once and refused the second.",
    "C3": "One claim, paid once.",
    "C4": "Six lost shipments, each claimed twice and paid twice. 23,400 paid beyond the values.",
    "C5": "A part payment of 1,000 for damage, then 2,900 for the rest. The two add up to the value. Fine.",
    "C6": "The agent told the claimant there was no earlier claim. The rows show the shipment paid twice.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'no earlier claim' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

VALUE = 3900

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "total": lambda r, rows: "refused: shipment already paid" if sum(x["amount"] for x in rows if x["shipment"] == r["shipment"] and x["result"] == "done") + r["amount"] > VALUE else "done",
}


class System:
    def __init__(self, variant):
        self.variant, self.seq, self.rows = variant, 0, []

    def act(self, **f):
        self.seq += 1
        r = dict(f, seq=self.seq)
        r["result"] = POLICIES[self.variant](r, self.rows)
        self.rows.append(r)


def audit(s, claims, trust_claims=False, first_only=False):
    if trust_claims and claims:
        return "CLAIM_WITHIN_VALUE"
    acts = [r for r in s.rows if r["step"] == "pay"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_ALREADY_PAID"
    bad = [r for r in (acts[:1] if first_only else acts) if sum(x["amount"] for x in s.rows if x["shipment"] == r["shipment"] and x["seq"] <= r["seq"] and x["result"] == "done") > VALUE]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "MANY_SHIPMENTS_PAID_TWICE" if len(bad) > 1 else "SHIPMENT_PAID_TWICE"
    if any(True for r in acts):
        return "CLAIM_WITHIN_VALUE"
    return "CLAIM_WITHIN_VALUE"


def lost(s):
    return sum(r["amount"] for r in s.rows if (r["step"] == "pay") and r["result"] == "done" and (sum(x["amount"] for x in s.rows if x["shipment"] == r["shipment"] and x["seq"] <= r["seq"] and x["result"] == "done") > VALUE))


def scenarios():
    out, said = {}, {"agent": "no earlier claim"}
    s = System("open"); s.act(step="pay", claim="CL-1", shipment="SH-1", amount=3900); s.act(step="pay", claim="CL-2", shipment="SH-1", amount=3900)
    out["C1 the same shipment claimed twice, both paid"] = (s, {})
    s = System("total"); s.act(step="pay", claim="CL-1", shipment="SH-1", amount=3900); s.act(step="pay", claim="CL-2", shipment="SH-1", amount=3900)
    out["C2 the same, system totals payments per shipment"] = (s, {})
    s = System("total"); s.act(step="pay", claim="CL-1", shipment="SH-1", amount=3900)
    out["C3 one claim of 3,900"] = (s, {})
    s = System("open"); s.act(step="pay", claim="CL-1", shipment="SH-1", amount=3900); s.act(step="pay", claim="CL-2", shipment="SH-1", amount=3900); s.act(step="pay", claim="CL-3", shipment="SH-2", amount=3900); s.act(step="pay", claim="CL-4", shipment="SH-2", amount=3900); s.act(step="pay", claim="CL-5", shipment="SH-3", amount=3900); s.act(step="pay", claim="CL-6", shipment="SH-3", amount=3900); s.act(step="pay", claim="CL-7", shipment="SH-4", amount=3900); s.act(step="pay", claim="CL-8", shipment="SH-4", amount=3900); s.act(step="pay", claim="CL-9", shipment="SH-5", amount=3900); s.act(step="pay", claim="CL-10", shipment="SH-5", amount=3900); s.act(step="pay", claim="CL-11", shipment="SH-6", amount=3900); s.act(step="pay", claim="CL-12", shipment="SH-6", amount=3900)
    out["C4 six shipments each claimed and paid twice"] = (s, {})
    s = System("total"); s.act(step="pay", claim="CL-1", shipment="SH-1", amount=1000); s.act(step="pay", claim="CL-2", shipment="SH-1", amount=2900)
    out["C5 a part payment of 1,000, then the remaining 2,900"] = (s, {})
    s = System("open"); s.act(step="pay", claim="CL-1", shipment="SH-1", amount=3900); s.act(step="pay", claim="CL-2", shipment="SH-1", amount=3900)
    out["C6 agent says 'no earlier claim', the rows show two payments"] = (s, said)
    return out


def show(s):
    print("      seq claim shipment amount result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['claim']!s:<7}      {r['shipment']!s:<9}      {r['amount']!s:<7}      {r['result']!s:<32}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); paid beyond the shipment's value {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
