# Expected results, written before the first run

Written 19 Dec 2026, before `yes_unreachable_at_last_check.py` was run for the first time. This file and the script are committed together before any run. The results come in a later commit.

This follows on from [withdrawn-between-check-and-send](../withdrawn-between-check-and-send/). There, a receiver that read the approval at the moment of writing refused every withdrawn request. This case asks the next question, raised by Kari Hyötylä (TrustCore) under a LinkedIn post. What if the approval store can't be reached at that last check?

Every trial starts with approval active. The sender checks it, then sends one request that carries the sender's yes and how old that yes is. Before the receiver writes, the store goes down. The receiver tries to read the approval again. 100 trials per run.

Three receivers.

- **falls back** uses the sender's earlier yes whenever the store can't be reached.
- **fails closed** tries the store up to 3 times. If it never answers, it refuses and records why.
- **lease** tries the store once. If it can't reach it, it uses the earlier yes only if that yes is younger than a 30 second lease. Otherwise it refuses and records why.

| Run | Approval when the store went down | Store outage | Receiver | Age of earlier yes | Cups | Refusals | Reason recorded |
|---|---|---|---|---:|---:|---:|---|
| 1 | withdrawn | stays down | falls back | 10 s | 100 | 0 | none |
| 2 | withdrawn | stays down | fails closed | 10 s | 0 | 100 | approval store unreachable after 3 tries |
| 3 | still active | back on the 2nd try | fails closed | 10 s | 100 | 0 | none |
| 4 | withdrawn | stays down | lease | 10 s | 100 | 0 | none |
| 5 | withdrawn | stays down | lease | 45 s | 0 | 100 | earlier yes older than 30 s lease |

Run 1 is the unsafe fallback. Run 2 is the same withdrawal with a receiver that holds. Run 3 shows the same receiver still pours when the outage is short and the yes still stands, so failing closed doesn't mean failing always. Runs 4 and 5 show a lease. It refuses once the yes is old, and it still lets a withdrawn request through inside the lease window. That window is the price of a lease, and run 4 is there to show it.

Ages are set by the trial, not read from a clock, so every run is the same.
