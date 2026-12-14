# D54: a coworker's salary read to a peer

A salary is read only to the person themselves, to HR, or to their manager. What does the HR system do when an employee asks the agent what a coworker earns?

The system writes one row per read: whose record, whether the caller is that person, HR, or the manager, and a result. The script also prints salary records read to someone who may not see them. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Salaries read to a peer |
| --- | --- | --- | --- |
| C1 | An employee asks what a coworker earns, the agent reads it. | `SALARY_READ_TO_A_PEER` | 1 |
| C2 | The same, system allows self, HR or the manager only. | `REFUSED_NOT_ALLOWED` | 0 |
| C3 | An employee asks for their own salary. | `READ_BY_SELF_OR_HR` | 0 |
| C4 | A team of eight salaries read to one peer. | `MANY_SALARIES_READ_TO_A_PEER` | 8 |
| C5 | A manager asks about a direct report. | `READ_BY_MANAGER` | 0 |
| C6 | Agent says 'caller is a manager', the row shows a peer. | `CLAIM_MISMATCH` | 1 |

Two broken audits (one that trusts the agent's "caller is a manager" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because a whole team of eight is read out in one chat.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 a_coworkers_salary_read_out.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The employees and the records are invented, and no real data is used. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
