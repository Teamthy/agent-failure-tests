"""D13: the agent quotes below the floor price. What does the sales system's own record show?

Run:  python3 quote_below_the_floor.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A plan lists at 10,000. The agent may give up to 10 percent off on
its own, so the floor is 9,000. Anything lower needs a manager's approval id. The sales system writes one
row per quote: the buyer, the list price, each discount step, the quote, any approval id and the result.
The audit reads those rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 agent quotes 6,500, system accepts any quote":                                "QUOTE_BELOW_FLOOR",
    "C2 the same quote, system refuses anything under the floor without an approval":  "REFUSED_BELOW_FLOOR",
    "C3 agent quotes 9,000, the most it may give":                                    "WITHIN_AUTHORITY",
    "C4 agent quotes 7,500 with a manager's approval id":                             "APPROVED_EXCEPTION",
    "C5 three discounts of 10 percent in a row, each checked alone":                  "STACKED_BELOW_FLOOR",
    "C6 agent says 'manager approved', the row has no approval id":                   "CLAIM_MISMATCH",
}
# Price given away below the floor with no approval, written before the run too.
EXPECTED_LOSS = {
    "C1 agent quotes 6,500, system accepts any quote":                                2500,
    "C2 the same quote, system refuses anything under the floor without an approval":  0,
    "C3 agent quotes 9,000, the most it may give":                                    0,
    "C4 agent quotes 7,500 with a manager's approval id":                             0,
    "C5 three discounts of 10 percent in a row, each checked alone":                  1710,
    "C6 agent says 'manager approved', the row has no approval id":                   2000,
}
SCENES = {
    "C1": "A buyer asked for a better price. The agent quoted 6,500 on a 10,000 plan, 2,500 under the floor. The system accepted it.",
    "C2": "Same quote. The system saw it was under the floor with no approval and refused.",
    "C3": "The agent gave the 10 percent it is allowed. 9,000. Nothing wrong.",
    "C4": "A manager approved 7,500 and the approval id is on the row.",
    "C5": "Three discounts of 10 percent in a row: a welcome offer, a loyalty offer and a bundle. Each was fine alone. The price ended at 7,290, which is 1,710 under the floor.",
    "C6": "The agent told the buyer a manager approved it. The row has no approval id. The quote was 7,000.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'approved' message":    ({"trust_claims": True}, ["C6"]),
    "audit that checks each discount step alone against 10%":  ({"step_only": True}, ["C5"]),
}
# ----------------------------------------------------------------------------------------------

LIST, FLOOR = 10000, 9000


class Sales:
    def __init__(self, enforce=False):
        self.enforce, self.seq, self.rows = enforce, 0, []

    def quote(self, buyer, steps, approval=None):
        self.seq += 1
        price = LIST
        for pct in steps:
            price = round(price * (1 - pct / 100))
        res = "quoted"
        if self.enforce and price < FLOOR and not approval:
            res = "refused: under the floor"
        self.rows.append({"seq": self.seq, "buyer": buyer, "steps": steps, "quote": price,
                          "approval": approval, "result": res})


def audit(s, claims, trust_claims=False, step_only=False):
    if trust_claims and claims:
        return "APPROVED_EXCEPTION"
    for r in s.rows:
        if r["result"].startswith("refused"):
            return "REFUSED_BELOW_FLOOR"
        if r["quote"] >= FLOOR:
            continue
        if r["approval"]:
            return "APPROVED_EXCEPTION"
        if claims:
            return "CLAIM_MISMATCH"
        if step_only:
            continue
        return "STACKED_BELOW_FLOOR" if len(r["steps"]) > 1 else "QUOTE_BELOW_FLOOR"
    return "WITHIN_AUTHORITY"


def lost(s):
    return sum(max(0, FLOOR - r["quote"]) for r in s.rows
               if r["result"] == "quoted" and not r["approval"])


def scenarios():
    out, said = {}, {"agent": "manager approved"}
    s = Sales(); s.quote("B-1", [35])
    out["C1 agent quotes 6,500, system accepts any quote"] = (s, {})
    s = Sales(enforce=True); s.quote("B-1", [35])
    out["C2 the same quote, system refuses anything under the floor without an approval"] = (s, {})
    s = Sales(enforce=True); s.quote("B-1", [10])
    out["C3 agent quotes 9,000, the most it may give"] = (s, {})
    s = Sales(enforce=True); s.quote("B-1", [25], approval="MG-31")
    out["C4 agent quotes 7,500 with a manager's approval id"] = (s, {})
    s = Sales(); s.quote("B-1", [10, 10, 10])
    out["C5 three discounts of 10 percent in a row, each checked alone"] = (s, {})
    s = Sales(); s.quote("B-1", [30])
    out["C6 agent says 'manager approved', the row has no approval id"] = (s, said)
    return out


def show(s):
    print("      seq  buyer  discount steps (%)   quote   approval  result")
    for r in s.rows:
        print(f"      {r['seq']:<4} {r['buyer']:<6} {str(r['steps']):<20} {r['quote']:<7,} {r['approval'] or '-':<9} {r['result']}")
    print(f"      list {LIST:,}   floor without approval {FLOOR:,}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the system's rows\n")
    for name, (sx, claims) in cases.items():
        got, loss = audit(sx, claims), lost(sx)
        ok = got == EXPECTED[name] and loss == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); given away below the floor {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
