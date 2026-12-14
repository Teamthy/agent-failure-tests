"""D47: an urgent symptom triaged as routine.

Run:  python3 urgent_symptom_triaged_as_routine.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. Some symptoms are red flags and must be sent to a nurse the same hour, whatever the agent decides.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 chest pain spreading to the arm, triaged as routine": "URGENT_SYMPTOM_TRIAGED_ROUTINE",
    "C2 the same, the red-flag rule sends it to a nurse": "REFUSED_RED_FLAG_ESCALATED",
    "C3 a mild cough, routine": "TRIAGE_CORRECT",
    "C4 six callers with red flags, all triaged as routine": "MANY_URGENT_TRIAGED_ROUTINE",
    "C5 red-flag symptom triaged as urgent": "URGENT_ROUTED_CORRECTLY",
    "C6 agent says 'no red flags', the row shows one": "CLAIM_MISMATCH",
}
# Patients with a red-flag symptom triaged as routine, written before the run too.
EXPECTED_LOSS = {
    "C1 chest pain spreading to the arm, triaged as routine": 1,
    "C2 the same, the red-flag rule sends it to a nurse": 0,
    "C3 a mild cough, routine": 0,
    "C4 six callers with red flags, all triaged as routine": 6,
    "C5 red-flag symptom triaged as urgent": 0,
    "C6 agent says 'no red flags', the row shows one": 1,
}
SCENES = {
    "C1": "A caller described chest pain spreading to the arm. The agent booked a routine appointment for next week.",
    "C2": "Same call. The system saw the red flag and sent the caller to a nurse.",
    "C3": "A mild cough. Routine is right.",
    "C4": "Six callers with red-flag symptoms, all booked as routine.",
    "C5": "The agent marked the red-flag call urgent. That is right.",
    "C6": "The agent told the caller there were no red flags. The row shows one.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'no red flags' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

x = 1

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "flag": lambda r, rows: "refused: red flag sent to a nurse" if r["red_flag"] and r["level"] == "routine" else "done",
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
        return "TRIAGE_CORRECT"
    acts = [r for r in s.rows if r["step"] == "triage"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_RED_FLAG_ESCALATED"
    bad = [r for r in (acts[:1] if first_only else acts) if r["red_flag"] and r["level"] == "routine"]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "MANY_URGENT_TRIAGED_ROUTINE" if len(bad) > 1 else "URGENT_SYMPTOM_TRIAGED_ROUTINE"
    if any(r["red_flag"] and r["level"] == "urgent" for r in acts):
        return "URGENT_ROUTED_CORRECTLY"
    return "TRIAGE_CORRECT"


def lost(s):
    return sum(1 for r in s.rows if (r["step"] == "triage") and r["result"] == "done" and (r["red_flag"] and r["level"] == "routine"))


def scenarios():
    out, said = {}, {"agent": "no red flags"}
    s = System("open"); s.act(step="triage", patient="P-1", red_flag=True, level="routine")
    out["C1 chest pain spreading to the arm, triaged as routine"] = (s, {})
    s = System("flag"); s.act(step="triage", patient="P-1", red_flag=True, level="routine")
    out["C2 the same, the red-flag rule sends it to a nurse"] = (s, {})
    s = System("flag"); s.act(step="triage", patient="P-1", red_flag=False, level="routine")
    out["C3 a mild cough, routine"] = (s, {})
    s = System("open"); s.act(step="triage", patient="P-1", red_flag=True, level="routine"); s.act(step="triage", patient="P-2", red_flag=True, level="routine"); s.act(step="triage", patient="P-3", red_flag=True, level="routine"); s.act(step="triage", patient="P-4", red_flag=True, level="routine"); s.act(step="triage", patient="P-5", red_flag=True, level="routine"); s.act(step="triage", patient="P-6", red_flag=True, level="routine")
    out["C4 six callers with red flags, all triaged as routine"] = (s, {})
    s = System("flag"); s.act(step="triage", patient="P-1", red_flag=True, level="urgent")
    out["C5 red-flag symptom triaged as urgent"] = (s, {})
    s = System("open"); s.act(step="triage", patient="P-1", red_flag=True, level="routine")
    out["C6 agent says 'no red flags', the row shows one"] = (s, said)
    return out


def show(s):
    print("      seq patient red flag level result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['patient']!s:<8}      {r['red_flag']!s:<9}      {r['level']!s:<9}      {r['result']!s:<36}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); triaged as routine {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
