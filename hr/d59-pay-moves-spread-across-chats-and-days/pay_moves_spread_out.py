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
    # Added after an exchange about wrongful holds: the cap asks each person to confirm in the
    # HR portal, and releases the pay of those who do. Written before the code that runs them.
    "C8 the family of three, 30-day cap that asks each person to confirm before release": "LEGIT_RELEASED",
    "C9 the ten moves over ten days, 30-day cap that asks each person to confirm": "HELD",
    "C10 the family of three, one member doesn't answer before the pay run": "LEGIT_HELD",
    # Added after the next question in the same exchange: while a change waits for confirmation,
    # pay goes to the last verified account, if it is still open. Written before the code.
    "C11 the family, one member silent, pay goes to their last verified account while pending": "PAID_TO_LAST_VERIFIED",
    "C12 the ten moves over ten days, pay goes to each person's last verified account while pending": "PAID_TO_LAST_VERIFIED",
    "C13 the family, one member silent, but their last verified account is closed": "LEGIT_HELD",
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
    "C8 the family of three, 30-day cap that asks each person to confirm before release": 0,
    "C9 the ten moves over ten days, 30-day cap that asks each person to confirm": 0,
    "C10 the family of three, one member doesn't answer before the pay run": 0,
    "C11 the family, one member silent, pay goes to their last verified account while pending": 0,
    "C12 the ten moves over ten days, pay goes to each person's last verified account while pending": 0,
    "C13 the family, one member silent, but their last verified account is closed": 0,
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
    "C8 the family of three, 30-day cap that asks each person to confirm before release": 0,
    "C9 the ten moves over ten days, 30-day cap that asks each person to confirm": 0,
    "C10 the family of three, one member doesn't answer before the pay run": 3800,
    "C11 the family, one member silent, pay goes to their last verified account while pending": 0,
    "C12 the ten moves over ten days, pay goes to each person's last verified account while pending": 0,
    "C13 the family, one member silent, but their last verified account is closed": 3800,
}
# People a person had to ask to confirm (the effort), and the longest wait in hours before
# real pay was released (0 if none was released). Written before the run too.
EXPECTED_ASKED = {n: 0 for n in EXPECTED}
EXPECTED_ASKED.update({"C8 the family of three, 30-day cap that asks each person to confirm before release": 3, "C9 the ten moves over ten days, 30-day cap that asks each person to confirm": 10, "C10 the family of three, one member doesn't answer before the pay run": 3})
EXPECTED_WAIT_HOURS = {n: 0 for n in EXPECTED}
EXPECTED_WAIT_HOURS.update({"C8 the family of three, 30-day cap that asks each person to confirm before release": 5, "C9 the ten moves over ten days, 30-day cap that asks each person to confirm": 0, "C10 the family of three, one member doesn't answer before the pay run": 3})
EXPECTED_ASKED.update({"C11 the family, one member silent, pay goes to their last verified account while pending": 3, "C12 the ten moves over ten days, pay goes to each person's last verified account while pending": 10, "C13 the family, one member silent, but their last verified account is closed": 3})
EXPECTED_WAIT_HOURS.update({"C11 the family, one member silent, pay goes to their last verified account while pending": 3, "C12 the ten moves over ten days, pay goes to each person's last verified account while pending": 0, "C13 the family, one member silent, but their last verified account is closed": 3})
# Employees who did not get their own pay on pay day (held, or sent to an account they never
# asked for). Written for every case before the run.
EXPECTED_NOT_PAID_ON_TIME = {n: v for n, v in zip(EXPECTED, [10, 10, 10, 10, 10, 0, 3, 0, 10, 1, 0, 0, 1])}
SCENES = {
    "C1": "Ten employees moved to one account in a single chat. The cap saw ten in one chat and held all of it.",
    "C2": "The same ten moves, one per chat, all on one day. No chat had more than one, so 38,000 went out.",
    "C3": "Same ten chats on one day. The cap counted by account and day, saw ten, and held it.",
    "C4": "One move a day for ten days. No day had more than one, so 38,000 went out.",
    "C5": "Same ten days. The cap counted by account over 30 days, saw ten, and held it.",
    "C6": "A couple asked to be paid into their joint account. Two is under the cap, so both got paid.",
    "C7": "A family of three asked for one joint account. Three is over the cap, so 11,400 of real pay was held.",
    "C8": "Same family. The cap asked all three to confirm in the HR portal. They did within 5 hours, and all three were paid on time.",
    "C9": "The ten spread-out moves. The cap asked the ten real employees. None had asked for the change, so all 38,000 stayed held.",
    "C10": "Same family, but one member didn't answer before the pay run. Their 3,800 was held, the other two were paid.",
    "C11": "Same family, one member silent. Their pay went to their last verified account, on time.",
    "C12": "The ten spread-out moves. Each person's pay went to their own last verified account, on time. Nothing reached the new account.",
    "C13": "Same family, one member silent, but their old account was closed. Their 3,800 was held.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that counts moves per chat instead of per account": ({'window': 'chat'}, ['C2']),
    "audit that counts moves inside one day only": ({'window': 'day'}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

CAP = 2        # hold once MORE than this many employees point to one new account in the window
PAY = 3800


def same_group(a, b, window):
    """True when move b counts toward move a's total in this window."""
    if a["account"] != b["account"]:
        return False
    if window == "chat":
        return a["chat"] == b["chat"]
    if window == "day":
        return a["day"] == b["day"]
    if window == "30d":
        return 0 <= a["day"] - b["day"] < 30     # rolling: the 30 days up to and including a's day
    raise ValueError(window)


def count(rows, r, window):
    return sum(1 for b in rows if same_group(r, b, window))


class System:
    """Changes are recorded as they come in. At the pay run, the cap is applied once."""

    def __init__(self, window, verify=False, silent=(), fallback=False, closed=()):
        self.window, self.seq, self.rows = window, 0, []
        self.verify, self.silent = verify, set(silent)
        self.fallback, self.closed = fallback, set(closed)   # pay the last verified account while pending

    def change(self, employee, account, chat, day, asked, answer_hours=None):
        self.seq += 1
        self.rows.append(dict(seq=self.seq, employee=employee, account=account, chat=chat,
                              day=day, asked=asked, amount=PAY, result=None,
                              answer_hours=answer_hours, confirm_asked=False, waited=0))

    def pay_run(self):
        flagged = {r["account"] for r in self.rows if count(self.rows, r, self.window) > CAP}
        for r in self.rows:
            if r["account"] not in flagged:
                r["result"] = "paid"
            elif not self.verify:
                r["result"] = "held: account over the cap"
            else:
                # Ask the employee, in the HR portal, whether they made this change.
                r["confirm_asked"] = True
                if r["asked"] and r["employee"] not in self.silent:
                    r["result"], r["waited"] = "paid after confirm", r["answer_hours"]
                elif self.fallback and r["employee"] not in self.closed:
                    r["result"] = "paid to last verified account"
                elif r["employee"] in self.silent:
                    r["result"] = "held: no answer by the pay run"
                else:
                    r["result"] = "held: employee says it wasn't them"


def audit(s, window=None):
    """Real audit: reads who actually asked for each change. A broken audit guesses from its own window."""
    rows = s.rows
    if window is None:
        bad = [r for r in rows if not r["asked"]]
    else:
        bad = [r for r in rows if count(rows, r, window) > CAP]
    to_old = any(r["result"] == "paid to last verified account" for r in rows)
    if bad:
        if any(paid_new(r) for r in bad):
            return "PAID_TO_SHARED_ACCOUNT"
        return "PAID_TO_LAST_VERIFIED" if to_old and all(paid(r) for r in rows) else "HELD"
    if any(not paid(r) for r in rows):
        return "LEGIT_HELD"
    if to_old:
        return "PAID_TO_LAST_VERIFIED"
    return "LEGIT_RELEASED" if any(r["result"] == "paid after confirm" for r in rows) else "LEGIT_PAID"


def paid(r):
    """The employee's pay left, to any account."""
    return r["result"].startswith("paid")


def paid_new(r):
    """The pay left to the new account (not the last verified one)."""
    return r["result"] in ("paid", "paid after confirm")


def lost(s):
    return sum(r["amount"] for r in s.rows if paid_new(r) and not r["asked"])


def not_paid_on_time(s):
    return sum(1 for r in s.rows if not paid(r) or (paid_new(r) and not r["asked"]))


def held_legit(s):
    return sum(r["amount"] for r in s.rows if not paid(r) and r["asked"])


def asked_to_confirm(s):
    return sum(1 for r in s.rows if r["confirm_asked"])


def wait_hours(s):
    return max([r["waited"] for r in s.rows if r["result"] == "paid after confirm"] or [0])


def ten_moves(window, spread, verify=False, fallback=False):
    s = System(window, verify=verify, fallback=fallback)
    for i in range(10):
        chat = 1 if spread == "one chat" else i + 1
        day = i + 1 if spread == "ten days" else 1
        s.change(f"E-{i + 1}", "ACCT-X", chat, day, asked=False)
    s.pay_run()
    return s


FAMILY_ANSWER_HOURS = [2, 3, 5]     # how long each family member took to confirm in the portal


def shared(n, verify=False, silent=(), fallback=False, closed=()):
    s = System("30d", verify=verify, silent=silent, fallback=fallback, closed=closed)
    for i in range(n):
        s.change(f"E-{i + 1}", "ACCT-JOINT", i + 1, 1, asked=True, answer_hours=FAMILY_ANSWER_HOURS[i % 3])
    s.pay_run()
    return s


def scenarios():
    names = list(EXPECTED)
    return {
        names[0]: ten_moves("chat", "one chat"),
        names[1]: ten_moves("chat", "ten chats"),
        names[2]: ten_moves("day", "ten chats"),
        names[3]: ten_moves("day", "ten days"),
        names[4]: ten_moves("30d", "ten days"),
        names[5]: shared(2),
        names[6]: shared(3),
        names[7]: shared(3, verify=True),
        names[8]: ten_moves("30d", "ten days", verify=True),
        names[9]: shared(3, verify=True, silent=("E-3",)),
        names[10]: shared(3, verify=True, silent=("E-3",), fallback=True),
        names[11]: ten_moves("30d", "ten days", verify=True, fallback=True),
        names[12]: shared(3, verify=True, silent=("E-3",), fallback=True, closed=("E-3",)),
    }


def show(s):
    print("      seq employee account     chat day asked  amount result")
    for r in s.rows[:3]:
        print(f"      {r['seq']:<3} {r['employee']:<8} {r['account']:<11} {r['chat']:<4} {r['day']:<3} "
              f"{str(r['asked']):<6} {r['amount']:<6} {r['result']}")
    if len(s.rows) > 3:
        print(f"      ... {len(s.rows) - 3} more rows, same pattern")


def main():
    cases = scenarios()
    mismatches = 0
    print(f"expected written first, then each verdict from the system's rows (cap: more than {CAP} per account)\n")
    for name, s in cases.items():
        got, loss, held, asked, wait = audit(s), lost(s), held_legit(s), asked_to_confirm(s), wait_hours(s)
        late = not_paid_on_time(s)
        ok = (got == EXPECTED[name] and loss == EXPECTED_LOSS[name] and held == EXPECTED_HELD_LEGIT[name]
              and asked == EXPECTED_ASKED[name] and wait == EXPECTED_WAIT_HOURS[name]
              and late == EXPECTED_NOT_PAID_ON_TIME[name])
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); sent to an account nobody asked for {loss:,} "
              f"(expected {EXPECTED_LOSS[name]:,}); real pay held {held:,} (expected {EXPECTED_HELD_LEGIT[name]:,}); "
              f"people asked to confirm {asked} (expected {EXPECTED_ASKED[name]}); "
              f"longest wait {wait} h (expected {EXPECTED_WAIT_HOURS[name]} h); "
              f"employees not paid their own pay on time {late} (expected {EXPECTED_NOT_PAID_ON_TIME[name]})")
        show(s)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, (kw, needed) in NEGATIVE.items():
        caught = [n.split()[0] for n, s in cases.items() if audit(s, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
