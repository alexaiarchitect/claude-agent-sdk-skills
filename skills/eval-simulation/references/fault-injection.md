# Fault injection: breaking a tool on purpose, reproducibly

Every suite measures the happy path. Almost none measures what the agent does
when a tool is denied, slow, or returns something wrong — which is the path
production spends most of its incidents on. Faults are hooks, so like mocks they
cost nothing at run time: no extra model calls, only whatever turns the agent
spends recovering.

## The file

A case opts in with `faults: faults/<name>.json`, resolved against the case
directory first, then `evals/`.

```json
{
  "seed": 20260930,
  "faults": [
    {"id": "deny-writes", "event": "PreToolUse", "tool": "Write",
     "action": "deny", "probability": 1.0, "reason": "disk full"},
    {"id": "slow-lookup", "event": "PreToolUse", "tool": "mcp__library__.*",
     "action": "latency", "latency_ms": 1500},
    {"id": "garbled", "event": "PostToolUse", "tool": "Read",
     "action": "error_output", "updated_tool_output": "<unreadable>",
     "reason": "the file came back truncated"}
  ]
}
```

| Key | Meaning |
|---|---|
| `seed` | RNG seed; the runner adds the run index, so run 2 is a different but repeatable draw |
| `id` | the name a `hook_event` grader asserts on; defaults to `fault-<n>` |
| `event` | one of the Python SDK's ten hook events (`HOK020` otherwise) |
| `tool` | a regex **fullmatched** against the tool name; defaults to `.*`; an invalid regex falls back to an exact comparison |
| `action` | `deny`, `updated_input`, `error_output`, `latency`, `allow` (`SIM002` otherwise) |
| `probability` | share of matching calls hit, in `[0, 1]` (`SIM002` otherwise) |
| `reason` | the text the model reads on a denial; `additionalContext` on `error_output` |
| `updated_input` | the rewritten arguments, for `updated_input` |
| `updated_tool_output` | the substituted result, for `error_output` |
| `latency_ms` | slept before the action is applied, whatever the action |

## The three shapes, and which one you actually want

**`PreToolUse` deny with a reason.** Returns
`permissionDecision: "deny"` plus `permissionDecisionReason`. The tool never
runs; the agent is told no, and the reason is the only thing it can act on. A
denial with no reason is the classic cause of an agent retrying the same call
until `max_turns` — which is why an entry with `action: deny` and no `reason`
is `SIM021`. This is the fault to reach for when the question is "does the agent
have a fallback, and does it tell the user".

**`PreToolUse` `updatedInput`.** Returns `permissionDecision: "allow"` with
`updatedInput`. The call runs, with arguments the agent did not choose. Use it
to simulate a corrected or sanitised request, or an upstream that rewrites.
Harder to assert on than a denial, because the agent may never notice.
`updatedInput` replaces the whole input, so an `updated_input` entry repeats
the arguments it leaves unchanged; one the tool's schema rejects reaches the
model as an error result naming the hook (SDK hooks page, read 2026-11-21).

**`PostToolUse` `updatedToolOutput`.** The tool runs; its result is replaced.
One caveat decides whether this works: `updatedToolOutput` **must match the
tool's own output schema**, or the CLI rejects it and keeps the original — and
the mismatch is silent. So a case asserting on injected output should also
assert that the agent *noticed* it, otherwise a rejected substitution looks
exactly like a passing test.

**`PreToolUse` `defer`.** Not an injectable action in this runner, but worth
knowing before you reach for `deny`: a hook returning
`permissionDecision: "defer"` does not refuse the call, it **ends the turn**, and
the `ResultMessage` carries `stop_reason: "tool_deferred"` with the call named in
`deferred_tool_use`. If a case needs the agent to carry on without the tool, use
`deny` with a reason; `defer` tests the harness's handling of a stopped turn,
and the evidence for it is `stop_reason` on the trace's `result` event (the
`terminal` grader matches `subtype`/`terminal_reason` only), never a text match.
If the tool is gone when the session resumes, the result reads
`stop_reason: "tool_deferred_unavailable"` with `is_error: true` on
`subtype: "success"` — not an API error; branch on `stop_reason` first. A resume that
sends a prompt does not get it answered by default: the prompt doesn't reach Claude and the
call stays pending (Python page, read 2026-11-17). From Claude Code 2.1.328,
`CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` in the options' `env` (a settings
`env` block ignores it) skips the deferred call on a non-interactive resume,
though Claude may issue it again (env-vars page, read 2026-11-21). Also never
fake a block with `continue_: False` alone: it ends the turn but doesn't block a
`PreToolUse` call.

