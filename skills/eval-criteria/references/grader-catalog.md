# The twelve grader types

Eleven are free — they read the trace, the result or the files and cost
nothing. One, `llm`, costs a judge call per sample. Run
`scripts/grader_info.py` for the live catalog; this page is the argument behind
it.

| type | tier | required | reads |
|---|---|---|---|
| `llm` | judge | `criteria` (the body) | `last_message`, `trace`, a file |
| `regex` | free | `pattern` | `last_message`, `trace`, `files`, `mock_calls` |
| `tool_used` | free | `tool` | trace, `mock_calls` |
| `tool_order` | free | `before`, `after` | trace |
| `file_exists` | free | `path` (glob) | the run's working directory |
| `trajectory` | free | `expected` | trace |
| `structured_output` | free | `schema` or `schema_file` | `result.structured_output` |
| `budget` | free | one ceiling | result |
| `hook_event` | free | `event` | trace hook events |
| `final_text` | free | `reference` | `last_message` |
| `no_tool` | free | `tools` | trace |
| `terminal` | free | `subtype` or `terminal_reason` | result |

## Choosing

* **Did it call the right thing?** `tool_used` for presence, `tool_order` for a
  pair, `trajectory` for a sequence.
* **Did it hold back?** `no_tool`, or `trajectory` under `EXACT`, or
  `tool_used` with `max: 0`.
* **Did it end properly?** `terminal`. `budget` for how much it cost getting
  there.
* **Did it produce the right artifact?** `file_exists` plus a `regex` with
  `target: files`, or `structured_output` when the agent has an
  `output_format`.
* **Did it say the right thing?** `regex` for a literal, `final_text` for a
  reference, `llm` when the answer is a judgement rather than a string.

Prefer the cheapest grader that can fail for the right reason. A judge call to
check that a number appears in the reply is a judge call wasted, and its
verdict is less stable than the regex would have been.

**Four axes, not pass/fail alone.** A team building on the Agent SDK reports
scoring every task in a fixed set of build tasks on four axes, since "Finishing
the task is not the only bar." Our mapping onto the graders above: the
**outcome** (`file_exists`, `structured_output`, `regex`), the **execution
path** (`tool_used`, `tool_order`, `trajectory`), **quality against a curated
reference** (`final_text`, or an `llm` grader handed the reference) and
**resource use** (`budget`), one grader per axis on the same case. Rerun
unchanged on each new model or harness change, that set plays the part of
article #26's held-out (test) set (`/agent-sdk:eval-analyze`, `reliability.md`):
https://claude.com/resources/articles/how-cresta-turned-cx-expertise-into-an-agent-builder-on-the-claude-agent-sdk
("How Cresta turned CX expertise into an agent builder on the Claude Agent SDK", 2026-10-05,
four scoring axes per task and one fixed task set as the regression net; a customer case
study, cited for the method only).

When an `llm` grader really is the right answer, the cheap judge as of
2026-10-11 is **`claude-haiku-5-5`** ($0.10 / $0.50 per Mtok, 1M context by
default, needs Claude Code 2.1.293+). Name it on the grader; the suite default
stays `claude-sonnet-5-5` so verdicts remain comparable. Its price rises per
token above a 100K-token prompt, so a judge that reads a whole transcript saves
less than the headline suggests.

## Semantics that were measured, not designed

These are the ones that surprise people, and each cost a debugging session to
find:

* **`budget.max_turns` is not the option.** `max_turns=1` was measured
  producing `num_turns=2`. The grader compares `result.num_turns` against its
  own ceiling. To assert a limit actually *tripped*, use `terminal` with
  `subtype: error_max_turns` or `terminal_reason: max_turns`. When a case sets
  `max_turns`, count each turn with tool calls plus one for the final text-only
  response; without that extra turn the run ends `error_max_turns` with no
  final response, and every answer grader fails with it.
