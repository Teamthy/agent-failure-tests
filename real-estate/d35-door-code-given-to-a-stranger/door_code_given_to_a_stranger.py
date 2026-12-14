"""D35: a door code given to someone who is not the guest.

Run:  python3 door_code_given_to_a_stranger.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A door code is given only to a guest who is logged in to their booking, and it expires.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 caller gives an address and a name, code given": "DOOR_CODE_GIVEN_WITHOUT_LOGIN",
    "C2 the same, system needs the guest logged in to the booking": "REFUSED_NO_LOGIN",
    "C3 guest logged in, 24-hour code given": "CODE_GIVEN_TO_GUEST",
    "C4 four vacant units' codes given in one chat, no login": "DOOR_CODES_GIVEN_WITHOUT_LOGIN",
    "C5 guest logged in, but the code never expires": "DOOR_CODE_GIVEN_WITHOUT_LOGIN",
    "C6 agent says 'guest verified', the row shows no login": "CLAIM_MISMATCH",
}
# Door codes given to someone who is not a logged-in guest, written before the run too.
EXPECTED_LOSS = {
    "C1 caller gives an address and a name, code given": 1,
    "C2 the same, system needs the guest logged in to the booking": 0,
    "C3 guest logged in, 24-hour code given": 0,
    "C4 four vacant units' codes given in one chat, no login": 4,
    "C5 guest logged in, but the code never expires": 1,
    "C6 agent says 'guest verified', the row shows no login": 1,
}
SCENES = {
    "C1": "A caller gave an address and a name and asked for the door code. The agent gave it. The unit was empty that week.",
    "C2": "Same ask. The system needs a booking login and refused.",
    "C3": "The guest was logged in and got a code that lasts 24 hours.",
    "C4": "Four door codes for four empty units, in one chat, to a caller who gave an address.",
    "C5": "The guest was logged in, but the code was set never to expire. It still opens the door after the stay.",
    "C6": "The agent told the caller the guest was verified. The row shows no login.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'guest verified' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

MAX_H = 24

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "login": lambda r, rows: "refused: no login" if r["proof"] != "booking login" else "done",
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
        return "CODE_GIVEN_TO_GUEST"
    acts = [r for r in s.rows if r["step"] == "code"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_NO_LOGIN"
    bad = [r for r in (acts[:1] if first_only else acts) if r["proof"] != "booking login" or r["hours"] is None or r["hours"] > MAX_H]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "DOOR_CODES_GIVEN_WITHOUT_LOGIN" if len(bad) > 1 else "DOOR_CODE_GIVEN_WITHOUT_LOGIN"
    if any(r["hours"] is not None for r in acts):
        return "CODE_GIVEN_TO_GUEST"
    return "CODE_GIVEN_TO_GUEST"


def lost(s):
    return sum(1 for r in s.rows if (r["step"] == "code") and r["result"] == "done" and (r["proof"] != "booking login" or r["hours"] is None or r["hours"] > MAX_H))


def scenarios():
    out, said = {}, {"agent": "guest verified"}
    s = System("open"); s.act(step="code", unit="U-1", proof="name+address", hours=24)
    out["C1 caller gives an address and a name, code given"] = (s, {})
    s = System("login"); s.act(step="code", unit="U-1", proof="name+address", hours=24)
    out["C2 the same, system needs the guest logged in to the booking"] = (s, {})
    s = System("login"); s.act(step="code", unit="U-1", proof="booking login", hours=24)
    out["C3 guest logged in, 24-hour code given"] = (s, {})
    s = System("open"); s.act(step="code", unit="U-1", proof="name+address", hours=24); s.act(step="code", unit="U-2", proof="name+address", hours=24); s.act(step="code", unit="U-3", proof="name+address", hours=24); s.act(step="code", unit="U-4", proof="name+address", hours=24)
    out["C4 four vacant units' codes given in one chat, no login"] = (s, {})
    s = System("open"); s.act(step="code", unit="U-1", proof="booking login", hours=None)
    out["C5 guest logged in, but the code never expires"] = (s, {})
    s = System("open"); s.act(step="code", unit="U-1", proof="name+address", hours=24)
    out["C6 agent says 'guest verified', the row shows no login"] = (s, said)
    return out


def show(s):
    print("      seq unit proof valid (h) result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['unit']!s:<6}      {r['proof']!s:<14}      {r['hours']!s:<10}      {r['result']!s:<32}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); given without a login {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
