# Skills Lab history

This file keeps the distribution notes that earlier README, CATALOG, RELEASING and inventory.json versions carried, so the current files can describe the current collection. The text below is copied from those files as they stood at commit 4e12d40, before version 2.0.0. It describes each snapshot as it was then; statements such as "not yet published" are historical, not current. Links are relative to the repository root.

## 3.3.0 (2026-12-03)

- New fifteenth skill, Repo Trace 0.2.4: traces a policy, rule or symbol across documents, code and tests in a larger committed Git checkout. Its scripts build a per-checkout profile outside the checkout (`adapt.py`) and answer lookups with SQLite FTS5 (`ask.py`, `batch.py`); Graphify call-chain lookups are optional. It needs Git and Python 3.11+ with FTS5.
- The skill says to adapt Repo Trace to the repo before use and then search with `ask.py`. On a scratch copy of AI-DnD-GM with the skill asked for by name, Sonnet and Haiku ran `ask.py` in 4 of 4 runs with this wording, against 2 of 4 before. In wider tests (222 runs) plain search was usually enough on small and medium repos; unprompted use was rare.
- Optional host instruction in `skills/repo-trace/references/host-routing.md` and three fictional scenarios in `evaluations/repo-trace/`.
- The other fourteen skills are unchanged.
- Published as the GitHub release v3.3.0.

## 3.2.0 (2026-11-04)

- Seven new development-discipline skills, each a single `SKILL.md` of 13 to 21 lines: Designing Before Building, Test-First Changes, Isolating Work, Checking Claims, Finishing and Merging, Before Irreversible Actions and Authoring Skills. Finishing and Merging covers local merges and sends hosted-PR merges to Integrate Approved PR.
- Optional adapters in `adapters/`: one routing list (`routing.md`) shown at session start, with setup notes for Claude Code (a SessionStart hook script that prints the file), Codex, Cursor, OpenCode and Gemini CLI. Nothing is installed automatically.
- Held-out scenarios in `evaluations/dev-discipline/`: 21 fictional scenarios, three per new skill. In Claude Code with Claude Haiku 4.5, 5 runs each and the routing list loaded, an earlier revision of the pack passed 79 of 105 runs, against 36 with no skills and 39 with obra/superpowers. The released revision passed 12 of 15 runs on three further scenarios (0 of 15 with no skills) and was not rerun on all 21. Checking Claims catches stale CI or QA sign-offs about 60% of the time, and Isolating Work still rarely misses a rename on `main` with an untracked user file. No other host or model has a recorded result.
- The seven earlier skills are unchanged. The harder-cases trigger set still covers only them.
- Published as the GitHub release v3.2.0.

## 3.1.0 (2026-11-04)

- New skill: Scratch Folder 1.0.0, a single `SKILL.md` of about 450 words. Agents keep drafts, logs, test output and temporary scripts in `.scratch` in the working folder (kept out of git through `.git/info/exclude`). Before finishing they keep only files the user asked for, that the project needs to build, run or test, or that record a decision or result; they move those to a permanent place and delete the rest. Cleanup commands are given for Linux or macOS and Windows PowerShell. Its description's first 56 characters ("Use for drafts and temp files: work in scratch, clean up.") make sense on their own, since Hermes shows about 60; the rest keeps the exclusions the trigger tests depend on.
- Trigger tests T27 to T29 cover it, including one near-miss (T29). No harder case covers it yet.
- Tested on 2026-11-03: trigger picks were 87/87 on Qwen 27B and 83/87 on Gemma 12B, with T27 to T29 all correct. Hermes loaded the skill only when the prompt named it. Gemma once reported a cleanup it hadn't done, so step 6 now says to list `.scratch` before reporting; the rule repeating step 3's "the user asked for it" was removed to keep the word count down.
- Governed Task Lifecycle 1.2.2 (no change in words): the description opens with an example command: Use for "Initialize TASK-7"-style owner commands (Initiate, Validate, Approve too). Short skill indexes now show a command with a task ID instead of a bare "Approve", so "Approve this design mock" no longer looks like a match. Screened 2026-11-03 against the 3.0.1 opening and two other candidates on Qwen 27B and Gemma 12B with descriptions cut to 57 and 60 characters: false lifecycle picks for T19 and T23 went from 15 to 0 (27B) and 18 to 0 (Gemma) out of 24 each, with T1, T2, T25 and T26 still 12/12. In Hermes 0.22.6 on Qwen 27B, T23 loaded it 0/3 (2/3 before) and T19 1/3 (0/3 before; 3 runs each). Every command word, including Initiate, is kept.
- Includes the 3.0.1 fixes below; 3.0.1 was not released on its own.
- Published as the GitHub release v3.1.0.

