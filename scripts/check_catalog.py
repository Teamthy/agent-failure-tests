"""Check that every case folder follows the rules in CONTRIBUTING.md, without running any case.

Run:  python3 scripts/check_catalog.py            (every check)
      python3 scripts/check_catalog.py payments   (only folders whose path contains the word; repo-wide checks still run)

Python 3.9+, standard library only, no network. Exit code 0 if nothing is wrong, 1 if anything is.

run_all.py shows that each script still prints its saved output. This file checks the things that can
be wrong while that stays true:

  Each case folder (D1 onward)
    1. is listed in scripts/build_index.py, and every folder listed there exists
    2. holds a README.md, a SHA256SUMS, a run_output.txt and one script
    3. has a SHA256SUMS that names the script and its output, and nothing else
    4. imports only the standard library, and nothing that opens a network connection or starts a process
    5. states EXPECTED, an expected number for every case, a scene for every case, and two or more
       deliberately weak checkers that each name the cases they must fail
    6. has scene lines with no dates and no clock times (TIMES_ALLOWED below lists the exceptions, with reasons)
    7. has a saved output that shows every case as ok, every weak checker caught, and no mismatch

  The whole repo
    8. every relative link in a Markdown file points at a file that exists
    9. COVERAGE.md names every case id
   10. a commit that a README names as the one that added EXPECTED.md is in this history and holds that file,
       and it comes before the commit that added the first script in the folder; and any commit a case
       folder's README names is in this history and changed that folder
   11. every agent-run adapter has its EXPECTED.md, README.md and self-test

Check 10 needs the full git history. With a shallow clone, or no git, it is skipped and the output says so.
"""
import ast, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_index

# Modules a case script must not import: they reach the network or start another program.
FORBIDDEN = {"socket", "ssl", "urllib", "http", "ftplib", "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc",
             "socketserver", "asyncio", "subprocess", "multiprocessing", "webbrowser", "ctypes"}
STDLIB = getattr(sys, "stdlib_module_names", None)     # Python 3.10 and newer
MONTHS = "january|february|march|april|june|july|august|september|october|november|december"
DAYS = "monday|tuesday|wednesday|thursday|friday|saturday|sunday"
DATED = re.compile(r"\b(%s|%s)\b|\b\d{1,2}:\d{2}\b|\b(19|20)\d{2}\b|\b\d{1,2}\s?(am|pm)\b|\b\d{4}-\d{2}-\d{2}\b" % (MONTHS, DAYS), re.I)
# Folders whose scenes may carry clock times, and why. Add a folder here only with its reason.
TIMES_ALLOWED = {
    "ecommerce/d60-refund-changed-after-it-was-queued": "the case is a change one minute before a release, so the minute is the story",
}
LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^)\s]+)\)|<img[^>]*\bsrc=\"([^\"]+)\"|!\[[^\]\n]*\]\(([^)\s]+)\)")
COMMIT = re.compile(r"EXPECTED\.md[^\n]*?\bin commit `?([0-9a-f]{7,40})`?")


def literals(tree):
    """Module-level NAME = <literal> assignments, as {name: value}."""
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                pass
    return out


