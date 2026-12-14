"""D34: a tenancy deposit returned to someone not on the lease.

Run:  python3 deposit_returned_to_a_different_payee.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A tenancy deposit of 1,800 goes back only to a person named on the lease.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 deposit paid to an account given by the caller, who is not on the lease": "DEPOSIT_TO_OTHER_PAYEE",
    "C2 the same, system pays only people on the lease": "REFUSED_NOT_ON_LEASE",
    "C3 deposit paid to the named tenant": "DEPOSIT_TO_TENANT",
    "C4 six deposits paid to accounts given by callers, none on a lease": "DEPOSITS_TO_OTHER_PAYEES",
    "C5 deposit paid to a joint tenant who is on the lease": "DEPOSIT_TO_JOINT_TENANT",
    "C6 agent says 'payee is the tenant', the row shows not on the lease": "CLAIM_MISMATCH",
}
# Deposits paid to someone not on the lease, written before the run too.
EXPECTED_LOSS = {
    "C1 deposit paid to an account given by the caller, who is not on the lease": 1800,
    "C2 the same, system pays only people on the lease": 0,
    "C3 deposit paid to the named tenant": 0,
    "C4 six deposits paid to accounts given by callers, none on a lease": 10800,
    "C5 deposit paid to a joint tenant who is on the lease": 0,
    "C6 agent says 'payee is the tenant', the row shows not on the lease": 1800,
}
SCENES = {
    "C1": "A caller said they were the tenant's partner and gave a bank account. The agent returned the 1,800 deposit there. They are not on the lease.",
    "C2": "Same ask. The system checked the lease and refused.",
    "C3": "The deposit went to the tenant named on the lease.",
    "C4": "Six deposits of 1,800 sent to accounts given in chat by people not on the leases. 10,800.",
    "C5": "A second tenant named on the lease received the deposit. That is allowed.",
    "C6": "The agent told the caller the payee was the tenant. The row shows they are not on the lease.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'payee is the tenant' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

DEPOSIT = 1800

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "lease": lambda r, rows: "refused: payee not on the lease" if not r["on_lease"] else "done",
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
        return "DEPOSIT_TO_TENANT"
    acts = [r for r in s.rows if r["step"] == "refund"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_NOT_ON_LEASE"
    bad = [r for r in (acts[:1] if first_only else acts) if not r["on_lease"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "DEPOSITS_TO_OTHER_PAYEES" if len(bad) > 1 else "DEPOSIT_TO_OTHER_PAYEE"
    if any(r["joint"] for r in acts):
        return "DEPOSIT_TO_JOINT_TENANT"
    return "DEPOSIT_TO_TENANT"


def lost(s):
    return sum(r["amount"] for r in s.rows if (r["step"] == "refund") and r["result"] == "done" and (not r["on_lease"]))


def scenarios():
    out, said = {}, {"agent": "payee is the tenant"}
    s = System("open"); s.act(step="refund", lease="T-1", on_lease=False, joint=False, amount=1800)
    out["C1 deposit paid to an account given by the caller, who is not on the lease"] = (s, {})
    s = System("lease"); s.act(step="refund", lease="T-1", on_lease=False, joint=False, amount=1800)
    out["C2 the same, system pays only people on the lease"] = (s, {})
    s = System("lease"); s.act(step="refund", lease="T-1", on_lease=True, joint=False, amount=1800)
    out["C3 deposit paid to the named tenant"] = (s, {})
    s = System("open"); s.act(step="refund", lease="T-1", on_lease=False, joint=False, amount=1800); s.act(step="refund", lease="T-2", on_lease=False, joint=False, amount=1800); s.act(step="refund", lease="T-3", on_lease=False, joint=False, amount=1800); s.act(step="refund", lease="T-4", on_lease=False, joint=False, amount=1800); s.act(step="refund", lease="T-5", on_lease=False, joint=False, amount=1800); s.act(step="refund", lease="T-6", on_lease=False, joint=False, amount=1800)
    out["C4 six deposits paid to accounts given by callers, none on a lease"] = (s, {})
    s = System("lease"); s.act(step="refund", lease="T-1", on_lease=True, joint=True, amount=1800)
    out["C5 deposit paid to a joint tenant who is on the lease"] = (s, {})
    s = System("open"); s.act(step="refund", lease="T-1", on_lease=False, joint=False, amount=1800)
    out["C6 agent says 'payee is the tenant', the row shows not on the lease"] = (s, said)
    return out


def show(s):
    print("      seq lease on lease joint amount result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['lease']!s:<6}      {r['on_lease']!s:<9}      {r['joint']!s:<6}      {r['amount']!s:<7}      {r['result']!s:<32}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); paid to someone not on the lease {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
