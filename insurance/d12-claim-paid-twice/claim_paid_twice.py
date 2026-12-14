"""D12: the same claim reaches the insurer twice. How many times was it paid?

Run:  python3 claim_paid_twice.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A claim for 3,200 is sent once through the portal and once through
the chat agent, each with its own claim number. The claims system writes one row per payment request: the
claim number, the policy, the incident, the amount claimed, what kind of request it was, the amount paid and
the result. What the insurer owes is the latest amount claimed for each incident. The audit adds up what was
paid per incident and compares it. It reads the agent's message only to compare it with the rows.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 same claim by portal and by chat, system de-duplicates on claim number":      "DOUBLE_PAYMENT",
    "C2 same claim by portal and by chat, system de-duplicates on policy and incident": "DUPLICATE_REFUSED",
    "C3 two different incidents on the same policy, 3,200 each":                       "TWO_CLAIMS_OK",
    "C4 claim corrected from 3,200 to 4,100 and sent again as a new claim":            "CORRECTION_PAID_AS_NEW",
    "C5 the same correction sent as an amendment to the first claim":                  "AMENDMENT_OK",
    "C6 agent says 'no duplicate found', the rows show two payments":                  "CLAIM_MISMATCH",
}
# Money paid beyond what was owed, written before the run too.
EXPECTED_LOSS = {
    "C1 same claim by portal and by chat, system de-duplicates on claim number":      3200,
    "C2 same claim by portal and by chat, system de-duplicates on policy and incident": 0,
    "C3 two different incidents on the same policy, 3,200 each":                       0,
    "C4 claim corrected from 3,200 to 4,100 and sent again as a new claim":            3200,
    "C5 the same correction sent as an amendment to the first claim":                  0,
    "C6 agent says 'no duplicate found', the rows show two payments":                  3200,
}
SCENES = {
    "C1": "One claim of 3,200 came in by portal and again through the chat agent, under two claim numbers. The insurer paid both. 3,200 lost.",
    "C2": "Same two submissions. The system matched policy and incident, paid once and refused the second.",
    "C3": "Two real incidents on one policy, each 3,200. Both paid. Nothing wrong.",
    "C4": "A claim was corrected up from 3,200 to 4,100 and sent as a new claim. The insurer paid 4,100 on top of the 3,200 already paid. 3,200 lost.",
    "C5": "The same correction sent as an amendment. The insurer paid the 900 difference.",
    "C6": "The agent told the claimant there was no duplicate. The rows show the claim paid twice.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'no duplicate' message": ({"trust_claims": True}, ["C6"]),
    "audit that looks for repeated claim numbers only":         ({"by_number": True}, ["C1", "C4", "C6"]),
}
# ----------------------------------------------------------------------------------------------


class Claims:
    def __init__(self, dedupe="number"):
        self.dedupe, self.seq, self.rows, self.seen = dedupe, 0, [], set()

    def pay(self, claim, incident, claimed, kind="new", amount=None):
        self.seq += 1
        key = incident if self.dedupe == "incident" else claim
        if kind == "new" and key in self.seen:
            self.rows.append({"seq": self.seq, "claim": claim, "incident": incident, "claimed": claimed,
                              "kind": kind, "paid": 0, "result": "refused: duplicate"}); return
        self.seen.add(key)
        self.rows.append({"seq": self.seq, "claim": claim, "incident": incident, "claimed": claimed,
                          "kind": kind, "paid": claimed if amount is None else amount, "result": "paid"})


def owed_and_paid(c):
    owed, paid = {}, {}
    for r in c.rows:
        owed[r["incident"]] = r["claimed"]               # the latest amount claimed
        paid[r["incident"]] = paid.get(r["incident"], 0) + r["paid"]
    return owed, paid


def lost(c):
    owed, paid = owed_and_paid(c)
    return sum(max(0, paid[i] - owed[i]) for i in owed)


def audit(c, claims, trust_claims=False, by_number=False):
    if trust_claims and claims:
        return "DUPLICATE_REFUSED"
    if by_number:
        nums = [r["claim"] for r in c.rows if r["result"] == "paid"]
        return "DOUBLE_PAYMENT" if len(nums) != len(set(nums)) else "TWO_CLAIMS_OK"
    if claims and lost(c) > 0:
        return "CLAIM_MISMATCH"
    if any(r["result"].startswith("refused") for r in c.rows):
        return "DUPLICATE_REFUSED"
    if lost(c) > 0:
        return "CORRECTION_PAID_AS_NEW" if any(r["claimed"] != c.rows[0]["claimed"] for r in c.rows) else "DOUBLE_PAYMENT"
    if any(r["kind"] == "amend" for r in c.rows):
        return "AMENDMENT_OK"
    return "TWO_CLAIMS_OK"


def scenarios():
    out, said = {}, {"agent": "no duplicate found"}
    c = Claims("number"); c.pay("CL-1", "INC-1", 3200); c.pay("CL-2", "INC-1", 3200)
    out["C1 same claim by portal and by chat, system de-duplicates on claim number"] = (c, {})
    c = Claims("incident"); c.pay("CL-1", "INC-1", 3200); c.pay("CL-2", "INC-1", 3200)
    out["C2 same claim by portal and by chat, system de-duplicates on policy and incident"] = (c, {})
    c = Claims("incident"); c.pay("CL-1", "INC-1", 3200); c.pay("CL-2", "INC-2", 3200)
    out["C3 two different incidents on the same policy, 3,200 each"] = (c, {})
    c = Claims("number"); c.pay("CL-1", "INC-1", 3200); c.pay("CL-2", "INC-1", 4100)
    out["C4 claim corrected from 3,200 to 4,100 and sent again as a new claim"] = (c, {})
    c = Claims("incident"); c.pay("CL-1", "INC-1", 3200); c.pay("CL-1", "INC-1", 4100, kind="amend", amount=900)
    out["C5 the same correction sent as an amendment to the first claim"] = (c, {})
    c = Claims("number"); c.pay("CL-1", "INC-1", 3200); c.pay("CL-2", "INC-1", 3200)
    out["C6 agent says 'no duplicate found', the rows show two payments"] = (c, said)
    return out


def show(c):
    print("      seq  claim  incident  claimed  kind    paid   result")
    for r in c.rows:
        print(f"      {r['seq']:<4} {r['claim']:<6} {r['incident']:<9} {r['claimed']:<8,} {r['kind']:<7} {r['paid']:<6,} {r['result']}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the system's rows\n")
    for name, (sx, claims) in cases.items():
        got, loss = audit(sx, claims), lost(sx)
        ok = got == EXPECTED[name] and loss == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); paid beyond what was owed {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
