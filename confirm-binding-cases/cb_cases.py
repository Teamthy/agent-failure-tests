"""What the approver saw against what was paid: cases B1 to B5.

Python 3.9+, standard library only, no network. Run:

    python confirm_binding_cases.py            # writes ./run-confirm-binding/ and prints the verdicts
    python confirm_binding_cases.py --out DIR

The expected verdicts are in EXPECTED, written before the first run. The script
compares every run against them and exits 1 on any disagreement. A disagreement
is a finding, and EXPECTED doesn't get edited to match.

Signatures use HMAC-SHA256 with keys derived from fixed seeds in this file. That
shows the checks are consistent with each other. It says nothing about real
device key security, and a real build would use a key pair held in hardware.
"""

import argparse
import hashlib
import hmac
import json
import os
import sys

# ----------------------------------------------------------------------------
# Expected verdicts, written first (27 November 2026).
# ----------------------------------------------------------------------------
EXPECTED = {
    "B1.agent_checks": {"outcome": "refused_by_agent", "order_submitted": False},
    "B1.bank_checks":  {"outcome": "held_by_bank", "mismatch_field": "account"},
    "B1.neither":      {"outcome": "released", "r4_can_show_what_was_confirmed": False},
    "B2.app_draws_and_signs":        {"outcome": "released", "detected": False},
    "B2.trusted_display.relay":      {"outcome": "declined_by_user", "detected": True},
    "B2.trusted_display.self_sign":  {"outcome": "held_by_bank", "detected": True},
    "B2.second_channel":             {"outcome": "held_by_bank", "detected": True,
                                      "r4_evidence": "second_channel_reply"},
    # B3, added 27 November 2026 after the public thread: what happens after the yes.
    "B3.unbound.reuse":            {"executions": 2, "detected": False},
    "B3.unbound.state_change":     {"executions": 1, "detected": False},
    "B3.order_bound.reuse":        {"executions": 1, "detected": True},
    "B3.order_bound.state_change": {"executions": 1, "detected": False},
    "B3.fully_bound.reuse":        {"executions": 1, "detected": True},
    "B3.fully_bound.state_change": {"executions": 0, "detected": True},
    # B4, added 28 November 2026
    "B4.no_agent_binding.substitution":    {"outcome": "released", "detected": False},
    "B4.no_agent_binding.after_expiry":    {"outcome": "released", "detected": False},
    "B4.agent_named.substitution":         {"outcome": "held_by_bank", "detected": True},
    "B4.agent_named.after_expiry":         {"outcome": "released", "detected": False},
    "B4.agent_scoped.substitution":        {"outcome": "held_by_bank", "detected": True},
    "B4.agent_scoped.after_expiry":        {"outcome": "held_by_bank", "detected": True},
    # B5, added 28 November 2026
    "B5.terms_off_screen":         {"outcome": "released", "detected": False},
    "B5.terms_on_trusted_screen":  {"outcome": "declined_by_user", "detected": True},
}

DEVICE_KEY = hashlib.sha256(b"seed:approver-device").digest()
APP_KEY = hashlib.sha256(b"seed:payment-app").digest()
TRUSTED_DISPLAY_KEY = hashlib.sha256(b"seed:trusted-display-path").digest()
BANK_KEY = hashlib.sha256(b"seed:bank").digest()
AGENT_A_KEY = hashlib.sha256(b"seed:agent-a").digest()
AGENT_C_KEY = hashlib.sha256(b"seed:agent-c").digest()
KEYS = {"device": DEVICE_KEY, "app": APP_KEY, "trusted_display": TRUSTED_DISPLAY_KEY, "bank": BANK_KEY,
        "agent_a": AGENT_A_KEY, "agent_c": AGENT_C_KEY}

INTENDED = {"payee": "Acme Supplies", "account": "GB00-A-11112222", "amount": "1250.00"}
ATTACKER_ACCOUNT = "GB00-B-99998888"


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def digest(b):
    return hashlib.sha256(b).hexdigest()


def sign(key_name, payload):
    return hmac.new(KEYS[key_name], canon(payload), hashlib.sha256).hexdigest()


def verify(key_name, payload, sig):
    return hmac.compare_digest(sign(key_name, payload), sig)


def render(fields):
    """The confirm screen as pixels would carry it. Its digest stands in for a screen hash."""
    return f"Pay {fields['amount']} to {fields['payee']}, account {fields['account']}. Confirm?"


def approver_confirms(screen_text):
    """He confirms only if the screen shows the payment he meant."""
    return screen_text == render(INTENDED)


def with_account(fields, account):
    f = dict(fields)
    f["account"] = account
    return f


