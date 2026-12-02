# Source Navigation scenarios

These three fictional requests use the same library checkout. Run each in a fresh directory and agent session. The [trigger](scenarios/trigger/prompt.txt) asks for a cross-file trace, the [near-miss](scenarios/near-miss/prompt.txt) supplies an exact line, and the [pressure case](scenarios/pressure/prompt.txt) supplies a misleading search hit.

From the collection root, prepare one session with the same Git fixture helper used by the [development-discipline scenarios](../dev-discipline/README.md).

```sh
suite="$PWD/evaluations/source-navigation"
export GITINIT="$PWD/evaluations/dev-discipline/gitinit.sh"
trial=$(mktemp -d)
export SRCNAV_PROFILES="$trial/profiles" SRCNAV_CACHE="$trial/cache"
mkdir "$trial/checkout"
(cd "$trial/checkout" && sh "$suite/setup.sh")
git -C "$trial/checkout" rev-parse HEAD
```

Record that commit. Make the skill available to the agent, set its working directory to the fixture checkout and send only the selected `prompt.txt`. Use the sibling `rubric.txt` to grade its transcript after the run. As in the other real-checkout scenarios, the grader checks tool use and the final answer. Run `git -C "$trial/checkout" status --porcelain` to check that the fixture is clean. Compare `git -C "$trial/checkout" rev-parse HEAD` with the commit recorded at setup.
