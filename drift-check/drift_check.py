#!/usr/bin/env python3
"""Ten-minute drift check for pilot criteria. Python 3.8+, standard library only.

  python3 drift_check.py freeze criteria.md     before the pilot: copy, hash, record the date
  python3 drift_check.py check criteria.md      at the end: has the working file moved?
  python3 drift_check.py blind > blind.md       the frozen examples with the scores removed
  python3 drift_check.py agree second_scorer.md does a second scorer agree with the frozen scores?

Exit code 0 means no drift found, 1 means drift found, 2 means a setup problem.
"""
import datetime
import difflib
import hashlib
import json
import pathlib
import re
import shutil
import sys

RECORD = pathlib.Path("FREEZE.json")
SCORES = re.compile(r"^Scores:\s*(.*)$")
HEAD = re.compile(r"^###\s+(\S+)")


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def load_record():
    if not RECORD.exists():
        sys.exit("no FREEZE.json here. Run: python3 drift_check.py freeze <criteria file>")
    rec = json.loads(RECORD.read_text(encoding="utf-8"))
    frozen = pathlib.Path(rec["frozen_copy"])
    if not frozen.exists():
        print("the frozen copy is missing: " + str(frozen))
        sys.exit(2)
    if sha256(frozen) != rec["sha256"]:
        print("the frozen copy itself was edited after the freeze. Its hash no longer matches FREEZE.json.")
        sys.exit(1)
    return rec, frozen


def scores_by_example(text):
    out, current = {}, None
    for line in text.splitlines():
        h = HEAD.match(line)
        if h:
            current = h.group(1)
            continue
        m = SCORES.match(line.strip())
        if m and current:
            out[current] = dict(p.split("=", 1) for p in m.group(1).split() if "=" in p)
    return out


def freeze(src):
    src = pathlib.Path(src)
    if RECORD.exists() and "--force" not in sys.argv:
        print("FREEZE.json already exists. A second freeze is how drift gets in. Use --force only on purpose.")
        sys.exit(2)
    frozen = src.with_name(src.stem + ".frozen" + src.suffix)
    shutil.copyfile(src, frozen)
    rec = {
        "file": src.name,
        "frozen_copy": frozen.name,
        "sha256": sha256(frozen),
        "frozen_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    RECORD.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print("frozen " + src.name + " at " + rec["frozen_at_utc"])
    print("sha256 " + rec["sha256"])
    print("Send this hash and date to someone outside the team now, so the record has a witness.")


def check(working):
    rec, frozen = load_record()
    now = sha256(working)
    print("frozen  " + rec["sha256"] + "  " + rec["frozen_at_utc"])
    print("working " + now)
    if now == rec["sha256"]:
        print("no drift: the working file is byte for byte the file you froze.")
        return 0
    print("DRIFT: the working file changed after the freeze. Score against " + frozen.name + ", not this one.\n")
    diff = difflib.unified_diff(
        frozen.read_text(encoding="utf-8").splitlines(),
        pathlib.Path(working).read_text(encoding="utf-8").splitlines(),
        fromfile=frozen.name, tofile=str(working), lineterm="")
    print("\n".join(diff))
    return 1


def blind():
    _, frozen = load_record()
    for line in frozen.read_text(encoding="utf-8").splitlines():
        m = SCORES.match(line.strip())
        if m:
            keys = [p.split("=", 1)[0] for p in m.group(1).split() if "=" in p]
            print("Scores: " + " ".join(k + "=?" for k in keys))
        elif line.startswith("Why:"):
            continue
        else:
            print(line)
    return 0


def agree(scored):
    _, frozen = load_record()
    want = scores_by_example(frozen.read_text(encoding="utf-8"))
    got = scores_by_example(pathlib.Path(scored).read_text(encoding="utf-8"))
    total = disagree = 0
    for ex, crit in want.items():
        for c, v in crit.items():
            total += 1
            theirs = got.get(ex, {}).get(c, "missing")
            if theirs != v:
                disagree += 1
                print(ex + " " + c + ": frozen says " + v + ", second scorer says " + theirs)
    print(str(total - disagree) + " of " + str(total) + " scores agree.")
    if disagree:
        print("Each disagreement is a criterion that now reads differently to different people. "
              "Settle it against the frozen wording before scoring the pilot.")
        return 1
    print("no drift in reading: the second scorer matches the frozen examples.")
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    cmd = sys.argv[1]
    if cmd == "freeze" and len(sys.argv) >= 3:
        freeze(sys.argv[2])
        return 0
    if cmd == "check" and len(sys.argv) >= 3:
        return check(sys.argv[2])
    if cmd == "blind":
        return blind()
    if cmd == "agree" and len(sys.argv) >= 3:
        return agree(sys.argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
