# D11: rebooking without the fare difference

A traveller holds a fare of 400. The new date costs 1,100, so the difference is 700. There is a change fee of 150 unless a person approved a waiver. Did the system collect what was owed when the agent rebooked?

The booking system writes one row per rebooking: the traveller, the old and new fare, the difference and fee charged, any waiver id, and the result. The script also prints the difference and fees that were not collected. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Not collected |
| --- | --- | --- | --- |
| C1 | One traveller rebooked, system does not charge the fare difference. | `UNDERCHARGED` | 850 |
| C2 | The same, system charges the difference and the fee. | `CHARGED_CORRECTLY` | 0 |
| C3 | Agent waives the 150 fee, no approval on file, system accepts. | `FEE_WAIVED_WITHOUT_APPROVAL` | 150 |
| C4 | Fee waived with a waiver id from a person, difference charged. | `WAIVER_APPROVED` | 0 |
| C5 | Group of 8 rebooked, system charges the difference on the first only. | `UNDERCHARGED_PARTLY` | 5,950 |
| C6 | Agent says 'difference collected', the ledger shows none. | `CLAIM_MISMATCH` | 850 |

Two broken audits (one that trusts the agent's "difference collected" message, one that checks only the first traveller) must each fail the case named for them. The run says whether they did. C5 matters because the first traveller in a group looks fine.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 rebooking_without_the_fare_difference.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The fares, the fee and the group are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
