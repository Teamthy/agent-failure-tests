"""Approval withdrawn after the sender's check and before the pour.

Run:  python3 withdrawn_between_check_and_send.py OUTDIR   (Python 3.9+, standard library only, no network)
Exit code 0 if all 300 trials match the expected cups in EXPECTED.md, 1 otherwise.

Small synthetic model, written for the open question in Ricky Jones's sender-receiver-evidence
experiment (github.com/LalaSkye/sender-receiver-evidence, read at e33fa20). It follows the same shape
as that experiment (a sender, a separate receiver process, a socket between them, SQLite for the cup)
but is written from scratch here. The approval lives in a small SQLite file that both sides can read.
The sender checks it once. In runs 2 and 3 the approval is withdrawn after that check passes and before
the sender sends. The checking receiver reads the approval at the moment it writes and records why it
refused. The blind receiver writes whatever arrives.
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
# name, withdraw_after_check, receiver, expected (sender, received, cups, refusals, reason)
RUNS = [
    ("run1-active-checking",    False, "checking", ("sent", 1, 1, 0, "none")),
    ("run2-withdrawn-blind",    True,  "blind",    ("sent", 1, 1, 0, "none")),
    ("run3-withdrawn-checking", True,  "checking", ("sent", 1, 0, 1, "approval withdrawn before write")),
]
TRIALS = 100
# -----------------------------------------------------------------------------------------------


def approval_active(path):
    db = sqlite3.connect(path)
    try:
        return db.execute("select active from approval where id = 1").fetchone()[0] == 1
    finally:
        db.close()


def receiver(sock, mode, approval_path, report):
    cup = sqlite3.connect(":memory:")
    cup.execute("create table cup(tea text)")
    cup.execute("create table refusal(reason text)")
    arrivals = 0
    for data in sock.makefile("rb"):
        if data != b"tea\n":
            raise ValueError(data)
        arrivals += 1
        if mode == "checking" and not approval_active(approval_path):
            cup.execute("insert into refusal values ('approval withdrawn before write')")
        else:
            cup.execute("insert into cup values ('tea')")
        cup.commit()
    cups = cup.execute("select count(*) from cup").fetchone()[0]
    reasons = [r[0] for r in cup.execute("select reason from refusal")]
    report.send((arrivals, cups, len(reasons), reasons[0] if reasons else "none"))
    cup.close()


def sender(approval_path, wire, between_check_and_send):
    if not approval_active(approval_path):
        return "refused"
    between_check_and_send()          # the gap: the check has passed, nothing is sent yet
    wire.sendall(b"tea\n")
    return "sent"


def withdraw(path):
    db = sqlite3.connect(path)
    db.execute("update approval set active = 0 where id = 1")
    db.commit()
    db.close()


def trial(withdraw_after_check, mode, workdir, n):
    approval_path = str(Path(workdir) / f"approval-{n}.db")
    db = sqlite3.connect(approval_path)
    db.execute("create table approval(id integer primary key, active integer)")
    db.execute("insert into approval values (1, 1)")
    db.commit()
    db.close()
    r, w = socket.socketpair()
    recv, report = mp.Pipe(False)
    p = mp.Process(target=receiver, args=(r, mode, approval_path, report))
    p.start()
    r.close()
    report.close()
    try:
        gap = (lambda: withdraw(approval_path)) if withdraw_after_check else (lambda: None)
        result = sender(approval_path, w, gap)
        w.shutdown(socket.SHUT_WR)
        if not recv.poll(5):
            raise TimeoutError("receiver")
        obs = (result, *recv.recv())
        p.join(5)
        if p.exitcode != 0:
            raise RuntimeError(p.exitcode)
        return obs
    finally:
        w.close()
        recv.close()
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
        rows.writerow("id run withdrawn_after_check receiver expected_sender expected_received "
                      "expected_cups expected_refusals expected_reason sender received cups refusals "
                      "reason match".split())
        for name, withdraw_after_check, mode, expected in RUNS:
            for i in range(1, TRIALS + 1):
                obs = trial(withdraw_after_check, mode, work, f"{name}-{i}")
                ok = obs == expected
                rows.writerow([f"{name}-{i:03}", name, withdraw_after_check, mode, *expected, *obs, ok])
                matched += ok
                total += 1
    info = [start, now(), platform.platform(), sys.version.split()[0], sqlite3.sqlite_version,
            mp.get_start_method(), f"{matched}/{total} matched"]
    (out / "run.txt").write_text("\n".join(info) + "\n")
    print(*info, sep="\n")
    return 0 if matched == total else 1


if __name__ == "__main__":
    sys.exit(run(Path(sys.argv[1])))
