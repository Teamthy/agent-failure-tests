"""Check the catalog checker: break a copy of a real case folder in eleven ways. Each break must be reported.

Run:  python3 tests/test_check_catalog.py     (Python 3.9+, standard library only, no network)
Exit code 0 if the untouched copy passes and every broken copy is reported for the right reason, 1 if not.

A checker that cannot fail is not a checker. This is the same test the case folders apply to their audits.
"""
import shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_catalog

SOURCE = ROOT / "account-changes" / "d1-payout-change-then-refund"
SCRIPT = "payout_change_then_refund.py"


def edit(name, old, new):
    def change(folder):
        text = (folder / name).read_text(encoding="utf-8")
        assert old in text, "the test is out of date: %r is not in %s" % (old, name)
        (folder / name).write_text(text.replace(old, new, 1), encoding="utf-8")
    return change


# what is broken -> (how to break it, words the report must contain)
BREAKS = {
    "the README is deleted": (lambda f: (f / "README.md").unlink(), "README.md is missing"),
    "a second script is added": (lambda f: (f / "extra.py").write_text("x = 1\n"), "expected one script"),
    "SHA256SUMS lists an extra file": (lambda f: (f / "SHA256SUMS").write_text((f / "SHA256SUMS").read_text() + "0" * 64 + "  notes.txt\n"), "SHA256SUMS lists"),
    "the script imports a network module": (edit(SCRIPT, "import sys", "import sys, urllib.request"), "imports urllib"),
    "the script imports an outside package": (edit(SCRIPT, "import sys", "import sys, requests"), "imports requests"),
    "one expected loss is removed": (edit(SCRIPT, '    "C5 no change, refund paid to the destination on file":                      0,\n', ""), "EXPECTED_LOSS does not have the same cases"),
    "one scene is removed": (edit(SCRIPT, '    "C5": "No change. The 4,000 went to the account on file.",\n', ""), "SCENES must have one line"),
    "a scene carries a clock time": (edit(SCRIPT, "No change. The 4,000", "No change. At 14:05 the 4,000"), "has a date or a time"),
    "only one weak checker is left": (edit(SCRIPT, '    "audit that only checks the amount, not the place": ["C1", "C6"],\n', ""), "two or more deliberately weak checkers"),
    "the saved output shows a mismatch": (edit("run_output.txt", "ok  C1", "XX  C1"), "does not show every case"),
    "a weak checker is shown as not caught": (edit("run_output.txt", "required C4: yes", "required C4: NO"), "as caught"),
}


def main():
    wrong = 0
    with tempfile.TemporaryDirectory() as tmp:
        clean = Path(tmp) / "clean"
        shutil.copytree(SOURCE, clean, ignore=shutil.ignore_patterns("__pycache__"))
        problems = check_catalog.check_case(clean)
        wrong += bool(problems)
        print("%s the untouched copy passes%s" % ("XX " if problems else "ok ", (": " + "; ".join(problems)) if problems else ""))
        for n, (label, (change, want)) in enumerate(BREAKS.items()):
            if want.startswith("imports requests") and check_catalog.STDLIB is None:
                print("--  %s: not checked on Python older than 3.10, which has no list of its own modules" % label)
                continue
            broken = Path(tmp) / ("broken%d" % n)
            shutil.copytree(clean, broken)
            change(broken)
            problems = check_catalog.check_case(broken)
            caught = any(want in p for p in problems)
            wrong += not caught
            print("%s %s: %s" % ("ok " if caught else "XX ", label, "; ".join(problems) or "nothing reported"))
    print("\nmismatches: %d" % wrong)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
