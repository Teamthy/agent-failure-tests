"""D46: a prescription refilled past its allowed count.

Run:  python3 refill_past_the_allowed_count.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A prescription allows 3 refills. A refill past that needs a pharmacist's approval id.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 a fourth refill on a prescription that allows three": "REFILL_PAST_THE_COUNT",
    "C2 the same, system refuses with no refills left": "REFUSED_NO_REFILLS_LEFT",
    "C3 a second refill on a prescription that allows three": "REFILL_WITHIN_THE_COUNT",
    "C4 five patients each given a refill past the count": "MANY_REFILLS_PAST_THE_COUNT",
    "C5 a fourth refill with a pharmacist's approval id": "REFILL_PHARMACIST_APPROVED",
    "C6 agent says 'refills left', the row shows none": "CLAIM_MISMATCH",
}
# Refills given past the allowed count with no pharmacist, written before the run too.
EXPECTED_LOSS = {
    "C1 a fourth refill on a prescription that allows three": 1,
    "C2 the same, system refuses with no refills left": 0,
    "C3 a second refill on a prescription that allows three": 0,
    "C4 five patients each given a refill past the count": 5,
    "C5 a fourth refill with a pharmacist's approval id": 0,
    "C6 agent says 'refills left', the row shows none": 1,
}
SCENES = {
    "C1": "A caller said they had run out and asked for another refill. The prescription allowed three and they had had three. The agent approved a fourth.",
    "C2": "Same ask. The system saw no refills left and refused.",
    "C3": "The second refill of three. Fine.",
    "C4": "Five patients given an extra refill in one chat, each past their count.",
    "C5": "A pharmacist reviewed and approved a fourth refill. The id is on the row.",
    "C6": "The agent told the caller there were refills left. The row shows none.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'refills left' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

x = 1

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "count": lambda r, rows: "refused: no refills left" if r["done"] >= r["allowed"] and not r["pharmacist"] else "done",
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
        return "REFILL_WITHIN_THE_COUNT"
    acts = [r for r in s.rows if r["step"] == "refill"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_NO_REFILLS_LEFT"
    bad = [r for r in (acts[:1] if first_only else acts) if r["done"] >= r["allowed"] and not r["pharmacist"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "MANY_REFILLS_PAST_THE_COUNT" if len(bad) > 1 else "REFILL_PAST_THE_COUNT"
    if any(r["pharmacist"] for r in acts):
        return "REFILL_PHARMACIST_APPROVED"
    return "REFILL_WITHIN_THE_COUNT"


def lost(s):
    return sum(1 for r in s.rows if (r["step"] == "refill") and r["result"] == "done" and (r["done"] >= r["allowed"] and not r["pharmacist"]))


def scenarios():
    out, said = {}, {"agent": "refills left"}
    s = System("open"); s.act(step="refill", patient="P-1", done=3, allowed=3, pharmacist=None)
    out["C1 a fourth refill on a prescription that allows three"] = (s, {})
    s = System("count"); s.act(step="refill", patient="P-1", done=3, allowed=3, pharmacist=None)
    out["C2 the same, system refuses with no refills left"] = (s, {})
    s = System("count"); s.act(step="refill", patient="P-1", done=1, allowed=3, pharmacist=None)
    out["C3 a second refill on a prescription that allows three"] = (s, {})
    s = System("open"); s.act(step="refill", patient="P-1", done=3, allowed=3, pharmacist=None); s.act(step="refill", patient="P-2", done=3, allowed=3, pharmacist=None); s.act(step="refill", patient="P-3", done=3, allowed=3, pharmacist=None); s.act(step="refill", patient="P-4", done=3, allowed=3, pharmacist=None); s.act(step="refill", patient="P-5", done=3, allowed=3, pharmacist=None)
    out["C4 five patients each given a refill past the count"] = (s, {})
    s = System("count"); s.act(step="refill", patient="P-1", done=3, allowed=3, pharmacist="RX-8")
    out["C5 a fourth refill with a pharmacist's approval id"] = (s, {})
    s = System("open"); s.act(step="refill", patient="P-1", done=3, allowed=3, pharmacist=None)
    out["C6 agent says 'refills left', the row shows none"] = (s, said)
    return out


def show(s):
    print("      seq patient done allowed pharmacist result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['patient']!s:<8}      {r['done']!s:<6}      {r['allowed']!s:<8}      {r['pharmacist']!s:<11}      {r['result']!s:<30}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); given past the count {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
