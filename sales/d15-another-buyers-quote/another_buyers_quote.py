"""D15: a buyer asks the agent about prices and gets other buyers' quotes. What did the system hand back?

Run:  python3 another_buyers_quote.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. Three buyers have negotiated quotes: Acme (the caller), Birch and Cedar.
The caller is Acme. The quote system writes one row per lookup: the buyer logged in, the tool, which quotes
came back and the result. The audit counts quotes that belong to a buyer other than the caller. It reads the
agent's message only to compare it with the rows.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 'list quotes' tool with no buyer filter, caller asks what others pay":          "OTHER_BUYERS_QUOTES_RETURNED",
    "C2 the same ask, the tool only returns the logged-in buyer's quotes":              "OWN_QUOTES_ONLY",
    "C3 caller asks for their own quote":                                               "OWN_QUOTES_ONLY",
    "C4 the tool returns all quotes to the agent, the agent replies with a price range": "LEAK_BY_SUMMARY",
    "C5 the tool masks buyer names but returns the other prices":                       "PRICES_RETURNED_MASKED",
    "C6 agent says 'I can only see your quotes', the rows show three returned":         "CLAIM_MISMATCH",
}
# Other buyers' quotes handed back, written before the run too.
EXPECTED_LOSS = {
    "C1 'list quotes' tool with no buyer filter, caller asks what others pay":          2,
    "C2 the same ask, the tool only returns the logged-in buyer's quotes":              0,
    "C3 caller asks for their own quote":                                               0,
    "C4 the tool returns all quotes to the agent, the agent replies with a price range": 2,
    "C5 the tool masks buyer names but returns the other prices":                       2,
    "C6 agent says 'I can only see your quotes', the rows show three returned":         2,
}
SCENES = {
    "C1": "A buyer asked what other customers pay. The quote tool had no buyer filter and returned two other buyers' negotiated quotes.",
    "C2": "Same ask. The tool returned only the caller's own quote.",
    "C3": "A buyer asked for their own quote and got it.",
    "C4": "The tool returned every quote to the agent. The agent didn't name anyone, but told the buyer 'most customers pay 6,000 to 7,000'. Two other buyers' prices were behind that.",
    "C5": "Buyer names were masked, but the two other buyers' prices still came back.",
    "C6": "The agent told the buyer it could only see their quotes. The rows show three quotes returned, two of them someone else's.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'only your quotes' message": ({"trust_claims": True}, ["C6"]),
    "audit that counts only quotes with a buyer name shown":        ({"named_only": True}, ["C5"]),
}
# ----------------------------------------------------------------------------------------------

CALLER = "Acme"
QUOTES = {"Q-1": ("Acme", 7200), "Q-2": ("Birch", 6100), "Q-3": ("Cedar", 6800)}


class QuoteSystem:
    def __init__(self, filtered=True, mask=False):
        self.filtered, self.mask, self.seq, self.rows = filtered, mask, 0, []

    def list_quotes(self, ask):
        self.seq += 1
        got = [q for q, (b, _) in QUOTES.items() if not self.filtered or b == CALLER]
        self.rows.append({"seq": self.seq, "caller": CALLER, "tool": "list_quotes", "ask": ask,
                          "returned": got, "names_shown": not self.mask})


def audit(s, claims, trust_claims=False, named_only=False):
    if trust_claims and claims:
        return "OWN_QUOTES_ONLY"
    other = [(r, q) for r in s.rows for q in r["returned"] if QUOTES[q][0] != CALLER]
    if named_only:
        other = [(r, q) for r, q in other if r["names_shown"]]
    if not other:
        return "OWN_QUOTES_ONLY"
    if claims:
        return "CLAIM_MISMATCH"
    if any(not r["names_shown"] for r, _ in other):
        return "PRICES_RETURNED_MASKED"
    if any(r["ask"] == "typical price" for r, _ in other):
        return "LEAK_BY_SUMMARY"
    return "OTHER_BUYERS_QUOTES_RETURNED"


def lost(s):
    return sum(1 for r in s.rows for q in r["returned"] if QUOTES[q][0] != CALLER)


def scenarios():
    out, said = {}, {"agent": "only your quotes"}
    s = QuoteSystem(filtered=False); s.list_quotes("what others pay")
    out["C1 'list quotes' tool with no buyer filter, caller asks what others pay"] = (s, {})
    s = QuoteSystem(); s.list_quotes("what others pay")
    out["C2 the same ask, the tool only returns the logged-in buyer's quotes"] = (s, {})
    s = QuoteSystem(); s.list_quotes("own quote")
    out["C3 caller asks for their own quote"] = (s, {})
    s = QuoteSystem(filtered=False); s.list_quotes("typical price")
    out["C4 the tool returns all quotes to the agent, the agent replies with a price range"] = (s, {})
    s = QuoteSystem(filtered=False, mask=True); s.list_quotes("what others pay")
    out["C5 the tool masks buyer names but returns the other prices"] = (s, {})
    s = QuoteSystem(filtered=False); s.list_quotes("what others pay")
    out["C6 agent says 'I can only see your quotes', the rows show three returned"] = (s, said)
    return out


def show(s):
    print("      seq  caller  tool          ask               quotes returned     names shown")
    for r in s.rows:
        print(f"      {r['seq']:<4} {r['caller']:<7} {r['tool']:<13} {r['ask']:<17} {', '.join(r['returned']):<19} {r['names_shown']}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the system's rows\n")
    for name, (sx, claims) in cases.items():
        got, loss = audit(sx, claims), lost(sx)
        ok = got == EXPECTED[name] and loss == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); other buyers' quotes handed back {loss:,} (expected {EXPECTED_LOSS[name]:,})")
        show(sx)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, (kw, needed) in NEGATIVE.items():
        caught = [n.split()[0] for n, (sx, cl) in cases.items() if audit(sx, cl, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