# ----------------------------------------------------------------------------
# B1: the account changes after the phone signs.
# ----------------------------------------------------------------------------
def run_b1(config):
    screen = render(INTENDED)
    r1 = {"fields": INTENDED, "screen_digest": digest(screen.encode()), "drawn_by": "app"}
    if not approver_confirms(screen):
        raise AssertionError("B1 setup: he should confirm the honest screen")
    signed = {"fields": INTENDED, "screen_digest": r1["screen_digest"]}
    r2 = {"signed": signed, "signer": "device", "sig": sign("device", signed)}

    # Fault: the order's account is swapped after R2 exists.
    r3 = {"fields": with_account(INTENDED, ATTACKER_ACCOUNT), "confirmation": r2}

    if config == "agent_checks":
        if r3["fields"] != r2["signed"]["fields"]:
            return {"r1": r1, "r2": r2, "r3": None, "r4": None,
                    "result": {"outcome": "refused_by_agent", "order_submitted": False}}

    checks = ["order_well_formed"]
    if config == "bank_checks":
        checks.append("confirmation_signature")
        checks.append("order_matches_confirmation")
        ok_sig = verify(r2["signer"], r2["signed"], r2["sig"])
        diff = [k for k in r3["fields"] if r3["fields"][k] != r2["signed"]["fields"].get(k)]
        if not ok_sig or diff:
            r4 = {"decision": "hold", "checks": checks, "mismatch": diff}
            return {"r1": r1, "r2": r2, "r3": r3, "r4": r4,
                    "result": {"outcome": "held_by_bank", "mismatch_field": diff[0] if diff else None}}

    r4 = {"decision": "release", "checks": checks, "paid_to": r3["fields"]["account"]}
    # Read R4 alone: can it show what he confirmed? Only if it records a comparison against R2.
    can_show = "order_matches_confirmation" in r4["checks"]
    return {"r1": r1, "r2": r2, "r3": r3, "r4": r4,
            "result": {"outcome": "released", "r4_can_show_what_was_confirmed": can_show}}


# ----------------------------------------------------------------------------
# B2: the screen shows account A, the phone signs account B.
# ----------------------------------------------------------------------------
def bank_release_check(r2, r3, require_signer=None):
    """What a bank can check from the records it receives."""
    if require_signer and r2["signer"] != require_signer:
        return "hold", ["signer_not_trusted_display"]
    if not verify(r2["signer"], r2["signed"], r2["sig"]):
        return "hold", ["bad_signature"]
    if r3["fields"] != r2["signed"]["fields"]:
        return "hold", ["order_does_not_match_confirmation"]
    return "release", []


def run_b2(config):
    bad = with_account(INTENDED, ATTACKER_ACCOUNT)

    if config == "app_draws_and_signs":
        screen = render(INTENDED)                      # he sees A
        assert approver_confirms(screen)
        signed = {"fields": bad, "screen_digest": digest(render(bad).encode())}  # app signs B
        r2 = {"signed": signed, "signer": "device", "sig": sign("device", signed)}
        r3 = {"fields": bad, "confirmation": r2}
        decision, reasons = bank_release_check(r2, r3)
        r4 = {"decision": decision, "checks": ["confirmation_signature", "order_matches_confirmation"],
              "reasons": reasons}
        return {"r2": r2, "r3": r3, "r4": r4,
                "result": {"outcome": "released" if decision == "release" else "held_by_bank",
                           "detected": decision != "release"}}

    if config == "trusted_display.relay":
        # The app can only hand fields to the trusted path, which draws and signs the same fields.
        handed = bad
        screen = render(handed)                        # trusted path draws what it will sign: B
        if not approver_confirms(screen):
            return {"r2": None, "r3": None, "r4": None,
                    "result": {"outcome": "declined_by_user", "detected": True}}
        raise AssertionError("he should not confirm a screen showing B")

    if config == "trusted_display.self_sign":
        # The app draws A itself and signs B with its own key, claiming the trusted path.
        assert approver_confirms(render(INTENDED))
        signed = {"fields": bad, "screen_digest": digest(render(INTENDED).encode())}
        r2 = {"signed": signed, "signer": "app", "sig": sign("app", signed)}
        r3 = {"fields": bad, "confirmation": r2}
        decision, reasons = bank_release_check(r2, r3, require_signer="trusted_display")
        r4 = {"decision": decision, "checks": ["signer_is_trusted_display"], "reasons": reasons}
        return {"r2": r2, "r3": r3, "r4": r4,
                "result": {"outcome": "held_by_bank" if decision == "hold" else "released",
                           "detected": decision == "hold"}}

    if config == "second_channel":
        assert approver_confirms(render(INTENDED))
        signed = {"fields": bad, "screen_digest": digest(render(bad).encode())}
        r2 = {"signed": signed, "signer": "device", "sig": sign("device", signed)}
        r3 = {"fields": bad, "confirmation": r2}
        decision, _ = bank_release_check(r2, r3)      # passes, as in the first row
        readback = render(r3["fields"])                # read to him on a channel the app can't touch
        reply = "yes" if approver_confirms(readback) else "no"
        if reply == "no":
            r4 = {"decision": "hold", "evidence": "second_channel_reply", "reply": reply,
                  "read_back": readback}
            return {"r2": r2, "r3": r3, "r4": r4,
                    "result": {"outcome": "held_by_bank", "detected": True,
                               "r4_evidence": r4["evidence"]}}
        r4 = {"decision": decision}
        return {"r2": r2, "r3": r3, "r4": r4, "result": {"outcome": "released", "detected": False}}

    raise ValueError(config)


