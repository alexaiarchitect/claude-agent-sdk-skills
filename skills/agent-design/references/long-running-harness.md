# Long-running harnesses

An agent that works for hours does so in **sessions**, and each session starts
with no memory of the last — like engineers working in shifts. *Effective
harnesses for long-running agents* (2025-11-26) found that compaction alone does
not carry a large build across those boundaries. What does is a harness that
leaves the next session a clear, checkable state.

## Two failure modes, and the fix for each

| Failure | What happens | Harness fix (article #8) |
|---|---|---|
| doing too much at once | the session runs out of context mid-feature; the next one finds a half-built, undocumented feature | one feature per session; finish in a clean, committed state |
| declaring victory early | a later session sees progress and decides the job is done | a feature list it must read, with every item failing until tested |
| marking a feature done untested | unit tests or `curl` pass while the feature is broken for a user | end-to-end testing as a user would, with browser automation |
| time lost working out how to run the app | each session rediscovers the dev server | an `init.sh` the first session writes and every later one runs |

## Initializer and coding sessions

Article #8 uses one harness — same system prompt, same tools — and changes only
the first user prompt:

- **Initializer session**: writes `init.sh`, a progress file
  (`claude-progress.txt` in the article), an initial git commit, and a
  **feature list** that expands the spec into individual, testable features,
  each starting as failing. For the article's web-app clone that was over 200
  features.
- **Coding sessions**: one feature at a time; commit with a descriptive
  message; update the progress file; leave code that could be merged.

**Feature list in JSON, not Markdown.** The article found the model less likely
to rewrite or delete entries in a JSON file than in Markdown. Coding sessions
may flip only the `passes` field, and the prompt says plainly that removing or
editing tests is unacceptable.

**Git is the safety net.** A session can read `git log` to see what changed and
revert a bad step. Commit after each unit of work, so a run cut off midway loses nothing.

**Record what failed; test against a reference.** *Long-running Claude for scientific
computing* (2026-03-23, article #72; a multi-day Claude Code run, no Agent SDK mention)
adds two habits. The progress file lists **failed approaches and why**: without them each
new session retries the same dead ends. And the agent needs a **test oracle**, a reference
implementation, a measurable target or an existing suite, plus instructions to grow the
tests as it works. Its pipeline was tightly coupled, so one agent worked through it in
order and spawned subagents only as needed, unlike the parallel run of article #18
([subagent-decisions.md](subagent-decisions.md)).

**A progress file is not a memory note.** It serves one task and is done when the task is.
*The components of agent memory* (2026-11-06, article #30) describes notes for sessions that
have not happened yet (predictions of what a later session needs, a small top file loaded at
start, an offline pass that corrects them against the logs): [memory-design.md](memory-design.md).

**A scheduled run needs re-runs that are safe.** For an agent on a timer that writes outside
itself, *Building effective agent automations* (Martin, Avilla, 2026-10-08; a Managed Agents
example, the pattern is general) splits the progress record in two: a **bookmark per source**
(the newest item read, so a late or early run neither skips nor repeats) and a **ledger** of
what was already reported. The run checks whether its output exists, counts it as sent only on
the destination's confirmation, then updates bookmarks and ledger; when the outcome is unclear
it marks the run *maybe posted* and changes nothing else. A failed source keeps its bookmark
and is reported as unreadable, so the next run picks it up.

## The session-start routine

Every coding session begins the same way:

1. Confirm the working directory, and edit only there.
2. Read the git log and the progress file.
3. Read the feature list; pick the highest-priority feature still failing.
4. Run `init.sh`, then a basic end-to-end test **before** new work, and fix
   anything broken first — new work on a broken base makes it worse.

The article's browser tests had blind spots (native alert dialogs were invisible to its
automation), and features behind them were buggier: know what your verification cannot see.
A guard that keeps the agent off the feature list's definitions or the test files is part of
verification too: in a long unattended run register it with `on_failure="block"`
(claude-agent-sdk 0.2.177+), so a crash in the guard refuses the edit. A clock belongs in the
routine: Anthropic's 28.7-hour, 1,000-agent run (2026-11-09, article #43; no Agent SDK
mention) had the harness remind the lead 19 times how much time remained, because agents give
up on hard pieces early. Let a `PostToolUse` hook add the time left now and then, or a `Stop`
hook when the agent stops too soon. The limit must be real and large enough: a countdown too
short for the task makes the agent wrap up early (2026-12-08, article #61;
[harness-pruning.md](harness-pruning.md#show-real-limits)).

## Output the next session can use

*Building a C compiler with parallel Claudes* (2026-02-05, article #18) ran agents for two
weeks and designed the test harness for a reader with a small window and no sense of time:

- **Print little, log the rest.** A few summary lines to the console, details to a file;
  precomputed totals, not raw dumps. Every error on one line beginning `ERROR` with its
  reason, so `grep` finds it.
- **A fast, deterministic sample.** A default fast mode ran a fixed 1 % or 10 % sample of the
  tests per agent (different across agents): no hours on full runs, regressions still seen.
- **Orientation files kept current.** Each fresh container started with no context, so
  READMEs and progress files were updated often, the job of article #8's progress file.

Its caution applies to every long run: tests that pass are only as good as their coverage.

## Generator and evaluator

*Harness design for long-running apps* (2026-03-24) adds two findings:

- **Self-evaluation is lenient.** Agents praise their own mediocre work,
  especially on subjective tasks. Separate the generator from the evaluator; a
  standalone evaluator is generous at first, but tuning it to be skeptical was
  far easier than making the generator self-critical. In the article's words,
  "Out of the box, Claude is a poor QA agent" — it found real issues, then
  talked itself into approving.
- **Make subjective quality gradable.** Turn "is it good?" into named criteria
  both agents share, give each a hard threshold, and calibrate the evaluator
  with few-shot examples that carry detailed score breakdowns, which reduced
  score drift.

Its three-agent harness was a **planner** (expands a short prompt into a product spec, not into
implementation detail), a **generator** (feature by feature, git for history) and an
**evaluator** (clicks through the running app and grades against the criteria). Before each
sprint the two agreed a **sprint contract** (what "done" means and how it is checked) through
files. Copy the split and the criteria, not the rhythm: with a newer model the same author ran
the evaluator once, at the end (next section).

**Costs, as the article reports them**: a solo run of its game-maker task took 20 minutes and
$9; the full harness 6 hours and $200, with clearly better output; a later run of its updated
harness on a music app 3 h 50 min and $124.70. These are its own token costs, not estimates
for yours.

## Every component is an assumption

The same article's principle: "every component in a harness encodes an assumption about
what the model can't do on its own." Those assumptions go stale as models improve. When
the article's author moved to a newer model, he removed the sprint structure (the model
decomposed work itself), kept the planner (without it the generator under-scoped), and ran
the evaluator once at the end. That is the default here: one evaluation of finished work,
and none at all when the model does the task reliably alone. Evaluate earlier stages only
if your evals show that errors there survive to the end.

So:

- **Simplify one component at a time** and measure; cutting several at once
  hides which one was load-bearing. [harness-pruning.md](harness-pruning.md) has
  the list of usual candidates, what to keep, and the procedure.
- **Re-examine the harness when the model changes.** Strip what is no longer
  needed, add what is newly possible; for each piece ask what the harness can
  stop doing, since a compensation for an older model becomes dead weight
  (article #57, 2026-04-02).

The model-specific observations in articles #9 and #11 (which model showed "context
anxiety") are dated; current model facts come from the platform models overview.

## Oversight means being able to step in

Nobody can approve every action of a run that lasts for hours ([unattended-runs.md](unattended-runs.md)
maps what takes over each job). *Measuring AI agent autonomy in practice* (2026-02-18, article #69) found that
experienced Claude Code users approve more automatically and also interrupt more often; oversight, it argues,
is "being in a position to intervene when it matters". In an SDK agent:

- **Make the run visible** (the message stream, OpenTelemetry) and **stoppable**:
  `ClaudeSDKClient.interrupt()` exists, the one-shot `query()` has no equivalent.
- **Ask a person about the few actions that are hard to undo**, with `can_use_tool`
  ([agent-loop.md](agent-loop.md)); asking about all of them teaches people to click yes.
- **Read the agent's own stops.** A question, a missing credential or a request for
  approval shows where the task or the environment has a gap. In an unattended run, collect
  them with a [report tool](harness-pruning.md#let-the-agent-report-harness-problems).
- **Say which decisions come back to a person.** An agent that asks about everything is no
  longer autonomous; one that never asks will misread what was wanted. Name in the prompt
  what it settles itself (facts it can look up) and what it returns (preferences, intent,
  steps that are hard to undo) (*Trustworthy agents in practice*, 2026-04-09, article #75).

## The session is not the context window

*Scaling Managed Agents with stable interfaces* (2026-04-08) separates three
things one process usually holds: the **session** (an append-only log of
everything that happened), the **harness** (the loop) and the **sandbox** (where
code runs). Compaction, trimming and memory files are irreversible choices
about what to keep; a log kept outside the window lets a harness resume,
rewind or re-read without losing anything. A harness with no state of its own
can crash and restart from the log. Managed Agents is a Claude Platform
service; in the Agent SDK, the transferable parts are:

- keep the transcript outside the process: `session_store`, resume by session
  id (sessions and session-storage docs);
- archive before compaction with a `PreCompact` hook (leave it on the default
  `on_failure`: with `"block"` a timeout would block the compaction itself;
  from Claude Code 2.1.334 a callback that blocks keeps its reason, per the
  changelog);
- keep credentials out of the sandbox (`/agent-sdk:agent-deploy`).

## Always-on: inbox, timers, outbox

*Building always-on agents* (William Hu, 2026-11-13, article #48; Anthropic's architecture
guidance, no Agent SDK mention) treats being always on as an experience, not a process: the agent sleeps, wakes
for an event, does one **run** inside a session, saves what it learned and sleeps again.

- **Events go to an inbox, never straight to a run.** Webhooks, schedules and user messages
  are written to a durable table that a worker reads; "The inbox should be the source of
  truth", so an event a dead worker held is picked up by the next one.
- **One active worker per inbox** (start with one inbox per user). Dedupe on the source's
  own id, batch pending events into one run, and decide per kind whether an event that
  arrives mid-run waits for the next run, is folded into this one, or interrupts it.
- **A reply continues; anything else starts fresh.** A continuation event (the user
  answering) resumes the existing session; other events open a new one.
- **Timers write events, they never run.** Follow-ups the agent sets and recurring schedules
  live in their own store; a scheduler turns a due one into an inbox event.
- **The outbox ends a run** with a message, a decision that nothing needs sending, or a deferred
  tool call. Start quiet; tune volume with evals (`/agent-sdk:eval-criteria`, `budgets-and-efficiency.md`).

**Our mapping to the SDK.** A run is one `query()` call or one `ClaudeSDKClient` turn; a
continuation passes `resume=<session_id>`; the worker treats the run as done only after it
has drained the response, since a task notification may arrive after a result and open another
turn (headless docs, 2026-11-28). The app's memory store is its own folder or database,
separate from Claude Code auto memory, which still reaches SDK sessions unless
`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` is set (article #30; this plugin's runner sets it in
`RUN_ENV_DEFAULTS`; [memory-design.md](memory-design.md)). A deferred call in SDK terms is a
`PreToolUse` `"defer"`: `-p`/SDK runs only, one tool call in the turn, the result carries
`stop_reason: "tool_deferred"` and `deferred_tool_use`; the app resumes that session when the
answer arrives, so the inbox event that carries it is a continuation. From SDK 0.2.191 the SDK passes
`--await-initialize` itself when it resumes with the bundled CLI, so your hook is asked before the call reruns; on
0.2.190, or with `cli_path` set to another CLI (2.1.261+), add `extra_args={"await-initialize": None}` to that resume,
or an allowed call runs before your hook can refuse it. With `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` in the launch
environment (2.1.328) a resume skips the pending call instead (`/agent-sdk:agent-harness`, `hooks-catalog.md`).

**When the host goes away** (changelog 2.1.333). An SDK session whose host process has
exited stops its background commands, monitors and scheduled wakeups unless a subagent is
still running, so a worker can't use a monitor as its timer; keep timers in the app's own
store. `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` in `env` opts out. Background shell commands
have their own default limit, which `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` in `env` lengthens
(changelog 2.1.336; not on the env-vars page as of 2026-12-20). The CLI may write `keep_alive`
lines into stream-json output: the Python SDK drops unknown types, but code reading a raw
stream or a saved trace should skip them. Compaction no longer re-attaches uploaded files
and saved tool results; Claude reads them again when it needs them.

## Mapping to the Agent SDK

| Need | SDK mechanism |
|---|---|
| end a runaway session | `max_turns` (each turn with tool calls plus one for the final text-only response) and `max_budget_usd`; both are checked per turn, and the turn that reaches one ends with `error_max_turns` or `error_max_budget_usd` (agent-loop docs, 2026-12-05) |
| choose when compaction happens | `CLAUDE_CODE_AUTO_COMPACT_WINDOW` in `env` (100,000 tokens or more; no upper bound in the docs read 2026-11-21); it beats `/autocompact`, `--autocompact` and an `autoCompactWindow` setting. From Claude Code 2.1.334 the default on most 1M-context models (Sonnet 5+, Haiku 5.5, Opus 4.7+ and the Fable models) is a 400K window that compacts near 367K, rolling out, and on already with third-party providers or telemetry off; the headless page now says it too: `claude -p` and SDK sessions use the `auto` size unless a window is set (docs 2026-12-05). Set the variable to `1000000` to keep the full window. claude-agent-sdk 0.2.190 bundles 2.1.337, so the default applies there; 0.2.189 bundled 2.1.332 and kept the old one. A `compact_boundary` system message marks each compaction |
| rules that survive compaction | `CLAUDE.md` loaded through `setting_sources`, re-injected every request |
| continue a session | resume by session id, or `session_store` for transcripts kept off the host |
| separate evaluator | a second `query()` with its own prompt and read-only tools, or a subagent whose prompt is only to grade |

## In this plugin

- `design_check.py` DSG008 and `design_brief.py`'s long-running checklist.
- `/agent-sdk:agent-debug` (`failure-shapes.md`, `## stall`) diagnoses a run
  that stopped early or looped.
- `/agent-sdk:eval-criteria` for an `llm` grader as the separate evaluator;
  `/agent-sdk:agent-deploy` for hosting, session storage and sandboxing.

Sources: https://claude.dev/blog/unhobbling-agent-harnesses/ ("Unhobbling agent harnesses", 2026-12-08, a countdown that is real and large enough, one evaluation of finished work; no Agent SDK mention); https://www.anthropic.com/research/measuring-agent-autonomy ("Measuring AI agent autonomy in practice", 2026-02-18, oversight as the ability to intervene, agent-initiated stops as a signal; a usage study of Claude Code and the API, no Agent SDK mention); https://claude.com/resources/articles/harnessing-claudes-intelligence ("Agent harness design: 3 patterns for harnessing Claude's intelligence", 2026-04-02, ask what the harness can stop doing and prune compensations a newer model no longer needs; Claude API features, no Agent SDK mention); https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/ ("Safely scaling multi-agent teams with Claude Fable 5.2", 2026-11-09, time-remaining reminders, giving up early; no Agent SDK mention); https://www.anthropic.com/research/effective-harnesses-for-long-running-agents ("Effective harnesses for long-running agents", 2025-11-26, initializer and coding sessions, JSON feature list, progress file, git, one feature per session, session-start routine, end-to-end testing, the failure-mode table); https://www.anthropic.com/research/harness-design-long-running-apps ("Harness design for long-running apps", 2026-03-24, generator/evaluator split, gradable criteria, few-shot calibration, sprint contract, harness components as assumptions, reported costs and times); https://www.anthropic.com/research/managed-agents ("Scaling Managed Agents with stable interfaces", 2026-04-08, the session log outside the context window, a stateless harness); https://code.claude.com/docs/en/agent-sdk/agent-loop (read 2026-10-29, turns and budget, automatic compaction, `PreCompact`); https://code.claude.com/docs/en/env-vars (read 2026-10-29, re-read 2026-11-21, `CLAUDE_CODE_AUTO_COMPACT_WINDOW` minimum, no upper bound); https://code.claude.com/docs/en/agent-sdk/sessions (read 2026-10-29, resume); https://code.claude.com/docs/en/agent-sdk/session-storage (read 2026-10-29, `session_store`); https://www.anthropic.com/research/building-c-compiler ("Building a C compiler with parallel Claudes", 2026-02-05, small grep-friendly console output, a deterministic fast test sample, READMEs and progress files kept current). https://code.claude.com/docs/en/agent-sdk/hooks#block-the-action-when-a-callback-fails (read 2026-11-04, `on_failure` and the `PreCompact` timeout rule); https://claude.dev/blog/building-effective-agent-automations/ ("Building effective agent automations", 2026-10-08, per-source bookmarks, a reporting ledger, destination-confirmed completion and idempotent re-runs).; https://www.anthropic.com/research/components-of-agent-memory ("The components of agent memory", 2026-11-06, memory notes for later sessions as distinct from a task's progress file); https://claude.com/resources/articles/building-always-on-agents ("Building always-on agents", 2026-11-13, an event inbox as the source of truth with one active worker, dedupe and batching, continuation events, timers that only write events, an outbox that starts quiet; Anthropic's architecture guidance, no Agent SDK mention); https://code.claude.com/docs/en/headless (read 2026-11-28, a task notification can follow a result); https://code.claude.com/docs/en/model-config (read 2026-12-01, "Compaction near 400K on a 1M model": the `auto` window, the models it covers, the opt-outs and their precedence); https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.333 and 2.1.334, read 2026-12-01, background work ending with the SDK host, `keep_alive` lines, compaction without re-attached uploads, the 400K default covering `-p` and SDK runs, the `PreCompact` block reason); https://code.claude.com/docs/en/hooks#defer-a-tool-call-for-later (read 2026-11-28, `"defer"` in `-p` runs with one tool call); https://github.com/anthropics/claude-agent-sdk-python/commit/57b4e4b (released in v0.2.191, read 2026-12-13, `--await-initialize` added on a resume with the bundled CLI, not with `cli_path`); https://www.anthropic.com/research/long-running-claude ("Long-running Claude for scientific computing", 2026-03-23, a progress file that records failed approaches, a test oracle from a reference implementation, a commit per unit of work, one sequential agent for a tightly coupled pipeline; a Claude Code project, no Agent SDK mention); https://www.anthropic.com/research/trustworthy-agents ("Trustworthy agents in practice", 2026-04-09, calibrating when an agent hands a decision back; no Agent SDK mention). Written 2026-10-29 against claude-agent-sdk 0.2.174 / Claude Code 2.1.312 docs. Re-read 2026-11-14 against claude-agent-sdk 0.2.182 / Claude Code 2.1.325 docs. Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs. Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs. Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs (the headless 400K statement, per-turn caps; `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` from the 2.1.336 changelog). Re-read 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs (env-vars and model-config changed; nothing here moved). Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs (the resume flag added by the SDK from 0.2.191; `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` still absent from env-vars).
