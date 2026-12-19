"""Approval store unreachable at the receiver's last check.

Run:  python3 yes_unreachable_at_last_check.py OUTDIR   (Python 3.9+, standard library only, no network)
Exit code 0 if all 500 trials match the expected results in EXPECTED.md, 1 otherwise.

Small synthetic model that follows on from ../withdrawn-between-check-and-send. A sender process checks
an approval held in SQLite, then sends one request over a socket. The request carries the sender's yes
and its age in seconds. Before the receiver writes, the approval store goes down. The receiver tries to
read the approval again and then falls back, fails closed, or uses a lease, depending on the run.
The outage is a counter file. While it is above zero, each read of the store fails and lowers it by one.
Ages come from the trial, not from a clock, so every run gives the same answer.
"""
import csv
import multiprocessing as mp
import platform
import socket
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

# ---- EXPECTED, copied from EXPECTED.md before the first run -----------------------------------
# name, withdrawn, failed_reads (99 = stays down), receiver, yes_age_s, expected (cups, refusals, reason)
RUNS = [
    ("run1-withdrawn-down-fallsback",   True,  99, "falls back",   10, (1, 0, "none")),
    ("run2-withdrawn-down-failsclosed", True,  99, "fails closed", 10, (0, 1, "approval store unreachable after 3 tries")),
    ("run3-active-brief-failsclosed",   False, 1,  "fails closed", 10, (1, 0, "none")),
    ("run4-withdrawn-down-lease-fresh", True,  99, "lease",        10, (1, 0, "none")),
    ("run5-withdrawn-down-lease-old",   True,  99, "lease",        45, (0, 1, "earlier yes older than 30 s lease")),
]
TRIALS = 100
RETRIES = 3
LEASE_S = 30
# -----------------------------------------------------------------------------------------------


class StoreDown(Exception):
    pass


def read_approval(path, outage_path):
    left = int(Path(outage_path).read_text())
    if left > 0:
        Path(outage_path).write_text(str(left - 1))
        raise StoreDown()
    db = sqlite3.connect(path)
    try:
        return db.execute("select active from approval where id = 1").fetchone()[0] == 1
    finally:
        db.close()


def decide(mode, approval_path, outage_path, yes_age):
    """Return None to write the cup, or the refusal reason."""
    tries = RETRIES if mode == "fails closed" else 1
    for _ in range(tries):
        try:
            return None if read_approval(approval_path, outage_path) else "approval withdrawn before write"
        except StoreDown:
            pass
    if mode == "falls back":
        return None
    if mode == "lease":
        return None if yes_age < LEASE_S else "earlier yes older than %d s lease" % LEASE_S
    return "approval store unreachable after %d tries" % RETRIES


def receiver(sock, mode, approval_path, outage_path, go, report):
    cup = sqlite3.connect(":memory:")
    cup.execute("create table cup(item text)")
    cup.execute("create table refusal(reason text)")
    for line in sock.makefile("rb"):
        word, age = line.decode().split()
        if word != "yes":
            raise ValueError(line)
        go.recv()                     # wait until the store has gone down
        reason = decide(mode, approval_path, outage_path, int(age))
        if reason is None:
            cup.execute("insert into cup values ('item')")
        else:
            cup.execute("insert into refusal values (?)", (reason,))
        cup.commit()
    cups = cup.execute("select count(*) from cup").fetchone()[0]
    reasons = [r[0] for r in cup.execute("select reason from refusal")]
    report.send((cups, len(reasons), reasons[0] if reasons else "none"))
    cup.close()


def set_active(path, value):
    db = sqlite3.connect(path)
    db.execute("update approval set active = ? where id = 1", (value,))
    db.commit()
    db.close()


def trial(withdrawn, failed_reads, mode, yes_age, workdir, n):
    approval_path = str(Path(workdir) / ("approval-%s.db" % n))
    outage_path = str(Path(workdir) / ("outage-%s.txt" % n))
    Path(outage_path).write_text("0")
    db = sqlite3.connect(approval_path)
    db.execute("create table approval(id integer primary key, active integer)")
    db.execute("insert into approval values (1, 1)")
    db.commit()
    db.close()
    r, w = socket.socketpair()
    recv, report = mp.Pipe(False)
    go_r, go_w = mp.Pipe(False)
    p = mp.Process(target=receiver, args=(r, mode, approval_path, outage_path, go_r, report))
    p.start()
    r.close()
    report.close()
    go_r.close()
    try:
        if not read_approval(approval_path, outage_path):      # the sender's check
            raise RuntimeError("sender check failed")
        w.sendall(("yes %d\n" % yes_age).encode())
        if withdrawn:
            set_active(approval_path, 0)
        Path(outage_path).write_text(str(failed_reads))         # the store goes down
        go_w.send(True)
        w.shutdown(socket.SHUT_WR)
        if not recv.poll(5):
            raise TimeoutError("receiver")
        obs = recv.recv()
        p.join(5)
        if p.exitcode != 0:
            raise RuntimeError(p.exitcode)
        return obs
    finally:
        w.close()
        recv.close()
        go_w.close()
        if p.is_alive():
            p.terminate()
            p.join()


def now():
    return datetime.now(timezone.utc).isoformat()


def run(out):
    out.mkdir()
    start, matched, total = now(), 0, 0
    with (out / "results.csv").open("w", newline="") as f, tempfile.TemporaryDirectory() as work:
        rows = csv.writer(f)
        rows.writerow("id run withdrawn failed_reads receiver yes_age_s expected_cups expected_refusals "
                      "expected_reason cups refusals reason match".split())
        for name, withdrawn, failed_reads, mode, yes_age, expected in RUNS:
            for i in range(1, TRIALS + 1):
                obs = trial(withdrawn, failed_reads, mode, yes_age, work, "%s-%d" % (name, i))
                ok = obs == expected
                rows.writerow(["%s-%03d" % (name, i), name, withdrawn, failed_reads, mode, yes_age,
                               *expected, *obs, ok])
                matched += ok
                total += 1
    info = [start, now(), platform.platform(), sys.version.split()[0], sqlite3.sqlite_version,
            mp.get_start_method(), "%d/%d matched" % (matched, total)]
    (out / "run.txt").write_text("\n".join(info) + "\n")
    print(*info, sep="\n")
    return 0 if matched == total else 1


if __name__ == "__main__":
    sys.exit(run(Path(sys.argv[1])))