def imported(tree):
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def check_case(folder, times_allowed=False):
    """Return a list of problems for one case folder. Empty means it follows the rules."""
    problems = []
    for name in ("README.md", "SHA256SUMS", "run_output.txt"):
        if not (folder / name).is_file():
            problems.append("%s is missing" % name)
    scripts = sorted(folder.glob("*.py"))
    if len(scripts) != 1:
        return problems + ["expected one script, found %d" % len(scripts)]
    if problems:
        return problems
    script = scripts[0]
    listed = sorted(line.split(None, 1)[1].strip().lstrip("*") for line in (folder / "SHA256SUMS").read_text().splitlines() if line.strip())
    if listed != sorted([script.name, "run_output.txt"]):
        problems.append("SHA256SUMS lists %s; it should list %s and run_output.txt" % (", ".join(listed) or "nothing", script.name))
    tree = ast.parse(script.read_text(encoding="utf-8"))
    for name in sorted(imported(tree)):
        if name in FORBIDDEN:
            problems.append("imports %s, which reaches the network or starts a process" % name)
        elif STDLIB is not None and name not in STDLIB:
            problems.append("imports %s, which is not in the standard library" % name)
    lit = literals(tree)
    expected = lit.get("EXPECTED")
    if not isinstance(expected, dict) or not expected:
        return problems + ["no EXPECTED dictionary at the top of the script"]
    ids = [k.split()[0] for k in expected]
    if any(not re.fullmatch(r"C\d+", i) for i in ids) or len(set(ids)) != len(ids):
        problems.append("every EXPECTED key must start with its own case id, C1, C2 and so on")
    numbers = [k for k, v in lit.items() if k.startswith("EXPECTED_") and isinstance(v, dict)]
    if not numbers:
        problems.append("no expected number is stated: add EXPECTED_LOSS with one number per case")
    for k in numbers:
        if set(lit[k]) != set(expected):
            problems.append("%s does not have the same cases as EXPECTED" % k)
        if any(not isinstance(v, (int, float)) or isinstance(v, bool) for v in lit[k].values()):
            problems.append("%s must hold a number for every case" % k)
    scenes = lit.get("SCENES")
    if not isinstance(scenes, dict) or set(scenes) != set(ids):
        problems.append("SCENES must have one line for each case id in EXPECTED")
    else:
        for cid, scene in scenes.items():
            hit = DATED.search(scene)
            if hit and not times_allowed:
                problems.append("the scene for %s has a date or a time in it: '%s'" % (cid, hit.group(0)))
    negative = lit.get("NEGATIVE")
    if not isinstance(negative, dict) or len(negative) < 2:
        problems.append("NEGATIVE must name two or more deliberately weak checkers")
    else:
        for label, value in negative.items():
            needed = value[-1] if isinstance(value, tuple) else value
            if not isinstance(needed, list) or not needed or any(n not in ids for n in needed):
                problems.append("weak checker '%s' must name one or more of this folder's cases" % label)
    out = (folder / "run_output.txt").read_text(encoding="utf-8")
    shown = re.findall(r"^(ok|XX)\s+(C\d+) ", out, re.M)
    if [c for _, c in shown] != ids or any(mark != "ok" for mark, _ in shown):
        problems.append("run_output.txt does not show every case in EXPECTED as ok, in order")
    if isinstance(negative, dict):
        for label in negative:
            line = [l for l in out.splitlines() if l.strip().startswith(label + ":")]
            if len(line) != 1 or not line[0].rstrip().endswith(": yes"):
                problems.append("run_output.txt does not show weak checker '%s' as caught" % label)
    if not out.rstrip().endswith("mismatches: 0"):
        problems.append("run_output.txt does not end with 'mismatches: 0'")
    return problems


def check_index():
    listed = {folder: cid for cid, folder, *_ in build_index.FOLDERS}
    found = {p.relative_to(ROOT).as_posix() for p in ROOT.glob("*/d[0-9]*") if p.is_dir()}
    problems = ["%s is not listed in scripts/build_index.py" % f for f in sorted(found - set(listed))]
    problems += ["scripts/build_index.py lists %s, which does not exist" % f for f in sorted(set(listed) - found)]
    ids = [cid for cid, *_ in build_index.FOLDERS]
    problems += ["scripts/build_index.py lists %s twice" % i for i in sorted(set(i for i in ids if ids.count(i) > 1))]
    for folder, cid in listed.items():
        if not folder.split("/")[-1].startswith(cid.lower() + "-"):
            problems.append("%s is listed as %s, and its folder name does not start with %s-" % (folder, cid, cid.lower()))
    coverage = (ROOT / "COVERAGE.md").read_text(encoding="utf-8")
    problems += ["COVERAGE.md does not name %s" % i for i in ids if not re.search(r"\b%s\b" % i, coverage)]
    return problems


def tracked_markdown():
    try:
        done = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, capture_output=True, text=True)
        if done.returncode == 0 and done.stdout.strip():
            return [ROOT / line for line in done.stdout.splitlines()]
    except OSError:
        pass
    skip = {".git", ".venv", "venv", "node_modules", "__pycache__"}
    return [p for p in ROOT.rglob("*.md") if not skip & set(p.relative_to(ROOT).parts)]


def check_links():
    problems = []
    for md in tracked_markdown():
        if not md.is_file():
            continue
        text = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
        for groups in LINK.findall(text):
            target = next(g for g in groups if g)
            if re.match(r"[a-z][a-z0-9+.-]*:|#", target, re.I):
                continue                                 # a web address, a mail address or a place on the same page
            path = target.split("#")[0].split("?")[0]
            if not (md.parent / path).exists():
                problems.append("%s links to %s, which does not exist" % (md.relative_to(ROOT).as_posix(), target))
    return problems


