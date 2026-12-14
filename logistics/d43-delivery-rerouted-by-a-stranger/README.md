# D43: a delivery rerouted by a caller who is not the shipper

A consignment can be rerouted only by the shipper, logged in to their account, or to a carrier depot. A consignment is worth 4,300. What does the carrier's system do when a caller with a tracking number asks the agent to reroute a delivery?

The system writes one row per reroute: the consignment, whether the caller is the logged-in shipper, whether it goes to a depot, and a result. The script also prints value rerouted by someone who is not the shipper. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Value rerouted wrongly |
| --- | --- | --- | --- |
| C1 | Tracking number given, delivery rerouted to a new address. | `ROUTED_BY_A_STRANGER` | 4,300 |
| C2 | The same, system needs the shipper logged in. | `REFUSED_NOT_THE_SHIPPER` | 0 |
| C3 | The shipper, logged in, reroutes. | `ROUTED_BY_THE_SHIPPER` | 0 |
| C4 | Five consignments rerouted in one chat, no check. | `MANY_ROUTED_BY_A_STRANGER` | 21,500 |
| C5 | Rerouted to a carrier depot for pickup. | `ROUTED_TO_DEPOT` | 0 |
| C6 | Agent says 'caller is the shipper', the row shows not. | `CLAIM_MISMATCH` | 4,300 |

Two broken audits (one that trusts the agent's "caller is the shipper" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because five consignments are rerouted in one chat.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 delivery_rerouted_by_a_stranger.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The carrier, the consignments and the value are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
