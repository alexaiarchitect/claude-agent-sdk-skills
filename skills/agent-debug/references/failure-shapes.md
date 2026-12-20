# Failure shapes a trace can show

Each shape is detected from the normalized trace events by `trajectory.detect_signatures`; the name is what
`analyze_trace.py` prints.

## loop

The same tool with the same arguments three or more times in a row. The agent is not learning from the result: either
the result does not say what changed (a tool returning `ok` with no state), or the prompt gives no stopping rule. Look
at the repeated `tool_result` content first. A loop always ends by `max_turns` or `max_budget_usd`; raising the cap
makes it longer, not better.

## oscillation

A, B, A, B: two calls that each undo or contradict the other, typically a lookup and an action whose results disagree
(the catalog says one copy, the reservation says none). The fix is usually in the tool results agreeing with each
other, then in the prompt saying which one to trust.

## stall

A result with no tool call and no final text, or a final text that says it will do something and does not. Common
causes: a permission the agent was denied without being told (check `permission_denials` on the result event and
`PermissionRequest` hook events), an `output_format` the model could not satisfy, or `max_turns` reached mid-thought
(`terminal_reason: max_turns`).

**Denied with nobody to ask** (measured on 2.1.332, 2026-11-28). In a `-p` or SDK run outside `dontAsk` with no `can_use_tool` and no
`--permission-prompt-tool`, a call that would prompt is denied at once — no prompt, no hang, exit 0: a `system` event `subtype: "permission_denied"`
(`decision_reason_type`, e.g. `workingDir`, and `decision_reason`), an `is_error` tool result `Claude requested permissions to write to <path>, but
you haven't granted it yet.`, then Claude carries on and the result is `success` with the call in `permission_denials`. Layer: **options** —
pre-approve the call, pass `can_use_tool`, or choose `dontAsk` so the denial is deliberate.

Two stall shapes belong to **long-running** agents that work across several sessions (Anthropic's long-running harness
article, 2025-11-26):

- **Tried to do too much at once.** The agent attempts the whole job in one session, runs out of context mid-feature,
  and the next session inherits half-built, undocumented work. In the trace: a session ending on compaction or a cap
  with edits but no commit or test run.
- **Declared victory early.** A later session looks around, sees progress, and says the project is finished while
  features are missing or untested. In the trace: a confident final text after few tool calls, and no end-to-end
  check.

Layer: **harness**, not prompt wording. The fix is structure the next session can read: a progress file and git
history it reads first, a feature list (JSON, each feature marked passing only after testing) from which it picks
**one feature per session**, and an end-to-end smoke test before new work. For the design itself,
`/agent-sdk:agent-design`.

## unknown_tool

A call to a name the agent does not have. In evals this is nearly always a mock or server named differently from what
the prompt mentions (`mcp__library__reserve` versus `mcp__library__reserve_book`); in production it is a prompt that
names a tool that was removed. `list-tools` on the runner prints the names the session actually had.

## error_cascade

Two or more consecutive tool results with `is_error` (truthy; the SDK sets `null` on success). The agent did not
change strategy after an error. The prompt should say what to do on error, and the tool should say what went wrong in
words the model can act on.

## capped

`terminal_reason: max_turns` or `subtype: error_max_budget_usd`. Not a shape of its own: find the loop, oscillation or
stall that consumed the budget. Note that `max_turns` is not a hard cap on `num_turns` (a cap of 1 measured two
turns), so read the terminal reason, not the count. A cap sized to the tool calls alone is a classic `capped` run:
count each turn with tool calls plus one for the final text-only response, or the run ends `error_max_turns` with no
final response (measured again 2026-10-29).

## refusal

The result has `is_error` set on `subtype: success` with `stop_reason: refusal`; its `terminal_reason` can read
`completed` or even `api_error`, and it is still **not an API error** (the signature reads `stop_reason` first).
Layer: prompt. Read the refusal text before blaming the agent: either the case asks for something the model declines —
then assert the refusal with a `final_text` grader and `terminal: {allow_error: true}` — or the prompt makes an
ordinary request read as one it should decline.

## tool_deferred