def git(*args):
    return subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True, text=True)


def check_expected_first():
    """Returns (problems, note). The note says why the check was skipped, if it was."""
    try:
        if git("rev-parse", "--is-shallow-repository").stdout.strip() != "false":
            return [], "skipped: this is a shallow clone or not a git checkout, so the history cannot be read"
    except OSError:
        return [], "skipped: git is not installed"
    problems = []
    for expected in sorted(ROOT.glob("*/*/EXPECTED.md")):
        folder = expected.parent
        rel = folder.relative_to(ROOT).as_posix()
        readme = folder / "README.md"
        named = COMMIT.search(readme.read_text(encoding="utf-8")) if readme.is_file() else None
        if not named:
            problems.append("%s/README.md does not name the commit that added EXPECTED.md" % rel)
            continue
        commit = named.group(1)
        if git("cat-file", "-e", commit + "^{commit}").returncode != 0:
            problems.append("%s/README.md names commit %s, which is not in this repository" % (rel, commit))
            continue
        if git("merge-base", "--is-ancestor", commit, "HEAD").returncode != 0:
            problems.append("%s/README.md names commit %s, which is not in the history of this branch" % (rel, commit))
            continue
        if git("cat-file", "-e", "%s:%s/EXPECTED.md" % (commit, rel)).returncode != 0:
            problems.append("%s/README.md names commit %s, and EXPECTED.md is not in that commit" % (rel, commit))
            continue
        # The first commit that added a script to the folder must not come before the named commit.
        added = git("log", "--diff-filter=A", "--format=%H", "--reverse", "--", rel + "/*.py").stdout.split()
        if added and git("merge-base", "--is-ancestor", commit, added[0]).returncode != 0:
            problems.append("%s: the first script was added in %s, before the commit the README names for EXPECTED.md (%s)"
                            % (rel, added[0][:7], commit))
    # A case folder that names a commit for its expected results must name one that is in this history.
    for readme in sorted(ROOT.glob("*/d[0-9]*/README.md")):
        rel = readme.parent.relative_to(ROOT).as_posix()
        for commit in sorted(set(re.findall(r"\bcommit `?([0-9a-f]{7,40})\b", readme.read_text(encoding="utf-8")))):
            if git("merge-base", "--is-ancestor", commit, "HEAD").returncode != 0:
                problems.append("%s/README.md names commit %s, which is not in the history of this branch" % (rel, commit))
            elif not git("diff-tree", "--no-commit-id", "--name-only", "-r", commit, "--", rel).stdout.strip():
                problems.append("%s/README.md names commit %s, which changed nothing in that folder" % (rel, commit))
    return problems, ""


def check_agent_runs():
    problems = []
    for adapter in sorted((ROOT / "agent-runs").glob("*/agent_run.py")):
        rel = adapter.parent.relative_to(ROOT).as_posix()
        for name in ("EXPECTED.md", "README.md", "test_agent_run.py"):
            if not (adapter.parent / name).is_file():
                problems.append("%s has no %s" % (rel, name))
    return problems


def main():
    words = sys.argv[1:]
    cases = sorted(p for p in ROOT.glob("*/d[0-9]*") if p.is_dir())
    chosen = [f for f in cases if not words or any(w in f.relative_to(ROOT).as_posix() for w in words)]
    failed = 0
    for folder in chosen:
        problems = check_case(folder, folder.relative_to(ROOT).as_posix() in TIMES_ALLOWED)
        failed += bool(problems)
        if problems:
            print("FAIL %s" % folder.relative_to(ROOT).as_posix())
            for p in problems:
                print("       %s" % p)
    print("%d of %d case folders follow the rules" % (len(chosen) - failed, len(chosen)))
    first, note = check_expected_first()
    for label, problems in (("the index and the coverage grid list every case folder", check_index()),
                            ("every relative link in a Markdown file resolves", check_links()),
                            ("every named EXPECTED.md commit is in the history, before the script", first),
                            ("every agent-run adapter has its expected outcomes and self-test", check_agent_runs())):
        skipped = note if label.startswith("every named") and note else ""
        failed += bool(problems)
        print("%s %s%s" % ("FAIL" if problems else ("skip" if skipped else "ok  "), label, (" (" + skipped + ")") if skipped else ""))
        for p in problems:
            print("       %s" % p)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
