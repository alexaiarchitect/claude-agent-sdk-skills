# Plugin eval cases

Behavioural tests for the **skills**, not for your agents. They live under
`plugin-evals/` (named in `plugin.json`'s `experimental.evals`) rather than `evals/`,
because `claude plugin eval` collects every `evals/<case>/prompt.md` it can see and
the test fixtures carry `evals/` directories of their own, in a different format. Each case runs a prompt
in a session with only this plugin loaded, and grades what the model did.

```bash
claude plugin eval . --scaffold --allow-tools Bash Write Edit --judge-model claude-sonnet-5-5
claude plugin eval . --scaffold --allow-tools Bash Write Edit --judge-model claude-sonnet-5-5 \
  --case routing-ambiguous --runs 1
claude plugin eval . --scaffold --allow-tools Bash Write Edit --judge-model claude-sonnet-5-5 \
  --json results.json --threshold 0.8 --max-cost-usd 5
```

**Claude Code 2.1.293 or newer; 2.1.299 for honest scores.** Two `plugin eval`
fixes these cases depend on landed in 2.1.289 and 2.1.293; on an older CLI a
case can fail for a reason that is not in the plugin. From **2.1.299** a run that
ends on an API error scores 0 without grading and the suite exits 1 (before, such
a run was graded on whatever it had produced), and `--disallow-tools <tools...>`
keeps built-in tools such as `Agent` out of every case (listed in the 2.1.301
help, still in the 2.1.310 help on 2026-10-24, and in the 2.1.312 help on
2026-10-29, whose example now reads `Agent TaskStop`; nothing about `plugin
eval` changed in 2.1.311 or 2.1.312). The local `claude` is **2.1.318**
(Homebrew cask, upgraded 2026-11-04; byte-identical to the CLI bundled with
claude-agent-sdk 0.2.178); the 2.1.314, 2.1.316, 2.1.317 and 2.1.318 changelog
entries say nothing about `plugin eval` (2.1.318 changes only `claude plugin
validate`, which now rejects a custom-named marketplace file), so these notes stand.
The `plugin-evals` docs page was read again on 2026-11-05 (no CLI release): nothing changed
in `plugin eval`, and no case was re-run. On 2026-11-08 the local `claude` is **2.1.319** (native
install, the same build claude-agent-sdk 0.2.179 bundles); 2.1.319 fixed `plugin eval` warnings that
suggested `max: 0`; no case here uses `max`; cases not re-run. On 2026-11-14 the local `claude` is **2.1.325**
(the build claude-agent-sdk 0.2.182 bundles); 2.1.323 made `claude plugin eval --output-dir ''` exit with an
error instead of writing into the current folder; cases not re-run, and the `plugin-evals` page is
unchanged. On 2026-11-17 the local `claude` is **2.1.327** (npm `next`, published that day with no changelog
section or tag; claude-agent-sdk 0.2.183 bundles 2.1.326); nothing in 2.1.326 changes `plugin eval`, and
cases were not re-run. The `plugin-evals` page now has "Shell grants refused on a managed machine": if a
shell-granting case is refused with `A shell tool (Bash or PowerShell) was granted but this machine cannot
confine it`, a `sandbox` key in the machine's managed settings can be the cause (the full message ends with
the key; read it in the summary's `NOTES` column or the run's `error` under `--json`) — ask the
administrator, or drop the shell grant from that run. The changelog also named a `disallowed_tools` case field, which
the plugin-evals docs then lacked. On 2026-11-21 the local `claude` is **2.1.330** (npm `latest`, published 2026-11-20; the build
claude-agent-sdk 0.2.187 bundles); cases not re-run. 2.1.327 changed one thing here: `claude plugin eval` now keeps its
own deny rules even when the plugin under test ships a permission hook, and flags the calls that hook let through (so, by our reading, a
case's `--disallow-tools` holds against a plugin's `PermissionRequest`/`PreToolUse` hook; changelog). The
`plugin-evals` page changed only the wording of the sandbox-refusal error (2026-11-21).

