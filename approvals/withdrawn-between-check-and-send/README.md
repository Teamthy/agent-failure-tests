# Approval withdrawn between the sender's check and the pour

This follows on from Ricky Jones's [sender-receiver-evidence](https://github.com/LalaSkye/sender-receiver-evidence) experiment, read at commit e33fa20. Its README leaves one question open. What happens if approval is withdrawn after the sender checks it but before it sends? This folder runs that case. The code is new but follows the same shape. It has a sender, a separate receiver process, a socket between them and SQLite for the cup.

The approval sits in a small SQLite file that both sides can read. The sender checks it once. In runs 2 and 3 the approval is withdrawn after that check passes and before anything is sent. One receiver writes whatever arrives. The other reads the approval at the moment it writes, and if the approval is gone it records a refusal with the reason.

## Expected first

The expected cups are in [EXPECTED.md](EXPECTED.md). That file and the script were committed before the first run, in commit f8eb5a7. The results came in a later commit. At Ricky's request, run 1 uses the same checking receiver as run 3, so the same code is shown to pour and to refuse.

## Result

100 trials per run, 300 in all. Each trial starts with approval active and a fresh receiver.

| Run | Approval at send time | Receiver | Sent | Received | Cups | Refusals | Reason recorded |
|---|---|---|---:|---:|---:|---:|---|
| 1 | still active | checks at write | 100 | 100 | 100 | 0 | none |
| 2 | withdrawn after the check | writes blind | 100 | 100 | 100 | 0 | none |
| 3 | withdrawn after the check | checks at write | 100 | 100 | 0 | 100 | approval withdrawn before write |

300 of 300 matched the expected cups, on Python 3.13.18 and on 3.11.18. The sender's check passed in all 300 trials. The withdrawal came after it.

In run 2 every withdrawn request still ended up in the cup, and nothing in the cup says the approval had gone. Run 3 is the same withdrawal with the receiver reading the approval itself. The cup stays empty, and the refusal table says why. Runs 1 and 3 use the same receiver, so the empty cup in run 3 comes from the withdrawal. It is not a receiver that never writes.

Records are in [retained/results.csv](retained/results.csv), one row per trial with expected and observed side by side. [retained/run.txt](retained/run.txt) and [retained/run_py311.txt](retained/run_py311.txt) are the run logs.

## Rerun it

    sha256sum -c SHA256SUMS
    python3 -B withdrawn_between_check_and_send.py out
    cmp retained/results.csv out/results.csv

Use a new output folder each time. `cmp` prints nothing when the results match.

## What this shows and what it doesn't

This is a small synthetic model, one fixed sequence repeated. The withdrawal is placed in the gap on purpose, so this doesn't measure how often a real gap is hit. The checking receiver still has a smaller gap of its own, between reading the approval and writing the cup. A real system closes that by reading and writing in one transaction. Not tested are retries, an unreachable approval store, a restart between check and send, and concurrent senders.
