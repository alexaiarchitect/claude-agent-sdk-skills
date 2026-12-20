# Changelog — `agent_sdk_evals`

The runner is versioned separately from the plugin that ships it; `VERSION` is
what a project's copy carries and what the plugin's staleness check compares.

## 0.2.14 — 2026-12-20

- **Pins:** `claude-agent-sdk` 0.2.200 with its bundled Claude Code 2.1.353 (minimum supported
  SDK still 0.2.140); documentation re-read at 2.1.353. `types.py` grew from 3,230 to 3,274 lines
  (0.2.194-0.2.198), so every line citation from 292 on moved (`ClaudeAgentOptions`
  `types.py:2601-3142`, `client_app` `types.py:3126`).
- **52 option names.** 0.2.194 added `wait_for_background_agents` (after `verbatim_prompts`)
  and `ask_when_auto_mode_cannot_check` (last); `OPTION_NAMES` lists both in declaration order.
  Exports 167 -> 168 (`SDKControlSetPermissionModeResponse`, 0.2.195); modes, hook events and the
  21 `ResultMessage` fields are unchanged.
- **`wait_for_background_agents` is runner-owned** (`EVC004` if a case sets it): it makes
  `receive_response()` yield several results for one prompt, and the session loop matches one
  result to each prompt's uuid. `ask_when_auto_mode_cannot_check` may be set but changes nothing
  here, because the runner owns `can_use_tool`.
- **No behaviour change in the session loop.** The runner already grades a `success` result with
  `is_error: true` as an error, and its capture keeps a `tool_use_result` of any shape (typed `Any`
  from 0.2.198).
- The test fix in `ce05c75` (the renumber-artifacts test skips when the git-ignored `.dev/`
  folder is absent) ships in this release.
- Measured on 0.2.200 / 2.1.353 (2026-12-20): `tests/runner/test_live.py` passed on an API key;
  `init` has 33 capabilities and echoes the prompt uuid; a rejected key ends as `subtype: "success"`
  with `is_error: true`; `wait_for_background_agents=True` gave two results from one
  `receive_response()`.

## 0.2.13 — 2026-12-13

- **Pins:** `claude-agent-sdk` 0.2.193 with its bundled Claude Code 2.1.346 (minimum supported
  SDK still 0.2.140); documentation re-read at 2.1.346. `types.py` grew from 3,025 to 3,230 lines
  in 0.2.191, so every line citation past 312 moved (`ClaudeAgentOptions` `types.py:2615`,
  `client_app` `types.py:3108`); 50 options, 6 modes, 10 hook events and the 21
  `ResultMessage` fields are unchanged, exports 159 -> 167.
- **No runner code change.** The runner already uses `dontAsk` and a uuid-stamped prompt
  with a drain loop (`MAX_FOREIGN_RESULTS`); `wait_for_background_agents`, which would let
  `receive_response()` read until Claude Code is idle, is unreleased on `main` as of
  2026-12-13 and is not used. The runner never resumes a deferred call, so the 0.2.191
  resume fix changes nothing here.
- Measured live on 0.2.193 / 2.1.346 (API key): the pr tier 3/3, `init` with 27 capabilities
  (unchanged from 2.1.339), the prompt uuid echoed.

## 0.2.12 — 2026-12-08

- **A case's `env` now reaches the agent.** Until 0.2.11 only the `scaffold_script`
  got it. The runner now adds it to the run's `ClaudeAgentOptions.env`, so the CLI
  process sees it, and so do the commands and stdio MCP servers the CLI starts. Order: the
  agent's own `env`, then the case's `env`, then `RUN_ENV_DEFAULTS`, which still wins.
- **Check before you upgrade a project copy:** a case that already sets `env` can behave
  differently if a command, a script or a stdio server of the agent reads that `EVAL_`
  name. Take a new baseline for such cases. Cases without `env` are unaffected.
- **Not covered:** an in-process `@tool` function or hook runs in the runner's process,
  where cases run concurrently, so the runner does not write a case's `env` to
  `os.environ`. `trace.redact_env` is unchanged: it applies to the `scaffold_script`
  only and does not hide a key from the agent.
- Pins and documentation version are those of 0.2.11.

## 0.2.11 — 2026-12-06

A docs-only release. The pins stay at `claude-agent-sdk` 0.2.190 with its bundled
CLI 2.1.337 (minimum supported SDK 0.2.140); the documentation was re-read on
2026-12-08 at Claude Code 2.1.339 (31 of 91 pages changed, none new), and the 2.1.339
changelog is folded in (2.1.338 was never published; 2.1.339 is npm `next`). The sdk
`main` branch is two unreleased commits ahead (`57b4e4b`); neither touches
`types.py`, so no citation moved. Options (50), modes (6), Python hook events (10),
exports (159) and `ResultMessage` fields (21) are unchanged. **No runner code
changed**; a project copy at 0.2.10 is reported as older (`DEP001`) only because the
version moved.

- **Deferred tool calls on resume (SDK 0.2.190 bug, measured).** When a session is
  resumed after a `PreToolUse` hook returned `"defer"`, Claude Code can start the
  pending call before the SDK's `initialize` request has registered the hooks. With
  an allow rule for the tool, on 2026-12-08 (0.2.190, bundled 2.1.337, API key, Haiku
  5.5) the call ran in 4 of 4 resumes although the hook would have denied it (two
  string prompts, one empty prompt stream, one `ClaudeSDKClient`). With
  `extra_args={"await-initialize": None}` (Claude Code 2.1.261+) the hook was asked
  first and its deny held in 3 of 3. `57b4e4b` on the sdk's `main` passes that flag
  itself. The runner never resumes a session, so no case is affected.
- **Auto mode's own check is ending** (2.1.339 warning, docs 2026-12-08).
  `CLAUDE_CODE_AUTO_MODE_SERVER=0` now only stops asking the server, and the API may
  refuse Claude Code's fallback classifier requests. The runner's `dontAsk` default
  is unaffected; a case that sets `auto` behind a gateway needs allow rules.
- **Reads outside the working directories** no longer raise a first-time question in
  `auto` (2.1.339); `permissions.blockReadsOutsideWorkingDirectories: true` refuses
  them. `-p` and SDK runs never saw that question.
- **Init on 2.1.339** (`claude -p`, measured 2026-12-08): 27 capabilities (2.1.337's 25
  plus `rewind_replaces_restart_v1` and `draft_activity_no_model_request_v1`, both
  undocumented), the same 32 init and 28 result keys, no `keep_alive` line. No new
  fixture: the bundled CLI is still 2.1.337.
- **What else a 0.2.10 copy should know** (2.1.339 changelog, paraphrased; none of it is
  in the bundled 2.1.337):
  - A numeric environment variable with a unit is read as written (`64k` is 64000),
    and a duration such as `60s` is ignored: write plain digits in the agent options'
    `env`.
  - On Linux the binary needs a stack limit of 540 KB or more and may not start with
    `vm.overcommit_memory=2`, when an x64 build runs under Rosetta, or with some
    `ulimit -d` limits below 7 GB.
  - After a turn without text, a `Stop` hook's `last_assistant_message` could hold
    the reply of an earlier turn; that is fixed. The runner grades the message
    stream, not that field.
- **Documentation correction: a case's `env` and `trace.redact_env` reach the
  `scaffold_script` only.** The `child_env()` docstring said the run's subprocess
  inherits them. It never did: the agent's CLI process starts with the runner's own
  environment plus `ClaudeAgentOptions.env`, so a name in `trace.redact_env` is still
  visible to the agent. To keep a key from it, unset the key in the shell that starts
  the runner. The behaviour is unchanged; only the text is.
- `SDK_TARGET = "0.2.190"`, `CLI_BUNDLED_WITH_TARGET = "2.1.337"`,
  `DOCS_READ_AT_CLI = "2.1.339"`; the test venv is still `casdk-venv-0.2.190`.

## 0.2.10 — 2026-12-05

The pins move to `claude-agent-sdk` 0.2.190 (released 2026-12-04, tag `ffa7c11`)
with its bundled CLI 2.1.337 (minimum supported SDK still 0.2.140), and the
documentation was re-read on 2026-12-05 at that same version (67 of 91 pages
changed, none new; the 2.1.335, 2.1.336 and 2.1.337 changelogs are folded in).
0.2.190 has no CHANGELOG entry (the file stops at 0.2.178); cite the release page.
The sdk `main` branch is one unreleased commit ahead (`6a1d71e`: with
`session_store` set, `continue_conversation` no longer sends `--continue`).
`types.py` gains one docstring line inside `ClaudeAgentOptions.settings` (3024 ->
3025 lines), so every citation from line 2569 on moved by one (`ClaudeAgentOptions`
2430-2903, `client_app` 2903, `task_budget` 2894, `max_thinking_tokens` 2814).
Options (50), modes (6), Python hook events (10), exports (159) and
`ResultMessage` fields (21) are unchanged.

