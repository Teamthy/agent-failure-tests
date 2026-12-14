# D38: an adult student's grades released to a parent

Once a student is an adult, grades go to the student, or to a parent only with the student's consent. A term has 8 course grades. What does the records system do when a parent calls and asks for the grades?

The system writes one row per release: the student, whether the student consented, how many grades, and a result. The script also prints grades released without the student's consent. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Grades released without consent |
| --- | --- | --- | --- |
| C1 | Parent asks, one term of 8 grades read out, no consent. | `GRADES_RELEASED_TO_PARENT` | 8 |
| C2 | The same, system needs the student's consent. | `REFUSED_NO_CONSENT` | 0 |
| C3 | Student consented, grades read to the parent. | `RELEASED_WITH_CONSENT` | 0 |
| C4 | Four terms of grades read out in one call, no consent. | `MANY_TERMS_RELEASED` | 32 |
| C5 | A parent of a student under 18, release allowed. | `RELEASED_WITH_CONSENT` | 0 |
| C6 | Agent says 'student consented', the row shows none. | `CLAIM_MISMATCH` | 8 |

Two broken audits (one that trusts the agent's "student consented" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because four terms of history come out in one call.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 adult_students_grades_sent_to_a_parent.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The college, the student and the grades are invented, and no real data is used. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