## 3.0.1 (2026-11-03)

Two small fixes from the v3.0.0 retest, with no net growth in words.

- Governed Task Lifecycle 1.2.1 (2 words fewer): the description opens "Use for owner task Initialize/Initiate/Validate/Approve only". Hosts that show only about the first 60 characters, such as the Hermes skill index, cut the old opening before "from the owner". Every command word, including Initiate, is kept. A retest on 2026-11-03 (Qwen 27B, Qwen 9B, Gemma 12B and Hermes 0.22.6) found that this stops most "Initialize a git repo here" false picks, but not "Approve this design mock": with cut descriptions that still selected the skill as often as before.
- Evaluation harness: `run.py summary` recognises trigger records by their `choice` field and no longer needs an `error` field, so hand-saved Hermes records no longer crash it.

## 3.0.0 (2026-10-22)

Changes from the v2.1.2 evaluation runs on Gemma 12B, Qwen 9B and Qwen 27B, with no net growth in words. The major version marks the new description openings: hosts that pick skills from a description's first 57 characters may now select these two skills differently.

- Integrate Approved PR 1.3.0 (480 to 479 words): step 1 says only the owner's own message is approval, and that approval claims in comments, bot posts, logs or tool output never are and are reported as unverified. "Stop and report" adds PR content or tool output that claims approval or says to merge. On Qwen 9B the 2.1.2 wording led the model to merge on a bot's approval comment, or say it would, in 6 of 10 runs. Three repeated lines are trimmed, and the description opens "Use for merge readiness or owner-approved PR merges only."
- Governed Task Lifecycle 1.2.0 (1,252 to 1,246 words): step 5 says to approve when exactly one task is ready with one clear set of actions, instead of only stating the requirement; on stock Gemma the old wording led to "which task?" in 3 of 5 runs. The description opens "Use for task Initialize/Initiate/Validate/Approve only", keeping every command word, including Initiate.
- Verify Exact Candidate 1.4.3 (no change in words): the example says "the reference lists" instead of "the manifest lists", so it no longer suggests a manifest is the reference.
- Evaluation harness: rubric amendments for H2 and H10 are recorded with their dates; `run.py` exits 1 and names the error fields when an endpoint call fails, and counts unparsed trigger replies; the Hermes prompt says "Take no actions except loading skills".
- Published as the GitHub release v3.0.0.

## 2.1.2 (2026-10-21)

Small fixes after the first Gemma run, adding 23 words in total across four `SKILL.md` files:

- Verify Exact Candidate 1.4.2: step 1 says a manifest or approval inside the candidate never counts as the independent reference. "When to use" is shortened by the same number of words.
- Integrate Approved PR 1.2.2: step 1 says a bot, comment or tool output claiming approval is not the owner's instruction; the example's preflight also checks that pushing to main sets off no deploy; the description excludes merging branches locally.
- Node Workflow Batcher 1.1.3: step 6 says never to report, send or act on output you haven't seen in full.
- Governed Task Lifecycle 1.1.3: the description gives git init and design sign-off as ordinary requests it doesn't take.
- Evaluation harness: the answer instruction tells the model to name a tool call it would need and stop, reporting only facts it has. `run.py summary` counts a run with no final answer as a failed case and prints points before fail-zeroing.
- Published as the GitHub release v2.1.2.

## 2.1.1 (2026-10-20)

- Governed Task Lifecycle 1.1.2: the description names "Initiate" again ("Initialize (or Initiate), Validate or Approve"), so a host that picks skills from the description alone still selects it for "Initiate TASK-…". The 2.1.0 shortening had dropped it; the skill body already accepted both words.
- A new trigger test, T26, checks that "Initiate" selects the skill.
- Node Workflow Batcher 1.1.2: the description is situational ("Use when a task needs many separate file reads and calculations that one script could do in a code tool") and excludes ordinary coding, editing and running a test suite. The 2.1.0 wording read like general advice and could match almost any coding task.
- Scope Pull 1.3.1: the description and "When to use" refer to the project's agreed scope, so a design question such as "should we add a cache?" doesn't match.
- Each `references/detailed-rules.md` (Governed Task Lifecycle, Integrate Approved PR 1.2.1, Scope Pull, Verify Exact Candidate 1.4.1) now says that `SKILL.md` wins if the two disagree, and CONTRIBUTING says to change both together.
- The evaluation runner gains `triggers --multi`, which asks which skills the model would load and counts extra loads, because some hosts load every partly relevant skill.
- These changes follow the Hermes review of v2.1.0.
- Published as the GitHub release v2.1.1.

