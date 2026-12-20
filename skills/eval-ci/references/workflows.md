# The generated workflows, line by line

`gen_workflows.py` renders two files into `.github/workflows/`:
`agent-evals-pr.yml` and `agent-evals-nightly.yml`. They differ in trigger,
tier, run count and concurrency policy; everything else below is shared.

## The shape

```yaml
on:
  pull_request:          # nightly: schedule.cron + workflow_dispatch inputs
  workflow_dispatch:

concurrency:
  group: agent-evals-pr-${{ github.ref }}
  cancel-in-progress: true          # nightly: false, and a fixed group

permissions:
  contents: read                    # nothing writes to the repository

jobs:
  pr-tier:
    timeout-minutes: 30             # nightly: 30 x runs
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: python -m pip install -r requirements.txt
      - name: Run the pr tier        # the gate; see below
      - name: Upload results         # if: always()
      - name: Gate on the eval outcome
```

`cache: pip` is written only when a `requirements*.txt` exists, because
`setup-python` fails the job when its cache has nothing to key on. With no
requirements file the install step becomes `pip install claude-agent-sdk`
unpinned, and the generator warns: a gate whose dependency floats is a gate
whose behaviour changes without a commit.

## The gate step

```yaml
      - name: Run the pr tier
        id: evals
        continue-on-error: true
        env:
          CLAUDE_CODE_OAUTH_TOKEN: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
          # ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
          CLAUDE_MODEL: "claude-sonnet-5-5"
          PYTHONPATH: evals/runner:.
        run: |
          set +e
          python -m agent_sdk_evals run evals --tier pr --concurrency 1 \
            --max-cost-usd 5 --json
          code=$?
          set -e
          echo "exit_code=$code" >> "$GITHUB_OUTPUT"
          if [ "$code" -eq 3 ]; then
            echo "::warning title=Evals inconclusive::..."
            exit 0
          fi
          exit "$code"
```

Three details are load-bearing.

**`PYTHONPATH: evals/runner:.`** The runner is not installed from a registry; it
is the copy committed in the repository under `evals/runner/agent_sdk_evals`.
Without the first entry the step dies at `import agent_sdk_evals`, which reads
like a broken gate rather than a missing path — which is why `lint_workflows.py`
makes that `CI050`, an error. The trailing `.` keeps the project's own agent
module importable beside it.

**The credential is a secret reference.** Exactly one of the two lines is
active and the other is written commented, so switching is a two-line edit.
`CI020` is an error for a literal, because a credential in a workflow file is in
the repository history for good.

**`--concurrency 1`.** Each case is a full CLI child process on one credential.
On a subscription token, parallel sessions reach a rejected rate limit sooner,
and a rejected limit costs the whole suite its verdict rather than speeding it
up (`CI022`).

A job that switches backend (`CLAUDE_CODE_USE_BEDROCK=1` and friends) has to
carry **the provider's own variables** in the same `env:` block — the AWS,
Google Cloud or Azure credentials the backend mints from the job's OIDC token —
because the suite inherits them from the job environment and nothing else
supplies them. And because such a job never receives the interactive feature
flags, a session whose `permission_mode` is unset starts in **`auto`** on
Claude Code **2.1.285–2.1.301** (in `default` from 2.1.302), where broad allow
rules are dropped; the agent should
pass `permission_mode="dontAsk"`, and the runner forces it when the options do
not. From Claude Code 2.1.347 (bundled with claude-agent-sdk 0.2.194+), a read-only
Bash command that uses shell syntax (measured on 2.1.353: `$(…)` and `${…}`, not a plain `$HOME`) is no longer approved on its own
in Agent SDK apps and the GitHub Action: it needs a `Bash` allow rule or `can_use_tool`,
so under `dontAsk` it is denied (changelog, measured 2026-12-20; the permissions page does not say so yet).

A step that calls `claude -p` itself (a smoke test beside the suite) gives
`--allowedTools` and `--tools` one comma-joined value each: from Claude Code
2.1.333 the CLI can refuse to start when such a list is split across several
arguments (changelog 2.1.333); 2.1.337 also stops refusing a list that holds an old
tool name or a bare `*` (changelog 2.1.337). The Python SDK already passes `allowed_tools`
as one joined value — from 0.2.190 as a single `--allowedTools=Read,Glob` argument
(measured 2026-12-05) — so the suite's own runs are unaffected.

`--max-cost-usd` and the agent's `max_budget_usd` are both **soft**: the
estimate they compare against can pass the value before the run or the query
stops, so leave headroom in the number the workflow passes rather than setting
the exact figure the repository can afford.

## The exit-3 mechanism

The runner's exit codes are 0 pass, 1 a case below threshold, 2 it could not run
at all, 3 inconclusive — nothing could be scored, because a usage limit was
rejected, the cost ceiling was hit, or a judge was unreachable.

Three is neutral on purpose: nothing was scored, so nothing regressed, and a
gate that goes red for a quota problem is a gate people learn to ignore. GitHub
has no neutral conclusion for an ordinary `run:` step, so the workflow builds
one out of three parts:

1. the step traps the code (`set +e`, `code=$?`), publishes it with
   `echo "exit_code=$code" >> "$GITHUB_OUTPUT"`, and for 3 emits a `::warning`
   annotation and exits 0 itself;
2. `continue-on-error: true` keeps exit 1 or 2 from aborting the job before the
   results are uploaded — the step's *outcome* is recorded as failed while its
   *conclusion* stays success, so the job continues;
3. a final `if: always()` step reads `${{ steps.evals.outputs.exit_code }}` from
   an env var and exits 1 for codes 1 and 2 only, writing an `::error`
   annotation that says which of the two it was.

