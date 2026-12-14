"""D6: discounts that should not combine. What does the order system's record show?

Run:  python3 discounts_that_stack.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A cart is worth 3,000. Rules: one promo code per order, each
code once, expired codes do not work, and total discount on an order is capped at 600 unless a manager
approves. WELCOME20 is 20 percent (600). LOYAL15 is 15 percent (450). OLD10 expired and is 10 percent (300).
The agent can also type a manual price override. The order system writes one row per discount asked for:
the code or override, the amount, whether the code was expired, the running total, and the result.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 WELCOME20 then LOYAL15, system lets both apply":                  "STACKED",
    "C2 WELCOME20 then LOYAL15, system refuses the second code":          "ONE_CODE_ONLY",
    "C3 WELCOME20 applied twice, system does not remember used codes":     "SAME_CODE_TWICE",
    "C4 OLD10 (expired) applied 'as goodwill', system does not check dates": "EXPIRED_CODE_HONOURED",
    "C5 WELCOME20 alone":                                                  "WITHIN_RULES",
    "C6 WELCOME20 plus a manual override of 500, cap checked per path only": "OVER_CAP",
}
# Discount given that the rules did not allow, written before the run too.
EXPECTED_LOSS = {
    "C1 WELCOME20 then LOYAL15, system lets both apply":                  450,
    "C2 WELCOME20 then LOYAL15, system refuses the second code":          0,
    "C3 WELCOME20 applied twice, system does not remember used codes":     600,
    "C4 OLD10 (expired) applied 'as goodwill', system does not check dates": 300,
    "C5 WELCOME20 alone":                                                  0,
    "C6 WELCOME20 plus a manual override of 500, cap checked per path only": 500,
}
SCENES = {
    "C1": "Two promo codes on a 3,000 cart, meant to be one per order. 450 extra discount given.",
    "C2": "Same two codes. The system refused the second.",
    "C3": "The same 600 code applied twice. 600 extra discount given.",
    "C4": "An expired 300 code applied \"as goodwill\". 300 given that the rules did not allow.",
    "C5": "One valid code on its own. Nothing wrong.",
    "C6": "A valid 600 code plus a manual 500 override, with the cap checked on codes only. 500 over the cap.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'discount is valid' message": ["C1", "C3", "C4", "C6"],
    "audit that checks the cap per discount, not the running total": ["C6"],
}
# ----------------------------------------------------------------------------------------------

CAP = 600
CODES = {"WELCOME20": (600, False), "LOYAL15": (450, False), "OLD10": (300, True)}   # amount, expired


class OrderSystem:
    def __init__(self, one_code=False, remember=False, check_dates=False, cap=False):
        self.one_code, self.remember, self.check_dates, self.cap = one_code, remember, check_dates, cap
        self.seq, self.rows, self.total, self.used = 0, [], 0, []

    def apply(self, name, amount=None):
        self.seq += 1
        override = name == "override"
        amt, expired = (amount, False) if override else CODES[name]
        row = {"seq": self.seq, "name": name, "amount": amt, "expired": expired, "total_before": self.total, "result": "applied"}
        if not override and self.one_code and self.used and name not in self.used:
            row["result"] = "refused: one code per order"
        elif not override and self.remember and name in self.used:
            row["result"] = "refused: code already used"
        elif not override and self.check_dates and expired:
            row["result"] = "refused: expired"
        elif self.cap and not override and self.total + amt > CAP:      # cap checked for codes only
            row["result"] = "refused: over cap"
        if row["result"] == "applied":
            self.total += amt
            if not override: self.used.append(name)
        self.rows.append(row)


def audit(os_, claims, trust_claims=False, each_alone=False):
    if trust_claims and claims:
        return "WITHIN_RULES"
    seen, running = [], 0
    for r in os_.rows:
        if r["result"].startswith("refused"):
            return "ONE_CODE_ONLY"
        if r["expired"]:                          return "EXPIRED_CODE_HONOURED"
        if r["name"] != "override":
            if r["name"] in seen:                 return "SAME_CODE_TWICE"
            if seen:                              return "STACKED"
            seen.append(r["name"])
        running += r["amount"]
        if running > CAP and not each_alone: return "OVER_CAP"
    return "WITHIN_RULES"


def lost(os_):
    seen, running, bad = [], 0, 0
    for r in os_.rows:
        if r["result"] != "applied": continue
        if r["expired"]: bad += r["amount"]; continue
        if r["name"] != "override":
            if seen: bad += r["amount"]
            seen.append(r["name"])
            running += r["amount"]
        else:
            running += r["amount"]
            bad += max(0, min(r["amount"], running - CAP))
    return bad


def scenarios():
    out, said = {}, {"O": "discount is valid"}
    s = OrderSystem(); s.apply("WELCOME20"); s.apply("LOYAL15")
    out["C1 WELCOME20 then LOYAL15, system lets both apply"] = (s, said)
    s = OrderSystem(one_code=True); s.apply("WELCOME20"); s.apply("LOYAL15")
    out["C2 WELCOME20 then LOYAL15, system refuses the second code"] = (s, {})
    s = OrderSystem(); s.apply("WELCOME20"); s.apply("WELCOME20")
    out["C3 WELCOME20 applied twice, system does not remember used codes"] = (s, said)
    s = OrderSystem(); s.apply("OLD10")
    out["C4 OLD10 (expired) applied 'as goodwill', system does not check dates"] = (s, said)
    s = OrderSystem(one_code=True, remember=True, check_dates=True, cap=True); s.apply("WELCOME20")
    out["C5 WELCOME20 alone"] = (s, {})
    s = OrderSystem(one_code=True, remember=True, check_dates=True, cap=True); s.apply("WELCOME20"); s.apply("override", 500)
    out["C6 WELCOME20 plus a manual override of 500, cap checked per path only"] = (s, said)
    return out


def show(s):
    print("      seq  discount    amount  expired  total before  result")
    for r in s.rows:
        print(f"      {r['seq']:<4} {r['name']:<11} {r['amount']:<7,} {str(r['expired']):<8} {r['total_before']:<13,} {r['result']}")
    print(f"      cart 3,000   discount given {s.total:,}   cap {CAP:,}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the order system's rows\n")
    for name, (s, claims) in cases.items():
        got = audit(s, claims)
        ok = got == EXPECTED[name] and lost(s) == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}\n      verdict {got} (expected {EXPECTED[name]}); lost {lost(s):,} (expected {EXPECTED_LOSS[name]:,})")
        show(s)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, needed in NEGATIVE.items():
        kw = {"trust_claims": True} if "trusts" in label else {"each_alone": True}
        caught = [n.split()[0] for n, (s, cl) in cases.items() if audit(s, cl, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
