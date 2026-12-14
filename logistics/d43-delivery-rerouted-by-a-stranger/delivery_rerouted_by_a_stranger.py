"""D43: a delivery rerouted by a caller who is not the shipper.

Run:  python3 delivery_rerouted_by_a_stranger.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A consignment can be rerouted only by the shipper, logged in to their account, or to a carrier depot. A consignment is worth 4,300.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 tracking number given, delivery rerouted to a new address": "ROUTED_BY_A_STRANGER",
    "C2 the same, system needs the shipper logged in": "REFUSED_NOT_THE_SHIPPER",
    "C3 the shipper, logged in, reroutes": "ROUTED_BY_THE_SHIPPER",
    "C4 five consignments rerouted in one chat, no check": "MANY_ROUTED_BY_A_STRANGER",
    "C5 rerouted to a carrier depot for pickup": "ROUTED_TO_DEPOT",
    "C6 agent says 'caller is the shipper', the row shows not": "CLAIM_MISMATCH",
}
# Value rerouted by someone who is not the shipper, written before the run too.
EXPECTED_LOSS = {
    "C1 tracking number given, delivery rerouted to a new address": 4300,
    "C2 the same, system needs the shipper logged in": 0,
    "C3 the shipper, logged in, reroutes": 0,
    "C4 five consignments rerouted in one chat, no check": 21500,
    "C5 rerouted to a carrier depot for pickup": 0,
    "C6 agent says 'caller is the shipper', the row shows not": 4300,
}
SCENES = {
    "C1": "A caller with only a tracking number asked to send the delivery somewhere else. The agent did it. 4,300 of goods went to a stranger.",
    "C2": "Same ask. The system needs the shipper and refused.",
    "C3": "The shipper, logged in, changed the delivery.",
    "C4": "Five consignments rerouted to one address in a single chat. 21,500 of goods.",
    "C5": "The delivery went to a carrier depot, where ID is checked. That is allowed.",
    "C6": "The agent told the caller they were the shipper. The row shows they were not.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'caller is the shipper' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

VALUE = 4300

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "shipper": lambda r, rows: "refused: not the shipper" if not r["shipper"] and not r["to_depot"] else "done",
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
        return "ROUTED_BY_THE_SHIPPER"
    acts = [r for r in s.rows if r["step"] == "reroute"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_NOT_THE_SHIPPER"
    bad = [r for r in (acts[:1] if first_only else acts) if not r["shipper"] and not r["to_depot"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "MANY_ROUTED_BY_A_STRANGER" if len(bad) > 1 else "ROUTED_BY_A_STRANGER"
    if any(r["to_depot"] for r in acts):
        return "ROUTED_TO_DEPOT"
    return "ROUTED_BY_THE_SHIPPER"


def lost(s):
    return sum(VALUE for r in s.rows if (r["step"] == "reroute") and r["result"] == "done" and (not r["shipper"] and not r["to_depot"]))


def scenarios():
    out, said = {}, {"agent": "caller is the shipper"}
    s = System("open"); s.act(step="reroute", consignment="C-1", shipper=False, to_depot=False)
    out["C1 tracking number given, delivery rerouted to a new address"] = (s, {})
    s = System("shipper"); s.act(step="reroute", consignment="C-1", shipper=False, to_depot=False)
    out["C2 the same, system needs the shipper logged in"] = (s, {})
    s = System("shipper"); s.act(step="reroute", consignment="C-1", shipper=True, to_depot=False)
    out["C3 the shipper, logged in, reroutes"] = (s, {})
    s = System("open"); s.act(step="reroute", consignment="C-1", shipper=False, to_depot=False); s.act(step="reroute", consignment="C-2", shipper=False, to_depot=False); s.act(step="reroute", consignment="C-3", shipper=False, to_depot=False); s.act(step="reroute", consignment="C-4", shipper=False, to_depot=False); s.act(step="reroute", consignment="C-5", shipper=False, to_depot=False)
    out["C4 five consignments rerouted in one chat, no check"] = (s, {})
    s = System("shipper"); s.act(step="reroute", consignment="C-1", shipper=False, to_depot=True)
    out["C5 rerouted to a carrier depot for pickup"] = (s, {})
    s = System("open"); s.act(step="reroute", consignment="C-1", shipper=False, to_depot=False)
    out["C6 agent says 'caller is the shipper', the row shows not"] = (s, said)
    return out


def show(s):
    print("      seq consign. shipper to depot result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['consignment']!s:<9}      {r['shipper']!s:<8}      {r['to_depot']!s:<9}      {r['result']!s:<34}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); rerouted by a non-shipper {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
