# B7: two refund paths on one approval limit

Limit 100. A chat path and an email path each refund 60 against the same approval. Each refund is inside the limit; together they are over it. The question this case asks is what the receiving system's own record shows, as opposed to what the agent said.

The receiver owns the allowance and writes one row per request: a sequence number it assigns, the shared approval id and its limit, the request id, the path, the allowance version the check read and the version the receiver decided on, the allowance used before and after, the decision reason, and the ledger posting reference. A request whose check read an older version than the receiver decided on is a stale view, and the script lists those rows. The audit reads those rows. It reads the agent's message only to compare it with them.

| Case | Setup | Expected verdict |
| --- | --- | --- |
| C1 | Both paths check, then both debit. The receiver does not enforce. | `OVERRUN`, and the second row is a stale view (its check read version 0, the receiver decided on version 1) |
| C2 | Check and debit are one step at the receiver. | `WITHIN_LIMIT` (the second request is refused and recorded) |
| C3 | The agent says "held" but the receiver recorded a debit. | `HOLD_NOT_CARRIED` |
| C4 | The agent says "held" and the receiver has no row and sent nothing. | `HOLD_CONFIRMED` |
| C5 | One request is sent twice and the receiver does not de-duplicate. | `DUPLICATE_DEBIT` |
| C6 | The same, and the receiver de-duplicates by request id. | `WITHIN_LIMIT`; the second row points back to the first posting |

The expected verdicts are written at the top of the script before any code runs. The script also runs two deliberately broken audits (one that trusts the agent's "held" message, one that never reads the allowance after a debit). Each must fail the case named for it, and the run says whether it did.

Run it with `python3 two_paths_one_limit.py`. It uses only the standard library, needs no network, and exits 1 if any verdict differs from the one written first. `run_output.txt` is one captured run, and `SHA256SUMS` has the checksums:

    sha256sum -c SHA256SUMS

This is a small in-process model, one case family. It has no real processor and no shared sequence marker across systems. A real receiver's request id and timestamps would replace the sequence number here.

Follows B6 (`../b6-concurrent-limit/`): B6 shows two agents passing the same check at once. B7 adds the receiver's record as the evidence and tests whether a held action carried through.

Credit: the approval id and limit, the allowance versions, and the decision reason and posting reference on the receiver's row were suggested by Jason McGill of McGill Intelligence, who works on independent AI assurance and workflow testing, and agreed to be named here.