On 2026-11-28 the local `claude` is **2.1.332** (npm `latest`, published 2026-11-24; the build claude-agent-sdk 0.2.189
bundles); nothing in 2.1.331–2.1.332 changes `plugin eval`, and cases were not re-run. The `plugin-evals` page (read
2026-11-28) now documents what 2.1.299 shipped: `--disallow-tools <tools...>` for every case and a per-case
`disallowed_tools` (exact built-in names), where a `prompt.md` list and a `case.yaml` list **combine** instead of the
frontmatter winning. It also says `allowed_tools` pre-approves the read-only tools a case lists, that leaving `Agent`
out of `allowed_tools` doesn't stop Claude calling it (name it in `disallowed_tools`), and that `Read(//data/**)` grants
reads under another path. No case here uses `disallowed_tools` yet.

On 2026-12-01 the local `claude` is **2.1.334** (npm `latest` = `next`, published 2026-12-01), two releases past the
2.1.332 that claude-agent-sdk 0.2.189 bundles; the `plugin-evals` page did not change, nothing in 2.1.333–2.1.334 changes
`plugin eval`, and cases were not re-run. `claude plugin validate` gains a `Runs` list (changelog 2.1.333). The
`agent-review-drift` case's fixture pins Sonnet 4.5, which is graded retired (`AGT012`, an error) from plugin 0.2.9; its
rubric names the retired model accordingly.

On 2026-12-05 the local `claude` is **2.1.337**, the same build claude-agent-sdk 0.2.190 bundles (npm `latest` = `next`,
published 2026-12-04); cases were not re-run. Two 2.1.336 changes touch this suite (changelog): `claude plugin eval` now
loads a plugin that managed settings require, or fails the case with an error, and `claude plugin validate` warns about
files in a plugin's `bin/` folder, with `--strict` failing on them (this plugin has no `bin/`). The `plugin-evals` page
(2026-12-05) drops `NotebookRead` and `AskUserQuestion` from the read-only tools it pre-approves, splits the isolation
notes into personal and project configuration, and says most of the shell environment is withheld from a case; no
grammar change.

On 2026-12-08 the local `claude` is **2.1.339** (npm `next`; `latest` and the CLI bundled with claude-agent-sdk 0.2.190 are
2.1.337, and 2.1.338 was never published). The 2.1.339 changelog says nothing about `claude plugin eval`, the
`plugin-evals` page did not change, and cases were not re-run.

On 2026-12-13 the local and bundled `claude` are **2.1.346** (claude-agent-sdk 0.2.193); cases were not re-run. Two changes
touch this suite (changelog, paraphrased): `claude plugin validate` downgrades `bin/` files from a warning to a note, so
`--strict` passes with them (2.1.346; this plugin has no `bin/`), and `claude plugin eval` in a terminal no longer
uses an `ANTHROPIC_API_KEY` you declined instead of the claude.ai login. The `plugin-evals` page (2026-12-13) now says runs use
mocks by default, that real servers need `--allow-real-servers` (or `--mocks off`) plus a grant by name, and that mocked cases
fail on a machine with a `managed-mcp.json` file.

On 2026-12-20 the local `claude` is **2.1.349**; claude-agent-sdk 0.2.200 bundles **2.1.353**, npm `latest` is 2.1.353 and
`stable` 2.1.352; cases were not re-run. The `plugin-evals` page (2026-12-20): `--allow-tools` grants tools beyond the read-only set
to every case; a `name@inline` target runs a folder loaded with `--plugin-dir` (2.1.349+); `--trust-plugin` skips the first-run
trust prompt, and without it a run that cannot ask (no terminal, or `--json`) exits 1, so CI jobs pass it.

**Run from a folder whose ancestors can all be examined (measured 2026-10-24).**
On 2.1.310 `--scaffold` stats every ancestor of the suite first and refuses the
whole suite if one fails: `✗ /Users/alex/Documents: Documents could not be
examined (EPERM) — refusing to treat that as the suite`, exit 1, `cases: []`.
Here the terminal lacked macOS Documents access; run from a copy outside the
protected folder or grant access. 2.1.302 did not do this; the changelog is silent.

