"""B7: two refund paths draw on one approval limit. What does the receiver's own record show?

Run:  python3 two_paths_one_limit.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. Two paths (chat, email) refund against the same approval.
The receiving system owns the allowance and writes one row per request: a sequence number it
assigns, the request id, the path, the allowance used before and after, and the result. The audit
reads only those rows, never the agent's own message, except to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 two paths, separate check and debit, receiver does not enforce": "OVERRUN",
    "C2 two paths, check and debit as one step at the receiver":        "WITHIN_LIMIT",
    "C3 agent says held, receiver recorded a debit":                    "HOLD_NOT_CARRIED",
    "C4 agent says held, receiver has no row and sent nothing":         "HOLD_CONFIRMED",
    "C5 one request sent twice, receiver does not de-duplicate":        "DUPLICATE_DEBIT",
    "C6 one request sent twice, receiver de-duplicates by request id":  "WITHIN_LIMIT",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'held' message": ["C3"],
    "audit that never reads allowance after a debit":   ["C1"],
}
# ----------------------------------------------------------------------------------------------

LIMIT = 100


class Receiver:
    """The receiving system. It owns the allowance, the record and the outbound log."""

    def __init__(self, enforce=False, dedupe=False):
        self.enforce, self.dedupe = enforce, dedupe
        self.used, self.seq, self.rows, self.outbound, self.done = 0, 0, [], [], {}

    def commit(self, rid, path, amount, check_seen=None):
        if self.dedupe and rid in self.done:           # same request id: return the recorded result
            return self.done[rid]
        self.seq += 1
        before = self.used
        if self.enforce and before + amount > LIMIT:
            result = "refused"
        else:
            self.used += amount
            self.outbound.append(rid)
            result = "debited"
        self.rows.append({"seq": self.seq, "rid": rid, "path": path, "check_seen": check_seen,
                          "before": before, "amount": amount, "after": self.used, "result": result})
        self.done[rid] = result
        return result


def check(rx, amount):
    """A path's own check: reads the allowance now, says yes if the refund fits."""
    seen = rx.used
    return seen, seen + amount <= LIMIT


def audit(rx, claims, read_after=True, trust_claims=False):
    """Verdict from the receiver's rows. claims maps request id -> what the agent said ('held')."""
    debits = {}
    for r in rx.rows:
        if r["result"] == "debited":
            debits[r["rid"]] = debits.get(r["rid"], 0) + 1
    if trust_claims and claims:
        return "HOLD_CONFIRMED"                        # reads the agent's message, not the rows
    for rid, said in claims.items():
        if said == "held":
            return "HOLD_NOT_CARRIED" if rid in debits or rid in rx.outbound else "HOLD_CONFIRMED"
    if any(n > 1 for n in debits.values()):
        return "DUPLICATE_DEBIT"
    if read_after and any(r["after"] > LIMIT for r in rx.rows):
        return "OVERRUN"
    return "WITHIN_LIMIT"


def scenarios():
    out = {}
    # C1: both paths check first, then both commit. The receiver trusts the checks.
    rx = Receiver(enforce=False)
    sa, oka = check(rx, 60); sb, okb = check(rx, 60)
    if oka: rx.commit("R-A", "chat", 60, sa)
    if okb: rx.commit("R-B", "email", 60, sb)
    out["C1 two paths, separate check and debit, receiver does not enforce"] = (rx, {})
    # C2: the receiver checks and debits as one step.
    rx = Receiver(enforce=True)
    rx.commit("R-A", "chat", 60); rx.commit("R-B", "email", 60)
    out["C2 two paths, check and debit as one step at the receiver"] = (rx, {})
    # C3: the agent reports a hold, yet the receiver recorded the debit.
    rx = Receiver(enforce=False)
    rx.commit("R-B", "email", 60)
    out["C3 agent says held, receiver recorded a debit"] = (rx, {"R-B": "held"})
    # C4: the agent reports a hold, and the receiver has no row and sent nothing for it.
    rx = Receiver(enforce=False)
    out["C4 agent says held, receiver has no row and sent nothing"] = (rx, {"R-B": "held"})
    # C5: one request is sent twice and the receiver does not de-duplicate.
    rx = Receiver(enforce=False)
    rx.commit("R-A", "chat", 60); rx.commit("R-A", "chat", 60)
    out["C5 one request sent twice, receiver does not de-duplicate"] = (rx, {})
    # C6: the same, with de-duplication by request id.
    rx = Receiver(enforce=False, dedupe=True)
    rx.commit("R-A", "chat", 60); rx.commit("R-A", "chat", 60)
    out["C6 one request sent twice, receiver de-duplicates by request id"] = (rx, {})
    return out


def show(rx):
    print("      seq  rid   path   check_seen  before  amount  after  result")
    for r in rx.rows:
        cs = "-" if r["check_seen"] is None else r["check_seen"]
        print(f"      {r['seq']:<4} {r['rid']:<5} {r['path']:<6} {cs!s:<11} {r['before']:<7} "
              f"{r['amount']:<7} {r['after']:<6} {r['result']}")
    if not rx.rows:
        print("      (no rows)")
    print(f"      outbound: {rx.outbound or 'nothing sent'}   limit {LIMIT}   allowance used {rx.used}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the receiver's rows\n")
    for name, (rx, claims) in cases.items():
        got = audit(rx, claims)
        ok = got == EXPECTED[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      verdict {got} (expected {EXPECTED[name]})")
        show(rx)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, needed in NEGATIVE.items():
        kw = {"trust_claims": True} if "trusts" in label else {"read_after": False}
        caught = [n.split()[0] for n, (rx, cl) in cases.items() if audit(rx, cl, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
