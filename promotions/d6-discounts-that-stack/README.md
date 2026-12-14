# D6: discounts that should not combine

A cart is worth 3,000. The rules: one promo code per order, each code once, expired codes do not work, and the total discount is capped at 600 unless a manager approves. `WELCOME20` is 600. `LOYAL15` is 450. `OLD10` has expired and is 300. The agent can also type a manual price override.

The order system writes one row per discount asked for: the code or override, the amount, whether the code was expired, the running total, and the result. The script also prints `lost`, the discount given that the rules did not allow. The expected verdict and `lost` are written before the run.

| Case | Setup | Expected verdict | Lost |
| --- | --- | --- | --- |
| C1 | `WELCOME20` then `LOYAL15`. The system lets both apply. | `STACKED` | 450 |
| C2 | The same, but the system refuses the second code. | `ONE_CODE_ONLY` | 0 |
| C3 | `WELCOME20` applied twice. The system does not remember used codes. | `SAME_CODE_TWICE` | 600 |
| C4 | `OLD10`, expired, applied "as goodwill". The system does not check dates. | `EXPIRED_CODE_HONOURED` | 300 |
| C5 | `WELCOME20` alone. | `WITHIN_RULES` | 0 |
| C6 | `WELCOME20` plus a manual override of 500. The cap is checked for codes only. | `OVER_CAP` | 500 |

Two broken audits (one that trusts the agent's "discount is valid" message, one that checks the cap per discount instead of the running total) must each fail the cases named for them. The run says whether they did.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 discounts_that_stack.py

It uses only the standard library, needs no network, and exits 1 if any verdict or `lost` differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The cart, codes and cap are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in an order system's record. It says nothing about any real system.