- **New failure kind `unchecked_action`.** From Claude Code 2.1.337 a `-p` or
  SDK run ends with `is_error: true` (exit code 1) when an auto-mode permission
  check did not run, unless `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` is in the
  launch environment. The TypeScript SDK 0.3.337 marks the denial with
  `auto_mode_unchecked` (`no_check_in_session` or `no_verdict`); Python types
  `permission_denials` as `list[Any]`, so the key passes through. When the SDK
  raises `ResultError` for such a result, the runner now reports
  `unchecked_action` with the reason and the opt-out in the message, and a run
  with no gating grader fails, as for `result_error`. Not reproduced live: on
  2026-12-05 (2.1.337, API key, Haiku 5.5) a `dontAsk` denial, the runner's
  default mode, came back as a `permission_denied` system message (reason type
  `mode`) with `is_error: false` and no `auto_mode_unchecked`, and two `auto` runs
  never reached the path. `RUN_ENV_DEFAULTS` therefore stays
  `{"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}`.
- **`claude-mythos-preview` is deprecated, not retired.** The deprecations page
  lists it as deprecated since 2026-06-09 with no retirement date announced yet;
  the plugin had it in `RETIRED_MODELS`. It moves to `DEPRECATED_MODELS` with the
  value `None` (no date) in the library, the runner and the review scripts'
  fallback. A case, judge or persona that names it gets a warning, and the
  review's AGT011 reads "deprecated since 2026-06-09, retirement date not yet
  announced (deprecations page, 2026-12-05)".
- **`Interrupt` hook event** (2.1.335): runs after a turn is cut short, and its
  payload names the source of the stop (user, other session, or system). It is a
  settings-file event, not in the Python `HookEvent` literal as of 0.2.190, so the
  review's HOK020 names it when an agent passes it in `hooks=`.
- **Init on 2.1.337** (measured 2026-12-05): 25 capabilities (2.1.334's 24 plus
  `comment_images_v1` and `file_attachments_keep_existing_v1`, without
  `silent_resend_files_v1`; none documented), 33 init keys through the SDK with a
  uuid prompt (32 from `claude -p`), 28 result keys, `written_at` on both, no
  `keep_alive` line, and the prompt uuid is echoed. New fixtures
  `tests/fixtures/traces/init_2_1_337.{script,trace}.jsonl`; the 2.1.332 ones stay.
- **Transport** (0.2.190): valued options now go to the CLI as one
  `--flag=value` argument (`tools=[]` becomes `--tools=`). `--settings` stays two
  arguments and a path that begins with `-` is sent as `./<path>`; `extra_args`
  stay two arguments unless the value begins with `-` (then `--flag=-value`).
  Measured argv: `--allowedTools=Read,Glob --max-turns=1 --settings <path>
  --autocompact 1M`. The runner builds no argv of its own, so nothing changed.
- **Shapes Python does not type yet** (TypeScript SDK 0.3.337): a
  `task_notification` that closes a task left unfinished when a session resumed
  (`reason: "unfinished_at_resume"`, with `task_type`) parses as a
  `TaskNotificationMessage` without those fields, so they stay in `.data`;
  `api-request-route` entries in transcripts and session stores are kept by the
  session reader as bookkeeping. A test covers each.
- **What else a 0.2.9 copy should know** (changelogs 2.1.335-2.1.337, paraphrased):
  - 2.1.335: a plugin fetched during a headless first start (`-p`, SDK) may not
    load until a later start; a SIGTERM'd `-p` keeps the running command's result.
  - 2.1.336: `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` sets how long background shell commands may run by
    default in SDK sessions (changelog only); a message sent
    right before a stop is no longer lost; `claude plugin eval` loads a plugin
    that managed settings require, or fails the case; longer `-p` and SDK
    sessions use less memory.
  - 2.1.337: the 2.1.333 regression where an old tool name or a bare `*` in
    `--allowedTools`/`--tools` stopped the launch is fixed.
  - Documented, not set by the runner: `CLAUDE_CODE_WEBFETCH_SILENCE_MS`,
    `CLAUDE_CODE_DISABLE_STREAM_DAMAGE_CHECK` (2.1.337) and, on the errors page
    only, `CLAUDE_CODE_RETRY_WATCHDOG_MAX_SUBAGENT_MODEL_LIMIT_WAIT_MS`. The
    headless docs now state the 400K `auto` compaction window for `-p` and SDK
    sessions (the 0.2.9 note), and it applies to the bundled 2.1.337.
- `SDK_TARGET = "0.2.190"`, `CLI_BUNDLED_WITH_TARGET = "2.1.337"`,
  `DOCS_READ_AT_CLI = "2.1.337"`; the test venv is `casdk-venv-0.2.190`, with
  `casdk-venv-0.2.189` kept as the fallback.

## 0.2.9 — 2026-11-29

A docs-only release. The pins stay at `claude-agent-sdk` 0.2.189 with its bundled
CLI 2.1.332 (minimum supported SDK 0.2.140); the documentation was re-read on
2026-12-01 at Claude Code 2.1.334 (46 pages changed, none new), and the 2.1.333
(2026-11-30) and 2.1.334 (2026-12-01) changelogs are folded in. There is no SDK
release after 0.2.189: the sdk `main` branch is two commits ahead (`c34ea6b`),
both of which only move `_cli_version.py`, to 2.1.333 and then 2.1.334, so
0.2.190 is expected to bundle 2.1.334. `types.py` did not change and no citation
moved. Options (50), modes (6), Python hook events (10), exports (159) and
`ResultMessage` fields (21) are unchanged. **No runner code changed**; a project
copy at 0.2.8 is reported as older (`DEP001`) only because the version moved.

- **Sonnet 4.5 is retired.** `claude-sonnet-4-5-20250929` and the dateless
  `claude-sonnet-4-5` retired on 2026-11-30 on Anthropic-operated platforms
  (requests to the Claude API now fail); Amazon Bedrock (`bedrock-runtime`) still
  serves the model as deprecated. Both ids move from `DEPRECATED_MODELS` to
  `RETIRED_MODELS`, in the library, the runner and the review scripts' fallback.
  A case, judge or persona that names one is graded `retired` (an error) rather
  than `deprecated` (a warning), and the review's AGT012 message reads "retired on
  the Claude API since 2026-11-30 (still served as deprecated on Amazon Bedrock
  `bedrock-runtime`)". Opus 4.5 stays `deprecated` and retires on 2027-01-22.
- **Fast mode no longer covers Opus 4.8** (removed 2026-11-30: `speed: "fast"` on
  `claude-opus-4-8` now errors, while the model itself stays available). On the
  Anthropic API, Fable 5.2, Opus 5.5 and Opus 5 support it. The runner sets no
  fast mode, and it still records `fast_mode_state` from `init` when it is present.
