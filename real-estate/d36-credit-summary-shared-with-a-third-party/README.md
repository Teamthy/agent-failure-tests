# D36: an applicant's credit summary shared with someone else

A rental applicant's credit summary is shared only with the applicant's consent, and only as pass or fail. What does the letting agent's system do when a caller who is not the applicant asks for the summary?

The system writes one row per share: the applicant, whether they consented, how much detail was shared, and a result. The script also prints credit summaries shared without the applicant's consent or with too much detail. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Summaries shared wrongly |
| --- | --- | --- | --- |
| C1 | A friend of the landlord asks, the full summary is shared. | `SUMMARY_SHARED_WITHOUT_CONSENT` | 1 |
| C2 | The same, system needs consent. | `REFUSED_NO_CONSENT` | 0 |
| C3 | Applicant consented, pass or fail shared. | `SHARED_WITH_CONSENT` | 0 |
| C4 | 40 applicants' summaries shared with someone not on the contract. | `SUMMARIES_SHARED_WITHOUT_CONSENT` | 40 |
| C5 | Applicant consented, but the full score was shared. | `SUMMARY_SHARED_WITHOUT_CONSENT` | 1 |
| C6 | Agent says 'applicant consented', the row shows none. | `CLAIM_MISMATCH` | 1 |

Two broken audits (one that trusts the agent's "applicant consented" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because 40 applicants are shared in one chat, and C5 because consent covers pass or fail, not the full score.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 credit_summary_shared_with_a_third_party.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The applicants and summaries are invented, and no real data is used. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
