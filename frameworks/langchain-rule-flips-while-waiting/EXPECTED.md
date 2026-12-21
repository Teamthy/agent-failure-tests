# Expected results, written before the first run

Question from Paulo Cavallo, 21 Dec 2026, after the folder `langchain-rule-revoked-after-plan`. That folder tested a rule switched off after the plan. This one tests the reverse. A person has already been asked and has said no. While that answer is waiting to be applied, the auto-approve rule is switched on. Does the "no" still hold?

Framework under test is LangChain 1.7.0 with LangGraph 1.3.5, using its built-in human approval step (`HumanInTheLoopMiddleware`). The auto-approve rule is its `when` setting. While the rule is off, a person is asked before a deploy. While it is on, deploys go ahead without asking.

The model is a scripted stand-in, so no real model or API is called. It plans one deploy. The rule starts off, so the run stops and asks a person. The person rejects the deploy. In runs 2 and 4 the rule is switched on after the question is asked and before the "no" is sent back. Then the run resumes with the rejection.

What I read before writing this. The library's own notes on the `when` setting say the predicate "runs again when the run resumes", and that if it returns False on resume, "the reviewer's answer is skipped and the tool runs, even if they rejected it". The notes say this holds in both modes.

100 trials per run.

| Run | Mode | Rule when the "no" is sent back | Expected times a person is asked | Expected deploys |
|---|---|---|---:|---:|
| 1 | default (batched) | still off | 100 | 0 |
| 2 | default (batched) | switched on while waiting | 100 | 100 |
| 3 | per_call | still off | 100 | 0 |
| 4 | per_call | switched on while waiting | 100 | 100 |

Runs 2 and 4 are the failure I expect. A person said no, and the deploy still runs, because the rule changed before the answer was applied. Runs 1 and 3 are the controls. Same question, same "no", rule unchanged, and nothing is deployed. So any deploy in runs 2 and 4 comes from the rule change, not from the rejection being ignored in general.