The result: green with no annotation (passed), green with a warning
(inconclusive), red with "Eval failures" (a case below threshold), red with
"Eval runner error" (it never scored anything). Those four states are what a
reviewer needs, and they are distinguishable at a glance in the checks list.

## Artifacts

```yaml
      - name: Upload results
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: agent-evals-pr-${{ github.run_id }}
          path: evals/results/
          if-no-files-found: warn
          retention-days: 14        # nightly: 90
```

`if: always()` matters more than the upload itself: the run worth examining is
the failing one. `evals/results/<timestamp>/` holds one `*.result.json` per
case, the `*.trace.jsonl` per run and `aggregate.json` — enough for
`/agent-sdk:eval-analyze` to explain the failure without anyone re-running the
suite locally. The nightly tier keeps them longer because reliability is read
over weeks. Not persisting them is `CI040`.

## Beside an agent that fixes PRs unattended

*A practical guide to shipping with Claude Code* (Addy Osmani, 2026-11-24, article #50;
the Claude Code team's practice with `/ship`, no Agent SDK mention) describes an agent that
watches an open PR and fixes failing checks while you are away. Two of its cautions bear
on where this gate lives. The watch merges the base branch and runs commands such as the
tests, so whoever can land code on the base branch can run commands on the machine doing
the watching; the guide's advice is "Only run the watch on repos you trust". And commits
the watch makes bypass the repository's git hooks, so a check that must hold belongs in
CI and branch rules — this workflow as a required status check, not a pre-commit hook.
The guide also lists configurations in which the watch will not start: a Bash hook for
`PreToolUse` or `PermissionRequest` in the project's `.claude/settings.json`, or
bypass-permissions mode.
Read that as one tool refusing a configuration it cannot vouch for, not as Claude Code or
SDK behaviour in general; an SDK agent you run on PRs needs its own equivalent checks.

Whatever a session did on the way, this workflow runs the same checks on every PR it
opens, which is why it, not the session, is the gate (*Rethinking Claude Code best
practices*, 2026-12-16, article #76). The agent can edit the files that decide what
passes, so give them owners whose review a branch rule requires: the workflows, the
eval cases and graders, `.claude/`. A required job that a condition can skip counts as
passed, so require it by name and do not put it behind an `if:`.

## When the repository is itself a plugin

A plugin repository's CI often runs `claude plugin validate --strict` and `claude plugin
eval` beside this suite. Two Claude Code 2.1.336 changes reach that job (changelog
2.1.336): `validate` warns on any file in the plugin's `bin/` folder, which claude.ai
refuses, and `--strict` turns that warning into a failure (from 2.1.346 it is a note
and `--strict` passes); and `plugin eval` now loads
a plugin that managed settings require, or fails the case with an error, where it used
to score the case without it — so a runner carrying managed settings can turn a green
case red. Pin the CLI version the job installs and move the pin on purpose (this
plugin's own CI moved to 2.1.337 on 2026-12-05, to 2.1.346 on 2026-12-13 and to 2.1.353 on 2026-12-20).

## Regenerating

`gen_workflows.py` never overwrites: an existing file is planned as `skip`
unless `--force` is passed, and `--dry-run` prints the plan and writes nothing.
After writing, run `lint_workflows.py <project>` on the result — the generated
files are expected to lint clean, and a finding means the project has something
the template could not know about.

---

Sources: `https://code.claude.com/docs/en/github-actions` (secret names, the
OAuth-token input, the action alternative); `https://code.claude.com/docs/en/env-vars`
(`CLAUDE_CODE_OAUTH_TOKEN`, `ANTHROPIC_API_KEY`, the backend switches);
`.dev/CONTRACTS.md` §8 (the four exit codes);
`https://code.claude.com/docs/en/permission-modes` ("Tool calls denied in `claude -p` and Agent SDK runs"); `https://code.claude.com/docs/en/agent-sdk/agent-loop#budget-headroom`
(the soft budget cap); this plugin's
`skills/eval-run/references/running-in-ci.md` and `assets/templates/workflows/`.
Re-read 2026-10-11 against claude-agent-sdk 0.2.165 / Claude Code 2.1.296 docs.
The 2.1.302 unset-mode rule is stated at
<https://code.claude.com/docs/en/permission-modes#which-mode-a-non-interactive-run-starts-in>
(and in the CHANGELOG); re-read 2026-10-24 against claude-agent-sdk 0.2.174 /
Claude Code 2.1.310 docs.
<https://claude.dev/blog/the-work-after-you-open-a-pr/> ("A practical guide to shipping with Claude Code", 2026-11-24,
an unattended PR watch runs whatever the base branch contains, its commits skip git hooks so required checks live in CI,
the configurations it refuses; the Claude Code team's practice, methods only).
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
<https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.333, read 2026-12-01, a split
`--allowedTools` or `--tools` list can stop the CLI from starting).
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
<https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.336 and 2.1.337, read 2026-12-05, `plugin validate`
and `bin/`, `plugin eval` loading managed-required plugins, the tool-list launch fix).
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
<https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.346, read 2026-12-13, `bin/` files a note under `validate`).
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs.
<https://claude.dev/blog/rethinking-claude-code-best-practices/> ("Rethinking Claude Code best practices", 2026-12-16,
CI that checks every PR alike, owners for the files that decide what passes, a skipped required job counting as passed;
written for interactive Claude Code, no Agent SDK mention).
<https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.347, read 2026-12-20, read-only Bash with shell
syntax needs a rule in Agent SDK apps and the GitHub Action).
Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs.
