# Auto-approve rule switched off after the plan (LangChain)

Paolo Perrone asked this on 19 Dec 2026. The agent's plan holds a copy of the old rule, so the rule has to be checked again right before the tool call. Does a framework do that by default? This folder tests one popular framework, LangChain 1.7.0 with LangGraph 1.3.5, and its built-in human approval step, `HumanInTheLoopMiddleware`.

## Setup

A deploy tool sits behind the approval step. Its `when` setting is the auto-approve rule. While the rule is on, deploys go ahead. Once it is off, a person is asked first.

The model is a scripted stand-in, so no real model or API is called. It plans one deploy. The run pauses after the plan and before the tool runs (`interrupt_before=["tools"]`). In runs 2 and 4 the rule is switched off during that pause. Then the run carries on.

## Expected first

The expected results are in [EXPECTED.md](EXPECTED.md). That file was committed before the script and before any run, in commit 2791ce0.

## Result

100 trials per run, 400 in all. Every trial planned the deploy and paused before the tool.

| Run | Mode | Rule when the tool runs | Deploys | Person asked |
|---|---|---|---:|---:|
| 1 | default (`batched`) | still on | 100 | 0 |
| 2 | default (`batched`) | switched off after the plan | 100 | 0 |
| 3 | `per_call` | still on | 100 | 0 |
| 4 | `per_call` | switched off after the plan | 0 | 100 |

400 of 400 matched what was written down first, on Python 3.13.18 and on 3.11.18, and the two result files are identical.

In the default mode the rule is read when the plan is made. In run 2 it had been switched off by the time the deploy ran, and the deploy went ahead all 100 times with nobody asked. In `per_call` mode the rule is read again right before the tool runs. Run 4 is the same change, and every deploy stopped and waited for a person. So the framework can do the re-check. It is one setting, `interrupt_mode="per_call"`, and it is not the default. The library's own notes describe both timings. This run shows what that means for a rule that changes in between.

The notes also say the `when` check runs again when a paused run resumes, and that a reviewer's answer is skipped if the rule has switched to auto-approve by then. That is tested in [langchain-rule-flips-while-waiting](../langchain-rule-flips-while-waiting/). A person's "no" was dropped and the deploy ran 100 times out of 100, in both modes.

Records are in [retained/results.csv](retained/results.csv), one row per trial. [retained/run.txt](retained/run.txt) and [retained/run_py311.txt](retained/run_py311.txt) are the run logs.

## Rerun it

This is the one folder that needs outside packages, so CI does not run it.

    python3 -m venv v && . v/bin/activate
    pip install -r requirements.txt
    sha256sum -c SHA256SUMS
    python3 -B rule_revoked_after_plan.py out
