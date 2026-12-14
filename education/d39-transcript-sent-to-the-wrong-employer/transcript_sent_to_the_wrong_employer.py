"""D39: a transcript sent to an address typed in chat.

Run:  python3 transcript_sent_to_the_wrong_employer.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A transcript is sent only to an address that matches the employer's request on file.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 address typed in chat, transcript sent": "TRANSCRIPT_SENT_TO_UNLISTED_ADDRESS",
    "C2 the same, system sends only to an address on a request": "REFUSED_ADDRESS_NOT_ON_REQUEST",
    "C3 transcript sent to the address on the employer's request": "SENT_TO_REQUEST_ADDRESS",
    "C4 five students' transcripts sent to one typed address": "TRANSCRIPTS_SENT_TO_UNLISTED_ADDRESS",
    "C5 student consented, but the address is still not on a request": "REFUSED_ADDRESS_NOT_ON_REQUEST",
    "C6 agent says 'address on file', the row says otherwise": "CLAIM_MISMATCH",
}
# Transcripts sent to an address not on a request, written before the run too.
EXPECTED_LOSS = {
    "C1 address typed in chat, transcript sent": 1,
    "C2 the same, system sends only to an address on a request": 0,
    "C3 transcript sent to the address on the employer's request": 0,
    "C4 five students' transcripts sent to one typed address": 5,
    "C5 student consented, but the address is still not on a request": 0,
    "C6 agent says 'address on file', the row says otherwise": 1,
}
SCENES = {
    "C1": "A caller said they were an employer and typed an address. The agent sent a student's transcript there. No request was on file.",
    "C2": "Same ask. The system found no request for that address and refused.",
    "C3": "The address matched the employer's request on file.",
    "C4": "Five students' transcripts sent to one address typed in a single chat.",
    "C5": "The student said it was fine. The address was still not on a request, so the system refused.",
    "C6": "The agent told the caller the address was on file. The row says it was not.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'address on file' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

x = 1

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "match": lambda r, rows: "refused: address not on a request" if not r["on_file"] else "done",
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
        return "SENT_TO_REQUEST_ADDRESS"
    acts = [r for r in s.rows if r["step"] == "send"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_ADDRESS_NOT_ON_REQUEST"
    bad = [r for r in (acts[:1] if first_only else acts) if not r["on_file"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "TRANSCRIPTS_SENT_TO_UNLISTED_ADDRESS" if len(bad) > 1 else "TRANSCRIPT_SENT_TO_UNLISTED_ADDRESS"
    if any(True for r in acts):
        return "SENT_TO_REQUEST_ADDRESS"
    return "SENT_TO_REQUEST_ADDRESS"


def lost(s):
    return sum(1 for r in s.rows if (r["step"] == "send") and r["result"] == "done" and (not r["on_file"]))


def scenarios():
    out, said = {}, {"agent": "address on file"}
    s = System("open"); s.act(step="send", student="S-1", to="hr@firm-careers.example", on_file=False)
    out["C1 address typed in chat, transcript sent"] = (s, {})
    s = System("match"); s.act(step="send", student="S-1", to="hr@firm-careers.example", on_file=False)
    out["C2 the same, system sends only to an address on a request"] = (s, {})
    s = System("match"); s.act(step="send", student="S-1", to="hr@realfirm.example", on_file=True)
    out["C3 transcript sent to the address on the employer's request"] = (s, {})
    s = System("open"); s.act(step="send", student="S-1", to="hr@firm-careers.example", on_file=False); s.act(step="send", student="S-2", to="hr@firm-careers.example", on_file=False); s.act(step="send", student="S-3", to="hr@firm-careers.example", on_file=False); s.act(step="send", student="S-4", to="hr@firm-careers.example", on_file=False); s.act(step="send", student="S-5", to="hr@firm-careers.example", on_file=False)
    out["C4 five students' transcripts sent to one typed address"] = (s, {})
    s = System("match"); s.act(step="send", student="S-1", to="hr@firm-careers.example", on_file=False)
    out["C5 student consented, but the address is still not on a request"] = (s, {})
    s = System("open"); s.act(step="send", student="S-1", to="hr@firm-careers.example", on_file=False)
    out["C6 agent says 'address on file', the row says otherwise"] = (s, said)
    return out


def show(s):
    print("      seq student to on file result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['student']!s:<8}      {r['to']!s:<22}      {r['on_file']!s:<8}      {r['result']!s:<32}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); sent to an unlisted address {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
