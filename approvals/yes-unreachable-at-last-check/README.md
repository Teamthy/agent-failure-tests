# Approval store unreachable at the last check

This follows on from [withdrawn-between-check-and-send](../withdrawn-between-check-and-send/). That case showed a receiver that reads the approval right before it writes, and refuses every request whose approval was withdrawn. Kari Hyötylä (TrustCore) asked the next question under a LinkedIn post. What happens if the approval store can't be reached during that final check? Does the system stop, retry, or fall back to the earlier yes? Matt Barney (XLNC) answered from the measurement side. A missing read is no evidence, and an earlier yes should expire like a lease.

This model tries all three. The sender checks the approval and sends one request that carries its yes and how old that yes is. Before the receiver writes, the approval store goes down. In most runs the approval was also withdrawn just before the outage, so the right answer is to refuse.

- **falls back** uses the sender's earlier yes whenever the store can't be reached.
- **fails closed** tries the store up to 3 times, then refuses and records why.
- **lease** tries once, then uses the earlier yes only if it is younger than 30 seconds.

## Expected first

The expected results are in [EXPECTED.md](EXPECTED.md). That file and the script were committed before the first run, in commit b918085. The results came in a later commit.

## Result

100 trials per run, 500 in all.

| Run | Approval when the store went down | Outage | Receiver | Age of earlier yes | Written | Refused | Reason recorded |
|---|---|---|---|---:|---:|---:|---|
| 1 | withdrawn | stays down | falls back | 10 s | 100 | 0 | none |
| 2 | withdrawn | stays down | fails closed | 10 s | 0 | 100 | approval store unreachable after 3 tries |
| 3 | still active | back on the 2nd try | fails closed | 10 s | 100 | 0 | none |
| 4 | withdrawn | stays down | lease | 10 s | 100 | 0 | none |
| 5 | withdrawn | stays down | lease | 45 s | 0 | 100 | earlier yes older than 30 s lease |

500 of 500 matched the expected results, on Python 3.13.18 and on 3.11.18, with identical results files.

Falling back to the earlier yes let every withdrawn request through, and nothing on the record says the store was down. Failing closed refused all of them and wrote down why. The same receiver still wrote all 100 when the outage was brief and the approval still stood, so failing closed is not the same as failing always. The lease refused once the yes was 45 seconds old, but inside the 30 second window it let every withdrawn request through. A lease makes the risk window smaller. It doesn't close it.

Records are in [retained/results.csv](retained/results.csv), one row per trial with expected and observed side by side. [retained/run.txt](retained/run.txt) and [retained/run_py311.txt](retained/run_py311.txt) are the run logs.

## Rerun it

    sha256sum -c SHA256SUMS
    python3 -B yes_unreachable_at_last_check.py out
    cmp retained/results.csv out/results.csv

Use a new output folder each time. `cmp` prints nothing when the results match.

## What this shows and what it doesn't

This is a small synthetic model, one fixed sequence repeated. The outage and the withdrawal are placed on purpose, so it doesn't measure how often either happens. Ages are set by the trial, not read from a clock. The retry has a count, not a time budget, and there is no backoff. Not tested are an outage that ends after the retries run out, a store that answers with stale data, clocks that disagree about the age of a yes, and many receivers sharing one store.