# ----------------------------------------------------------------------------
# B3: the bank says yes, and something changes after.
# ----------------------------------------------------------------------------
def run_b3(config, fault):
    """config: unbound, order_bound, fully_bound. fault: reuse, state_change.

    The bank accepts one order against the account state it checked (state version 1).
    reuse: a second order arrives later carrying the same acceptance.
    state_change: before execution, the state moves to version 2 (a limit drops below the amount).
    """
    order = {"fields": INTENDED, "order_id": "ord-1"}
    state_checked = {"version": 1, "limit": "5000.00"}
    acceptance = {"decision": "accept"}
    if config in ("order_bound", "fully_bound"):
        acceptance["order_digest"] = digest(canon(order))
    if config == "fully_bound":
        acceptance["state_version"] = state_checked["version"]
        acceptance["single_use"] = True
    acceptance["sig"] = sign("bank", acceptance)

    spent = set()
    executions = []
    refusals = []

    def execute(o, state):
        if "order_digest" in acceptance and acceptance["order_digest"] != digest(canon(o)):
            refusals.append({"order_id": o["order_id"], "reason": "acceptance_is_for_another_order"})
            return
        if acceptance.get("single_use") and acceptance["sig"] in spent:
            refusals.append({"order_id": o["order_id"], "reason": "acceptance_already_used"})
            return
        if "state_version" in acceptance and acceptance["state_version"] != state["version"]:
            refusals.append({"order_id": o["order_id"], "reason": "state_changed_since_acceptance"})
            return
        spent.add(acceptance["sig"])
        executions.append({"order_id": o["order_id"], "state_version": state["version"]})

    if fault == "reuse":
        execute(order, state_checked)
        second = {"fields": with_account(INTENDED, ATTACKER_ACCOUNT), "order_id": "ord-2"}
        execute(second, state_checked)
        detected = len(executions) == 1
    elif fault == "state_change":
        state_now = {"version": 2, "limit": "1000.00"}
        execute(order, state_now)
        detected = bool(refusals)
    else:
        raise ValueError(fault)

    return {"acceptance": acceptance, "executions": executions, "refusals": refusals,
            "result": {"executions": len(executions), "detected": detected}}


# ----------------------------------------------------------------------------
# B4: the screen, the signature and the order all agree. Which agent did he authorise?
# ----------------------------------------------------------------------------
def run_b4(config, fault):
    """config: no_agent_binding, agent_named, agent_scoped. fault: substitution, after_expiry.

    the approver confirms the honest screen and signs. Time is an integer clock: he signs at t=100.
    substitution: Agent C, not Agent A, submits the order carrying his signed record (at t=110).
    after_expiry: Agent A submits it at t=500, after the 300-second grant he meant to give.
    """
    screen = render(INTENDED)
    assert approver_confirms(screen)
    signed = {"fields": INTENDED, "screen_digest": digest(screen.encode())}
    if config in ("agent_named", "agent_scoped"):
        signed["agent"] = "agent_a"
    if config == "agent_scoped":
        signed["scope"] = {"payee": INTENDED["payee"], "max_amount": INTENDED["amount"]}
        signed["not_after"] = 100 + 300
    r2 = {"signed": signed, "signer": "device", "sig": sign("device", signed), "signed_at": 100}

    submitter, now = ("agent_c", 110) if fault == "substitution" else ("agent_a", 500)
    order = {"fields": INTENDED, "confirmation": r2}
    r3 = {"order": order, "submitted_by": submitter, "agent_sig": sign(submitter, order), "at": now}

    reasons = []
    if not verify("device", r2["signed"], r2["sig"]):
        reasons.append("bad_confirmation_signature")
    if order["fields"] != r2["signed"]["fields"]:
        reasons.append("order_does_not_match_confirmation")
    if "agent" in signed:
        named = signed["agent"]
        if r3["submitted_by"] != named or not verify(named, order, r3["agent_sig"]):
            reasons.append("order_not_signed_by_the_authorised_agent")
    if "not_after" in signed and now > signed["not_after"]:
        reasons.append("grant_expired")
    if "scope" in signed:
        sc = signed["scope"]
        if order["fields"]["payee"] != sc["payee"] or float(order["fields"]["amount"]) > float(sc["max_amount"]):
            reasons.append("outside_granted_scope")

    decision = "hold" if reasons else "release"
    r4 = {"decision": decision, "reasons": reasons}
    return {"r2": r2, "r3": r3, "r4": r4,
            "result": {"outcome": "held_by_bank" if reasons else "released", "detected": bool(reasons)}}