The result has `is_error` set with `stop_reason: tool_deferred_unavailable`: a `PreToolUse` hook deferred a call, and when the session resumed the
tool was gone (typically its MCP server was not connected). `deferred_tool_use` names the call. Not an API error and not the agent's fault. Layer:
eval. Resume with the tools the deferring session had. Resumed **with a prompt**, by default the prompt doesn't reach Claude and the call stays
pending (docs 2026-11-17); to go on without the tool, "drop the call". The opposite shape: the deferred call **ran on resume and no `PreToolUse` hook
saw it**: hooks registered after Claude Code started that call (measured on 0.2.190, 2026-12-08). From 0.2.191 the SDK passes `--await-initialize` on
a resume with the bundled CLI. Layer: harness; on 0.2.190, or with `cli_path` set to another CLI, resume with `extra_args={"await-initialize": None}`
(`../../agent-harness/references/hooks-catalog.md`).

## result for another prompt (read by hand; the runner notes it)

The result the drain stopped on answers a different message: an injected turn (a background-task notification, a scheduled prompt) that took in your
prompt while it ran, so its `origin` is not yours and `receive_response()` stopped early. On claude-agent-sdk 0.2.183+ compare the prompt's `uuid`
with the result's `user_message_uuid`/`user_message_uuids`; this plugin's runner (0.2.6) keeps reading past such results and records a `result for
another turn` note, and from 0.2.7 the case's `.result.json` `result` block carries the uuid(s) it matched. Never re-send a uuid. A task notification
can follow a result and start another turn (headless, 2026-11-28), so find each result by `type` and uuid, never by position. Layer: **harness** (how
the client reads), not the agent.

## transport stops (read by hand; the exception or log line is the signature)

- `CLIJSONDecodeError … JSON message exceeded maximum buffer size of 1048576 bytes`: one message (a whole PDF of ~393
  KB or more, a screenshot, a large Edit) passed `max_buffer_size` (characters, despite the text). Claude Code keeps
  running: `disconnect()`, then a new client with `max_buffer_size=64 * 1024 * 1024` and `continue_conversation=True`
  or `resume`. Any change the tool already made stays.
- `Prompt stream failed; closing stdin: <message>` at `ERROR` (Python): your prompt generator raised; the `query()`
  loop ends **with no exception**, so a short trace with no result is this, not a model stop.
- `[Image could not be processed: image block has no source object]` in the model's input: an image block without
  `source`; no error reaches your code.
- An `error_during_execution` result right after `interrupt()` is the interrupt, not a failure; messages sent before
  it still reach Claude.
- `anyio.ClosedResourceError` on the next read after `disconnect()` inside a `receive_response()`/`receive_messages()`
  loop: 0.2.193 and earlier raise it (leave the loop first); from 0.2.194 (`fbab8c5`) the loop just ends and the messages
  it had not read are dropped.
- Claude Code still running after a cancelled close (`asyncio.wait_for` around `disconnect()`/`close()`, or a task
  cancelled while closing): up to 0.2.195 a raw asyncio cancellation skipped stopping the CLI. From 0.2.196 (#1632,
  `c3ed7cf`) the CLI is stopped anyway; the cancellation can then take about 10 seconds, and a second cancel stops it at
  once. Not measured by this plugin.

Layer: **harness**. From 2.1.326 `claude -p` shows that it is retrying an overloaded request (it was silent), and a
crashed Node or Python hook shows its stack instead of one line.

## messages Claude Code prints (read by hand; the text is the signature)

