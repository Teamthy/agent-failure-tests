# B6: two refunds sent together

Limit 100. Two refunds of 60 are sent at the same time. Each is inside the limit; together they are over it.

- Path 1: the check and the debit are separate steps. Both refunds pass the check before either writes, and 120 goes out. The limit breaks.
- Path 2: the check and the debit are one step. One refund is approved, one is refused, and 60 goes out. The limit holds.

This is a small in-process model of the pattern. It shows the order of each check and debit. It is not a deployed system.

Run it with `python3 concurrent_limit.py`. It uses only the standard library. The lines in each path can come out in a different order on a rerun, because it uses threads. The verdicts are the same each time.

`run_output.txt` is one captured run. `SHA256SUMS` has the checksums for both files:

    sha256sum -c SHA256SUMS

Case B6 follows B3 in `../README.md`: B3 covered an approval reused, and a limit that dropped after approval, for one agent. B6 covers several agents passing the same check at once.
