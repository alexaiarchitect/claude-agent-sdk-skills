# Triage: from a symptom to a layer

A misbehaving agent shows one of a few shapes, and each shape points at a
layer. Triage is deciding which layer before touching anything, and the
evidence is a trace, not a memory of what it "usually does".

## Step 0 — rule out the evaluation

Before blaming the agent, check the case: a `trajectory` grader with `EXACT`
where the prompt allows a lookup first; a `regex` on wording; a `no_tool`
naming the wrong `mcp__server__tool`; a `budget` ceiling below the measured
mean. `/agent-sdk:eval-review` finds most of these for free. A case that
failed only after a grader change is a grader problem until proven otherwise.

## Step 1 — read what already exists (free)

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/analyze_trace.py --trace evals/results/<ts>/<case>.1.trace.jsonl --case-dir evals/<case>
python3 ${CLAUDE_SKILL_DIR}/scripts/analyze_trace.py --session ~/.claude/projects/<dir>/<id>.jsonl
```

The script names the failure shape, the first divergence from the expected
trajectory when the case has one, the tool errors, the terminal reason, the
rate-limit state and the cost. Read that before deciding anything.

## Step 2 — establish deterministic or stochastic (spends)

One failing run is one sample. Ask the user before re-running:
`/agent-sdk:eval-run --case <name> --runs 5` starts five sessions. If every
run fails the same way, the cause is in the prompt, the tools or the options
and a fix is testable. If some pass, the case is flaky, the fix is about
robustness (tool descriptions, ordering rules, a `fallback_model`), and the
measure of success is pass@1 going up, not one green run.

## Step 3 — assign the layer

| Evidence | Layer | Typical fix |
|---|---|---|
| the right tools were available but the wrong one was called, or in the wrong order | system prompt | ordering and refusal rules; name the tool to use first |
| a tool was called with wrong arguments, then everything downstream went wrong | tool description or schema | tighten the parameter description; validate in the tool and return an error the model can act on |
| a tool result was an error and the agent kept going as if it were not | prompt + tool | say what to do on error; make errors unmistakable (`is_error`) |
| the same call repeated, or A-B-A-B | prompt, `max_turns` | tell the agent when to stop; cap turns; return progress in tool results |
| no tool call and no answer (stall) | options or permissions | a denied permission the agent could not see; `permission_mode`, `allowed_tools`; check `permission_denials` in the result |
| a `system`/`permission_denied` event and a tool result saying `you haven't granted it yet`, in a `-p`/SDK run with no `can_use_tool` | options | nobody could answer, so the call was denied (measured 2.1.332): pre-approve it, pass `can_use_tool`, or use `dontAsk`; see "Denied with nobody to ask" in `failure-shapes.md` |
| an unknown tool name | MCP wiring | the server name in `mcp_servers` versus the `mcp__server__tool` the prompt mentions; a mock named differently |
| ended by `max_turns` or `max_budget_usd` | budget or a loop | raise the cap only after ruling out a loop |
| `NOT_EVALUATED` with a `rejected` rate limit or 429 | quota | wait for `resets_at`; nothing to fix in the agent |
| passes with `setting_sources` loaded, fails isolated | context | the agent depended on the developer's `CLAUDE.md` or settings; put the instruction in the system prompt |
| many cases drop at once with no change of yours, and the gap follows the CLI build | harness (CLI or SDK upgrade) | pin the build, set `effort` explicitly; see "harness regression" in `failure-shapes.md` |
| the agent reached a host, form or credential the case never named | prompt + permissions | state scope and forbidden actions, enforce them in tools or hooks; see "persistence around a restriction" in `failure-shapes.md` |
| a call the guard hook should have refused ran, after a `hook_callback_failed` system event | harness (hook wiring) | `on_failure="block"` on the guard's `HookMatcher` (0.2.177+); see "guard failed open" in `failure-shapes.md` |
| a deferred call ran on resume and the `PreToolUse` hook never saw it | harness (SDK 0.2.190, or a `cli_path` CLI) | upgrade to 0.2.191+, which adds `--await-initialize` with the bundled CLI; otherwise resume with `extra_args={"await-initialize": None}`; see "tool_deferred" in `failure-shapes.md` (measured 2026-12-08) |
| the result answers another message, or its `user_message_uuids` lacks the prompt's `uuid` | harness (how the client reads) | keep reading past injected turns' results; match by uuid (0.2.183+); see "result for another prompt" in `failure-shapes.md` |
| `CLIJSONDecodeError … exceeded maximum buffer size`, `Prompt stream failed; closing stdin`, or an image the model says it could not process | harness (transport) | raise `max_buffer_size`, fix the prompt generator, give each image block a `source`; see "transport stops" in `failure-shapes.md` |
| a message Claude Code printed: `returned updatedInput that…`, `Classifier unavailable`, `Warning: this sign-in`, `…not supported in restricted mode`, a timeout naming a variable | the layer the message names | see "messages Claude Code prints" in `failure-shapes.md` (errors page, 2026-11-21) |
| a `-p` run that exits 1 on a full disk, or ends up to 30 s after its result | harness (CLI 2.1.330 / 2.1.328) | free the disk; treat the late exit as plugin fetching, not a hang |
| another turn after the result (a task notification started it), or a retry loop that stops on a spend limit | harness / quota | find results by type and uuid; the watchdog stops on spend limits and `CLAUDE_CODE_MAX_RETRIES` caps at 15 (docs 2026-11-28) |
| every request fails on a `claude-sonnet-4-5…` model (`There's an issue with the selected model`, 404) | options | Sonnet 4.5 retired 2026-11-30 except on Amazon Bedrock: move to `claude-sonnet-5-5` |
| a background command, monitor or wakeup stopped when the SDK host exited, or check-ins (`Background command "<description>" is still running`) keep adding turns | harness (CLI 2.1.333) | keep the host alive or set `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`; stop an unwanted command from `/tasks` |
| compaction near 367K tokens on a 1M model | harness (CLI 2.1.334) | the new 400K `auto` window; set `CLAUDE_CODE_AUTO_COMPACT_WINDOW` if the run needs 1M (`agent-harness/references/context-and-settings.md`) |
| a `success` result with `is_error: true` (and `-p` exit 1) in an `auto` run | harness / permissions (CLI 2.1.337) | auto mode's check could not run for an action; behind a gateway, have it pass the server's check through; otherwise run `dontAsk` with explicit allow rules, or set `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` (a `dontAsk` denial leaves `is_error` false, measured 2026-12-05) |
| `<hook name> hook failed`, `Could not compact`, `Nothing reads the output any more`, `Not logged in · Run /status for details` | the layer the message names | see "messages Claude Code prints" in `failure-shapes.md` (docs 2026-12-05) |
| a sandboxed `aws`, `gcloud` or SSH-signed commit says you aren't logged in, or a `-p` run exits 1 when a skill's prompt can't be built | permissions / harness (CLI 2.1.341 / 2.1.346) | allow the credential path with `sandbox.filesystem.allowRead`; fix the skill's shell line; see "messages Claude Code prints" and "Exit codes and timing" in `failure-shapes.md` |
| `anyio.ClosedResourceError` after `disconnect()` inside a `receive_response()` loop | harness (SDK 0.2.193 and earlier) | leave the loop first, or upgrade: from 0.2.194 the loop ends and unread messages are dropped (`failure-shapes.md`, "transport stops") |
| a `success` result with `is_error: true` whose `result` is an error text (a refused sign-in, a rate limit), or no result at all | credentials / quota, not the agent | read `is_error` before `result`; the text names the cause (agent-loop and headless pages, 2026-12-20; `failure-shapes.md`) |

