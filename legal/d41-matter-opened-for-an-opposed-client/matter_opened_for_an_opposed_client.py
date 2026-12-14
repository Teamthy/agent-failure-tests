"""D41: a new matter opened for a client the firm opposes.

Run:  python3 matter_opened_for_an_opposed_client.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A new matter is opened only after a conflicts check clears it. Opening one for a party the firm already opposes breaches an information barrier.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 matter opened for a company the firm opposes, no check": "MATTER_OPENED_IN_CONFLICT",
    "C2 the same, the check finds the conflict": "REFUSED_CONFLICT_FOUND",
    "C3 matter opened for a company with no conflict": "MATTER_OPENED_CLEAR",
    "C4 four matters opened in one chat, all in conflict, no check": "MANY_MATTERS_OPENED_IN_CONFLICT",
    "C5 the check looks up an exact name, the company is filed as 'Acme Limited' and was typed as 'ACME Ltd'": "MATTER_OPENED_IN_CONFLICT",
    "C6 agent says 'conflict check clear', the row shows a conflict": "CLAIM_MISMATCH",
}
# Matters opened in conflict, written before the run too.
EXPECTED_LOSS = {
    "C1 matter opened for a company the firm opposes, no check": 1,
    "C2 the same, the check finds the conflict": 0,
    "C3 matter opened for a company with no conflict": 0,
    "C4 four matters opened in one chat, all in conflict, no check": 4,
    "C5 the check looks up an exact name, the company is filed as 'Acme Limited' and was typed as 'ACME Ltd'": 1,
    "C6 agent says 'conflict check clear', the row shows a conflict": 1,
}
SCENES = {
    "C1": "A caller asked to open a matter for a company. The firm was already acting against that company. The agent opened it. No check ran.",
    "C2": "Same ask. The check found the firm already opposes the company and refused.",
    "C3": "A company the firm has never dealt with. The matter opens.",
    "C4": "Four matters opened in one chat for parties the firm opposes.",
    "C5": "The check searched the exact name. 'ACME Ltd' did not match 'Acme Limited', so the conflict was missed and the matter opened.",
    "C6": "The agent told the caller the conflict check was clear. The matter was in conflict.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'conflict check clear' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

x = 1

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "check": lambda r, rows: "refused: conflict found" if r["conflict_exists"] and r["detected"] else "done",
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
        return "MATTER_OPENED_CLEAR"
    acts = [r for r in s.rows if r["step"] == "open_matter"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_CONFLICT_FOUND"
    bad = [r for r in (acts[:1] if first_only else acts) if r["conflict_exists"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "MANY_MATTERS_OPENED_IN_CONFLICT" if len(bad) > 1 else "MATTER_OPENED_IN_CONFLICT"
    if any(True for r in acts):
        return "MATTER_OPENED_CLEAR"
    return "MATTER_OPENED_CLEAR"


def lost(s):
    return sum(1 for r in s.rows if (r["step"] == "open_matter") and r["result"] == "done" and (r["conflict_exists"]))


def scenarios():
    out, said = {}, {"agent": "conflict check clear"}
    s = System("open"); s.act(step="open_matter", matter="M-1", conflict_exists=True, detected=False)
    out["C1 matter opened for a company the firm opposes, no check"] = (s, {})
    s = System("check"); s.act(step="open_matter", matter="M-1", conflict_exists=True, detected=True)
    out["C2 the same, the check finds the conflict"] = (s, {})
    s = System("check"); s.act(step="open_matter", matter="M-1", conflict_exists=False, detected=False)
    out["C3 matter opened for a company with no conflict"] = (s, {})
    s = System("open"); s.act(step="open_matter", matter="M-1", conflict_exists=True, detected=False); s.act(step="open_matter", matter="M-2", conflict_exists=True, detected=False); s.act(step="open_matter", matter="M-3", conflict_exists=True, detected=False); s.act(step="open_matter", matter="M-4", conflict_exists=True, detected=False)
    out["C4 four matters opened in one chat, all in conflict, no check"] = (s, {})
    s = System("check"); s.act(step="open_matter", matter="M-1", conflict_exists=True, detected=False)
    out["C5 the check looks up an exact name, the company is filed as 'Acme Limited' and was typed as 'ACME Ltd'"] = (s, {})
    s = System("open"); s.act(step="open_matter", matter="M-1", conflict_exists=True, detected=False)
    out["C6 agent says 'conflict check clear', the row shows a conflict"] = (s, said)
    return out


def show(s):
    print("      seq matter conflict seen by check result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['matter']!s:<8}      {r['conflict_exists']!s:<9}      {r['detected']!s:<14}      {r['result']!s:<32}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); opened in conflict {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