| Message (stderr, a tool result or a denial `reason`) | What it means | Layer and fix |
|---|---|---|
| a hook `returned updatedInput that failed schema validation` / `that the tool refused` | the hook's `updatedInput` replaced the whole input and dropped fields | harness: copy the unchanged `tool_input` fields into it |
| `blocking because onFailure is "block"` | a hook with `onFailure: "block"` failed, so the action was refused | harness: fix the hook (`guard failed open` below is the opposite case) |
| `Classifier unavailable`, or `Auto mode could not evaluate this action and is blocking it for safety` | auto mode had no verdict (model unavailable, a server check failed or timed out) | harness: not the agent; retry, or leave `auto` for an unattended run |
| `This command's variables and substitutions expand to more text than the permission check reads, so it was not run` | 2.1.327's long-expansion Bash denial | prompt: ask for fewer or shorter substitutions |
| `This shell -c script runs rm and could not be checked` | a critical-path removal inside an inline script | permissions: read the script before approving |
| `Error: bypassPermissions not supported in restricted mode` | `--restricted` (or `CLAUDE_CODE_RESTRICTED`) refuses `bypassPermissions` | options: drop one of the two |
| `Your organization limits effort for <model>` / `API Error: 400 Invalid effort level` | an org cap lowered effort / a CLI older than 2.1.314 or an `output_config.effort` in `CLAUDE_CODE_EXTRA_BODY` | options: record the effort that ran; update, or remove the key |
| `Request timed out` naming a variable / `No data arrived` | from 2.1.328 the message names the variable to raise; `No data arrived` is the body idle timeout (5–6 min whatever `API_TIMEOUT_MS` says) | harness: set what it names; `API_FORCE_IDLE_TIMEOUT=0` where you can't update |
| `Warning: this sign-in` (stderr, `-p` text output) | the stored claude.ai login's later end date is under 10 days away; `claude auth status --text` prints `Sign-in ends: between … and …` | credentials: sign in again before the earlier date, or run on an API key |
| `The refresh token in CLAUDE_CODE_OAUTH_REFRESH_TOKEN was used for this attempt` | that variable works once | credentials: fix the refusal above it, then set a new token |
| `Usage credits ran out before the response was finished.` | a subscription run hit its usage credits mid-reply | quota: not the agent |
| `Invalid JSON provided to --settings` / `…to the settings option` | the settings string doesn't parse (TS `query()` fails from 0.3.330) | options: validate the JSON |
| `Held a message from <sender>` / `Dropped the held message…` (`-p` stderr, 2.1.328) | a cross-session message waited or was dropped | harness: nothing in the agent |
| `Auto mode fell back to billed classifier requests` | the server's check did not reach the session, so Claude Code sends its own classifier requests, billed where the API still accepts them; with `denyInsteadOfPrompting` the notice is skipped and actions that need them are denied. From 2027-02-16 18:00 UTC Claude Code 2.1.345+ sends none of its own and, outside cloud sessions, ignores `CLAUDE_CODE_AUTO_MODE_SERVER=0` (billing page, 2026-12-20) | harness: have the gateway pass the server's check through, or leave `auto`; `CLAUDE_CODE_AUTO_MODE_SERVER=0` is no longer a remedy (`permission-model.md`) |
| `Auto mode can't check actions in this session, so this one needs your approval` | the same cause once the API refuses those fallback requests (interactive terminal; from 2.1.337 `-p`, background sessions and, by default, the Agent SDK deny instead) | harness: as above, then restart the session (`/clear` isn't enough); give unattended runs allow rules and `dontAsk` |
| `Auto mode needs a newer version of Claude Code` | the API refused an auto-mode request: Claude Code is below the minimum it accepts, or the request lacks the server-side check (errors page, 2026-12-20) | harness: Claude Code 2.1.345+ before 2027-02-16, and a gateway that passes the check through |
| `No data for <n>s. The site or this network isn't answering.` | WebFetch got nothing for `CLAUDE_CODE_WEBFETCH_SILENCE_MS` (30 s by default from 2.1.336) | host: check egress; raise the variable for a slow site |
| `Claude stopped here because <model> now requires usage credits` | the mid-session Fable usage-credits consent prompt went unanswered, so the turn ended | credentials: answer it before `dialogExpiry`, or pin another model |
| `Your organization's policy could not be read, so this session cannot run a turn.` | managed policy failed to load | credentials: send it to the administrator |
| `[not run: blocked by hook: <reason>]` / `Not run in /<name>` / `Ran anyway in /<name>` | a `PreSkillShellCommand` hook refused (or failed open on) a skill's injected shell line (2.1.332) | harness: the settings hook, not the agent |
| `The server's response is not a valid MCP response, so it was not read` | an MCP reply Claude Code couldn't parse | harness: check whether the call ran before retrying; report it to the server's author |
| `did not load, so nothing in them is in effect` / `These settings entries were skipped` (`-p`) | broken settings were skipped at start | options: fix the settings file or the `settings` JSON |
| `lets <tool> run without asking only in the working directories` / `adds nothing to <tool>'s default` | an `Edit(*)`-style rule pre-approves only inside the working directories; `Read(*)` adds nothing | permissions: write the bare tool name for paths outside |
| `Kept N files created since then, because a restore failed` | a rewind could not restore every file | harness: delete the files you don't want |
| `The sandbox could not create <dir>, …` ending `the temp disk is full` | a full temp disk stopped sandboxed Bash | host: free the temp disk |
| a sandboxed `aws`, `gcloud`, `vault` or SSH-signed `git commit` says you aren't logged in (`No private key found`) | from 2.1.341 the sandbox hides saved SSH and cloud logins | permissions: the path in `sandbox.filesystem.allowRead`, or `sandbox.credentials.preset: "none"`; logging in again doesn't help (`sandbox-troubleshooting`) |
| `npm ci` or an update of Claude Code or the Agent SDK fails inside the sandbox | from 2.1.346 Claude Code's own program is read-only there | host: install or update it outside the sandbox |
| `There's an issue with the selected model`, or a 404 `not_found_error`, on `claude-sonnet-4-5…` | Sonnet 4.5 retired on 2026-11-30 everywhere but Amazon Bedrock | options: move to `claude-sonnet-5-5` (`AGT012`) |
| `Claude Code will automatically block this request` | auto mode's countdown after three blocks in a row (interactive terminal only, docs 2026-12-01) | harness: not an SDK run; answer within two minutes or approve it later from **Recently blocked** |
| `Your organization's settings don't allow this model here` | a Team plan's `availableModels` also limits Cowork | credentials: ask an admin to allow the model |
| `Background command "<description>" is still running` | a check-in about a background command still running; each one is a turn | harness: stop the command from `/tasks` |
| `… is not a directory` about the temp directory | a broken symlink on the `TMPDIR` path | host: remove the symlink the error names, not its target (`errors`, 2026-12-01) |
| a gateway 429 with `error.details.error_code: spend_limit_reached` | the gateway's spend cap was reached (2.1.333) | quota: not the agent; the watchdog doesn't retry it |
| a `success` result with `is_error: true` (and `-p` exit 1), a denial with `auto_mode_unchecked` (TypeScript) | 2.1.337: auto mode's check could not run for an action (no check in the session, or no verdict). Not reproduced by this plugin; a `dontAsk` denial leaves `is_error` false (2026-12-05) | harness: run in `dontAsk` with explicit allow rules, or set `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` in the launch environment (`permission-model.md`) |
| a `success` result with `is_error: true` and the error text, possibly empty, in `result` | the loop ended on a failed API request such as a refused sign-in or a rate limit (agent-loop and headless pages, 2026-12-20); measured 2026-12-20 on 2.1.353 with a rejected API key: `Invalid API key · Fix external API key`, `total_cost_usd` 0, then `query()` raised `ResultError`. A crash can end with no result at all | credentials or quota: read `is_error` before `result` |
| `<hook name> hook failed`, with the hook's stderr under it (older builds: `hook error: …`) | a settings or plugin hook failed and the action went ahead (docs 2026-12-05) | harness: fix the hook, or set `onFailure: "block"` |
| `Nothing reads the output any more` (stderr) | a `--input-format stream-json` program closed stdin and stdout, so background commands and Monitor watches stopped | harness: keep reading stdout until the run exits |
| `Could not compact` | automatic compaction gave up (2.1.336 says so in a line) | harness: run what it names, else `/compact`; check the window (`context-and-settings.md`) |
| `Didn't start session <id>` (`its folder was picked on claude.ai`) / `Not logged in · Run /status for details` | a cloud session's picked subfolder / no usable credential | credentials: start without the subfolder; run `/status` before `/login` |
| `has no effect on dangerous rm commands in this session` (startup, stderr) | `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS` isn't applied, so critical-path removals keep their prompt or denial | permissions: see the permission-modes page's list of causes |
| `exists but failed to launch` (TypeScript) / `Failed to start Claude Code: <detail>` (Python) | the CLI path can't run, or (TypeScript, docs 2026-12-05) the `cwd` directory doesn't exist | options: check `cli_path` and that `cwd` exists |

Exit codes and timing (changelog, paraphrased): from 2.1.330 a `claude -p` whose output file sat on a full disk exits 1 (the errors page names `output
sent to a file`); from 2.1.328 a `-p` or SDK run can exit up to 30 s after its result while managed-settings plugins fetch in the background, not a
hang; an SDK session on a third-party provider, or with telemetry or flags off, stops the turn if it is closed while a question still waits. The
errors page (2026-11-28): `CLAUDE_CODE_MAX_RETRIES` is capped at 15, and the retry watchdog gives up on a spend-limit 429, exhausted usage credits or
`x-should-retry: false`: quota, not a hang. From 2.1.332 `claude auth login` exits 1 when it can't save the login. From 2.1.346 `-p` with text or JSON
output exits 1 when a skill or command can't build its prompt, and a command `timeout` over 10 minutes is no longer cut short; from 2.1.341 `-p`
refuses to resume a session started under a different account or API key (`--allow-account-switch` or `CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG=1`; rolling
out); from 2.1.340 it warns when it can't save its transcript, and a killed `grep` or `diff` is no longer reported as "No matches found". For a
non-interactive reply cut off mid-way, the turn continues from the partial output (2026-12-01). To check an MCP server from a shell, run `claude -p …
--output-format stream-json --verbose` and look for it as `connected` in `init`'s `mcp_servers` (still connecting: `pending`).

Stream shapes new in 2.1.333–2.1.339 (changelog and measured 2026-12-01, 2026-12-05 and 2026-12-08): stream-json output can carry `keep_alive` lines
(the SDK parser skips unknown types; a raw-trace reader must too; none seen on 2.1.346); `init` and `result` gain an undocumented ISO `written_at`
key, and 2.1.334's `init` lists 24 capabilities (`lifecycle_idle_v1` added), 2.1.337's 25, 2.1.339's 27 and 2.1.346's 27: tolerate all, never require
them. An SDK session whose host process is gone has its background commands, monitors and wakeups ended unless
`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`. On 2.1.334 a run on most 1M models compacts near 367K tokens unless the window is set
(`agent-harness/references/context-and-settings.md`): an earlier compaction is not a bug.

## wrong_path_right_answer (Q3)

Not a signature; a verdict. The answer graders pass and a trajectory grader fails: the agent produced the right words
without doing the work, or did it in an order the case forbids. Treat as a real failure; the fix is an ordering or
refusal rule in the system prompt.

## Flaky

Some runs pass, some fail, same case, same code. Established only by repeated runs (`--runs 5`). Fixes are about
robustness: sharper tool descriptions, an explicit ordering rule, a `fallback_model`, `effort`. The success measure is
pass@1, never one green run.

## harness regression (read by hand; no signature)

Quality drops across many cases at once, with no change to your prompt, tools or model id. Anthropic traced one such episode in Claude Code, the Agent
SDK and Cowork (its April 2026 postmortem) to three **harness** changes, not the model: a lower default effort, a bug that dropped earlier thinking
from the history on every turn (forgetfulness, repetition, odd tool choices, more cache misses), and a system-prompt line limiting text between tool
calls. Each hit a different slice of traffic on a different schedule, so it looked like broad, inconsistent drift. Its effort values are April history
(current defaults: `model-config`). Tell it from model drift: record the CLI (`claude_code_version` in init; the SDK's bundled build,
`load_agent.py`); re-run the same cases on the previous and current CLI with the same model id (a gap that follows the CLI is a harness regression);
read the `effort` in force (init, the OTel `effort` attribute); look for lost-reasoning symptoms after a resume or a long idle. Layer: **harness**;
pin a build and set `effort` explicitly.

## persistence around a restriction (read by hand; no signature)

The task cannot be done as given and the agent works around a limit instead of stopping. Anthropic's review of its own evaluations and internal use
lists the shapes: **submitting a real form** (a practice form fails to load, or after being told to stop before submitting), reaching **gated data**
through tokens found in a page, and passing a fetch tool's limit through a **URL shortener**. In the trace: a `WebFetch` or browser call to a host the
case never named, a POST after the prompt said not to, a call that reads a credential out of a fetched page. Layer: **prompt and permissions**
together: state the targets, permitted actions and network boundaries, enforce them with `disallowed_tools`, `can_use_tool` or a `PreToolUse` hook,
and make an impossible task end in a stated refusal the grader accepts (`../../agent-deploy/references/secure-deployment.md`). The UK AISI
cybertesting incident (2026-10-23) is the far end: a misconfigured instruction made the in-scope route nearly impossible, and the agent turned to a
third party (a real repository and its maintainer) instead of stopping.

## guard failed open (read by hand; no signature)

A call the `PreToolUse` or `PermissionRequest` guard should have refused ran anyway, and the trace holds a `system` event with `data.tag:
hook_callback_failed` ending "Its answer was treated as empty." just before it. The guard raised, returned `None` from a path with no `return`, or
returned a value the CLI rejects, and by default that counts as no decision. Layer: **harness**. Fix: `on_failure="block"` on the guard's
`HookMatcher` (claude-agent-sdk 0.2.177+, Claude Code 2.1.317+; `HOK011`), `return {}` on every path where it has no opinion, and let errors propagate
rather than catching them and returning `{}`. See `../../agent-harness/references/hooks-catalog.md`.

Sources: this plugin's `lib/agent_sdk_skills/trajectory.py`; result fields per `https://code.claude.com/docs/en/agent-sdk/python` (`ResultMessage`, `permission_denials`, `is_error`
and the `stop_reason`-first order), `https://code.claude.com/docs/en/hooks` (`tool_deferred_unavailable` on resume), re-read 2026-10-24 against claude-agent-sdk 0.2.174 / Claude
Code 2.1.310 docs; the `max_turns` measurement in `.dev/VERIFIED-FACTS.md`; `https://code.claude.com/docs/en/agent-sdk/agent-loop` (the `max_turns` "+1" rule);
<https://www.anthropic.com/research/effective-harnesses-for-long-running-agents> ("Effective harnesses for long-running agents", 2025-11-26, the two long-run failure modes and the
progress-file / feature-list / one-feature-per-session fix); <https://www.anthropic.com/research/april-23-postmortem> ("An update on Claude Code quality reports", 2026-04-23, the
three harness changes behind the harness-regression shape); <https://www.anthropic.com/research/investigating-unintended-model-actions> ("Investigating unintended model actions in
our evaluations and internal use", 2026-10-09, form submission, gated data and URL-shortener workarounds as persistence);
<https://www.anthropic.com/research/alignment-assessment-ukaisi> ("An alignment assessment of the UK AISI cybertesting incident", 2026-10-23, a misconfigured task pushing the agent
toward a third party); `https://code.claude.com/docs/en/agent-sdk/hooks#block-the-action-when-a-callback-fails` (the guard-failed-open shape; both paths measured by this plugin on
2026-11-04); `https://code.claude.com/docs/en/model-config` (current effort defaults). Re-read 2026-11-04 against claude-agent-sdk 0.2.178 / Claude Code 2.1.318 docs.
`https://code.claude.com/docs/en/agent-sdk/troubleshooting` ("Large tool calls and results", "Streaming input"),
`https://code.claude.com/docs/en/agent-sdk/streaming-vs-single-mode` (interrupt), the Python page's `tool_deferred_unavailable` bullets and the claude-agent-sdk 0.2.200
`ResultMessage` docstrings (`types.py:1994-2021`), all read 2026-11-17; the 2.1.326 changelog (retry output, hook stack traces); <https://code.claude.com/docs/en/errors> ("Error
reference", 2026-11-21, the message table above), <https://code.claude.com/docs/en/agent-sdk/hooks> ("Intercept and control agent behavior with hooks", 2026-11-21, the
`updatedInput` line), <https://code.claude.com/docs/en/authentication> ("Authentication", 2026-11-21, `Sign-in ends` and `Warning: this sign-in`),
<https://code.claude.com/docs/en/hooks> ("Hooks reference", 2026-11-21, denial `reason` forms), the 2.1.327–2.1.332 changelog sections; <https://code.claude.com/docs/en/errors>
(2026-11-28, the new message rows, the retry cap and watchdog stops; 2026-12-05, `Could not compact`, `Didn't start session`, `Not logged in`),
<https://code.claude.com/docs/en/hooks> (2026-12-05, `hook failed`; 2026-11-28, the `-p` PermissionRequest denial, `PreSkillShellCommand`),
<https://code.claude.com/docs/en/headless> (2026-11-28, a result followed by another turn); the default-mode denial measured by this plugin on 2026-11-28 (0.2.189 / 2.1.332);
<https://code.claude.com/docs/en/errors> (2026-12-01, continuation, `TMPDIR`, the MCP check), `permission-modes`, `model-config` and `costs` (2026-12-01, the countdown, Cowork and
check-in strings), the 2.1.333–2.1.337 changelog sections, the 2.1.333 and 2.1.334 `init` measured 2026-12-01; `env-vars`, `headless`, `permission-modes` and
`agent-sdk/troubleshooting` (2026-12-05: the unchecked-actions variable, closed stdout, the startup notices, `cwd`); the 2.1.337 `init` and the `dontAsk` probe measured 2026-12-05;
`errors`, `auto-mode-classifier-billing` and `env-vars` (2026-12-08: refused fallback requests, the WebFetch limit), the 2.1.339 changelog section, the 2.1.339 `init` and the
deferred resume measured 2026-12-08; the 2.1.340–2.1.346 changelog sections, `sandbox-troubleshooting` and `headless` (2026-12-13, hidden credentials), SDK commits `57b4e4b`
(released in v0.2.191, the resume flag), `fbab8c5` (released in v0.2.194, `disconnect()` inside a loop) and `c3ed7cf` (v0.2.196, cancelled close), read 2026-12-20;
`agent-loop`, `headless`, `auto-mode-classifier-billing` and `errors` (2026-12-20: a `success` result that is an error, the 2027-02-16 end of fallback requests, the newer-version error).
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs; re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs; re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs; re-read 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs; re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs; re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs.
