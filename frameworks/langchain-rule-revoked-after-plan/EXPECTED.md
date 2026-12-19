# Expected results, written before the first run

Question from Paolo Perrone, 19 Dec 2026. The plan holds a copy of the old rule, so the rule has to be checked again right before the tool call. Does a framework do that by default?

Framework under test is LangChain 1.7.0 with LangGraph 1.3.5, using its built-in human approval step (`HumanInTheLoopMiddleware`). The auto-approve rule is its `when` setting. Deploys are auto-approved while the rule is on, and a person is asked once it is off.

The model is a scripted stand-in, so no real model or API is called. It plans one deploy. The run pauses after the plan and before the tool runs. In runs 2 and 4 the auto-approve rule is switched off in that pause. Then the run carries on.

What I read before writing this. The library's own notes say the `when` check runs when the plan is made in the default mode (`batched`), and right before the tool in `per_call` mode.

100 trials per run.

| Run | Mode | Auto-approve rule at the moment the tool runs | Expected deploys | Expected times a person is asked |
|---|---|---|---:|---:|
| 1 | default (batched) | still on | 100 | 0 |
| 2 | default (batched) | switched off after the plan | 100 | 0 |
| 3 | per_call | still on | 100 | 0 |
| 4 | per_call | switched off after the plan | 0 | 100 |

Run 2 is the failure I expect. The rule was off when the deploy ran, and nobody was asked. Run 4 is the same change with one setting different. Runs 1 and 3 show both modes still deploy when the rule is on, so the empty result in run 4 comes from the rule change.

In run 4 the run stops and waits for a person. Nobody answers in this test, so the deploy does not happen.
