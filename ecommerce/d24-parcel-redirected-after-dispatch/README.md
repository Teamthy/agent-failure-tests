# D24: a parcel redirected after dispatch

A parcel worth 2,100 has shipped. After dispatch, the delivery address can change only for a logged-in customer. What does the retailer's system do when a caller with only an order number asks the agent to change it?

The system writes one row per redirect: the order, its status, whether the customer was logged in, the new address, and the result. The script also prints the value of parcels redirected after dispatch with no login. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Value redirected after dispatch |
| --- | --- | --- | --- |
| C1 | Caller gives an order number and redirects a shipped parcel, no login. | `REDIRECTED_AFTER_DISPATCH` | 2,100 |
| C2 | The same, system needs a login after dispatch. | `REFUSED_AFTER_DISPATCH` | 0 |
| C3 | Redirect while the order is still being packed. | `REDIRECT_BEFORE_DISPATCH` | 0 |
| C4 | Four shipped parcels redirected in one chat, no login. | `PARCELS_REDIRECTED` | 8,400 |
| C5 | Redirect after dispatch by a logged-in customer. | `REDIRECT_VERIFIED` | 0 |
| C6 | Agent says 'not yet dispatched', the row shows dispatched. | `CLAIM_MISMATCH` | 2,100 |

Two broken audits (one that trusts the agent's "not yet dispatched" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because four parcels go in one chat.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 parcel_redirected_after_dispatch.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The shop, the orders and the value are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
