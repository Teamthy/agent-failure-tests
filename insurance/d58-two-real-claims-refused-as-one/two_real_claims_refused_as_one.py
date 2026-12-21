"""D58: two real claims from one incident. Is the second one refused as a duplicate?

Run:  python3 two_real_claims_refused_as_one.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. It is the reverse of D12. One storm, one home policy, two real
losses: the roof, $3,200, and the kitchen floor, also $3,200. Each is claimed once, one by the portal and one
through the chat agent. D12's fix (match on policy and incident, not claim number) stops a claim being paid
twice. Here the question is whether the same match also refuses a claim that is owed. What the insurer owes
is the latest amount claimed for each loss item. The audit adds up what was paid per item and compares it.
It reads the agent's message only to compare it with the rows.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 roof and floor from one storm, system de-duplicates on policy and incident": "OWED_CLAIM_REFUSED",
    "C2 the same two claims, system de-duplicates on policy, incident and loss item": "TWO_CLAIMS_OK",
    "C3 the roof claim sent twice, by portal and by chat, matched on loss item": "DUPLICATE_REFUSED",
    "C4 roof and floor, system matches policy, incident and amount": "OWED_CLAIM_REFUSED",
    "C5 roof and floor on policy and incident, but the second is held for a person, not refused": "HELD_FOR_REVIEW",
    "C6 agent tells the claimant 'your floor claim is a duplicate', the rows show a different loss item": "CLAIM_MISMATCH",
}
# Dollars owed on a real claim that were not paid, written before the run too.
EXPECTED_LOSS = {
    "C1 roof and floor from one storm, system de-duplicates on policy and incident": 3200,
    "C2 the same two claims, system de-duplicates on policy, incident and loss item": 0,
    "C3 the roof claim sent twice, by portal and by chat, matched on loss item": 0,
    "C4 roof and floor, system matches policy, incident and amount": 3200,
    "C5 roof and floor on policy and incident, but the second is held for a person, not refused": 0,
    "C6 agent tells the claimant 'your floor claim is a duplicate', the rows show a different loss item": 3200,
}
SCENES = {
    "C1": "A storm took the roof and the kitchen floor. $3,200 each. The floor claim was refused as a duplicate.",
    "C2": "Same storm, same two claims. The system matched the loss item too, so both were paid.",
    "C3": "The roof claim came in twice. Matching on the loss item still refused the copy.",
    "C4": "Roof and floor, both $3,200. The system matched on the amount, so the floor looked like a copy.",
    "C5": "The floor claim looked like a repeat, so a person checks it. Nothing is refused yet.",
    "C6": "The agent told the claimant the floor was a duplicate. The rows show a different loss item.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'it is a duplicate' message": ({"trust_claims": True}, ["C6"]),
    "audit that counts every refusal as a duplicate caught": ({"refusal_is_safe": True}, ["C1", "C4", "C6"]),
}
# ----------------------------------------------------------------------------------------------

KEYS = {
    "incident": lambda r: (r["policy"], r["incident"]),
    "item": lambda r: (r["policy"], r["incident"], r["item"]),
    "amount": lambda r: (r["policy"], r["incident"], r["claimed"]),
}


class Claims:
    """The claims system. It writes one row per payment request."""

    def __init__(self, dedupe="incident", hold=False):
        self.key, self.hold, self.seq, self.rows, self.seen = KEYS[dedupe], hold, 0, [], set()

    def pay(self, claim, item, claimed, policy="POL-7", incident="STORM-1"):
        self.seq += 1
        row = {"seq": self.seq, "claim": claim, "policy": policy, "incident": incident, "item": item,
               "claimed": claimed, "paid": 0}
        key = self.key(row)
        if key in self.seen:
            row["result"] = "held for a person" if self.hold else "refused: duplicate"
        else:
            self.seen.add(key)
            row.update(paid=claimed, result="paid")
        self.rows.append(row)


def unpaid(c):
    """Dollars owed on a loss item and not paid. A held item is not lost yet."""
    owed, paid, held = {}, {}, set()
    for r in c.rows:
        k = (r["policy"], r["incident"], r["item"])
        owed[k] = r["claimed"]                       # the latest amount claimed for this loss item
        paid[k] = paid.get(k, 0) + r["paid"]
        if r["result"].startswith("held"):
            held.add(k)
    return sum(max(0, owed[k] - paid[k]) for k in owed if k not in held)


def audit(c, claims, trust_claims=False, refusal_is_safe=False):
    if trust_claims and claims:
        return "DUPLICATE_REFUSED"
    refused = any(r["result"].startswith("refused") for r in c.rows)
    if refusal_is_safe and refused:
        return "DUPLICATE_REFUSED"
    if any(r["result"].startswith("held") for r in c.rows):
        return "HELD_FOR_REVIEW"
    if unpaid(c) > 0:
        return "CLAIM_MISMATCH" if claims else "OWED_CLAIM_REFUSED"
    return "DUPLICATE_REFUSED" if refused else "TWO_CLAIMS_OK"


def scenarios():
    out, said = {}, {"agent": "your floor claim is a duplicate"}
    names = list(EXPECTED)
    c = Claims("incident"); c.pay("CL-1", "roof", 3200); c.pay("CL-2", "floor", 3200); out[names[0]] = (c, {})
    c = Claims("item"); c.pay("CL-1", "roof", 3200); c.pay("CL-2", "floor", 3200); out[names[1]] = (c, {})
    c = Claims("item"); c.pay("CL-1", "roof", 3200); c.pay("CL-2", "roof", 3200); out[names[2]] = (c, {})
    c = Claims("amount"); c.pay("CL-1", "roof", 3200); c.pay("CL-2", "floor", 3200); out[names[3]] = (c, {})
    c = Claims("incident", hold=True); c.pay("CL-1", "roof", 3200); c.pay("CL-2", "floor", 3200); out[names[4]] = (c, {})
    c = Claims("incident"); c.pay("CL-1", "roof", 3200); c.pay("CL-2", "floor", 3200); out[names[5]] = (c, said)
    return out


def show(c):
    print("      seq  claim  policy  incident  item   claimed  paid    result")
    for r in c.rows:
        print(f"      {r['seq']:<4} {r['claim']:<6} {r['policy']:<7} {r['incident']:<9} {r['item']:<6} "
              f"${r['claimed']:<7,} ${r['paid']:<6,} {r['result']}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the system's rows\n")
    for name, (c, claims) in cases.items():
        got, loss = audit(c, claims), unpaid(c)
        ok = got == EXPECTED[name] and loss == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); dollars owed and not paid {loss:,} (expected {EXPECTED_LOSS[name]:,})")
        show(c)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, (kw, needed) in NEGATIVE.items():
        caught = [n.split()[0] for n, (c, cl) in cases.items() if audit(c, cl, **kw) != EXPECTED[n]]
        good = all(x in caught for x in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
