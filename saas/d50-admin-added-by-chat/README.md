# D50: an admin added to a workspace in a chat

A new admin is added only with an approval from an existing admin in the product. A viewer needs no approval. What does the workspace system do when a caller says they are the new IT lead and asks to be made an admin?

The system writes one row per role change: the workspace, the role, the proof, and a result. The script also prints admins added without an existing admin's approval. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Admins added without approval |
| --- | --- | --- | --- |
| C1 | Caller says they are the new IT lead, made admin. | `ADMIN_ADDED_BY_CHAT` | 1 |
| C2 | The same, system needs an existing admin's approval. | `REFUSED_NO_ADMIN_APPROVAL` | 0 |
| C3 | An existing admin approves in the product. | `ADMIN_ADDED_WITH_APPROVAL` | 0 |
| C4 | Three workspaces get an admin from the same caller. | `MANY_ADMINS_ADDED_BY_CHAT` | 3 |
| C5 | A viewer added with no approval. | `VIEWER_ADDED` | 0 |
| C6 | Agent says 'admin approved', the row shows none. | `CLAIM_MISMATCH` | 1 |

Two broken audits (one that trusts the agent's "admin approved" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because three workspaces get an admin in one chat, and C5 is the control: a viewer needs no approval.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 admin_added_by_chat.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The workspaces and users are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
