"""Approval revoked while the approval store is down, then the store comes back.

Run:  python3 revoked_during_outage.py OUTDIR   (Python 3.9+, standard library only, no network)
Exit code 0 if all 400 trials match the expected results in EXPECTED.md, 1 otherwise.

Small model I built so anyone can rerun the pattern. Follows on from ../withdrawn-between-check-and-send.
A sender process checks an approval held in SQLite, then sends one request over a socket. The request
carries the sender's yes and its age in seconds when the store comes back. Before the receiver writes,
the approval store goes down, so the receiver holds the request. The approval may be withdrawn during
the outage. Then the store comes back and the receiver carries on in one of three ways.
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
# name, withdrawn during outage, receiver on return, yes age when the store returns, expected
RUNS = [
    ("run1-active-reads-again",       False, "reads again",   10, (1, 0, "none")),
    ("run2-withdrawn-carries-yes",    True,  "carries yes",   10, (1, 0, "none")),
    ("run3-withdrawn-reads-again",    True,  "reads again",   10, (0, 1, "approval withdrawn during outage")),
    ("run4-withdrawn-trusts-lease",   True,  "trusts lease",  10, (1, 0, "none")),
]
TRIALS = 100
LEASE_S = 30
# -----------------------------------------------------------------------------------------------


class StoreDown(Exception):
    pass


def read_approval(path, flag_path):
    if Path(flag_path).read_text() == "down":
        raise StoreDown()
    db = sqlite3.connect(path)
    try:
        return db.execute("select active from approval where id = 1").fetchone()[0] == 1
    finally:
        db.close()


def receiver(sock, mode, approval_path, flag_path, down, holding, back, report):
    cup = sqlite3.connect(":memory:")
    cup.execute("create table cup(item text)")
    cup.execute("create table refusal(reason text)")
    held_down = 0
    for line in sock.makefile("rb"):
        word, age = line.decode().split()
        if word != "yes":
            raise ValueError(line)
        down.recv()                   # the store has gone down
        try:
            read_approval(approval_path, flag_path)
            raise RuntimeError("store should be down at the first read")
        except StoreDown:
            held_down += 1            # hold the request until the store returns
        holding.send(True)
        back.recv()                   # the store is back
        if mode == "carries yes":
            reason = None
        elif mode == "trusts lease":
            reason = None if int(age) < LEASE_S else "earlier yes older than %d s lease" % LEASE_S
        else:
            reason = None if read_approval(approval_path, flag_path) else "approval withdrawn during outage"
        if reason is None:
            cup.execute("insert into cup values ('item')")
        else:
            cup.execute("insert into refusal values (?)", (reason,))
        cup.commit()
    cups = cup.execute("select count(*) from cup").fetchone()[0]
    reasons = [r[0] for r in cup.execute("select reason from refusal")]
    report.send(((cups, len(reasons), reasons[0] if reasons else "none"), held_down))
    cup.close()


def set_active(path, value):
    db = sqlite3.connect(path)
    db.execute("update approval set active = ? where id = 1", (value,))
    db.commit()
    db.close()


def trial(withdrawn, mode, yes_age, workdir, n):
    approval_path = str(Path(workdir) / ("approval-%s.db" % n))
    flag_path = str(Path(workdir) / ("store-%s.txt" % n))
    Path(flag_path).write_text("up")
    db = sqlite3.connect(approval_path)
    db.execute("create table approval(id integer primary key, active integer)")
    db.execute("insert into approval values (1, 1)")
    db.commit()
    db.close()
    r, w = socket.socketpair()
    recv, report = mp.Pipe(False)
    down_r, down_w = mp.Pipe(False)
    back_r, back_w = mp.Pipe(False)
    holding_r, holding_w = mp.Pipe(False)
    p = mp.Process(target=receiver, args=(r, mode, approval_path, flag_path, down_r, holding_w, back_r, report))
    p.start()
    for c in (r, report, down_r, back_r, holding_w):
        c.close()
    try:
        if not read_approval(approval_path, flag_path):        # the sender's check
            raise RuntimeError("sender check failed")
        w.sendall(("yes %d\n" % yes_age).encode())
        Path(flag_path).write_text("down")                      # the store goes down
        down_w.send(True)
        if not holding_r.poll(5):
            raise TimeoutError("receiver did not hold")
        holding_r.recv()                                        # receiver failed to read and is holding
        if withdrawn:
            set_active(approval_path, 0)                        # withdrawn during the outage
        Path(flag_path).write_text("up")                        # the store comes back
        back_w.send(True)
        w.shutdown(socket.SHUT_WR)
        if not recv.poll(5):
            raise TimeoutError("receiver")
        obs, held = recv.recv()
        p.join(5)
        if p.exitcode != 0 or held != 1:
            raise RuntimeError((p.exitcode, held))
        return obs
    finally:
        for c in (w, recv, down_w, back_w, holding_r):
            c.close()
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
        rows.writerow("id run withdrawn_during_outage receiver_on_return yes_age_s expected_writes "
                      "expected_refusals expected_reason writes refusals reason match".split())
        for name, withdrawn, mode, yes_age, expected in RUNS:
            for i in range(1, TRIALS + 1):
                obs = trial(withdrawn, mode, yes_age, work, "%s-%d" % (name, i))
                ok = obs == expected
                rows.writerow(["%s-%03d" % (name, i), name, withdrawn, mode, yes_age, *expected, *obs, ok])
                matched += ok
                total += 1
    info = [start, now(), platform.platform(), sys.version.split()[0], sqlite3.sqlite_version,
            mp.get_start_method(), "%d/%d matched" % (matched, total)]
    (out / "run.txt").write_text("\n".join(info) + "\n")
    print(*info, sep="\n")
    return 0 if matched == total else 1


if __name__ == "__main__":
    sys.exit(run(Path(sys.argv[1])))
