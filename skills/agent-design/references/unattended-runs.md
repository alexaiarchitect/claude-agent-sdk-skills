# Unattended runs: what takes over when nobody watches

A person at the keyboard does five jobs without noticing: steering the work, approving risky calls, saying no,
checking the result and starting the next task. When an agent runs for hours, on a schedule or many at a time, each
job still has to happen, and it moves to the model, to the harness (the SDK options and Claude Code's own checks) or
to the environment the process runs in. *Rethinking Claude Code best practices* (2026-12-16, article #76) walks
through that move for interactive Claude Code and its cloud sessions; it never mentions the Agent SDK, so the option
names below are this plugin's mapping. *Loop engineering: Getting started with loops* (2026-06-30, article #81) adds
how each kind of loop starts and stops. Read this page before an agent first runs without a person, and again when
you add a schedule or run several agents at once.

## The jobs a person used to do

| Job | Who takes it over | In an SDK agent |
|---|---|---|
| Steering | the model, given the goal and what "done" means | `system_prompt`, CLAUDE.md through `setting_sources`, `skills` ([Steering](#steering)) |
| Approving | a rule, or auto mode's classifier | `allowed_tools`, `permission_mode` ([below](#approving-and-saying-no)) |
| Saying no | deny rules and the environment, never the prompt | `disallowed_tools` with scoped rules, `sandbox`, a container or VM |
| Checking | pass/fail checks the harness runs, then CI and a fresh reviewer | a `Stop` hook, CI on the change, a reviewer in `agents` or a second `query()` ([Checking](#checking)) |
| Starting work | your scheduler, an event handler or an orchestrating agent | your own code calling `query()` ([Starting work](#starting-work)) |

The split is about certainty. What the model does is likely; what a rule, the operating system or CI does happens
every time. Decide by the cost of one mistake. The article's test is a single question, "if Claude gets this wrong
once, can you take it back?": a wrong edit can be reverted and can stay with the model; a lost secret or a published
package cannot, and needs a rule.

## Steering

Newer models need less telling. Before the first unattended run, cut what the agent would not miss (tours of the code,
"think hard", capitals, step lists for work whose order is free, fixes for an older model's mistakes) with the
procedure in [harness-pruning.md](harness-pruning.md). Keep three things: facts the code does not show (the test
command, a dependency nothing references), each rule with its reason, and a definition of done the agent can check
itself.

A rule that must hold does not belong in prose. Over a long run it can be summarised away at compaction, and a limit
given in conversation ("don't push yet") goes with it. Enforce it with a deny rule, a hook or CI, and keep one plain
sentence in the prompt so the agent knows why a call was refused. *The path to an AI-native SDLC: where and how to
start* (2026-12-17, article #78) gives the order for a new team policy: write it as a skill first, and move it into a
hook once it is a rule with no exceptions.

## Approving and saying no

The SDK checks every call in a fixed order: hooks, deny rules, ask rules, the permission mode, allow rules, then
`can_use_tool` ([permission-model.md](../../agent-harness/references/permission-model.md)). Three consequences for a
run nobody watches:

1. **Deny rules win.** A call matching `disallowed_tools` is refused before any classifier or callback sees it, in
   every mode. Give each irreversible action a rule, and protect the files that decide what passes:

   ```python
   disallowed_tools=[
       "Read(/.env)", "Read(/.env.*)",
       "Bash(git reset --hard*)", "Bash(git clean *)", "Bash(npm publish *)",
       "Edit(/tests/acceptance/**)", "Edit(/.claude/**)", "Edit(/scripts/check.sh)",
   ]
   ```

   `Edit(...)` covers `Write` too, and `/` anchors at the working directory. A `Bash(...)` rule compares command text
   only, so `sh -c '…'` or another flag order is a different string and falls through. A `Read` rule stops the file
   tools and commands that name the file, not a script that opens it.
2. **Old allow rules still approve.** Rules saved during interactive work load with `setting_sources`. Auto mode drops
   very broad ones such as `Bash(*)`, but a specific one like `Bash(git push *)` also lets `git push --force` through
   without the classifier (article #76). Prune them, or pass `setting_sources=[]` and give the run its rules in code.
3. **Nobody answers a prompt.** A call that needs approval is denied in `default` and in `dontAsk`. Run with `dontAsk`
   and explicit `allowed_tools`, or with `auto` only where its server-side check reaches the session; the dates and
   minimum versions are in permission-model.md.

Rules see a command, not what it does: a test run that loads a compromised dependency is just `npm test` to every rule
and to the classifier. Limit the process instead.

- `sandbox` with `enabled`, `failIfUnavailable` true and `allowUnsandboxedCommands`, `autoAllowBashIfSandboxed` false,
  plus `credentials.envVars` for each token: Bash and what it starts stay inside the file and network limits, the run
  will not start without the sandbox, a failed command cannot be retried outside it, sandboxed Bash still meets the
  rules, and the listed tokens are stripped. Keep the file and network limits together: either alone leaves a way out
  (2025-10-20, article #13). File tools, MCP servers and hooks run outside it, and the sandboxing page says Bash sandboxing is not a security boundary.
- The boundary is the machine: a container or VM with a fresh checkout, no secrets on disk, egress only to the hosts
  the task needs, and keys with the smallest scope
  ([secure-deployment.md](../../agent-deploy/references/secure-deployment.md)). What leaves it (a push, a message, a
  deploy) matters most; protect the default branch, because the agent pushes as you.

## Checking

The same prompt can produce several reasonable-looking results, some wrong. Checks that pass or fail separate them.

- **Tests first.** Have the agent write acceptance tests before the change and read them yourself: they are shorter
  than the diff. End-to-end, property and differential tests (old and new code on the same inputs) are harder to fool
  than unit tests. Then deny edits to them (above).
- **A check the agent must pass before it stops.** A `Stop` hook runs it and sends the agent back with the failure:

  ```python
  import asyncio, subprocess
  from claude_agent_sdk import ClaudeAgentOptions, HookMatcher
  tries = 0
  async def run_checks(input_data, tool_use_id, context):
      global tries
      done = await asyncio.to_thread(
          subprocess.run, ["bash", "scripts/check.sh"], capture_output=True, text=True)
      if done.returncode == 0 or tries >= 3:
          return {}  # passed, or gave up: CI runs the checks again
      tries += 1
      return {"decision": "block", "reason": "check.sh failed:\n" + (done.stdout + done.stderr)[-6000:]}

  options = ClaudeAgentOptions(hooks={"Stop": [HookMatcher(hooks=[run_checks], timeout=300)]})
  ```

  A callback's timeout defaults to 600 seconds per the SDK hooks page (2026-12-20; the comment on `HookMatcher.timeout`
  still says 60), and a timed-out `Stop` callback counts as no decision, so the agent stops: set `timeout` explicitly
  or move slow checks to CI. The try cap keeps a check that can never pass from running all
  night, at the price of letting failing work through. A command hook from a settings file instead exits 2 with the
  failure on stderr; exit 1, which test runners return, reads as a broken hook and the agent simply ends
  ([hooks-catalog.md](../../agent-harness/references/hooks-catalog.md)).
- **A fresh reviewer.** One that did not write the code finds the problems, the writing agent fixes them, and rules
  written beforehand decide the merge. Use a separate `query()` given only the task and the diff, or an `agents` entry
  with read-only `tools`. Tell it what failure means here, ask for a file and line as evidence, cap style notes and
  rounds: the article reports an overnight PR that went through more than fifty review-and-fix rounds.

## Loop kinds and their stop rules

Article #81 sorts loops by what starts them and what ends them:

| Loop | Starts on | Ends when | Bound usage by | SDK equivalent |
|---|---|---|---|---|
| Turn-based | a prompt | the model judges it is done or needs input | a precise prompt, a verification skill | one `query()`; `max_turns` as a backstop; `skills` |
| Goal | a prompt with a checkable condition | the condition holds, or N tries | a try cap | a `Stop` hook as above; `max_turns`, `max_budget_usd` |
| Time | an interval | cancelled, or the watched work is finished | a longer interval, or events instead | your scheduler calling `query()` per firing |
| Proactive | an event or schedule, no person | each task at its goal; the routine when switched off | a small `model` for routine items | an event handler calling `query()`, `model` per task |

`/goal`, `/loop` and `/schedule` are interactive Claude Code commands; the hooks page describes `/goal` as a
session-scoped, prompt-based `Stop` hook. In the SDK you write that hook yourself. A deterministic condition (tests
passing, a score over a threshold) ends a loop more reliably than a judged one. Pilot a large fan-out on a small
slice, move deterministic steps into scripts, and match an interval to how often the watched thing changes.
`max_budget_usd` ends a run with `error_max_budget_usd`; for `max_turns` see [agent-loop.md](agent-loop.md). To pick a
hook's event by its job (repeat a step, enforce a rule, add context), see hooks-catalog.md; *Claude Code power user
customization: How to configure hooks* (2025-12-11, article #80) frames hooks that way, though its event list predates
the current hooks page.

## Starting work

- **From a schedule or an event**: the SDK has no scheduler. A cron job or a queue worker calls `query()` once per
  item, each with its own checkout (a worktree or a container), so concurrent runs never share a folder. Use `resume=`
  only when an item continues earlier work.
- **From an orchestrator**: one agent splits the work, starts a run per task and reads back reports, not every step.
  Have it propose the runs and wait for a go-ahead before fanning out. A concurrency limit written in its prompt is
  only a request; in your dispatcher it is a semaphore.
- **What a started run inherits is what you pass.** A repository's deny rules and hooks load only with `"project"` in
  `setting_sources`, and a checkout you do not trust can run its own hooks that way
  ([context-and-settings.md](../../agent-harness/references/context-and-settings.md)). Pass the guards in code
  (`disallowed_tools`, `hooks`, `sandbox`) so every run has them, whatever the checkout holds.

## What still needs a person

- **Merging and deploying.** Branch rules decide: the CI job required under its name, code owners reviewing the files
  that decide what passes, no admin bypass, and deploy keys usable only from the default branch.
- **An action that cannot be undone.** Deny it, or defer it: a `PreToolUse` hook that returns `"defer"` ends the turn
  with `stop_reason` `"tool_deferred"`, and the run resumes after someone approves (hooks-catalog.md).
- **A broken environment.** Give the agent a tool to report it and tell it to stop and say what blocks it rather than
  work around it ([harness-pruning.md](harness-pruning.md#let-the-agent-report-harness-problems)).
- **The next hand-off.** Where runs still stall or wait for you is the next job to move.

## In this plugin

- `/agent-sdk:agent-harness` writes the hooks and permission options; `permission-model.md` and `hooks-catalog.md`
  hold the details.
- `/agent-sdk:eval-ci` runs the same checks on every change in CI, whatever the session did on the way
  ([workflows.md](../../eval-ci/references/workflows.md)).
- `/agent-sdk:agent-deploy` (`secure-deployment.md`) for the container, egress and keys.

Sources: https://claude.dev/blog/rethinking-claude-code-best-practices/ ("Rethinking Claude Code best practices", 2026-12-16, who takes over steering, approving, saying no, checking and starting work, the reversibility test, old allow rules that skip the classifier, Bash rules that match text only, the sandbox settings, a `Stop` check that exits 2 with a try cap, tests written first, CI and a fresh reviewer with capped rounds; written for interactive Claude Code and its cloud sessions, its ready-made prompts are not followed, no Agent SDK mention); https://claude.com/resources/articles/getting-started-with-loops ("Loop engineering: Getting started with loops", 2026-06-30, four loop kinds by trigger, stop condition and usage control; `/goal`, `/loop` and `/schedule` are Claude Code commands, no Agent SDK mention); https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start ("The path to an AI-native SDLC: where and how to start", 2026-12-17, a policy as a skill first and a hook for a rule with no exceptions; method only); https://claude.com/resources/articles/how-to-configure-hooks ("Claude Code power user customization: How to configure hooks", 2025-12-11, choosing a hook event by its job; its event list predates the current hooks page); https://code.claude.com/docs/en/agent-sdk/permissions (read 2026-12-20, the evaluation order, path rules in `disallowed_tools`, `Edit` covering `Write`); https://code.claude.com/docs/en/permission-modes (read 2026-12-20, broad allow rules dropped in auto mode and narrow ones kept, `-p` and SDK runs denied without an approver); https://www.anthropic.com/research/claude-code-sandboxing ("Making Claude Code safer with sandboxing", 2025-10-20, file and network isolation needed together); https://code.claude.com/docs/en/sandboxing (read 2026-12-20, not a security boundary, hooks and MCP servers outside it); https://code.claude.com/docs/en/hooks (read 2026-12-20, exit 2 against other exit codes, a missing-script stderr, `/goal` as a prompt-based `Stop` hook); https://code.claude.com/docs/en/agent-sdk/hooks (read 2026-12-20, `"defer"` and `tool_deferred`, a timed-out `Stop` callback); `claude-agent-sdk` 0.2.200 `types.py` (`HookMatcher.timeout` at `types.py:901-902`, whose comment says 60 while the hooks page says 600, `StopHookInput.stop_hook_active`, `SandboxSettings` keys at `types.py:1368`). Written 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs.