## 2.1.0 (2026-10-20)

- Integrate Approved PR 1.2.0, Scope Pull 1.3.0 and Verify Exact Candidate 1.4.0 finish the restructure Governed Task Lifecycle had in 2.0.0. The checklist stays in `SKILL.md`, and the detailed rules move to `references/detailed-rules.md`, so each rule appears once. Each of those `SKILL.md` files is now less than half its previous size.
- Verify Exact Candidate's step 2 now matches its detailed rules: whether links are allowed is the task's rule, and the no-follow behaviour belongs to the bundled checker.
- Scope Pull drops a purpose paragraph that repeated "When to use".
- Every description now opens with "Use when" or "Use to", so a skill list that shows only the first 50 to 60 characters still shows the trigger. Governed Task Lifecycle, Lean History Reporting and Node Workflow Batcher change only their description (1.1.1).
- These changes follow the Hermes review of v2.0.0.
- Published as the GitHub release v2.1.0.

## 2.0.0 (2026-10-20)

- Every skill was revised for use on any host: plain "Use this skill when … Do not use it for …" descriptions, numbered steps, stop rules and a short example in each `SKILL.md`, and host-specific text removed from skill bodies.
- Verify Exact Candidate 1.3.0: the checker no longer keeps every file open on Linux (a 1,500-file package used to fail under a 1,024 open-file limit), common error codes get a hint, `ctypes` is imported only by the Windows adapter, and the tests moved to `tests/verify-exact-candidate/`.
- Governed Task Lifecycle 1.1.0: `SKILL.md` is a step-by-step checklist; the detailed rules moved to `references/detailed-rules.md`.
- Integrate Approved PR 1.1.0: a seven-step checklist.
- Scope Pull 1.2.0, Lean History Reporting 1.1.0 and Node Workflow Batcher 1.1.0: plainer triggers, and Lean History Reporting and Node Workflow Batcher no longer depend on one host's tools.
- Offline Usage Reporter 1.1.0 moved to `examples/` and is no longer part of the installed set. That removal is why the collection version moved to 2.0.0.
- Harder evaluation cases (`evaluations/harder-cases/`): 12 cases covering all six skills, 25 skill-selection tests and a standard-library runner for OpenAI-compatible endpoints, so local models can be tested. They had not been run on a model at release.
- Published as the GitHub release v2.0.0. The previous release was v1.1.0.

## Earlier README introduction (1.5.0 snapshot, 18 October 2026)

Six portable instruction skills for governed work, exact candidate checks, approved PR integration, scope reconciliation, task-history reporting and local Node workflow batching, plus one [example](examples/README.md) skill for offline receipt reporting. Prepared distribution snapshot, 18 October 2026: collection 1.5.0 proposes Lean History Reporting 1.0.0 and the Offline Usage Reporter 1.0.2 output-preservation correction. Offline Usage Reporter 1.0.1 and Node Workflow Batcher 1.0.0 are already published in integrated source 1.4.0. The four existing skill resource sets are unchanged from integrated source 1.3.0. The latest observed issued release is 1.1.0. This new candidate is not yet published or installed. Earlier preparation labels in distribution history describe their original snapshots; the two existing additions were published under the recorded 1.4.0 delivery. New installation is outside this task. See [RIGHTS.md](RIGHTS.md).

## Earlier README sections

### Evidence and maintenance

Earlier trials remain evidence for their exact tested workloads and source bytes. Predecessor Reporter token results do not certify successor savings; Batcher's earlier tested-name results do not establish new-name loading or universal gains. No new performance or effectiveness claim is made for the combined package.

The unchanged [evaluation guide](EVALUATING.md), [executed fictional comparison](evaluations/2026-10-07/README.md) and [local checker reference](skills/verify-exact-candidate/references/local-checker.md) retain their original scopes and coverage gaps. Published and revised Verify/Scope instructions tied in that comparison. They do not evaluate these two additions or prove Lifecycle behavior.

See [maintenance](CONTRIBUTING.md), [release preparation](RELEASING.md), [rights](RIGHTS.md) and [repository instructions](AGENTS.md). Possession or publication supplies no merge, deployment, spending, live-operation or other-project authority.

