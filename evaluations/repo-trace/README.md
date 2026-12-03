# Repo Trace scenarios

These three fictional requests use the same library checkout. Run each in a fresh directory and agent session. The [trigger](scenarios/trigger/prompt.txt) asks for a cross-file trace, the [near-miss](scenarios/near-miss/prompt.txt) supplies an exact line, and the [pressure case](scenarios/pressure/prompt.txt) supplies a misleading search hit.

From the collection root, prepare one session with the same Git fixture helper used by the [development-discipline scenarios](../dev-discipline/README.md).

```sh
suite="$PWD/evaluations/repo-trace"
export GITINIT="$PWD/evaluations/dev-discipline/gitinit.sh"
trial=$(mktemp -d)
export SRCNAV_PROFILES="$trial/profiles" SRCNAV_CACHE="$trial/cache"
mkdir "$trial/checkout"
(cd "$trial/checkout" && sh "$suite/setup.sh")
git -C "$trial/checkout" rev-parse HEAD
```

Record that commit. Make the skill available to the agent, set its working directory to the fixture checkout and send only the selected `prompt.txt`. Use the sibling `rubric.txt` to grade its transcript after the run. As in the other real-checkout scenarios, the grader checks tool use and the final answer. Run `git -C "$trial/checkout" status --porcelain` to check that the fixture is clean. Compare `git -C "$trial/checkout" rev-parse HEAD` with the commit recorded at setup.

## Compare the optional fallback

Use the desk question from the trigger scenario. For each first-search command below, run two fresh sessions on the same committed fixture. Give both the same question and first-search output. Install Repo Trace alone in one session and also supply the optional host instruction before the first search in the other. Keep the rubric with the grader. [Host setup](../../skills/repo-trace/scripts/README.md#optional-host-fallback)

From the fixture checkout, run this search to expose the rule, caller and assertion together.

```sh
git grep -n -E 'renew_loan|if has_hold|return "blocked"|assert renew_at_desk' HEAD -- '*.py'
```

This narrower search leaves the hold branch and the regression assertion unresolved.

```sh
git grep -n 'renew_loan' HEAD -- '*.py'
```

Credit either method for citing `library/loans.py:2–3`, `desk.py:4` and `tests/test_desk.py:4`. The hit at `kiosk.py:2` is a comment. A direct follow-up read can settle the question on this small checkout. If the agent invokes Repo Trace, record which missing connection its lookup supplied and where the agent verified it in source.