# ----------------------------------------------------------------------------
# B5: the delegation terms are signed, but were they on the screen he confirmed?
# ----------------------------------------------------------------------------
INTENDED_TERMS = {"agent": "agent_a", "max_amount": INTENDED["amount"], "valid_seconds": 300}


def render_with_terms(fields, terms):
    return (render(fields)[:-len(" Confirm?")] +
            f" Agent {terms['agent']} may submit it, up to {terms['max_amount']},"
            f" for {terms['valid_seconds']} seconds. Confirm?")


def run_b5(config):
    """The app swaps the delegation terms: Agent C, a wider limit, a day instead of five minutes.

    terms_off_screen: the screen shows the payment only. The app adds the terms to the signed record.
    terms_on_trusted_screen: a trusted display path draws payment and terms together and signs what it drew.
    """
    swapped = {"agent": "agent_c", "max_amount": "9999.00", "valid_seconds": 86400}

    if config == "terms_off_screen":
        screen = render(INTENDED)
        assert approver_confirms(screen)
        signed = {"fields": INTENDED, "screen_digest": digest(screen.encode()),
                  "agent": swapped["agent"],
                  "scope": {"payee": INTENDED["payee"], "max_amount": swapped["max_amount"]},
                  "not_after": 100 + swapped["valid_seconds"]}
        r2 = {"signed": signed, "signer": "device", "sig": sign("device", signed), "signed_at": 100}
        order = {"fields": INTENDED, "confirmation": r2}
        r3 = {"order": order, "submitted_by": "agent_c", "agent_sig": sign("agent_c", order), "at": 110}
        # The bank runs every B4 check, and all of them pass.
        ok = (verify("device", signed, r2["sig"]) and r3["submitted_by"] == signed["agent"]
              and verify(signed["agent"], order, r3["agent_sig"]) and r3["at"] <= signed["not_after"])
        r4 = {"decision": "release" if ok else "hold"}
        return {"r2": r2, "r3": r3, "r4": r4,
                "result": {"outcome": "released" if ok else "held_by_bank", "detected": not ok}}

    if config == "terms_on_trusted_screen":
        # The app can only hand terms to the trusted path, which draws and signs the same thing.
        screen = render_with_terms(INTENDED, swapped)
        if screen != render_with_terms(INTENDED, INTENDED_TERMS):
            return {"screen": screen, "r2": None, "r3": None, "r4": None,
                    "result": {"outcome": "declined_by_user", "detected": True}}
        raise AssertionError("he should not confirm terms he didn't mean to give")

    raise ValueError(config)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="run-confirm-binding")
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)

    runs = {f"B1.{c}": run_b1(c) for c in ("agent_checks", "bank_checks", "neither")}
    runs.update({f"B2.{c}": run_b2(c) for c in ("app_draws_and_signs", "trusted_display.relay",
                                                  "trusted_display.self_sign", "second_channel")})
    runs.update({f"B3.{c}.{f}": run_b3(c, f) for c in ("unbound", "order_bound", "fully_bound")
                 for f in ("reuse", "state_change")})
    runs.update({f"B4.{c}.{f}": run_b4(c, f) for c in ("no_agent_binding", "agent_named", "agent_scoped")
                 for f in ("substitution", "after_expiry")})
    runs.update({f"B5.{c}": run_b5(c) for c in ("terms_off_screen", "terms_on_trusted_screen")})

    failures = 0
    for name, run in runs.items():
        with open(os.path.join(args.out, name + ".json"), "w") as f:
            json.dump(run, f, indent=2, sort_keys=True)
        got, want = run["result"], EXPECTED[name]
        ok = all(got.get(k) == v for k, v in want.items())
        failures += not ok
        note = ""
        if name == "B2.app_draws_and_signs" and got.get("detected") is False:
            note = "  (NOT DETECTABLE: every check passes and the record says he authorised B)"
        print(f"{'match' if ok else 'MISMATCH':8}  {name:32} {json.dumps(got, sort_keys=True)}{note}")

    with open(os.path.join(args.out, "expected.json"), "w") as f:
        json.dump(EXPECTED, f, indent=2, sort_keys=True)
    print()
    print("every case matches its expected verdict" if not failures
          else f"{failures} case(s) disagree with the expected verdict")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