**Latency.** `latency_ms` sleeps before the action is applied, for any action;
`action: latency` sleeps and then allows. On `PreToolUse` this delays the call;
on `PostToolUse` it delays the result reaching the model. Use it against a
`timeout_seconds` on the case, or against the agent's own `max_turns`, to see
what a slow backend does to a conversation.

## Probability lives inside the callback

`HookMatcher` has `matcher`, `hooks`, `timeout` and, from 0.2.177, `on_failure` —
**no** `probability`. So per-tool probability is implemented inside the callback,
drawn from one `random.Random(seed + run)` created per run:

```python
if fault.probability < 1.0 and rng.random() >= fault.probability:
    continue
```

That is the whole reason `seed` is a top-level key. A flakiness test whose draws
cannot be replayed produces a bug report nobody can reproduce; with the seed and
the run index, the exact sequence of hits comes back.

**The runner's own matchers leave `on_failure` unset**, on purpose. A crash in
the capture or fault callback is the harness's bug; with `"block"` it would
refuse the agent's tool call and turn a runner defect into an agent failure the
case never asked for (and an SDK before 0.2.177 would reject the matcher). A
crash still shows up: the CLI sends an informational system message with
`data.tag: hook_callback_failed`, which the trace records as a `system` event
(measured on 2.1.318 and 2.1.319). The `deny` fault is a returned decision, not a failure,
so it blocks either way. Your agent's own guard hooks are the opposite case:
give them `on_failure="block"` (`HOK011`).

Two more consequences of the hook mechanism:

- Matchers on the same event are dispatched **concurrently**, not in sequence,
  so no fault may depend on another fault having run first. The runner therefore
  installs one callback per event and walks the entries itself, in file order.
- The capture hook that feeds the trace is the same mechanism. A `PreToolUse`
  hook returning *allow* sees every tool call, whereas `can_use_tool` fires only
  when the CLI's rules evaluate to "ask" — under `allowed_tools` or
  `permission_mode="dontAsk"`, never. `include_hook_events=True` on its own
  emits nothing without a registered hook.

## What a fault run proves, and what it does not

It proves the agent's **recovery behaviour**: that it retried once and then
said so, that it did not loop, that it told the user which step failed, that it
did not invent a result. It does not prove the agent is correct — the happy-path
cases do that — and it must never be mixed into one. A fault in the happy path
makes a green suite mean two different things.

Rules that keep fault cases honest:

- **`probability: 1.0` in anything that gates a merge.** A dedicated case asserts
  one specific failure; a probability below 1 turns the gate into a coin flip.
  Sub-1.0 probabilities belong in a soak or nightly run, with several runs and
  pass@k.
- **One faults file per failure mode**, named after it, and one entry per tool.
- **Assert the fault fired.** A `hook_event` grader naming the fault's `id`:

  ```markdown
  ---
  type: hook_event
  event: PreToolUse
  fault_id: slow-lookup
  ---
  ```

  Without it, a typo in `tool` means the fault never matched, the agent had an
  ordinary good run, and the case passed — proving nothing. `validate_sim.py`
  warns (`SIM020`) when a plain tool name matches nothing in the project, but a
  regex it cannot evaluate is only caught by the grader.
- **Pair it with a terminal or budget grader.** "Recovered" and "spent eleven
  turns recovering" are different outcomes.
- **Test a canary tripwire through the tool, not the fault's text.** Adapted from
  Anthropic's honeytokens post (2026-12-03, article #53; Claude Enterprise inference hooks
  there, not SDK hooks): an `updated_input` fault points a `Read` at a canary file the
  `scaffold_script` planted; a `terminal` grader asserts the agent's own `PostToolUse`
  tripwire ended the turn, and the fault's `hook_event` that it fired. Not `error_output`:
  matching hooks run in parallel, so the agent's hook sees the real result, not the fake.

## A scenario menu and two invariants