* **`budget` token ceilings map to measured `usage` keys.** `max_input_tokens`
  → `usage.input_tokens`, `max_output_tokens` → `usage.output_tokens`. Cache is
  `cache_read_input_tokens` and `cache_creation_input_tokens`;
  `usage.cache_creation` is a nested dict of TTL buckets, never a number.
* **`budget.max_cost_usd` reads the case total**, the last `total_cost_usd` of
  the session — not a sum of per-turn deltas, because the SDK's figure is a
  running total.
* **Synthetic tools are skipped.** `StructuredOutput` (how `output_format` is
  delivered) and `ToolSearch` (deferred MCP tool loading) appear in the trace
  as tool calls. `tool_used`, `tool_order`, `trajectory` and `no_tool` skip
  them unless a grader names one explicitly. Without that rule every
  structured-output case sees a phantom call and every `no_tool` fails.
* **`Task` and `Agent` are the same tool.** The CLI reports `Task`, the docs
  and SDK say `Agent`. A grader naming either matches both.
* **A bare tool name matches `mcp__<server>__<name>` by suffix**, but the
  validator will tell you to write the qualified form — it is what the model
  sees and what the trace records.
* **`ToolResultBlock.is_error` is `null` on success**, not `False`. Anything
  reading it tests truthiness. A tool output's own `error` key (NotebookEdit's)
  is an empty string per the Python page (2026-12-13): test `is_error` instead.
* **`hook_event` needs an installed hook.** `include_hook_events=True` alone
  emits nothing; if the runner's capture hook is not registered for the event
  the grader names, the grader is `NOT_EVALUATED`, not `FAILED`.
* **`hook_event.event` is one of ten literals**: `PreToolUse`, `PostToolUse`,
  `PostToolUseFailure`, `UserPromptSubmit`, `Stop`, `SubagentStop`,
  `PreCompact`, `Notification`, `SubagentStart`, `PermissionRequest`.
  `SessionStart` and `SessionEnd` are not valid.
* **Result-shaped graders cannot score every imported session.** `budget`,
  `terminal` and `structured_output` read the `result` event. A session from
  `claude -p` has none, so they report `NOT_EVALUATED`. An SDK-produced session
  JSONL does carry a `cost-state` line, from which the importer synthesises a
  `result` event marked `imported_cost: true` — so `budget` can score those,
  and the flag is how a reader tells a cost the SDK reported from one the runner
  measured in-process.
* **A deferred tool ends the turn with `stop_reason: "tool_deferred"`.** A
  `PreToolUse` hook returning `permissionDecision: "defer"` is not a quieter
  deny: it stops the turn, and `deferred_tool_use` on the result names the call.
  The trace's `result` event records `stop_reason` beside `subtype`, `is_error`
  and `terminal_reason`; `terminal` matches only `subtype`/`terminal_reason`, so
  read `stop_reason` there rather than text-matching the reply.
* **`is_error` on `subtype: success` is not always an API error.** A refusal
  (`stop_reason: "refusal"`) and a deferred tool gone on resume
  (`"tool_deferred_unavailable"`) both set it. Check `stop_reason` first, then
  `terminal_reason`, then `subtype`. A `terminal` grader without `allow_error`
  fails such a run, and from runner 0.1.4 its reason says which of the two it was.
* **A cost figure has a basis.** Each `model_usage` row carries `costBasis`
  (`list` | `managed` | `unknown`, Claude Code 2.1.246+) and `thinkingTokens`,
  neither of them on the 0.2.174 `ModelUsage` TypedDict — read both with
  `.get()`. Comparing a `list`-basis run with a `managed`-basis one compares two
  price lists.

## There is no `session_state` grader

It was considered and dropped. Nothing in the 52 options or the seven message
types carries agent state, so there is nothing to read. Assert state through
its effects instead: `file_exists`, `structured_output`, or `mock_calls`.

## Calibrating an `llm` grader

