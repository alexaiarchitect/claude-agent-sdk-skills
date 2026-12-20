# Running the suite in CI

The runner needs three things a CI job must provide: the project's interpreter
with `claude-agent-sdk` installed, a credential the bundled CLI accepts, and
the runner copy, which is already in the repository under `evals/runner/`.
`/agent-sdk:eval-ci` writes the workflow; this page explains what it contains.

## The step

```yaml
- run: python -m pip install -r requirements.txt
- name: Agent evals (pr tier)
  env:
    CLAUDE_CODE_OAUTH_TOKEN: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
    # ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}   # API billing instead
    CLAUDE_MODEL: claude-sonnet-5-5
    PYTHONPATH: evals/runner:.
  run: python -m agent_sdk_evals run evals --tier pr --concurrency 1 --max-cost-usd 5 --json
```

The step's exit code is the gate. `3` (inconclusive) should not be read as a
regression: the generated workflow marks it as neutral where the platform
allows, and fails otherwise.

## Credentials in CI

- **Subscription token**: `claude setup-token` locally mints a long-lived
  `CLAUDE_CODE_OAUTH_TOKEN`; store it as a repository secret. It is tied to
  the plan of whoever ran the command, which suits a personal repository and
  not an organization-wide secret. Runs draw on that plan's usage limits, and
  a `rejected` status marks the rest of the suite `NOT_EVALUATED`.