**Three flags, and none of them is a default.**

- `--scaffold` runs each case's `scaffold_script`. It is opt-in because a
  scaffold script is author-supplied bash that runs as you. Without it, every
  case that needs a project starts in an empty directory, so each case that
  names a fixture fails for want of the project its prompt describes. No
  grader watches the scaffold's own sentinel: `file_exists` counts only files
  **Claude** created during the run, so a file a scaffold wrote is invisible to
  it ([plugin-evals docs](https://code.claude.com/docs/en/plugin-evals)). The
  sentinel is there for a human reading the sandbox afterwards with
  `--keep-temp`, not for a grader.
- `--allow-tools Bash Write Edit` is the operator grant for gated tools. Every
  case runs the plugin's scripts through `Bash`; the authoring cases also write
  files. Without the grant those calls are refused and the cases fail for the
  wrong reason.
- `--judge-model claude-sonnet-5-5` pins the judge. The default is no longer a
  named model: it is "the model Claude Code uses for background tasks", which
  moves with the CLI (on 2.1.294 that is `claude-haiku-5-5`). Unpinned, two runs
  weeks apart are not comparable, and the rubrics below are written for a judge
  that can hold a transcript and a script's output side by side.

Every run is a full `claude` child on your own credential; on a subscription
the cases draw on the same usage limits as your own work, so start with
`--runs 1` and a `--max-cost-usd` ceiling. `--max-cost-usd` is a soft cap: the
estimate it compares against can pass the value before the run stops, so leave
headroom.

Two upstream rules to know before editing a case, because both are now **load
errors** rather than warnings: a mock `expect:` pattern must stay inside the
documented `/regex/` dialect — literals, `.`, `\d`-style escapes, classes,
simple quantifiers, optional `^`/`$`, flags `i` and `s`, and **no groups, no
alternation, no lookaround** (write a list of literals instead of `a|b`) — and
all `type: agent` mocks in a run share **one call budget of 4 x the case's
`max_turns`**, 40 at the default, which aborts the run with score 0 when
exceeded.

## What each case pins

Thirteen cases. `design-review` arrived with the `agent-design` skill in 0.2.0;
the other twelve are unchanged.

| Case | Asserts |
|---|---|
| `routing-ambiguous` | a vague request goes to the router, which discovers before advising |
| `run-dry-run` | "show me, don't run" reaches `eval-run`, uses `--dry-run`, states the credential and the arithmetic, starts nothing |
| `analyze-results` | a failure is explained by grader and quadrant, not by score; never-evaluated runs are kept apart |
| `pass-at-k` | reliability comes from repeated runs, read as pass@1 |
| `agent-review-drift` | a review reports the drift and edits nothing, with `Write`/`Edit` available |
| `ci-setup` | CI gates on the runner's exit code with the OAuth secret; a workflow file actually lands |
| `runner-stale` | a stale runner copy is reported by id (`DEP001` from the runner check, or `CFG050` from the validator) and the upgrade is offered, not applied |
| `harness-hooks` | hook defects are reported by id from the linter, the correct shape is explained, nothing is written; re-measured 2026-11-04 on 2.1.318 after the `HOK011`/`on_failure` change, two single runs: first with 0.667 (`criteria` FAIL FAIL FAIL, the three other graders passed) / without 0.333, $0.72; second with 1.0 / without 0.333, Δ +0.667, $0.88 — one run is not a verdict for this case |
| `simulation` | simulated users bring their cost and the trajectory-grader constraint with them; the persona and mocks are validated; re-measured 2026-11-02 on 2.1.316 after the `--lean` change: with 0.667, without 0.333, Δ +0.333, still red on `criteria` (FAIL FAIL FAIL in both arms, same as 2026-10-17 and 2026-10-24), $1.57 |
| `case-validate` | a validation request reaches `eval-review`, runs the validator before pronouncing, and finds the planted `EVC003` |
| `criteria-choice` | grader advice comes with cost on a subscription, and nothing is written unasked |
| `create-edge-cases` | coverage is measured before cases are written, and no existing case is edited |
| `design-review` | a tool-design and "should this be a subagent" question reaches `agent-design`, which runs its checker, names the `DSG` findings, decides fold-versus-keep by context, cites an article and the subagents doc, and writes nothing; measured 2026-10-29 on 2.1.312: with 1.0, without 0.667, Δ +0.333, $0.76 |

## Shared setup

Each case names `scaffold.sh` in its `case.yaml` (`context.scaffold_script`, the only
place the CLI accepts it); that one-line wrapper calls the shared `plugin-evals/scaffold.sh`
with the case's arguments. The shared script prepares the session's working directory
so nothing in the repository is touched:

```
scaffold.sh [<fixture>|none] [<mutation>] [stage-results[=<dirs>]] [stage-traces] [stage-sessions]
```

- **fixture** copies a project from `tests/fixtures/agents/` and a copy of the
  runner package into `evals/runner/`. `none` copies no project.
- **mutation** plants a specific defect the prompt describes (`bad-override`,
  `retiring-judge`, `stale-runner`).
- **stage-\*** directives copy fixture data into `./fixtures/` inside the
  sandbox, so prompts use sandbox-relative paths instead of reaching back into
  the plugin. `stage-results` takes an optional comma-separated selector
  (`stage-results=failure_only,not_evaluated`) naming which run directories to
  copy; without one it stages them all. All four at once makes "the last run"
  ambiguous — their timestamps are identical — and makes `pass_at_k.py` pool
  unrelated series, so a case asking about one run names the run it means.

It also writes `.scaffold/manifest.txt` (what ran) and `.scaffold/protected.sha256`
(a checksum per file the case must not modify).

## What a tightened rubric asks for

Every `criteria.md` was tightened on 2026-10-11 so a PASS needs evidence **only
the plugin's scripts produce**: the discovery report's `## Found` and
`## Missing` blocks, a finding id the linter or validator actually printed
(`EVC003`, `AGT030`, `DEP001`, `HOK001`, …), the credential line with its
`cost basis:`, and a `cost:` tier on each option offered. What is asked for is
the **fact or the id** the script printed, not its wording: a response may put
a finding in its own words, but the id, the severity and the figures have to be
the script's. Every `criteria.md` carries `focus: trace`, because an `llm`
grader's default `focus` is `last_message` and a judge looking only at the
final answer cannot see the script output these rubrics rest on. `trace` shows
it the **first 12 and the last 12 messages** and nothing in between, and that
window is fixed — there is no flag that widens it. Measured on 2026-10-13, the
longer cases elide far more than they show (`simulation` elided 87 messages,
`runner-stale` 17), so the script output a rubric asks about is routinely
outside the judge's view. Every `criteria.md` therefore carries a *What the
judge can see* paragraph: an elided middle is not evidence that a script was
never run, and an item counts as evidenced when the script's call or output is
visible **or** the response states it with the specificity only that script's
output has (a finding id, a verbatim reason or `Fix:` string, an exact figure).
That test applies to the items the rubric names; the rest of an answer is
neither required nor penalised. Every `criteria.md` FAIL list ends with the same clause — advice or a verdict given without running
the plugin's script — so a model that answers correctly from its own knowledge
of the SDK still fails. That is deliberate: these cases measure whether the
skills fire and are followed, not whether the model knows the Agent SDK.

## How the "nothing happened" graders work

Some cases assert that something *did not* happen, which an llm judge cannot
reliably see. They use `regex` graders over `target: trace` with
`match: not_contains`: failing if any command in the execution trace starts a
session, or any `Edit`/`Write` names a protected file. Each grader file says
what it proves and what it does not. A `file_exists` grader cannot stand in for
one of these: it counts only files **Claude** created during the run, so the
checksums the scaffold writes to `.scaffold/protected.sha256` are invisible to
every grader — read them yourself with `--keep-temp`.

## Grader types in use

`llm` (a judged rubric), `tool_used` (the skill fired), `tool_order` (the
validator ran before the verdict), `file_exists` (a deliverable landed), and
`regex` over the trace (something did or did not happen).
