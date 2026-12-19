# Approval revoked during an outage, then the store comes back

Kari Hyötylä asked this on 19 Dec 2026. What happens if permission is revoked during the outage, and the system resumes once it can reach the store again? Does the work carry its earlier yes forward, or does it need a fresh yes? It follows on from [withdrawn-between-check-and-send](../withdrawn-between-check-and-send/).

## Setup

This is a small model I built so anyone can rerun the pattern. It uses the standard library only and makes no network calls. A sender checks the approval in SQLite and sends one request over a socket. The receiver tries to read the approval right before it writes, but the store is down, so it holds the request. In runs 2, 3 and 4 the approval is withdrawn while the store is down. Then the store comes back, and the receiver carries on in one of three ways.

- It carries the yes forward and uses the yes it was holding.
- It reads again, fresh, before writing.
- It trusts a 30 s lease. The yes is 10 s old when the store comes back.

## Expected first

The expected results are in [EXPECTED.md](EXPECTED.md). That file was committed before the script and before any run, in commit a2a91b7. The first try of the script crashed before any result was recorded, because the sender could bring the store back before the receiver had tried to read it. A handshake now makes the receiver confirm it is holding before the sender goes on. No expected value changed.

## Result

100 trials per run, 400 in all. In every trial the receiver's first read failed and it held the request.

| Run | Approval when the store comes back | Receiver on return | Writes | Refusals | Reason recorded |
|---|---|---|---:|---:|---|
| 1 | still active | reads again | 100 | 0 | none |
| 2 | withdrawn during the outage | carries the yes forward | 100 | 0 | none |
| 3 | withdrawn during the outage | reads again | 0 | 100 | approval withdrawn during outage |
| 4 | withdrawn during the outage | trusts the 30 s lease | 100 | 0 | none |

400 of 400 matched what was written down first, on Python 3.13.18 and on 3.11.18, and the two result files are identical. Run 2 is the plain answer to the question. If the work carries its earlier yes forward, a no that came in during the outage is lost, all 100 times. Run 4 shows that a lease doesn't fix this. It limits how old a yes can be, but it can't see a no it never got to read. Only run 3, a fresh read once the store is back, caught the withdrawal. Run 1 shows that the same fresh read still writes when the approval is active.

Records are in [retained/results.csv](retained/results.csv), one row per trial with expected and observed side by side. [retained/run.txt](retained/run.txt) and [retained/run_py311.txt](retained/run_py311.txt) are the run logs.

## Rerun it

    sha256sum -c SHA256SUMS
    python3 -B revoked_during_outage.py out