- **API key**: `ANTHROPIC_API_KEY` as a secret; bills the API; the
  `--max-cost-usd` ceiling then means money. Expect one stderr notice per run
  ("claude.ai connectors are disabled because ANTHROPIC_API_KEY … takes
  precedence over your claude.ai login") — measured, informational, **not a
  failure**, so do not let a log scan fail the job on it.
- **Cloud providers**: `CLAUDE_CODE_USE_BEDROCK=1` and friends with the
  cloud's OIDC credentials — and the provider's own variables in the same
  `env:` block, since the suite inherits them from the job.
- Never pass a credential as a plain `env:` literal; the workflow linter flags it.

A gateway token, a third-party provider and telemetry turned off each stop a
session from receiving the interactive feature flags, and on Claude Code
**2.1.285–2.1.301** such a session starts in **`auto`** permission mode when
`permission_mode` is unset — where a classifier reviews each call and broad
allow rules are dropped; 2.1.302 starts it in `default`. The agent should pass the mode explicitly (`dontAsk`
for CI); the runner forces `"dontAsk"` when it is unset, and `lint_agent.py`
reports the omission as `OPT013`. Both cost ceilings are **soft**: the estimate
can pass `--max-cost-usd` or `max_budget_usd` before the run stops, so leave
headroom.

Anthropic's policy note applies: a subscription may not be offered to third
parties' use of a product. A personal CI on a personal plan is your own use.

## Record the machine, not just the score

An agent eval is an end-to-end test of the run's environment too. Anthropic's
infrastructure-noise study (2026-02-05) found that resource limits alone moved
a coding benchmark by 6 percentage points, that tight limits kill runs that
would have passed, and (anecdotally) that pass rates shift with the time of day.
For a CI gate that means:

- **write the resource configuration down and keep it fixed**: runner image,
  CPU and memory limits, concurrency, model id, SDK version and bundled CLI
  (the run's `init` event and `results/*/aggregate.json` carry the last three);
- **repeat runs across different times and days** before trusting a small
  movement — a nightly schedule does this for free, so compare a week of
  nightlies, not two runs;
- compare scores only between runs with matched configuration: the article
  says "leaderboard differences below 3 percentage points deserve skepticism
  until the eval configuration is documented and matched", and a suite of
  twenty cases moves 5 points when one case flips.

## Test the build you ship, on every prompt change

*An update on Claude Code quality reports* (2026-04-23) traced weeks of reported
quality loss to three harness changes — a lower default effort, a cache
optimisation that dropped earlier reasoning every turn, and one verbosity line
in the system prompt — not to the model or the API. Each hit a different slice
of traffic on a different schedule, so together they looked like vague,
inconsistent degradation. Anthropic's fixes translate directly to a CI gate:

- run the suite on **every system-prompt change**, per model if the agent can
  run on more than one (a matrix over `CLAUDE_MODEL`), not only on code
  changes;
- run it on the **exact build that ships**: the SDK version from the lockfile
  and the CLI it bundles, which the run's `init` event records as
  `claude_code_version`; a gate that runs a newer or older `claude` (through
  `cli_path` or `PATH`) tests something else;
- rerun the **same scored task set, unchanged**, whenever a new Claude model
  or a harness change is on the table, and compare before switching; a team
  building on the Agent SDK reports using its fixed build tasks this way as
  its regression net:
  <https://claude.com/resources/articles/how-cresta-turned-cx-expertise-into-an-agent-builder-on-the-claude-agent-sdk>
  ("How Cresta turned CX expertise into an agent builder on the Claude Agent
  SDK", 2026-10-05, rerunning one fixed scored task set before a switch);
- keep `effort` explicit in the options, since a changed default moves scores
  without a line of your code changing. The article's effort figures are April
  2026 history; current defaults are in the `model-config` docs.

A run whose CLI cannot start is not a failed case. The Claude Code
`CHANGELOG.md` (2.1.314) says `claude -p` used to exit 0 with no output when
startup failed and now prints the error and exits 1. Separately, this plugin
measured on 2026-11-02 six bad flags or configs that exited 1 with the error on
stderr on both 2.1.310 and 2.1.316; through the SDK the same failure raises
`ProcessError` (`exit_code=1`), which the runner records as a
`NOT_EVALUATED` run with the reason, never as a pass or a regression.

Three later changes for a CI job (changelog): from **2.1.317** `claude -p` also
exits 1 (text and json output) when a full disk or quota lost its transcript or
`~/.claude.json` writes, so a runner short of disk now fails loudly; a `claude -p`
started inside a cloud or self-hosted runner session gets its own session id
instead of writing into that session's transcript
(`CLAUDE_CODE_DISABLE_NESTED_SESSION_ID=1` restores the old sharing). From
**2.1.318**, with a stored claude.ai sign-in, `claude -p` text output prints
`Warning: this sign-in` on stderr once the login's later end date is under 10
days away (the `authentication` page, 2026-11-21; `claude auth status --text`
prints `Sign-in ends: between … and …`) and its JSON carries
`credential_expires_at` — grep the step log for it. `CLAUDE_CODE_OAUTH_TOKEN`
belongs in the job's environment: project and local settings files ignore it.

Three more from 2.1.328–2.1.330 (changelog, paraphrased): a short `-p` or SDK
run can exit **up to 30 seconds after its result** while it fetches
managed-settings plugins in the background, so give a step's timeout that
headroom rather than reading the delay as a hang; a `claude -p` whose output file sat on a full disk now exits 1 with an error (2.1.330; it exited 0
with nothing); and `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` in the launch
environment stops a `-p --resume`/`--continue` from running a deferred call.

From the 2026-11-28 docs and 2.1.331–2.1.332: a task notification can follow a
result and start another turn, so a step that parses `-p` stream-json finds each
`result` by `type` (and uuid), never as the last line; `claude -p --bare` skips
Agent SDK hook callbacks as well as settings hooks, so a run whose guard is a
hook can't use it; `claude auth login` exits 1 when it can't save the login; and
on self-hosted runners a `CLAUDE_CODE_OAUTH_TOKEN` prefix may end `oat02-`, so
mask the whole value rather than matching `oat01-`.

From 2.1.333–2.1.334 (changelog, paraphrased; the bundled 2.1.332 has none of it): pass
`--allowedTools`/`--tools` as one quoted, comma-joined value, since some lists
split over several arguments now stop the launch; `claude -p` piped into a slow
reader waits up to 30 s for it; an SDK session's background commands end once
the host process is gone (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` keeps them);
and a CI step reading stream-json must skip `keep_alive` lines.

From 2.1.335–2.1.337 (changelog, paraphrased; the bundled 2.1.337 has all of it): **`claude plugin eval` loads a plugin that
managed settings require, or fails the case with an error** (it used to score the case without it), so a managed runner's
results can change with no change of yours (2.1.336); **`claude plugin validate` warns about files in a plugin's `bin/`
folder and `--strict` fails on them** (2.1.336; this plugin ships no `bin/`); plugins downloaded on a first headless launch
may load only at a later start, so install them in the image rather than at job time (2.1.335); `-p` no longer waits 30 s at
exit on an unreachable plugin registry (2.1.336); and an `auto`-mode run whose safety check could not run ends with
`is_error: true` and exit 1 unless `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` (2.1.337) — the runner's `dontAsk` runs
were unaffected in the 2026-12-05 probe. The `plugin-evals` page (2026-12-05) drops `NotebookRead` and `AskUserQuestion`
from the pre-approved read-only tools and withholds most of the shell environment from a case.

From 2.1.339 (changelog, paraphrased; bundled from SDK 0.2.193): the Linux binary needs a stack limit of 540 KB or more and
may not start with `vm.overcommit_memory=2` or some `ulimit -d` limits below 7 GB, so a locked-down runner can fail before the
first case (2.1.340 fixes x64 containers on Apple-silicon Macs); and a duration such as `60s` in a numeric environment variable is
ignored, so write `60000`. **2.1.340–2.1.346 for a CI job** (bundled with 0.2.193): in `acceptEdits` every `mv` now asks, so a
headless run in that mode needs an allow rule such as `Bash(mv *)`; a command `timeout` over 10 minutes is honoured; `-p` with text
or JSON output exits 1 when a skill or command cannot build its prompt (2.1.346); `-p` warns when it cannot save its transcript
(2.1.340); a killed `grep` or `diff` is no longer reported as "no matches"; resumed `-p` sessions keep earlier messages, and `-p`
refuses to resume a session that a different account or API key started (2.1.341, rolling out; `--allow-account-switch` or
`CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG=1`); `"defaultMode": "default"` at the top level of user or managed settings no longer starts
auto mode (2.1.341). With the Bash sandbox on, sandboxed commands no longer see saved SSH or cloud logins (2.1.341;
`agent-deploy/references/secure-deployment.md`). An `auto` run
behind a gateway that drops the server's check needs allow rules, because nobody can answer the prompt (docs
2026-12-08); the runner's `dontAsk` already works that way. **2.1.347–2.1.353 for a CI job** (bundled with 0.2.200; changelog
paraphrased): a read-only Bash command containing shell syntax (`$(…)`, `${…}`, measured 2026-12-20) is no longer approved on its own in SDK apps
and the GitHub Action (`can_use_tool` or a `Bash` allow rule must approve it), and `Bash(rm *)`-style rules no longer cover the command run through `xargs` (`agent-harness/references/permission-model.md`);
`CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP=1` lets `-p` restore a damaged `~/.claude.json` instead of exiting 1 (2.1.348); `-p` stops before
continuing a Claude plan's session on a Console API key (`--fork-session` or `--allow-account-switch`, 2.1.348); `!` shell lines in skills
are left for Claude when arguments are piped (2.1.348); the retry event carries `usage_limit` while it waits on a usage limit with `CLAUDE_CODE_RETRY_WATCHDOG` set (headless page, 2.1.348+); resumed sessions no longer lose
earlier conversation after an empty message, and `-p` results no longer hold only the last part of the answer (2.1.352). **One call can
yield several results** when background work runs past the final turn: `-p --output-format json` gains `earlier_results` (2.1.353), keep
the last nonzero `total_cost_usd`, and a stderr line starting `Background tasks still running` means the 10-minute wait cap was hit
(cost-tracking and headless pages, 2026-12-20; `agent-deploy/references/cost-controls.md`).

Two docs points of 2026-11-17 for parallel jobs. Two `claude -p` runs (or SDK clients) that resume **the same
session at once** write to one transcript and can lose messages: a matrix that resumes a shared session gives each
leg `--fork-session` (`fork_session=True`). `--permission-prompts none` lasts one run, while
`permissions.denyInsteadOfPrompting` in user or managed settings persists; the runner's `dontAsk` needs neither. From
runner 0.2.6 every prompt goes out as a uuid-stamped user message and the drain keeps reading past results of injected
turns (at most three), so a trace's result is the one that answers the case's prompt; from runner 0.2.7 the case's
`.result.json` `result` block carries the `user_message_uuid`/`user_message_uuids` it matched (only when present).

## The other shape: `claude-code-action`

`anthropics/claude-code-action@v1` runs Claude Code itself in a job and accepts
`claude_code_oauth_token` or `anthropic_api_key`. It can install this plugin
(`plugin_marketplaces`, `plugins`) and run `/agent-sdk:eval-run` as its
prompt, which is useful for a written summary; it is not a deterministic gate,
because an agent decides what to run. Use the plain step for the gate and the
action, if at all, for the narrative.

---

Sources: `https://code.claude.com/docs/en/github-actions` (secrets, the OAuth
token, `claude-code-action` inputs), `https://code.claude.com/docs/en/env-vars`
(`CLAUDE_CODE_OAUTH_TOKEN`), `https://code.claude.com/docs/en/agent-sdk/quickstart`
(the third-party note), `https://code.claude.com/docs/en/permission-modes`
("Tool calls denied in `claude -p` and Agent SDK runs"); this plugin's `skills/eval-ci`. The API-key
stderr notice was measured by this plugin on 2026-10-11 against SDK 0.2.165 with
bundled CLI 2.1.294. Re-read 2026-10-11 against claude-agent-sdk 0.2.165 /
Claude Code 2.1.296 docs. The 2.1.302 unset-mode rule is stated at
<https://code.claude.com/docs/en/permission-modes#which-mode-a-non-interactive-run-starts-in>
(and in the CHANGELOG); re-read 2026-10-24 against claude-agent-sdk 0.2.174 /
Claude Code 2.1.310 docs. <https://www.anthropic.com/research/infrastructure-noise>
("Infrastructure noise in agentic coding evals", 2026-02-05, resource
configuration as an experimental variable, repeats across times and days, the
3-point threshold).
<https://www.anthropic.com/research/april-23-postmortem> ("An update on Claude
Code quality reports", 2026-04-23, three harness changes that looked like model
drift, per-model evals on every system-prompt change, testing the exact public
build); the `-p` startup exit code per the Claude Code `CHANGELOG.md` (2.1.314)
and measured by this plugin on 2026-11-02 (2.1.310 and 2.1.316); the 2.1.317 and
2.1.318 entries per the same changelog; <https://code.claude.com/docs/en/sessions> (concurrent resumes) and
<https://code.claude.com/docs/en/headless> (`--permission-prompts none`), read 2026-11-17; `.dev/CONTRACTS.md` §22.5
(the runner's matching rule).
Re-read 2026-11-14 against claude-agent-sdk 0.2.182 / Claude Code 2.1.325 docs.
Re-read 2026-11-17 against claude-agent-sdk 0.2.183 / Claude Code 2.1.326 docs.
<https://code.claude.com/docs/en/authentication> ("Authentication", 2026-11-21, `Sign-in ends`, the `-p` warning),
<https://code.claude.com/docs/en/env-vars> ("Environment variables", 2026-11-21,
`CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME`), the 2.1.328 and 2.1.330 changelog sections.
Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.
<https://code.claude.com/docs/en/headless> ("Run Claude Code programmatically", 2026-11-28, results found by type,
`--bare` and SDK callbacks), the 2.1.332 changelog section (`claude auth login`, the `oat02-` prefix).
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs (the 2.1.333–2.1.334 changelog sections).
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
Re-read 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs (the 2.1.339 changelog section, `permission-modes`).
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs (the 2.1.340–2.1.346 changelog sections, as paraphrased above).
Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs (the 2.1.347–2.1.353 changelog sections, `agent-sdk/cost-tracking`, `headless`).
