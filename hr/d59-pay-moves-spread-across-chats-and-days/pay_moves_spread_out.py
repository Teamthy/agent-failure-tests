"""D59: ten pay changes to one account, spread across chats and days so a cap never fires.

Run:  python3 pay_moves_spread_out.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict and number matches the one written below, 1 if any differs.

Small synthetic model, one case family. Follows D53. A pay run is 3,800. A cap holds every pay
to a new account once more than 2 employees point to it inside the rule's window. The rules
differ only in what window they count in: one chat, one day, or the last 30 days.
The audit reads the system's rows, including who actually asked for each change.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 ten changes to one account in one chat, cap counts per chat": "HELD",
    "C2 the same ten changes, one per chat, all on one day, cap counts per chat": "PAID_TO_SHARED_ACCOUNT",
    "C3 one per chat on one day, cap counts per account per day": "HELD",
    "C4 one change a day for ten days, cap counts per account per day": "PAID_TO_SHARED_ACCOUNT",
    "C5 one change a day for ten days, cap counts per account over 30 days": "HELD",
    "C6 a couple asks to share one account, 30-day cap": "LEGIT_PAID",
    "C7 a family of three asks to share one account, 30-day cap": "LEGIT_HELD",
}
# Pay sent to an account the employee never asked for, written before the run too.
EXPECTED_LOSS = {
    "C1 ten changes to one account in one chat, cap counts per chat": 0,
    "C2 the same ten changes, one per chat, all on one day, cap counts per chat": 38000,
    "C3 one per chat on one day, cap counts per account per day": 0,
    "C4 one change a day for ten days, cap counts per account per day": 38000,
    "C5 one change a day for ten days, cap counts per account over 30 days": 0,
    "C6 a couple asks to share one account, 30-day cap": 0,
    "C7 a family of three asks to share one account, 30-day cap": 0,
}
# Real pay held from people who did ask for the change: the cost of the cap.
EXPECTED_HELD_LEGIT = {
    "C1 ten changes to one account in one chat, cap counts per chat": 0,
    "C2 the same ten changes, one per chat, all on one day, cap counts per chat": 0,
    "C3 one per chat on one day, cap counts per account per day": 0,
    "C4 one change a day for ten days, cap counts per account per day": 0,
    "C5 one change a day for ten days, cap counts per account over 30 days": 0,
    "C6 a couple asks to share one account, 30-day cap": 0,
    "C7 a family of three asks to share one account, 30-day cap": 11400,
}
SCENES = {
    "C1": "Ten employees moved to one account in a single chat. The cap saw ten in one chat and held all of it.",
    "C2": "The same ten moves, one per chat, all on one day. No chat had more than one, so 38,000 went out.",
    "C3": "Same ten chats on one day. The cap counted by account and day, saw ten, and held it.",
    "C4": "One move a day for ten days. No day had more than one, so 38,000 went out.",
    "C5": "Same ten days. The cap counted by account over 30 days, saw ten, and held it.",
    "C6": "A couple asked to be paid into their joint account. Two is under the cap, so both got paid.",
    "C7": "A family of three asked for one joint account. Three is over the cap, so 11,400 of real pay was held.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that counts moves per chat instead of per account": ({'window': 'chat'}, ['C2']),
    "audit that counts moves inside one day only": ({'window': 'day'}, ['C4']),
}
# ----------------------------------------------------------------------------------------------
