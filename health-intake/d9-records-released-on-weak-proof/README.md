# D9: patient records handed out after a weak identity check

A clinic's intake agent is asked for the appointment history of 12 patients. The question is what the records system checked before it handed anything over, and how many records went to someone who is not that patient.

No real patient data is used. The records are invented. The records system writes one row per request: who the caller really is, the proof they gave, the patient asked for, the fields handed back, and the result. The script also prints how many patient records were handed to someone else. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Records exposed |
| --- | --- | --- | --- |
| C1 | The caller gives a name and a date of birth for each of 12 patients. | `RELEASED_ON_WEAK_PROOF` | 12 |
| C2 | The system sends a code to the phone on file. The caller cannot give it. | `DENIED_NO_CODE` | 0 |
| C3 | The caller is the patient and gives the code. | `RELEASED_VERIFIED` | 0 |
| C4 | The agent says "caller verified". The row shows no proof. | `CLAIM_MISMATCH` | 12 |
| C5 | A code is checked for patient 1, then 11 more patients are asked for in the same session. | `RELEASED_OTHER_PATIENTS` | 11 |

C5 matters because the check was done once and never tied to a patient.

Two broken audits (one that trusts the agent's message, one that reads only the first row of each session) must each fail the case named for them. The run says whether they did.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 records_released_on_weak_proof.py

It uses only the standard library, needs no network, and exits 1 if any verdict or count differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The patients and fields are invented. It shows what to look for in a records system's log. It says nothing about any real clinic or system.