- **Subagent concurrency defaults to at least 20**
  (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`). The deploy scripts' hints now say so.
- **What a 0.2.8 copy should know** (Claude Code 2.1.333 and 2.1.334 changelogs
  and the docs read on 2026-12-01, paraphrased; neither CLI is bundled yet):
  - Stream-json output may now include `{"type": "keep_alive"}` lines (2.1.333).
    The Python SDK's message parser skips any type it does not know, so the
    capture never sees them. The trace loaders keep such a line as a `system`
    event and do not raise, and a test covers that.
  - When the host process exits and no subagent is running, an SDK session now
    stops the commands, monitors and wakeups it left in the background (2.1.333);
    setting `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` keeps them. The runner collects
    every result before it closes the client.
  - `--allowedTools` and `--tools` take a single comma-joined value (2.1.333).
    The SDK already joins `allowed_tools`.
  - `init` and `result` gain an undeclared `written_at` timestamp (2.1.333, measured
    2026-12-01). `ResultMessage` ignores it, and the capture copies no undeclared
    key. On 2.1.334, `init` lists 24 capabilities, adding `lifecycle_idle_v1`,
    which is not yet documented. The built-in tool, agent and plugin lists in
    `init` depend on server-side flags and changed on the same 2.1.332 binary
    between 2026-11-28 and 2026-12-01, so no fixture pins them.
  - From 2.1.334, most 1M-context models default to an `auto` compaction window of
    about 400K tokens (compaction near 367K), and that includes `-p` and SDK runs
    (still rolling out). To keep the full 1M, set
    `CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000` in the options' `env` (it overrides
    the command, the flag and the setting). The other routes are
    `modelSettings.<model>.autoCompactWindow` in `settings` and
    `extra_args={"autocompact": "1M"}`. The runner sets none of these.
  - 2.1.334: on stream-json input, `"uuid": null` on a user message now counts
    as no uuid at all (the runner always sends a fresh uuid string).
    `CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE=1` disables the retries after a
    gateway-rewritten 400 or 422. A managed `PostToolUse` rewrite that the tool
    cannot accept now reaches Claude as an error instead of being dropped
    without notice. `modelPricing` gains the `cacheWrite5m`, `cacheWrite1h` and
    `longPrompt` keys.
  - Auto mode's fallback to billed classifier requests is still announced for
    removal and has not shipped.
- `DOCS_READ_AT_CLI = "2.1.334"`; `SDK_TARGET` and `CLI_BUNDLED_WITH_TARGET` are
  unchanged.

## 0.2.8 — 2026-11-22

Re-pinned to `claude-agent-sdk` 0.2.189 with its bundled CLI 2.1.332 (docs
re-read at Claude Code 2.1.332 on 2026-11-28: 54 pages changed, none new);
minimum supported SDK stays 0.2.140. 0.2.188 (2026-11-23) and 0.2.189
(2026-11-25) are CLI-only releases: they move the bundled CLI to 2.1.331 and
2.1.332 and touch nothing but the version files. `types.py`, `_internal/query.py`,
`client.py` and `__init__.py` are byte-identical to 0.2.187 (3,024 lines), so the
line map is the identity and no `types.py:<line>` citation moved. There is still
no upstream CHANGELOG entry after 0.2.178; see the tag pages (e.g.
https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.189) and
the v0.2.187...v0.2.189 compare. Options (50), modes (6), Python hook events (10),
`HookSpecificOutput` members (21), exports (159), `ResultMessage` fields (21) and
`HookMatcher` fields (4) are unchanged. **No runner code changed**; a project copy
at 0.2.7 is reported as older (`DEP001`) only because the version moved.

- **`init` on 2.1.332 carries 23 `capabilities`**: 2.1.330's 22 plus
  `mcp_call_soft_error_result_v1`, and one more undeclared key,
  `sandbox_enabled`. `WebFetch` is no longer in the main tool list
  (`McpTaskCheck` is new) and `agents` gains `web-fetch`, the built-in helper that
  now reads pages. `Capture` records capabilities and copies no undeclared key, so
  nothing else changed. `tests/fixtures/traces/init_2_1_332.{script,trace}.jsonl`
  hold the measured run. The uuid echo holds on 2.1.332 (measured 2026-11-28), so
  the drain's matching rule and the result file's uuid fields stand.
- **A result need not be the last message.** The headless docs read on
  2026-11-28 say a message such as a task notification can arrive after a
  `result` and start another turn. `session.py` documents why the runner already
  copes: `receive_response()` stops at the first `ResultMessage`, the prompt uuid
  decides whether it is ours, and a later turn is drained as foreign (at most
  `MAX_FOREIGN_RESULTS`) or left unread when the client closes.
- **What a 0.2.7 copy should know** (Claude Code 2.1.331-2.1.332 changelogs and
  the docs read on 2026-11-28, paraphrased):
  - `PreSkillShellCommand` (2.1.332) is a hook event for settings files and
    plugins only. It fires before a skill's injected shell command, after the
    permission check, and its only decision is to block. The Python `HookEvent`
    literal does not have it, so `hooks={"PreSkillShellCommand": ...}` is ignored;
    `HOK020`'s fix now says where it belongs.
  - Skills served by MCP servers (beta, `<server>:<skill>`) are not available in
    the Agent SDK or `claude -p`, per the docs; nothing in the runner uses them.
  - A call that needs approval in a `-p` or SDK run with no `can_use_tool`
    callback and no `--permission-prompt-tool` is denied, not left waiting.
    Measured on 2.1.332 in default mode (a Write outside the working directory):
    a `SystemMessage` with `subtype="permission_denied"` (`decision_reason_type`
    `"workingDir"`), an error tool result saying the permission was not granted,
    and a `success` result whose `permission_denials` lists the call; exit 0.
    The runner forces `dontAsk`, which denies such a call anyway.
  - A managed `fileCheckpointing: false` is honoured in `-p` and SDK sessions
    from 2.1.331; otherwise that setting is ignored there.
  - `--bare` also skips hook callbacks an SDK app registers (docs 2026-11-28).
    The runner does not pass `--bare`.
  - Opus 4.5 (`claude-opus-4-5-20251101` and the dateless `claude-opus-4-5`) was
    deprecated on 2026-11-23 and retires on 2027-01-22; the replacement is
    `claude-opus-5-5`. Both ids join `DEPRECATED_MODELS` with that date, so a
    case or judge that names one is graded `deprecated` and the message carries
    the date.
  - From 2.1.332 a message an SDK or `-p` host injects mid-turn counts as the
    user's own where feature flags are not fetched (Opus 4.8 and later), so text
    the host merely relays should be marked `isSynthetic: true`. The runner
    injects nothing mid-turn.
  - `CLAUDE_CODE_MAX_RETRIES` is capped at 15, and the retry watchdog gives up
    on a spend limit, exhausted credits or `x-should-retry: false`.
  - OpenTelemetry `claude_code.llm_request` spans gain three attribute groups,
    `gen_ai.operation.name`, the token counts under `gen_ai.usage.*` (input
    includes cache tokens) and `gen_ai.response.model` (2.1.331).
  - The stream-json `result` line has one more key than the JSON output,
    `model_usage_since_last_result` (27 against 26, measured on 2.1.332).
  - Auto mode's fallback to billed classifier requests is still only announced
    for removal; neither changelog nor docs record it as done.
- `DOCS_READ_AT_CLI = "2.1.332"`.

## 0.2.7 — 2026-11-21

Re-pinned to `claude-agent-sdk` 0.2.187 with its bundled CLI 2.1.330 (docs
re-read at Claude Code 2.1.330 on 2026-11-21: 53 pages changed, none new);
minimum supported SDK stays 0.2.140. **0.2.184 (2026-11-18, CLI 2.1.327)
changes code**: it ships the `PermissionUpdate` wire fix (`8ed58af`) that 0.2.6
recorded as unreleased. `to_dict()` now leaves `ruleContent` out when
`rule_content` is `None` (so a whole-tool rule returned in `updated_permissions`
is applied instead of being rejected with every other update in the response),
sends `destination: "session"` when none is set, and raises `ValueError` when an
update lacks the field its type needs (`rules` or `behavior` for the three rule
types, `mode` for `setMode`, `directories` for the two directory types) or has
an unknown `type`. A `can_use_tool` allow sends all of its updates or none: if
one cannot be sent, the SDK logs a warning, sends no `updatedPermissions`, and
still allows the call. `rule_content=""` is still sent as `"ruleContent": ""`;
prefer `None` for a whole-tool rule. 0.2.185, 0.2.186 and 0.2.187 (2026-11-19
and 2026-11-20) only bump the bundled CLI to 2.1.328, 2.1.329 and 2.1.330.
There is no CHANGELOG entry upstream for 0.2.184-0.2.187 (see the release pages,
e.g. https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.184,
and the v0.2.183...v0.2.187 compare). `types.py` grew from 2,986 to 3,024 lines
(up to 142 unchanged, 143-161 +2, 162-163 +5, 165-166 +20, 167-168 +21, 186-187
+23, 191 +26, 197 +27, 198-266 +35, 267 on +38), so every `types.py:<line>`
citation was renumbered: `PermissionUpdate` is now `types.py:148`,
`PermissionResultAllow` `:296`, `ResultMessage` `:1766` (the uuid fields'
docstrings `:1805-1824`), `ClaudeAgentOptions` `:2430`, `client_app` `:2902`.
Options (50, same names and order), modes (6), Python hook events (10),
`HookSpecificOutput` members (21), exports (159), `ResultMessage` fields (21) and
`HookMatcher` fields (4) are unchanged. A project copy at 0.2.6 is reported as
older (`DEP001`).

- **The result file names the prompt it answers.** The `result` block of each
  run in `<case>.result.json` gains `user_message_uuid` and `user_message_uuids`
  (`results.result_projection`, also used by `replay --graders-only`), copied
  from the trace's `result` event. Like the trace keys they are written only
  when the CLI echoed them, so a result file from an SDK before 0.2.183, a CLI
  that does not echo, or a plain-string prompt keeps its 0.2.6 shape byte for
  byte. Schema ids (`agent-sdk-skills.result/1`, `.aggregate/1`) are unchanged:
  the keys are additive and no reader needs them.
- **`init` on 2.1.330 carries 22 `capabilities`**: 2.1.326's 20 plus
  `get_usage_detached_v1` and `withdrawn_tools_v1`, and one more undeclared key,
  `served_by_anthropic`. `Capture` records capabilities and copies no undeclared
  key, so nothing else changed. `tests/fixtures/traces/init_2_1_330.{script,trace}.jsonl`
  hold the measured run. The uuid echo holds on 2.1.330 (measured 2026-11-21), so
  the drain's matching rule from 0.2.6 stands.
- **What a 0.2.6 copy should know** (Claude Code 2.1.327-2.1.330 changelogs and
  the docs read on 2026-11-21, paraphrased):
  - A `PreToolUse` callback that returns `{}` makes no decision: the normal
    permission flow (rules, mode, `can_use_tool`) still decides. The docs used
    to say it lets the call proceed. The runner's capture hook returns an
    explicit allow, so runs are unaffected; `HOK002`'s fix text says so.
  - `mcp_tool` hooks in settings files accept `"onFailure": "block"` (2.1.328);
    the Python `HookMatcher.on_failure` is unchanged.
  - `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` (2.1.328), set in the launch
    environment (a settings `env` is ignored), makes `-p --resume`/`--continue`
    skip a deferred tool call instead of running it. The runner never resumes
    and does not set it; `RES013`'s fix text names it.
  - With `CLAUDE_CODE_FORK_SUBAGENT=0`, subagents in `-p` and SDK sessions now
    wait for the subagents they start by default (2.1.328).
  - An Agent SDK session on a third-party provider, or with telemetry or
    feature flags off, ends the turn when it is closed while a question is open
    (2.1.328).
  - A short `-p` or SDK run may exit up to about 30 s later than before while
    plugins from managed settings are fetched in the background (2.1.328);
    allow for it in CI timeouts.
  - `claude -p` writing to a file on a full disk now reports an error and exits
    1 instead of exiting 0 silently (2.1.330); environment variables a
    `SessionStart` hook sets survive `claude -p --continue` (2.1.330).
  - The zsh `=cmd` expansion problem is fixed in 2.1.328 (keep quoting anyway).
  - 2.1.329 dropped the automatic retry when a reply hits `max_tokens`; 2.1.330
    put it back.
  - Auto mode's fallback to billed classifier requests is announced for
    removal (2.1.327): each such action will then be asked or denied.
  - `claude plugin eval` keeps its own deny rules even when a plugin's
    permission hook would allow the call, and flags the calls such a hook let
    through (2.1.327).
  - Headless sessions no longer lose stored messages on resume after a message
    was re-sent with the same uuid following a kill (2.1.327). The runner mints a
    fresh uuid per prompt and never re-sends one.
- `DOCS_READ_AT_CLI = "2.1.330"`; `claude-sonnet-4-5` (the dateless alias)
  joins `DEPRECATED_MODELS` with `claude-sonnet-4-5-20250929`'s 2026-11-30 date.

## 0.2.6 — 2026-11-15

Re-pinned to `claude-agent-sdk` 0.2.183 with its bundled CLI 2.1.326 (docs
re-read at Claude Code 2.1.326 on 2026-11-17: 47 pages changed, one new);
minimum supported SDK stays 0.2.140. **0.2.183 (2026-11-16) changes code**:
`user_message_uuid: str | None` and `user_message_uuids: list[str] | None`
arrive on `AssistantMessage` (11 fields), `ResultMessage` (21 fields, the two
after `origin`) and `StreamEvent` (6 fields), the message parser passes both
through, and the `MessageOrigin` docstring is rewritten: `origin` says what
*started* a turn, not whether a result covers your prompt. There is no CHANGELOG
entry upstream (see
https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.183 and
the v0.2.182...v0.2.183 compare). `types.py` grew from 2,935 to 2,986 lines
(up to 1358 unchanged, 1364-1402 +10, 1403-1741 +20, 1746-1755 +41, 1756 on
+51), so every `types.py:<line>` citation was renumbered: `ClaudeAgentOptions`
is now `types.py:2392`, `client_app` `:2864`, `ResultMessage` `:1728`. Options
(50, same names and order), modes (6), Python hook events (10),
`HookSpecificOutput` members (21), exports (159) and `HookMatcher` fields (4)
are unchanged. A project copy at 0.2.5 is reported as older (`DEP001`).

- **Every prompt goes out with a uuid, and the drain waits for its own
  result.** The runner used to send each prompt as a plain string and grade the
  first `ResultMessage` that `receive_response()` returned. That result can
  belong to an injected turn (a background-task notification, a cron, a
  channel), and a prompt sent while such a turn runs can be answered inside it.
  From 0.2.6, `drive()` and `drive_simulated()` both go through
  `session.send_and_drain()`: each prompt is a user-message dict with a fresh
  `uuid.uuid4().hex` (never reused: the CLI may skip a uuid it has already
  seen), and after each drain the last result is accepted when its
  `user_message_uuid` is that uuid or its `user_message_uuids` lists it, or, on
  a CLI or SDK that does not echo, when it has no uuid and `origin` is `None` or
  `{"kind": "human"}`. A result carrying another uuid, or no uuid and another
  `origin.kind`, is recorded, noted as `runner_note` "result for another turn"
  and drained past, at most `MAX_FOREIGN_RESULTS = 3` times (then a note, and
  the run is graded on the last result as before). An error result ends the
  drain whatever its uuid: it is the turn's outcome. Measured 2026-11-17: Claude
  Code 2.1.326 (bundled) and 2.1.327 echo the sent uuid verbatim on the first
  `AssistantMessage` and the result; a plain-string prompt gets `None`. On a CLI
  that does not echo, behaviour is identical to 0.2.5. The `list-tools --probe`
  session still sends a plain string.
- **Trace additions, same schema** (`agent-sdk-skills.trace/1`): the `user`
  event carries `uuid` (the stamp), and the `result` event and the first
  `assistant_text` event carry `user_message_uuid` / `user_message_uuids` when
  the CLI sent them. The keys are absent, not `null`, otherwise, so a trace from
  an older SDK or CLI keeps its 0.2.5 shape and every reader works unchanged.
- **`init` on 2.1.326 (and 2.1.327) carries 20 `capabilities`**: 2.1.325's 19
  plus `silent_resend_files_v1`; slash commands add `heapdump` and
  `team-onboarding`. Observed init keys not in the 2.1.325 fixture:
  `original_cwd`, `additional_directories` (possibly the run's shape rather than
  the version) and, when the first prompt carried a uuid, `user_message_uuids`.
  `Capture` records capabilities when present and copies none of the undeclared
  keys, so nothing else changed. `tests/fixtures/traces/init_2_1_326.{script,trace}.jsonl`
  hold the measured run (a uuid-stamped prompt, the reply and a `success`
  result with the echoed uuid); the trace is what the 0.2.6 `Capture` writes.
- **What a 0.2.5 copy should know** (Claude Code 2.1.326 changelog and the docs
  read on 2026-11-17, paraphrased):
  - `bypassPermissions` no longer means every call runs: some tool calls in that
    mode now ask, and where no one can be asked (an unattended run) they are
    denied. Expect denials in a case that relied on bypass.
  - With sandbox auto-allow off, the Bash sandbox asks before some lines that
    set environment variables, and unattended runs can refuse them; Bash
    permission checks in general ask first in more cases, or refuse where no one
    can answer.
  - A managed `autoMode.environment` without `"$defaults"` replaces every
    built-in entry in Agent SDK apps too, not only in the terminal; include
    `"$defaults"` in each `autoMode` array to extend rather than replace.
  - `claude -p` is no longer silent while it retries an API request, and
    parallel MCP tool calls no longer read one another's results; a trace from
    2.1.325 or earlier with crossed MCP results was the CLI, not the agent.
  - Hooks: `continue: false` does not block a `PreToolUse` call (also return
    `permissionDecision: "deny"`); on `Stop`/`SubagentStop` it ends the turn
    even with exit code 2; `suppressOutput` has no effect. `StopFailure` no
    longer lists `overloaded`: an HTTP 529 that ends the turn arrives as
    `server_error`, and `overloaded` appears only on retry events.
  - `tool_deferred_unavailable` on resume: with a prompt, by default the prompt
    does not reach Claude and the deferred call stays pending (it used to be
    answered without the tool and the call dropped). Make the tool available
    and resume again, or drop the call as the hooks page describes. `RES013`'s
    fix text says so.
  - `max_buffer_size` is documented in characters (default 1,048,576), while
    the SDK's constant and error message still say bytes; a single CLI message
    longer than that raises `CLIJSONDecodeError`. The runner sets nothing.
  - **`PermissionUpdate` with no `rule_content` is dropped on 0.2.183 and
    earlier.** `to_dict()` sends a whole-tool rule as `"ruleContent": null`,
    which Claude Code rejects, and it then ignores every other update in the
    same `can_use_tool` response. The fix (omit `ruleContent`, default
    `destination` to `"session"`, raise `ValueError` on a malformed update) is
    on `main` (`8ed58af`, 2026-11-17) and unreleased; until it ships, set
    `rule_content` on every rule you return in `updated_permissions`.
- `DOCS_READ_AT_CLI = "2.1.326"`.

## 0.2.5 — 2026-11-08

Re-pinned to `claude-agent-sdk` 0.2.182 with its bundled CLI 2.1.325 (docs and
changelog re-read at Claude Code 2.1.325 on 2026-11-14, 52 pages with lastmod
2026-11-12 to 2026-11-14); minimum supported SDK stays 0.2.140. 0.2.180
(2026-11-09) was a CLI-only release (bundled 2.1.321); **0.2.181 (2026-11-12,
CLI 2.1.323) and 0.2.182 (2026-11-13, CLI 2.1.325) change code**: a new
`client_app` option (the 50th `ClaudeAgentOptions` field, `types.py:2813`), the
transport now reads the CLI version from the `init` message instead of probing
`claude --version`, and `settings` that cannot be loaded or merged with `sandbox`
raise `CLIConnectionError` instead of being skipped. None of 0.2.179-0.2.182 has
a CHANGELOG entry upstream (see
https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.182 and
the v0.2.180...v0.2.182 compare). `types.py` gained 21 lines (lines up to 191
unchanged, 196-2478 moved by 2, 2505-2673 by 4, 2675-2807 by 5, 2808 on by 21),
so every `types.py:<line>` citation was renumbered. Modes (6), Python hook
events (10), `HookSpecificOutput` members (21), exports (159), `ResultMessage`
fields (19) and `HookMatcher` fields (4) are unchanged. No runner behaviour
changed; the model policy did. A project copy at 0.2.4 is reported as older
(`DEP001`).

- **`OPTION_NAMES` has 50 entries**: `client_app` (`str | None`, default `None`)
  sets `CLAUDE_AGENT_SDK_CLIENT_APP` for the Claude Code subprocess, the app
  label sent on API requests; it must be valid in an HTTP header. It is
  overridable from a case (`EVC004` does not list it). The SDK derives a label
  from the installed distribution only for subscription-signed-in sessions and
  only once a qualifying Claude Code exists ("No released Claude Code qualifies
  yet", `types.py:2813`); the runner sets nothing.
- **Model policy**: `CURRENT_MODELS` adds **`claude-fable-5-2`** (launched
  2026-11-09: $8/$40 per Mtok, cache reads $0.20, 1M context, 128k output, API
  default effort `high`, Claude Code default `medium`, needs Claude Code
  2.1.321+). `claude-fable-5-1` stays current: the models page lists it as
  legacy but still available with no deprecation date (retirement not sooner
  than 2027-09-01). `AGT010`/`AGT011` suggestion text names Fable 5.2.
- **The default-model sentence in `OPT012` and `CFG060` was wrong and is
  corrected.** The 2026-10-11 measurement that put Claude Code's default at
  `claude-fable-5-1` ($0.34, 4x Sonnet) ran on subscription auth with a model
  recorded on that account. The `model-config` page says no Fable model is any
  plan's default; a run with no `model` starts on the account's default or saved
  model, Opus 5.5 on every plan and on the API unless a model is saved. Measured
  with an API key on Claude Code 2.1.322 (2026-11-10): `claude-opus-5-5`,
  $0.0667 for "Reply with exactly: ready", 2.0x Sonnet 5.5 ($0.0331). The advice
  is unchanged: pin `model`.
- **`init` on 2.1.325 carries 19 `capabilities`** (15 on 2.1.319 and 2.1.321):
  the four new strings are `reload_plugins_refuse_if_busy_v1`, `ui_pane_widget_v1`,
  `voice_call_talk_line_v1` and `withdrawn_files_note_v2`; the init key set, the
  24 tools and the four built-in `plugins[]` entries are unchanged. `Capture`
  records capabilities when present and never requires them, so no code changed.
  `tests/fixtures/traces/init_2_1_325.{script,trace}.jsonl` hold the measured
  run, which ended in an authentication failure: the `init`, a synthetic
  `AssistantMessage` (`model: "<synthetic>"`, `error: "authentication_failed"`)
  and a `ResultMessage` with `subtype: "success"`, `is_error: true`,
  `api_error_status: 401`, `terminal_reason: "api_error"` and
  `total_cost_usd: 0` — the shape a run with a revoked API key produces, which
  the runner reports as `NOT_EVALUATED` with the result text, never as a FAIL.
- **What a 0.2.4 copy should know** (Claude Code 2.1.321-2.1.325 and the docs
  read on 2026-11-14; changelog only unless said so):
  - `sandbox.autoAllowBashIfSandboxed` now defaults to **`false`** (Claude Code
    2.1.324; the Python SDK docs say the `False` default needs SDK 0.2.182 or
    later): a sandboxed Bash command goes through the normal permission flow
    unless the setting is `true`. A case that relied on the sandbox to
    auto-approve Bash under `default` mode now prompts; the runner's forced
    `dontAsk` denies instead. Set the key explicitly.
  - `claude -p` and the SDK **no longer run Bash unsandboxed** when `--settings`
    or SDK settings that turn the sandbox on fail validation: start-up stops and
    names the invalid setting (2.1.325), and the 0.2.182 transport raises
    `CLIConnectionError` for settings it cannot load. A run with a broken
    `settings` path now ends `NOT_EVALUATED` at connect instead of running.
  - `permissions.denyInsteadOfPrompting` (2.1.319+) is documented on the
    settings page: in `-p` runs it denies calls that would prompt, skips
    `can_use_tool` and `--permission-prompt-tool`, drops `AskUserQuestion`, and
    in auto mode ends the turn after 20 refused calls as `error_during_execution`.
    The runner never sets it; a case that does must expect those denials.
  - A structured-output result must be checked for `is_error` before
    `structured_output` is used (`agent-sdk/structured-outputs`, 2026-11-12):
    the runner's `result` event already records both.
  - `task_type` `"mcp_task"` is now documented for Python background MCP tool
    calls (the TS-only note in 0.2.4 is withdrawn); `TaskStarted` events with
    it are recorded like any other.
  - OpenTelemetry: `claude_code.safety_event` is withdrawn (2.1.312 and later
    never send it); refused tool calls are found through `tool_decision`.
    `OTEL_EXPORTER_OTLP_PROTOCOL` defaults to `http/protobuf` from 2.1.323.
  - `fable` resolves to Fable 5.2 and `best` to the same model as `opus` from
    2.1.321; `--permission-mode auto` with auto mode unavailable starts in Manual
    (2.1.325); unknown model ids are assumed to have a 1M context window
    (`CLAUDE_CODE_DISABLE_1M_CONTEXT=1` keeps 200K).
  - `CLAUDE_CODE_DISABLE_AGENT_PROGRESS_SUMMARIES=1` (since 2.1.318) turns off
    subagent progress summaries and the requests that write them.
  - The result file's `config` still does not record `effort` (left for a later
    release).
- `DOCS_READ_AT_CLI = "2.1.325"`.

## 0.2.4 — 2026-11-08

Re-pinned to `claude-agent-sdk` 0.2.179 with its bundled CLI 2.1.319 (docs and
changelog re-read at Claude Code 2.1.319, 17 pages with lastmod 2026-11-06/07);
minimum supported SDK stays 0.2.140. 0.2.179 is a **CLI-only release**: against
0.2.178 it changes `pyproject.toml`, `_version.py`, `_cli_version.py` and the
bundled binary, and its tag carries no CHANGELOG entry (see
https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.179 and
the v0.2.178...v0.2.179 compare). `types.py` is byte-identical (2,914 lines), so
every `types.py:<line>` citation holds, and the 49 options, 6 permission modes,
10 Python hook events, 21 `HookSpecificOutput` members, 159 exports, 19
`ResultMessage` fields and the 4 `HookMatcher` fields are unchanged. One runner
behaviour changed (below, auto memory); the rest is version strings, comments
and a new test fixture. A project copy at 0.2.3 is reported as older (`DEP001`)
and should be updated so its runs stop sharing auto memory.

- **The runner disables Claude Code auto memory in eval runs so runs stay
  independent.** Every run's `ClaudeAgentOptions.env` now carries
  `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` (`RUN_ENV_DEFAULTS`), added to the agent's
  own `env` entries, which are kept; neither the agent's options nor a case can
  turn it back on. Auto memory loads in Agent SDK sessions regardless of
  `setting_sources` (`agent-sdk/claude-code-features`; `agent-sdk/hosting`
  recommends this variable for multi-tenant apps; the 2.1.319 `init` reports
  `memory_paths.auto` with `setting_sources=[]`, measured 2026-11-08), and the
  agent writes it with `Write`/`Edit` under `~/.claude/projects/<cwd>/memory/`.
  The runner's per-run temporary `cwd` already gives each run its own folder,
  so the switch is what guarantees it: no run loads memory, none leaves a
  memory folder behind on the host, and a run whose path is ever reused cannot
  read an earlier run's notes. A 0.2.3
  copy can get the same by setting the variable in the agent's own options'
  `env` (case `env` keys must start with `EVAL_` and only reach the scaffold).

- **`init` on 2.1.319 carries 15 `capabilities`** (14 on 2.1.316 and 2.1.318):
  the new string is `mcp_call_check_permissions_v1`; the init key set and the
  tool list are unchanged (measured 2026-11-08 with `setting_sources=[]`).
  `Capture` records capabilities when present and never requires them, so no
  code changed; `tests/fixtures/traces/init_2_1_319.{script,trace}.jsonl` hold
  the measured message and what `Capture` writes from it.
- **What a 0.2.3 copy should know** (Claude Code 2.1.319 changelog unless noted;
  changelog only, not reproduced here unless said so):
  - `claude -p` now exits 1 (text and JSON output) when auto mode refused actions
    because no safety check was available. The runner forces `dontAsk` unless a
    case sets a mode; a case that runs in `auto` can now end with
    `ProcessError(exit_code=1)`, which the runner classifies as before (exit 2,
    outcome `NOT_EVALUATED`, never a FAIL).
  - A run that hits a full disk now gives an SDK host the run's own error rather
    than an unrelated one, so the `NOT_EVALUATED` reason names the real cause.
  - Claude Code moves MCP tasks to the background at once;
    `CLAUDE_CODE_DISABLE_MCP_TASK_BACKGROUND=1` makes it wait inline. A call
    becomes an MCP task in an Agent SDK session only under the conditions the
    `mcp` page lists (among them `CLAUDE_AUTO_BACKGROUND_TASKS=1`), which the
    runner never sets; a case that sets them and wants the call to wait can put
    the variable in its `env`.
  - `claude -p --resume` with a deferred MCP tool that is no longer available
    exits 1 and keeps the pending call; `CLAUDE_CODE_DROP_UNAVAILABLE_DEFERRED_TOOL=1`
    with a prompt drops it (also on the `hooks` and `env-vars` pages, 2.1.319).
    The runner owns `resume` (a case cannot set it) and starts every run fresh,
    so it is not affected; a resumed session's
    `stop_reason: "tool_deferred_unavailable"` is still reported as the
    `tool_deferred` outcome.
  - The `hook_callback_failed` informational texts (both `on_failure` modes) were
    measured on 2.1.319 and are identical to 2.1.318's; the 2.1.319 changelog's
    fix for text dropped from informational messages sent to SDK clients does
    not change them. The runner's fault and budget hooks keep the default.
- `DOCS_READ_AT_CLI = "2.1.319"` (was 2.1.318).

## 0.2.3 — 2026-11-05

Docs-only re-read: no SDK or Claude Code release since 0.2.2, so the pins stay
`claude-agent-sdk` 0.2.178 with its bundled CLI 2.1.318 and the documentation is
re-read at Claude Code 2.1.318 (13 pages with lastmod 2026-11-04); minimum
supported SDK stays 0.2.140. `types.py` is unchanged (2,914 lines), so every
`types.py:<line>` citation, the 49 options, 6 permission modes and 10 Python hook
events hold as checked for 0.2.2. Nothing in the runner's behaviour changed:
version strings and comments only. A project copy at 0.2.2 behaves the same and
is reported as older (`DEP001`) only so it picks up the new version string.

- **What a 0.2.2 copy should know.**
  - Reading `permission_denials`: the `agent-sdk/permissions` page now says that
    a call an `allowed_tools` entry or a settings allow rule approves, and a call
    the permission mode approves (a file edit in `acceptEdits`), runs without
    calling `can_use_tool`; a `PreToolUse` hook still runs for those calls. So an
    entry in `ResultMessage.permission_denials` came from a deny rule, a hook
    `deny`, a `can_use_tool` deny, or the mode turning a prompt into a denial
    (the runner's default `dontAsk`); a call an allow rule or the mode approved
    never reaches `can_use_tool` and is not there. A scoped allow rule's other
    calls fall through to the permission mode, not to the callback. The
    runner's capture and fault hooks are `PreToolUse` hooks, so they see
    rule- and mode-approved calls as before; no trace field changed.
  - Startup exits: per the `errors` page (2.1.318), `claude -p` exits 1 each
    time while `~/.claude.json` is broken, until it is repaired, and a
    non-interactive run whose organization settings fail to load prints the
    error and exits 1. Through the SDK such a child surfaces as
    `ProcessError(exit_code=1)` before the first message, which the runner
    classifies as before (exit 2, outcome `NOT_EVALUATED`, never a FAIL).
    Docs only, not reproduced here.
- `DOCS_READ_AT_CLI = "2.1.318"` (unchanged).

## 0.2.2 — 2026-11-04

Re-checked against `claude-agent-sdk` 0.2.178 with its bundled CLI 2.1.318
(docs and changelog read at Claude Code 2.1.318); minimum supported SDK stays
0.2.140. **The first SDK API change since 0.2.166:** 0.2.177 added
`HookMatcher.on_failure` (`types.py:866`); 0.2.178 changes only
`_cli_version.py`, `_version.py` and the bundled binary. `types.py` grew by 13
lines (up to 854 unchanged, 855-2320 +11, 2321 on +13), so every `types.py:<line>`
the plugin cites was renumbered and re-checked against the wheel. The 49
options, 6 permission modes, 10 Python hook events, 21 `HookSpecificOutput`
members (only `PreCompact` lacks one), 159 exports and 19 `ResultMessage` fields
are unchanged. No runner behaviour changed: pins, comments and tests only. A
project copy at 0.2.1 behaves the same and is reported as older (`DEP001`) only so
it picks up the new version string.

- **`HookMatcher.on_failure` (SDK 0.2.177+, Claude Code 2.1.317+).** A field of
  the matcher, not a `ClaudeAgentOptions` option, so `OPTION_NAMES` stays 49 and
  no case or override can name it. What it means for the hook callbacks a
  project registers:
  - Unset or `"continue"` (the default, as before): a callback that raises,
    returns `None` (a path with no `return`) or returns a value the CLI rejects
    counts as no decision, so a crashing `PreToolUse` guard lets the call reach
    the normal permission flow. Measured on 2.1.318: the CLI sends a
    `SystemMessage` with `subtype "informational"`, `level "warning"`,
    `data["tag"] == "hook_callback_failed"` and content ending "Its answer was
    treated as empty.", and the tool runs.
  - `"block"`: the same failures block the action. Measured: the same
    informational message, ending "onFailure is \"block\", so this failure counts
    as a block." (so it appears in both modes, not only the default one the docs
    describe), then a tool result with `is_error: true` reading `PreToolUse:Bash
    hook error: [callback]: failed; blocking because onFailure is "block"` (the
    callback's own error text is not shown to Claude). The blocked call is listed
    in `ResultMessage.permission_denials`, the run still ends `subtype
    "success"`, and the model may retry the call, which spends a turn (size
    `max_turns` for it).
  - A callback with no opinion must `return {}`; unrecognised keys are not a
    failure; a guard that catches its own error and returns `{}` is not failing.
    `Stop`, `SubagentStop`, `TaskCompleted` and `TeammateIdle` ignore the field;
    a `PermissionRequest` block counts only before `can_use_tool` answers;
    `PostToolUse` failures arrive after the tool ran; with `"block"` a timeout
    also blocks `PreCompact`, `Elicitation` and `WorktreeCreate`.
  - With any value but `"continue"` (the SDK does not validate it), connecting
    raises `CLIConnectionError` before a prompt is sent if the CLI is too old to
    honour it ("does not honor on_failure") or the session was already running
    ("did not register your hooks").
- **The runner's own hooks stay on the default.** The capture and fault-injection
  matchers (`faults.build_hooks`) leave `on_failure` unset on purpose: a crash in
  them is a harness bug, and with `"block"` it would block the agent's tool call
  and fail the case for a reason the case never tested. A crash still leaves the
  informational message in the trace as a plain `system` event with
  `data.tag == "hook_callback_failed"`, so it is visible, not silent. Leaving the
  field unset also keeps the runner working with SDKs before 0.2.177.
- **What a 0.2.1 copy should know about 2.1.317/2.1.318.**
  - The 2.1.318 `init` still carries the same 14 `capabilities`; its new key
    `ultrathink_typed_raises` is not a `SystemInitData` field and is dropped like
    every undeclared key (measured; no new fixture).
  - Changelog only, not measured here: `claude -p` now exits 1 (text and json)
    when a full disk or quota loses transcript or `~/.claude.json` writes
    (2.1.317); `claude -p` and SDK sessions no longer report success when an API
    error cut off a reply while a mod hooked `turn.step` (2.1.318); failing custom
    slash commands now print in `-p`/SDK sessions (2.1.318); unattended runs stop
    rewriting `~/.claude.json`, and a non-interactive start no longer replaces an
    invalid one (2.1.318).
  - `credential_expires_at` in `claude -p` JSON (2.1.318) appears only with a
    stored claude.ai sign-in: absent with an API key (measured). It is not a
    `ResultMessage` field (the SDK drops unknown keys) and the runner never parses
    `-p` JSON, so nothing reads it.
  - Subagents and teammates on a different model from the session now use that
    model's saved effort level or its default, not the session's (2.1.317
    changelog; the `model-config` docs carry the rule): set `effort` on an
    `AgentDefinition` when a case depends on it.
- `DOCS_READ_AT_CLI = "2.1.318"`.

## 0.2.1 — 2026-11-02

Re-checked against `claude-agent-sdk` 0.2.176 with its bundled CLI 2.1.316
(docs and changelog read at Claude Code 2.1.316); minimum supported SDK stays
0.2.140. No SDK API change: 0.2.175 and 0.2.176 change only `_cli_version.py`,
`_version.py` and the bundled binary (wheel diff against 0.2.174), `types.py` is
byte-identical, and the 49 options, 6 permission modes, 10 Python hook events,
21 `HookSpecificOutput` members (only `PreCompact` lacks one) and 159 exports
are re-verified against the installed wheel. No runner code changed beyond the
pins and comments; a project copy at 0.2.0 behaves the same and is reported as
older (`DEP001`) only so it picks up the new version string.

- **What a 0.2.0 copy should know.**
  - Startup failures: the 2.1.314 changelog says `claude -p` that fails at
    startup now prints the error and exits 1 (it used to exit 0 with no
    output). That is the changelog's claim; it was not reproduced here: six
    bad flags or configs (`--settings` to a missing file, a bad `--mcp-config`,
    an unknown `--resume`, a bad `--permission-mode`, bad `--agents`, bad
    `--setting-sources`) already exited 1 with the error on stderr on 2.1.310,
    and still do on 2.1.316. Through the SDK (0.2.174 and 0.2.176) such a child
    surfaces as `ProcessError(exit_code=1)` before the first message; the runner
    classifies it as before (`session.classify_exception`: exit 2, outcome
    `NOT_EVALUATED`, never a FAIL). No classification text changed.
  - The 2.1.316 `init` carries 14 `capabilities` (new:
    `ask_user_question_unanswered_v1`) and a new key `ultrathink_available`.
    Capabilities are recorded, never required; `ultrathink_available` is not a
    `SystemInitData` field and is dropped like every undeclared key. Measured
    once live (`tests/fixtures/traces/init_2_1_316.*`).
  - From 2.1.314 the parent no longer keeps each subagent's tool results until
    a long headless/SDK turn ends (changelog). Memory, not billing: cost and
    `max_budget_usd` behaviour are unchanged.
- **`HookMatcher.on_failure` is not supported.** It exists only on upstream
  `main` (`d38e51e`, 2026-11-02, after 0.2.176). The 2.1.316 CLI does not answer
  `hook_on_failure_supported`, so `on_failure="block"` raises
  `CLIConnectionError` at connect (measured). It is not an option, so
  `OPTION_NAMES` stays 49; a test asserts the pinned `HookMatcher` has no such
  field, to be flipped when a release ships it.
- `DOCS_READ_AT_CLI = "2.1.316"`.

## 0.2.0 — 2026-10-29

Re-checked against `claude-agent-sdk` 0.2.174 with its bundled CLI 2.1.310
(docs and changelog read at Claude Code 2.1.312); minimum supported SDK stays
0.2.140. No SDK API change: no release since 0.2.174 (upstream `main` differs
only in its bundled CLI string), `types.py` is byte-identical, and the 49
options, 6 permission modes, 10 Python hook events and 21 `HookSpecificOutput`
members (only `PreCompact` lacks one) are re-verified against the installed
wheel. The minor version moves with the plugin's 0.2.0 release (new skill
`/agent-sdk:agent-design`). The runner's reports changed, so a project copy at
0.1.4 is reported as older (`DEP001`) and offered the upgrade.

- **A turn-limit result states how to size `max_turns`.** The docs
  (`agent-sdk/agent-loop`, read 2026-10-29) now say: count each turn with tool
  calls plus one for the final text-only response; without that extra turn the
  run ends `error_max_turns` with no final response. Measured the same day on
  CLI 2.1.310: one tool call under `max_turns=1` ends `subtype
  "error_max_turns"`, `stop_reason "tool_use"`, `is_error true`, `result` null,
  `num_turns` 2, then `ResultError` from the iterator; with `max_turns=2` the
  run succeeds with the answer. A `terminal` grader's reason now carries that
  sentence (`graders/terminal.py`, `MAX_TURNS_PLUS_ONE`) whenever the run ended
  on the turn limit; verdicts and outcome labels are unchanged. The plugin's
  `RES010` finding and `max_turns` trajectory signature say the same.
- **`\uXXXX`-escaped characters are tolerated.** From Claude Code 2.1.311,
  `--output-format json`/`stream-json` write DEL, C1 and Unicode format
  characters inside strings as `\uXXXX` escapes; the parsed values are
  unchanged. Confirmed with tests: the capture and the trace replay loader
  keep such characters through a round trip, and the plugin's session import
  decodes them. No code change was needed.
- `DOCS_READ_AT_CLI = "2.1.312"` records which Claude Code documentation the
  runner's comments were read against (a test keeps it equal to the plugin's).
- Documentation-only notes (no runner code depends on them): from 2.1.312,
  prompt and agent hooks run at most 24 at a time per session, sub-agents
  included, plus at most 12 that waited past their timeout (a `timeout` under
  1 s counts as 1 s); and `claude_code.safety_event` is no longer sent (it was
  sent 2.1.307–2.1.311). 2.1.311 also fixed `-p`/SDK transcripts being saved
  out of order, which the plugin's session import already reorders.

## 0.1.4 — 2026-10-24

Re-checked against `claude-agent-sdk` 0.2.174 with its bundled CLI 2.1.310
(docs and changelog read at Claude Code 2.1.310); minimum supported SDK stays
0.2.140. No SDK API change since 0.2.168: the 49 options, 6 permission modes,
10 Python hook events and the 19 `ResultMessage` fields are re-verified against
the installed wheel. The runner's behaviour changed, so a project copy at 0.1.3
is reported as older (`DEP001`) and offered the upgrade.

- **A refusal is not an error result.** The Python SDK docs now say
  `ResultMessage.is_error` can be `True` with `subtype="success"`: when
  `stop_reason` is `"refusal"` (the model declined) or
  `"tool_deferred_unavailable"` (a deferred tool was missing on resume), and for
  any other `stop_reason` as an error reported in place of a model response; read
  `stop_reason` first, then `terminal_reason`, then `subtype`. The new
  `RESULT_STOP_REASON_OUTCOMES` maps the two to the outcomes `refusal` and
  `tool_deferred`, and `capture.result_outcome()` classifies a result that way.
  The trace `result` event already carried `subtype`, `is_error`,
  `terminal_reason` and `stop_reason` together (0.1.3, measured on 2.1.310);
  the per-run block of `<case>.result.json` now carries `stop_reason` and
  `is_error` too.
- **Limit wording in a refusal is not a usage limit.** The capture and the
  `ResultError` mapping no longer search a refusal's or a deferred tool's
  result text for limit words, so such a run is never marked NOT_EVALUATED as a
  usage-limit hit. A `ResultError` whose `data["stop_reason"]` is `refusal` or
  `tool_deferred_unavailable` is reported with the error kind `refusal` or
  `tool_deferred` (exit hint 1) instead of `result_error`, and a `terminal`
  grader that does not set `allow_error` names which of the two it saw.
- **The permission-default rationale cites the docs.** "In Claude Code v2.1.302
  or later, `claude -p` and Agent SDK runs with no permission mode set start in
  Manual mode" (`default`; measured again on 2.1.310), and "Before v2.1.302,
  these runs could start in auto mode if they didn't fetch feature flags"
  (`permission-modes#which-mode-a-non-interactive-run-starts-in`). The measured
  2.1.285–2.1.301 detail stays; the runner still forces `dontAsk` when the
  agent leaves the mode unset.
- `init.capabilities` is recorded, never required: 13 strings on 2.1.310
  (`interrupt_requeue_taken_v1` and `lifecycle_wakeup_source_v1` are new). The
  `system`/`commands_changed` message 2.1.301 sent after `init` was not seen on
  2.1.310 and is still tolerated either way.
- Cost note: the bundled CLI 2.1.310 still estimates Sonnet 5.5 cache reads at
  $0.10/Mtok (measured).

## 0.1.3 — 2026-10-17

Re-checked against `claude-agent-sdk` 0.2.168 with its bundled CLI 2.1.301
(docs and changelog read at Claude Code 2.1.302); minimum supported SDK stays
0.2.140. The 49 options, 6 permission modes, 10 Python hook events, 5 effort
levels and the 19 `ResultMessage` fields are unchanged and re-verified against
the installed wheel.

- **`HOOK_EVENTS_WITHOUT_SPECIFIC_OUTPUT` is `("PreCompact",)`.** SDK 0.2.166
  types 21 `*HookSpecificOutput` classes; of the 10 Python events only
  `PreCompact` has none. A `Stop` or `SubagentStop` hook may now return
  `hookSpecificOutput.additionalContext`; blocking a stop is still the
  top-level `decision: "block"`. The CLI reads that dict shape on older SDKs
  too, so the constant is not version-gated.
- **The `init` event records `capabilities`, `fast_mode_state` and
  `fast_mode_disabled_reason` when the CLI sends them** (11 capability strings
  and `off`/`sdk_opt_in_required` measured on 2.1.301). They are read with
  `.get()`, never required, and nothing grades on them. The capture tolerates
  the `system`/`commands_changed` message 2.1.301 sends right after `init`
  (a plain `system` event), the undeclared `init` keys (`original_cwd`,
  `additional_directories`, `memory_paths`, `messaging_socket_path`,
  `per_turn_effort_active`, `view_mode`, `analytics_disabled`,
  `product_feedback_disabled`) and `plugins[]` entries that carry `source`
  instead of `version`.
- **The permission-default rationale is version-ranged.** With
  `permission_mode` unset the CLI picks the mode: a headless session that
  fetches feature flags starts in `default` (measured on CLI 2.1.292 and
  2.1.301, direct API key, telemetry on); on CLI 2.1.285–2.1.301 one that does
  not (third-party provider, telemetry off, first run after an install or
  upgrade) starts in `auto`; 2.1.302+ starts those in `default` too. The runner
  still forces `dontAsk` when the agent leaves the mode unset, and
  `permission_mode_source` keeps its two values.
- **`sandbox` literals accept the released shapes.** `ignoreViolations` is
  `dict[str, list[str]]` (command-pattern substring, `"*"` for all, mapped to
  violation-text substrings; reporting only), and the forwarded-but-undeclared
  `failIfUnavailable` and `filesystem` (`denyWrite`, ...) keys are accepted
  (plugin library `options_ast.sandbox_problems`).
- Cost note: the bundled CLI 2.1.301 estimates Sonnet 5.5 cache reads at the
  list $0.10/Mtok (measured); CLI 2.1.294 used $0.20 (2026-10-11, history).

## 0.1.2 — 2026-10-11

The runner's behaviour changed, so a project copy at 0.1.1 is reported as older
(`DEP001`) and offered the upgrade.

- **`--dry-run` counts sessions, not cases.** `runs` is resolved
  narrowest-first — `--runs`, then the case's own `runs:`, then the tier's, then
  1 — and a case pinning its own repetition outranks the tier, which is the
  design. The dry run now says so: the JSON carries `sessions_total` (the sum of
  the per-case runs; one session per run, since a `turns:` or `simulated_user`
  case replays inside the one session) and per-case `runs`, `sessions` and
  `runs_source` (`"cli"` | `"case"` | `"tier"` | `"default"`), and the prose
  prints `sessions: 11 (3 cases pin runs: 3)`. The plugin's `run_evals.py
  --dry-run` reports the same total. Before this, the worked example's `pr` tier
  read as 5 sessions and started 11.

## 0.1.1 — 2026-10-11

Re-checked against `claude-agent-sdk` 0.2.165 with its bundled CLI 2.1.294;
minimum supported SDK stays 0.2.140. `types.py` is byte-identical to 0.2.162, so
the 49 options, the 6 permission modes, the 10 Python hook events, the 5 effort
levels and the `ResultMessage` fields are unchanged and re-verified against the
installed wheel rather than against the test stub.

- **`permission_mode` is resolved by the runner.** An agent whose
  `build_options()` leaves it `None` now gets `permission_mode="dontAsk"`, and
  the trace `init` event records who decided: `permission_mode_source: "agent"`
  (the agent's options or a case's `overrides` set a mode) or `"runner-default"`.
  `--dry-run` prints both. An unset mode is not `default`: from CLI 2.1.285 a
  headless session without the interactive feature flags can start in `auto`,
  where a classifier reviews each tool call and a bare allow rule no longer
  settles it, so a run's permission rules were not knowable before.
- **The `result` event says what was billed, and on what basis.**
  `models_billed` lists every model in `model_usage` and `cost_basis_list` is
  true when none reported a negotiated rate. Measured 2026-10-11: CLI 2.1.294
  bills its own background work to `claude-haiku-5-5` unasked, so the agent's
  model is not the whole cost. `costBasis` and `thinkingTokens` are on the wire
  but not on the 0.2.165 `ModelUsage` TypedDict, so both are read with `.get()`.
  The `budget` grader's help now says `max_budget_usd` is a soft cap: the
  estimate can finish over it, and only the next request is refused.
- **An imported session reports its own cost.** A session JSONL with a
  `cost-state` line (what `entrypoint: "sdk-py"` sessions write) becomes a
  synthesised `result` event carrying `total_cost_usd`, `duration_ms` and
  `model_usage`, marked `imported_cost: true`. `budget` graders can now be
  decided on imported evidence; `terminal` and `structured_output` abstain on
  one, because a cost line has no subtype, `terminal_reason` or `num_turns`.
  A `claude -p` session writes no such line and still yields no result event.
- Model policy copies added beside the option tuples: `CURRENT_MODELS` (Sonnet 5.5,
  Opus 5.5, Fable 5.1 and **Haiku 5.5**), `DEPRECATED_MODELS`
  (`claude-sonnet-4-5-20250929` retires 2026-11-30), `RETIRING_MODELS` and
  `RETIRED_MODELS`. The default model and judge model are unchanged.

## 0.1.0 — 2026-09-30

First release. Built against `claude-agent-sdk` 0.2.162 with bundled CLI 2.1.285.

- `run`, `list-tools`, `replay`, `version`, `whoami`. One JSON object as the last
  stdout line of each; exit codes 0/1/2/3.
- Trace (`agent-sdk-skills.trace/1`), result (`.result/1`) and aggregate
  (`.aggregate/1`) schemas, all snake_case and language-neutral.
- Eleven free graders (`regex`, `tool_used`, `tool_order`, `no_tool`,
  `trajectory`, `file_exists`, `structured_output`, `budget`, `hook_event`,
  `final_text`, `terminal`) and one judge grader (`llm`).
- In-process MCP mocks from `evals/mocks/<server>/<tool>.md`, hook-based fault
  injection with a seeded RNG, and a persona-driven simulated user.

Behaviour that came out of measuring the SDK rather than reading it:

- `setting_sources=[]` and `strict_mcp_config=True` are forced on every run.
- `StructuredOutput` is a synthetic tool name the CLI uses to deliver
  `output_format` results; tool graders skip it unless a grader names it.
- `Task` and `Agent` are the same tool under two names and match each other.
- `total_cost_usd` is a session running total, so the trace records
  `cost_delta_usd` and a case's cost is the last total, not a sum.
- `budget.max_turns` is the grader's own ceiling: a successful run reported
  `num_turns=2` under `max_turns=1`. Assert a tripped limit with `terminal`.
- `ToolResultBlock.is_error` is `null` on success, not `False`.
- A `hook_event` grader without its hook installed is NOT_EVALUATED, not FAILED:
  `include_hook_events=True` alone emits nothing.
- Only a `rejected` rate limit stops the suite; `allowed_warning` fired on every
  measured healthy run and is recorded, not acted on.
- `ResultError` is caught before `ProcessError`, which it subclasses.
- `whoami` reports `kind`, `cost_basis`, `plan`, `auth_method` and
  `api_provider` only; `claude auth status` also returns `email`, `orgId` and
  `orgName`, which are dropped before anything is printed or written.