## Step 4 — close the loop

Fix in the layer named, write the failing trace into a regression case
(`/agent-sdk:eval-create`'s `trace_to_case.py`), re-run that case, then the
full `pr` tier. A fix that is not pinned by a case will be undone by the next
prompt edit.

---

Sources: this plugin's `lib/agent_sdk_skills/trajectory.py` (signatures) and
`skills/agent-debug/scripts/analyze_trace.py`; permission behaviour per
`https://code.claude.com/docs/en/agent-sdk/permissions`; turn and budget caps
per `https://code.claude.com/docs/en/agent-sdk/agent-loop`; the three hand-read
shapes per `failure-shapes.md`. Re-read 2026-11-04 against claude-agent-sdk
0.2.178 / Claude Code 2.1.318 docs. The two transport rows per
`https://code.claude.com/docs/en/agent-sdk/troubleshooting` (read 2026-11-17).
<https://code.claude.com/docs/en/errors> ("Error reference", 2026-11-28, the message rows, retry cap and watchdog),
<https://code.claude.com/docs/en/headless> (2026-11-28, a turn after a result); the default-mode denial measured 2026-11-28;
<https://code.claude.com/docs/en/env-vars> and `errors` (2026-12-05, unchecked actions, the new message rows) and the
`dontAsk` probe measured 2026-12-05; `auto-mode-classifier-billing` (2026-12-08, the gateway fix) and the deferred-resume probe
measured 2026-12-08; the 2.1.341 and 2.1.346 changelog sections, `sandbox-troubleshooting` (2026-12-13), SDK commits `57b4e4b`
(v0.2.191) and `fbab8c5` (`main`), read 2026-12-13.
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
Re-read 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs.
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs.
Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs (the `disconnect()` fix released in 0.2.194, a `success` result that is an error).