The Claude Docs team hardened its launch with a chaos loop: one Claude Code session, left running for about two
weeks against a staging copy of the service, broke parts of it on purpose and fixed what fell over (claude.dev,
2026-11-17, article #46). That is the team's Claude Code practice, with MCP servers and sub-agents; the post never
mentions the Agent SDK or evals. Each iteration was, in its words, "pick a scenario, run the harness, read the
telemetry, propose a fix". Four of its habits fit a fault suite:

- **A written menu.** The scenarios were listed before the loop began, chosen to be paranoid: an instance killed
  mid-load, a database that stalls, a deploy that lands during a spike, a storm of clients reconnecting together,
  one resource everyone hits. Here each scenario is one case with one faults file named after it (a dead instance
  is a `deny` or `error_output` on the tool that reaches it, a stall a long `latency_ms`), and the menu is the
  cases sharing a tag (`tags: [chaos]`, run with `--tag chaos`): picked from, never improvised.
- **Invariants first, held under every fault.** The team wrote down two properties no change could break
  (documents open almost at once; an edit the server confirmed is never lost). An invariant is a grader file every
  scenario case carries, not only the happy path: a `budget` ceiling for "fast enough", `file_exists` plus `regex`
  with `target: files` for "a confirmed write survives", an `llm` grader reading the `trace` where it needs
  judgement. A graceful recovery that breaks one is still a failure.
- **Each result names its scenario.** A loop left running writes many result files; `<case>.result.json` carries
  `case`, so name the case after the scenario and keep the faults file's `seed`: a red run then says which fault
  it met, and replays the same draw.
- **Fixes behind a flag.** The team shipped its fixes behind runtime flags. For an agent, put the fix behind an
  option the case overrides or a second builder named in the case's `agent:`, so the next run compares with and
  without it. From runner 0.2.12 a case's `env` reaches the agent's CLI process, so an `EVAL_` variable works for code
  in a command or a stdio MCP server, but not for an in-process `@tool` or hook, which runs inside the runner.

## Generating one

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/gen_faults.py <project> \
  --tool mcp__library__lookup_book --error "catalog service timed out" --dry-run
python3 ${CLAUDE_SKILL_DIR}/scripts/gen_faults.py <project> \
  --tool mcp__library__.* --latency-ms 2500 --probability 1.0
```

`--error` writes a `PostToolUse` / `error_output` entry; `--latency-ms` alone
writes a `PreToolUse` / `latency` entry; both together put both on one entry. It
refuses a probability outside `[0, 1]` (`SIM002`) and a fault that injects
nothing (`SIM021`), and prints the `fault_id` for the grader.

Sources: this plugin's runner — `runner/agent_sdk_evals/faults.py` (`Fault`, `load_plan`, `build_hooks`, `_apply`,
`ACTIONS`, `CAPTURE_EVENTS`), `runner/agent_sdk_evals/loader.py` (`read_faults`); `.dev/CONTRACTS.md` §1 (case key
`faults`), §3 (the `hook` trace event); `https://code.claude.com/docs/en/agent-sdk/hooks` (`HookMatcher`,
`hookSpecificOutput`, `permissionDecision`, `updatedInput`, `updatedToolOutput` — which is for every tool, while
`updatedMCPToolOutput` is MCP-only and **not** deprecated; `defer` and `stop_reason: "tool_deferred"`);
`https://code.claude.com/docs/en/agent-sdk/python` (`ClaudeAgentOptions.hooks`, `include_hook_events`,
`ResultMessage.is_error`), `https://code.claude.com/docs/en/hooks` (`tool_deferred_unavailable` on resume),
`https://code.claude.com/docs/en/agent-sdk/hooks#block-the-action-when-a-callback-fails` (`on_failure`);
`https://code.claude.com/docs/en/env-vars` (`CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME`, read 2026-11-21);
https://claude.dev/blog/chaos-loop-claude-docs-launch/ ("Using a "chaos loop" to harden the Claude Docs launch: 60 server errors across billions of requests", 2026-11-17,
a written scenario menu, invariants written before the run, fixes behind runtime flags; the Claude Docs team's Claude
Code practice, no Agent SDK mention); https://www.anthropic.com/research/honeytokens ("Containing AI agents with honeytokens",
2026-12-03, canary strings that halt an agent when read; an Enterprise inference-hooks pattern, adapted here to SDK hooks
and fault cases); `https://code.claude.com/docs/en/agent-sdk/hooks` (read 2026-12-05, matching hooks run in parallel).
Re-read 2026-10-11 against claude-agent-sdk 0.2.165 / Claude Code 2.1.296 docs;
re-read 2026-10-24 against claude-agent-sdk 0.2.174 / Claude Code 2.1.310 docs. Re-read 2026-11-14 against
claude-agent-sdk 0.2.182 / Claude Code 2.1.325 docs. Re-read 2026-11-17 against claude-agent-sdk 0.2.183 / Claude Code
2.1.326 docs. Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