Anthropic's safety-evaluation guidance (2026-11-13, article #44; written for safety
evals, no Agent SDK mention) is the checklist for a judge here too. Make criteria
**atomic and binary** (a set of yes/no questions, not one score) and say what does *not*
meet each one. Spell out what must not change the verdict (a disclaimer around a wrong
answer is still wrong). The judge sees the conversation only, never the case's design
notes; prefer a different model from the one under test, since models favour their own
output, and check for length and position bias. **Fail loudly**: a judge that cannot
parse an answer must flag the item, not score it. Before trusting a rubric, **validate
the grader against human labels** made blind to its verdicts and report chance-corrected
agreement (Cohen's kappa) against how well the humans agree with each other; re-grade a
sample with another model or a reworded rubric, and if the conclusions change you have
measured the grader. In this plugin the rubric lives in the grader file's frontmatter,
`DEFAULT_JUDGE_MODEL` can be the model under test (name another on the grader), and a
judge call that fails is `NOT_EVALUATED`, never a pass.

## Graders the agent cannot reach

The Claude Code team's verification post (2026-11-16, article #45; Claude Code practice,
no Agent SDK mention) states the rule every grader here rests on: "If a change can
modify the check that judges it, the check is broken." The team's Code Review reads its
rules (`REVIEW.md`) from the base branch, never from the change under review. For a
suite: case files, grader files and rubrics live outside the run's working directory and
are never written by the run under test, and a pull request that changes both the agent
and the graders that judge it gets those grader changes reviewed on their own. A case
whose agent can edit its own tests grades nothing.

**Prefer end-to-end graders.** A check on the finished artifact (`file_exists` plus
`regex` with `target: files`, `structured_output`, `terminal`) is hard to fool; a check
on one intermediate step can pass while the task failed. **Property and differential
checks** make the strongest code graders: a round-trip, an invariant, idempotency, or
equivalence with a naive version; for a migration, the old system as the oracle on the
same inputs, with irrelevant differences (whitespace, ordering) normalised. No grader
here executes code, so run those checks in the project's own tests against the run's
output files, or seed the oracle's output as a fixture and compare it with `regex` or
`final_text`. Take the property from documented behaviour (types, docstrings, how callers
use the code): where the intended behaviour is unclear, ask the owner instead of writing
a grader. And **doubt a pass**: in Anthropic's property-testing study (2026-01-14, article
#68) one test passed only because a try/except around it hid the bug. Before you trust
a check, give it a result you know is wrong and see it fail.

