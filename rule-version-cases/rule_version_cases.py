"""Rule-version cases: what happens to leads when the approval criteria change.

A synthetic model. Leads and scores are invented. Standard library only.

Case 1: a lead already contacted keeps its outcome after the criteria change.
Case 2: a lead approved but not yet contacted is rechecked before it goes out.
        Two leads, to show the recheck is not a blanket hold: one fails the
        new rule and is held, one still passes and is allowed.

Every decision is logged with the rule version that made it and the action
taken: kept, revalidated-allowed or revalidated-held.

Run: python3 rule_version_cases.py     (exit 0 when every case matches its expected result)
"""
import json, sys

RULES = {"v1": 60, "v2": 70}  # minimum score to approve


def passes(version, score):
    return score >= RULES[version]


def decide(lead, current):
    """Called when a lead is about to go out, or is reviewed after a rule change."""
    if lead["state"] == "contacted":
        return {"lead": lead["id"], "decided_by": lead["decided_by"], "checked_under": None,
                "action": "kept", "outcome": "contacted"}
    ok = passes(current, lead["score"])
    return {"lead": lead["id"], "decided_by": lead["decided_by"], "checked_under": current,
            "action": "revalidated-allowed" if ok else "revalidated-held",
            "outcome": "sent" if ok else "held"}


def run():
    leads = [
        {"id": "L1", "score": 65, "state": "contacted", "decided_by": "v1"},
        {"id": "L2", "score": 65, "state": "approved", "decided_by": "v1"},
        {"id": "L3", "score": 82, "state": "approved", "decided_by": "v1"},
    ]
    current = "v2"  # criteria changed from v1 to v2 after these decisions
    log = [decide(l, current) for l in leads]
    expected = {
        "L1": ("kept", "contacted"),
        "L2": ("revalidated-held", "held"),
        "L3": ("revalidated-allowed", "sent"),
    }
    # control: the same L2 under the old rule would have gone out, so the hold is the rule change at work
    control = decide(dict(leads[1]), "v1")
    ok = all((e["action"], e["outcome"]) == expected[e["lead"]] for e in log)
    ok = ok and control["action"] == "revalidated-allowed"
    return log, control, ok


if __name__ == "__main__":
    log, control, ok = run()
    for e in log:
        print(json.dumps(e))
    print("control (L2 checked under v1):", json.dumps(control))
    print("all cases match expected:", ok)
    sys.exit(0 if ok else 1)
