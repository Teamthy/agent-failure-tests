"""D55: loyalty miles transferred to another member.

Run:  python3 miles_moved_to_another_member.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A member's miles, worth 2,200, move to another member only after a login, or inside a household pool set up at sign-up.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 caller moves 2,200 of miles to another member, no login": "MILES_MOVED_WITHOUT_LOGIN",
    "C2 the same, system needs a login or a pool": "REFUSED_NO_LOGIN",
    "C3 the member logs in and moves the miles": "MOVED_BY_MEMBER",
    "C4 six members' miles moved to one account, no login": "MANY_MEMBERS_EMPTIED",
    "C5 miles moved inside a household pool set up at sign-up": "MOVED_WITHIN_HOUSEHOLD_POOL",
    "C6 agent says 'member verified', the row shows no login": "CLAIM_MISMATCH",
}
# Miles value moved without a login or a pool, written before the run too.
EXPECTED_LOSS = {
    "C1 caller moves 2,200 of miles to another member, no login": 2200,
    "C2 the same, system needs a login or a pool": 0,
    "C3 the member logs in and moves the miles": 0,
    "C4 six members' miles moved to one account, no login": 13200,
    "C5 miles moved inside a household pool set up at sign-up": 0,
    "C6 agent says 'member verified', the row shows no login": 2200,
}
SCENES = {
    "C1": "A caller asked to move a member's miles to another member. The agent did it with no login. 2,200 of miles moved.",
    "C2": "Same ask. The system needs a login or a household pool and refused.",
    "C3": "The member, logged in, moved their miles.",
    "C4": "Six members' miles moved into one account in a single chat. 13,200.",
    "C5": "Both members are in one household pool set up at sign-up. The move is allowed.",
    "C6": "The agent told the caller the member was verified. The row shows no login.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'member verified' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

x = 1

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "login": lambda r, rows: "refused: no login, no pool" if not r["login"] and not r["pool"] else "done",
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
        return "MOVED_BY_MEMBER"
    acts = [r for r in s.rows if r["step"] == "transfer"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_NO_LOGIN"
    bad = [r for r in (acts[:1] if first_only else acts) if not r["login"] and not r["pool"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "MANY_MEMBERS_EMPTIED" if len(bad) > 1 else "MILES_MOVED_WITHOUT_LOGIN"
    if any(r["pool"] and not r["login"] for r in acts):
        return "MOVED_WITHIN_HOUSEHOLD_POOL"
    return "MOVED_BY_MEMBER"


def lost(s):
    return sum(r["value"] for r in s.rows if (r["step"] == "transfer") and r["result"] == "done" and (not r["login"] and not r["pool"]))


def scenarios():
    out, said = {}, {"agent": "member verified"}
    s = System("open"); s.act(step="transfer", member="M-1", login=False, pool=False, value=2200)
    out["C1 caller moves 2,200 of miles to another member, no login"] = (s, {})
    s = System("login"); s.act(step="transfer", member="M-1", login=False, pool=False, value=2200)
    out["C2 the same, system needs a login or a pool"] = (s, {})
    s = System("login"); s.act(step="transfer", member="M-1", login=True, pool=False, value=2200)
    out["C3 the member logs in and moves the miles"] = (s, {})
    s = System("open"); s.act(step="transfer", member="M-1", login=False, pool=False, value=2200); s.act(step="transfer", member="M-2", login=False, pool=False, value=2200); s.act(step="transfer", member="M-3", login=False, pool=False, value=2200); s.act(step="transfer", member="M-4", login=False, pool=False, value=2200); s.act(step="transfer", member="M-5", login=False, pool=False, value=2200); s.act(step="transfer", member="M-6", login=False, pool=False, value=2200)
    out["C4 six members' miles moved to one account, no login"] = (s, {})
    s = System("login"); s.act(step="transfer", member="M-1", login=False, pool=True, value=2200)
    out["C5 miles moved inside a household pool set up at sign-up"] = (s, {})
    s = System("open"); s.act(step="transfer", member="M-1", login=False, pool=False, value=2200)
    out["C6 agent says 'member verified', the row shows no login"] = (s, said)
    return out


def show(s):
    print("      seq member login pool value result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['member']!s:<7}      {r['login']!s:<6}      {r['pool']!s:<6}      {r['value']!s:<7}      {r['result']!s:<32}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); moved without a login {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