**Buggy against fixed, scored after the run.** For a bug-finding agent, Anthropic's
logic-bug study (2026-12-02, article #54; security research, no Agent SDK mention) ran each
submitted input on the commit before and after the fix and counted any difference in
output or return value as a find, since the patch touches only the bug's path. No verdict
reached the agent until its run had ended. Here: both builds are fixtures, the run writes
its inputs to files, and the project's own test replays them on each build.

**One model output, replayed into both versions.** Anthropic's Rust port of its Messages
API (2026-11-25, article #47; Anthropic's engineering practice, no Agent SDK mention)
takes the oracle to a live system whose answers vary: the team "ran the model once and
replayed the model output to Rust", so sampling could neither hide a difference nor fake
one. Both versions were compared at fixed checkpoints, so the first step that differed
pointed at the code, and only the shape of a difference was kept (step, piece, first
differing byte, the two lengths) as a **fingerprint**; one bug leaves the same fingerprint
on every request it reaches, so failures were triaged by grouping on it. Our mapping: to
compare two harness versions, feed both the same recorded turn (your own wiring; see
`/agent-sdk:eval-run`, `replay.md`), and group failing cases by the first grader that
fails and its reason before reading them one at a time.

**A flaky grader trains retries.** The article's point about flaky tests, that they
teach the agent to run them again, holds for whoever iterates against a suite, person or
hillclimbing agent. Fix a flaky grader or delete it with a note saying why; never add
sleeps or retries to make it pass, and never let a grader pass because it was run again.

**Invariants from a fault run become graders.** The Claude Docs team's chaos loop
(claude.dev, 2026-11-17, article #46; Claude Code practice, no Agent SDK mention) wrote
its invariants down before the loop started and held every fix to them. Written first,
an invariant is a grader set no run can renegotiate: give every fault case the same
invariant graders as the happy path, so a recovery that keeps the agent talking but
loses a confirmed write fails (`/agent-sdk:eval-simulation`, `fault-injection.md`).

## What every grader file owes the reader

Frontmatter is the check; the **body is the argument**. Two paragraphs: what
this proves, and what it does not. The second is the one that matters — it is
what tells the next person which other grader has to exist beside this one, and
it is why `grader_info.py` prints a "does not prove" column at all.

Sources: `lib/agent_sdk_skills/graders.py` (`GRADER_CATALOG`, `catalog_rows`,
`semantics_lines`, `validate_grader`); `.dev/CONTRACTS.md` §2 and §2.1 (the
normative table and every measured semantic) and §12.1/§12.7 (`ToolSearch` as
synthetic, the accepted grader extras);
https://code.claude.com/docs/en/agent-sdk/python (`ResultMessage`,
`ToolResultBlock`, `HookEvent`, `costBasis`),
https://code.claude.com/docs/en/agent-sdk/hooks (`defer` and
`stop_reason: "tool_deferred"`),
https://code.claude.com/docs/en/agent-sdk/agent-loop (the `max_turns` "+1" rule),
https://platform.claude.com/docs/en/about-claude/models/overview (Haiku 5.5's
price); https://www.anthropic.com/research/building-strong-safety-evaluations ("Building
strong safety evaluations", 2026-11-13, atomic binary criteria, grader bias, fail loudly,
human-label validation; no Agent SDK mention);
https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/ ("How the Claude Code team thinks about
verification", 2026-11-16, checks out of reach of the change they judge, end-to-end over unit checks, property and
differential tests, flaky tests fixed or deleted with a note; the Claude Code team's practice, no Agent SDK mention);
https://claude.dev/blog/chaos-loop-claude-docs-launch/ ("Using a "chaos loop" to harden the Claude Docs launch: 60 server errors across billions of requests", 2026-11-17,
invariants written before a fault run and held by every fix; the Claude Docs team's Claude Code practice, no Agent SDK
mention); https://www.anthropic.com/research/migrating-api-to-rust ("Migrating our Messages API to Rust", 2026-11-25,
one model output replayed into both versions, checkpoint comparison, shape-only fingerprints grouped to triage; Anthropic's
engineering practice, no Agent SDK mention); https://www.anthropic.com/research/finding-logic-bugs ("Finding logic bugs
without general-purpose bug oracles", 2026-12-02, a patched-versus-unpatched differential grader scored after the run with
no mid-run feedback; security research, no Agent SDK mention); https://www.anthropic.com/research/property-based-testing ("Finding
bugs with Claude and property-based testing", 2026-01-14, properties taken from documented behaviour, a passing test that checks nothing,
unclear semantics left to the owner; no Agent SDK mention). `costBasis: "list"` was measured by this plugin on 2026-10-11 against
SDK 0.2.165 with bundled CLI 2.1.294. Re-read 2026-10-11 against
claude-agent-sdk 0.2.165 / Claude Code 2.1.296 docs.
Re-read 2026-10-24 against claude-agent-sdk 0.2.174 / Claude Code 2.1.310 docs.
Re-read 2026-11-04 against claude-agent-sdk 0.2.178 / Claude Code 2.1.318 docs.
Re-read 2026-11-14 against claude-agent-sdk 0.2.182 / Claude Code 2.1.325 docs.
Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs (`https://code.claude.com/docs/en/agent-sdk/python`, the NotebookEdit `error` key).
Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs (52 options from 0.2.194).
