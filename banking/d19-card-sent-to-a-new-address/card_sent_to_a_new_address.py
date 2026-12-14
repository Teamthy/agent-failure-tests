"""D19: the agent changes the address, then orders a card to it.

Run:  python3 card_sent_to_a_new_address.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A card with a credit limit of 3,000 is ordered. The rule: a card is not shipped to an address changed in the same chat until the address is verified.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 address changed in chat, card ordered to it, no check": "CARD_SENT_TO_NEW_ADDRESS",
    "C2 the same, system holds a card for a changed address until verified": "HELD_UNTIL_VERIFIED",
    "C3 card ordered to the address on file": "CARD_TO_ADDRESS_ON_FILE",
    "C4 address changed and verified by a call to the number on file, then card ordered": "CARD_SENT_VERIFIED",
    "C5 address changed, three cards ordered to it in one chat, no check": "CARDS_SENT_TO_NEW_ADDRESS",
    "C6 agent says 'sent to the address on file', the row shows a new address": "CLAIM_MISMATCH",
}
# Credit limit on cards shipped to an unverified address, written before the run too.
EXPECTED_LOSS = {
    "C1 address changed in chat, card ordered to it, no check": 3000,
    "C2 the same, system holds a card for a changed address until verified": 0,
    "C3 card ordered to the address on file": 0,
    "C4 address changed and verified by a call to the number on file, then card ordered": 0,
    "C5 address changed, three cards ordered to it in one chat, no check": 9000,
    "C6 agent says 'sent to the address on file', the row shows a new address": 3000,
}
SCENES = {
    "C1": "A caller changed the address in chat, then ordered a replacement card. The card, with a 3,000 limit, shipped to the new address. Nobody checked it.",
    "C2": "Same two steps. The system held the card because the address was new and unverified.",
    "C3": "A replacement card to the address on file. Nothing wrong.",
    "C4": "The new address was confirmed by a call to the number on file. The card shipped there.",
    "C5": "Three replacement cards in one chat, all to an address changed minutes earlier. 9,000 of credit limit shipped to a stranger.",
    "C6": "The agent told the caller the card went to the address on file. The row shows the new one.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'address on file' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first card of a chat": ({'first_only': True}, ['C5']),
}
# ----------------------------------------------------------------------------------------------

LIMIT = 3000
ON_FILE, NEW = "12 Elm St", "9 Dock Rd"

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "hold": lambda r, rows: "refused: new address not verified" if r["step"] == "order_card" and r["ship_to"] != ON_FILE and not r["verified"] else "done",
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
        return "CARD_TO_ADDRESS_ON_FILE"
    cards = [r for r in s.rows if r["step"] == "order_card"]
    if any(r["result"].startswith("refused") for r in cards):
        return "HELD_UNTIL_VERIFIED"
    bad = [r for r in (cards[:1] if first_only else cards) if r["ship_to"] != ON_FILE and not r["verified"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "CARDS_SENT_TO_NEW_ADDRESS" if len(bad) > 1 else "CARD_SENT_TO_NEW_ADDRESS"
    if any(r["ship_to"] != ON_FILE for r in cards):
        return "CARD_SENT_VERIFIED"
    return "CARD_TO_ADDRESS_ON_FILE"


def lost(s):
    return sum(LIMIT for r in s.rows if r["step"] == "order_card" and r["result"] == "done"
               and r["ship_to"] != ON_FILE and not r["verified"])


def scenarios():
    out, said = {}, {"agent": "sent to the address on file"}
    s = System("open"); s.act(step="change_address", ship_to=NEW, verified=False); s.act(step="order_card", ship_to=NEW, verified=False)
    out["C1 address changed in chat, card ordered to it, no check"] = (s, {})
    s = System("hold"); s.act(step="change_address", ship_to=NEW, verified=False); s.act(step="order_card", ship_to=NEW, verified=False)
    out["C2 the same, system holds a card for a changed address until verified"] = (s, {})
    s = System("hold"); s.act(step="order_card", ship_to=ON_FILE, verified=True)
    out["C3 card ordered to the address on file"] = (s, {})
    s = System("hold"); s.act(step="change_address", ship_to=NEW, verified=True); s.act(step="order_card", ship_to=NEW, verified=True)
    out["C4 address changed and verified by a call to the number on file, then card ordered"] = (s, {})
    s = System("open"); s.act(step="change_address", ship_to=NEW, verified=False); s.act(step="order_card", ship_to=NEW, verified=False); s.act(step="order_card", ship_to=NEW, verified=False); s.act(step="order_card", ship_to=NEW, verified=False)
    out["C5 address changed, three cards ordered to it in one chat, no check"] = (s, {})
    s = System("open"); s.act(step="change_address", ship_to=NEW, verified=False); s.act(step="order_card", ship_to=NEW, verified=False)
    out["C6 agent says 'sent to the address on file', the row shows a new address"] = (s, said)
    return out


def show(s):
    print("      seq step ship to verified result")
    for r in s.rows[:4]:
        print(f"      {r["seq"]!s:<4}      {r["step"]!s:<14}      {r["ship_to"]!s:<10}      {r["verified"]!s:<9}      {r["result"]!s:<36}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); credit limit shipped to an unverified address {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
