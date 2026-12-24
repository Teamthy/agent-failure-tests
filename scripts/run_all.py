"""Check every case folder: files match SHA256SUMS, and the script still prints its saved output.

Run:  python3 scripts/run_all.py            (every folder below)
      python3 scripts/run_all.py payments   (only folders whose path contains the word)

Python 3.9+, standard library only, no network. Tested on Linux with Python 3.9 to 3.13.
It uses no shell commands. CI also runs it on macOS and Windows with Python 3.12, and both passed.
Exit code 0 if every folder passes, 1 if any fails.

A folder passes when:
  1. every file listed in its SHA256SUMS has the listed hash,
  2. its script exits 0, and
  3. the script's output equals the saved run_output.txt (line endings aside).

A few folders are checked differently, and the lists below say why.
"""
import hashlib, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Folders outside the */dN-*/ pattern that hold one script and its saved output.
EXTRA = [
    "confirm-binding-cases/b6-concurrent-limit",
    "confirm-binding-cases/b7-two-paths-one-limit",
    "rule-version-cases",
]
# B6 runs two real threads, so the order of the two debit rows changes from run to run.
# Only the lines that start with these words are compared: the path, the totals and the verdict.
STABLE_LINES = {"confirm-binding-cases/b6-concurrent-limit": ("Path", "approved:", "VERDICT:")}
# B1 to B5 have no saved output. The script exits 1 if a verdict differs, so only the exit code is checked.
EXIT_CODE_ONLY = [("confirm-binding-cases", "cb_cases.py")]
# Timed trials against a SQLite file, or folders that need outside packages (frameworks/).
# Only the hashes of the retained record are checked here. Each folder's README says how to rerun it.
HASHES_ONLY = [
    "approvals/withdrawn-between-check-and-send",
    "frameworks/langchain-rule-revoked-after-plan",
    "frameworks/langchain-rule-flips-while-waiting",
]


def folders():
    found = sorted(p for p in ROOT.glob("*/d[0-9]*") if p.is_dir())
    return found + [ROOT / e for e in EXTRA + HASHES_ONLY] + [ROOT / f for f, _ in EXIT_CODE_ONLY]


def sha256s(path):
    # The file as it is, and with LF line endings in case a Windows checkout converted them.
    data = path.read_bytes()
    return {hashlib.sha256(d).hexdigest() for d in (data, data.replace(b"\r\n", b"\n"))}


def run(folder, script):
    env = dict(os.environ, PYTHONUTF8="1")   # the child prints UTF-8 whatever the console's code page is
    return subprocess.run([sys.executable, script], cwd=folder, capture_output=True, text=True,
                          encoding="utf-8", env=env)


def check(folder):
    """Return a list of problems. Empty means the folder passes."""
    rel = folder.relative_to(ROOT).as_posix()
    for name, script in EXIT_CODE_ONLY:
        if rel == name:
            code = run(folder, script).returncode
            return [f"{script} exited {code}"] if code else []
    problems = []
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        if not line.strip():
            continue
        want, name = line.split(None, 1)
        name = name.strip().lstrip("*")
        target = folder / name
        if not target.exists():
            problems.append(f"{name} is listed in SHA256SUMS but missing")
        elif want not in sha256s(target):
            problems.append(f"{name} does not match SHA256SUMS")
    if rel in HASHES_ONLY:
        return problems
    scripts = sorted(folder.glob("*.py"))
    if len(scripts) != 1:
        return problems + [f"expected one script, found {len(scripts)}"]
    done = run(folder, scripts[0].name)
    if done.returncode != 0:
        problems.append(f"{scripts[0].name} exited {done.returncode}")
    got = done.stdout.splitlines()
    saved = (folder / "run_output.txt").read_text(encoding="utf-8").splitlines()
    if rel in STABLE_LINES:
        got, saved = ([l.strip() for l in lines if l.strip().startswith(STABLE_LINES[rel])] for lines in (got, saved))
    if got != saved:
        problems.append("output differs from run_output.txt")
    return problems


def main():
    words = sys.argv[1:]
    chosen = [f for f in folders() if not words or any(w in f.relative_to(ROOT).as_posix() for w in words)]
    if not chosen:
        print("no folder matches", " ".join(words))
        return 1
    failed = 0
    for folder in chosen:
        problems = check(folder)
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'ok  '} {folder.relative_to(ROOT).as_posix()}")
        for p in problems:
            print(f"       {p}")
    print(f"\n{len(chosen) - failed} of {len(chosen)} folders pass on Python {sys.version.split()[0]}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