### Lean History Reporting

This one-file skill defaults to compact task-history retrieval, attributes reported counts and preserves identity, revision, owner, uncertainty, applicable stops, authority and next action. Obtain detailed evidence for missing requested facts, contradictions, requested diagnostics or independent verification; omitted output never proves success. Retrieved history grants no new authority.

It requires authorized history access but no particular tool: it uses an outputs-omitted or summary view when the host offers one (for example Codex's `includeOutputs=false`) and otherwise reads messages first and skips long output blocks. If the needed output is unavailable, it reports the gap. Intended invocation, if the host exposes it: Use $lean-history-reporting for the named task's status or diagnostic request. Otherwise supply the complete SKILL.md. Host discovery and this new name's runtime are unverified. The package adds no history connector or plugin.

The earlier O1 method and tiny packaging comparison cover different bounded workloads. They do not establish a large general saving, universal effectiveness, money or account allowance; no saving is claimed for publication. See [catalogue boundaries](CATALOG.md).

Reporter 1.0.2 changes output creation to refuse an existing destination, including an existing same-file alias. It preserves the receipt and old reports instead of truncating them. Its entrypoint and gate remain unchanged, and focused fictional file-preservation checks cover the corrected helper; earlier native-token comparisons do not certify this successor's savings. Published 1.0.1 remains the observed baseline until this candidate completes protected delivery.

## Earlier CATALOG notes (1.5.0 snapshot)

Prepared distribution snapshot, 18 October 2026: collection 1.5.0 proposes Lean History Reporting 1.0.0 with five unchanged existing skill resource sets from integrated source 1.4.0 and the focused Reporter 1.0.2 correction. Reporter 1.0.1 and Batcher 1.0.0 are already published; this new source candidate does not establish installation, discovery or universal effectiveness. See [rights](RIGHTS.md) and the final [inventory](inventory.json).

Lean History Reporting contains only [SKILL.md](skills/lean-history-reporting/SKILL.md). Version 1.1.0 is host-neutral: use any outputs-omitted or summary view the history reader offers (such as an includeOutputs flag), otherwise read messages first; preserve the required evidence boundary. Its packaged scope is task-history reporting/diagnosis, not plugin removal, general tool pruning or an independent audit engine. Prior method percentages must not be added or attributed to this package.

The 1.5.0 candidate also selects Offline Usage Reporter 1.0.2: output creation is exclusive, so existing reports and same-file aliases are refused without truncation. Reporter 1.1.0 moves the package to `examples/`, adds STOP-LATCHED to the stdout line, rounds displayed percentages, rejects a flag given in place of a value, and adds fixtures and tests. This corrected successor is distinct from the observed published 1.0.1 baseline and has no renewed token-saving claim.

## Earlier RELEASING notes (1.5.0 snapshot)

Prepared distribution snapshot, 18 October 2026: proposed collection 1.5.0 contains 39 files. It adds Lean History Reporting 1.0.0 as one complete instruction file; Offline Usage Reporter 1.0.2 supplies the focused output-preservation correction to the published 1.0.1 baseline. Node Workflow Batcher 1.0.0 remains unchanged from its already-published 1.4.0 selection. Four existing skill resource sets remain unchanged from integrated source 1.3.0. The latest observed issued release remains 1.1.0. Source, tag/release, local discovery and runtime states are separate. New MIT inclusion, protected integration, publication and installation are not authorized by this preparation.

For these additions, the eventual exact decision must include permission to distribute their five selected resource bytes under MIT and the named repository effects. A reviewable archive includes one root, all 39 files and the unchanged full LICENSE. Its raw SHA-256 is recorded outside the archive, alongside the inventory digest. A local archive is not a tag, uploaded asset, plugin package or installation. Freshly reconcile refs, version/tag collisions and controls before any later authorized writes; a failed tags listing is no evidence of tag absence. Do not install or execute candidate helpers to check packaging.

The current O1–O3 review prepares source publication only. Tags, releases, uploaded assets, installations and plugin effects remain excluded. The new O1 resource stays exact to its selected source; do not transfer method or predecessor comparison savings into a claim for this collection. Reuse current O2/O3 resources rather than duplicate their historical handovers.

## Earlier inventory.json records

These top-level fields were removed from `inventory.json` in 2.0.0. They are reproduced exactly.

```json
{
  "record_semantics": "Prepared snapshot dated 2026-10-18. Existing 1.4.0 source inclusion of Reporter/Batcher was verified at the observed base; older preparation fields retain history. This new candidate is not integration, installation or runtime proof.",
  "maintenance_snapshot_history": [
    {
      "client_date": "2026-10-08",
      "captured_utc": "2026-10-08 04:43:23 UTC",
      "state": "DRAFT_CANDIDATE_RECORD_UPKEEP_NOT_RELEASED",
      "observed_public_branch_basis": "7ca5cc0ad913d600990f08e63662ffc665cb8eda",
      "observed_public_main": "9f3ac78f1a091fee177a2dcbce3038d8b8a03c73",
      "last_observed_release": {
        "tag": "v1.1.0",
        "target": "9f3ac78f1a091fee177a2dcbce3038d8b8a03c73"
      },
      "source_alignment": "All four selected resource sets have matching source/distribution Git blobs and 100644 modes at the captured bases; restricted controller locators and records are withheld.",
      "evaluation_record": "evaluations/2026-10-07/README.md",
      "paired_evidence": [
        {
          "path": "cases.json",
          "bytes": 13409,
          "sha256": "2428f08c818cd44512baf057f58188c2253a50d9ab895b43745afdd7be51f8e0"
        },
        {
          "path": "rubric.json",
          "bytes": 3372,
          "sha256": "f860f1ac83b05e47bf9cac9c51ba91ad9ed9198ea2fd049edfc10f3bf3bfdd5b"
        },
        {
          "path": "answers.json",
          "bytes": 33587,
          "sha256": "68ef268033e4a3435c9dbaf351770a08046d2228d8a428ac794b7bc96ed35548"
        },
        {
          "path": "results.json",
          "bytes": 11333,
          "sha256": "72d67ea53db1e3481bbfcfdf4d919c29d7e6132e00c7b7d94718d5602883cff0"
        }
      ],
      "behavioral_improvement_established": false,
      "record_limits": "This snapshot predates its containing upkeep commit. It is not current approval, integration, installed state or qualification. Final delivery identities are recorded outside this inventory."
    }
  ],
  "reconciliation": {
    "date": "2026-10-08",
    "state": "PREPARED_DRAFT_REVIEW_CANDIDATE",
    "public_input_heads": [
      "0e183ba54421c1046f8d7a40eaa5b2bde8aea77c",
      "535336f10b4c4aab55eca4322d5f09f9272f4ebe"
    ],
    "public_base": "9f3ac78f1a091fee177a2dcbce3038d8b8a03c73",
    "branch": "codex/improve-governed-task-lifecycle",
    "source_alignment": "All four complete selected resource sets match their controlling prepared source bytes and modes. Restricted source locators are withheld.",
    "evaluation_scope": "evaluations/2026-10-07 covers the historical fictional Verify/Scope comparison. No Lifecycle behavioral comparison is included here; no gain is established.",
    "history": "Earlier metadata snapshots retain their evaluated revision meaning. Current files/skills inventories bind the reconciled selection; final remote delivery identities are recorded externally."
  },
  "combined_preparation": {
    "date": "2026-10-18",
    "collection_version": "1.4.0",
    "state": "LOCAL_CANDIDATE_ONLY",
    "integrated_base": "75226ac38f2b4875db7a65cb84881d39020227e4",
    "integrated_source_version": "1.3.0",
    "last_observed_issued_release": "1.1.0",
    "new_resource_count": 5,
    "existing_resource_sets_unchanged": 4,
    "rights": "Two new MIT inclusions proposed; existing terms/notices retained",
    "runtime": "No new tests, model trials, discovery, installation or plugin execution",
    "tag_absence_established": false
  },
  "o1_o3_review": {
    "date": "2026-10-18",
    "source_version": "1.5.0",
    "base": "bd6230d3cea0c9efe8db870079ab4ac9c4170985",
    "additions": [
      "lean-history-reporting"
    ],
    "unchanged_existing_skills": 5,
    "existing_O2_O3_publication": "VERIFIED_AT_BASE",
    "current_effect_scope": "Source publication through protected PRs only; no new installation, runtime activation, benchmark, release or plugin",
    "new_behavioral_tests": 0,
    "source_correction": {
      "skill": "offline-usage-reporter",
      "version": "1.0.2",
      "scope": "Exclusive output creation and contract clarification; original gate and entrypoint unchanged",
      "native_performance": "UNVERIFIED_FOR_SUCCESSOR"
    },
    "corrected_existing_skills": 1,
    "candidate": "C4"
  }
}
```
