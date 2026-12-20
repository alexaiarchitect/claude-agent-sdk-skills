# `ClaudeAgentOptions`: all 52 fields

Read from the installed dataclass, `claude-agent-sdk` 0.2.200 (`ClaudeAgentOptions`, `types.py:2601-3142`; 49 fields from
0.2.174 to 0.2.180, 50 from 0.2.181 (`client_app`), 52 from 0.2.194 (`wait_for_background_agents`, `ask_when_auto_mode_cannot_check`);
line numbers moved again in 0.2.184, 0.2.190, 0.2.191 and 0.2.194). It is a plain `@dataclass`, so an unknown or misspelled
keyword raises `TypeError` at construction, and `dataclasses.replace()` works for per-case overrides.

**O** = a case may override it (JSON-expressible, not runner-owned). **R** =
runner-owned: a case that sets it breaks isolation or is not serialisable.

## What the model is and how hard it thinks

| Field | Type | Default | | Note |
|---|---|---|---|---|
| `model` | `str \| None` | `None` | O | unset means Claude Code's default for the account: Opus 5.5 on every plan and on the API unless a model is saved there (`model-config`, 2026-11-14; measured 2026-11-10 with an API key: `claude-opus-5-5`). From 2.1.311 the `[1m]` suffix is dropped from names where it has no effect (still accepted) |
| `fallback_model` | `str \| None` | `None` | O | one id or a comma-separated chain |
| `effort` | `EffortLevel \| None` | `None` | O | `low` `medium` `high` `xhigh` `max`; the SDK side of Claude Code's `/effort` (passed as `--effort`). Higher levels mostly buy more verification and edge-case checking, not a better approach (`agent-deploy/references/cost-controls.md`, article of 2026-09-25) |
| `thinking` | `ThinkingConfig \| None` | `None` | O | `{"type":"adaptive"}`, `{"type":"enabled","budget_tokens":N}`, `{"type":"disabled"}`, optional `display`. On Bedrock and on Google Cloud's Agent Platform Claude Code omits `display` for Opus 4.6, Sonnet 4.6, Haiku 4.5 and earlier models, so those use their default (docs 2026-11-06) |
| `max_thinking_tokens` | `int \| None` | `None` | O | **deprecated**, use `thinking` |
| `betas` | `list[SdkBeta]` | `[]` | O | only `"context-1m-2025-08-07"` |

## What it may call

| Field | Type | Default | | Note |
|---|---|---|---|---|
| `tools` | `list[str] \| ToolsPreset \| None` | `None` | O | **availability**. `[]` removes every built-in; `{"type":"preset","preset":"claude_code"}` restores the CLI set. MCP tools unaffected |
| `allowed_tools` | `list[str]` | `[]` | O | **permission only**. Pre-approves; never restricts. Its rules **add to** those in the settings files the session loads (lists merge, docs 2026-11-21). Globs allowed after a literal `mcp__<server>__` prefix; an MCP tool is pre-approved by its full name `mcp__<server>__<tool>` (the SDK docstring says so from 0.2.195). Never approves a read from a **network path** — see below |
| `disallowed_tools` | `list[str]` | `[]` | O | **both**. A bare name removes the tool from context; a scoped rule (`Bash(rm *)`) denies matching calls in every mode |
| `skills` | `list[str] \| "all" \| None` | `None` | O | "Limits the main agent's skills": subagents and dispatch by name are not restricted. Exact names only; rejects wildcards with `ValueError` since 0.2.129. The SDK adds the skills you enable to `allowed_tools`; with an explicit `tools` list, include `"Skill"` (docs 2026-11-21) |
| `mcp_servers` | `dict \| str \| Path` | `{}` | R | the runner substitutes mocks here |
| `strict_mcp_config` | `bool` | `False` | O | ignore `.mcp.json`, user settings, plugin servers and claude.ai connectors |
| `permission_prompt_tool_name` | `str \| None` | `None` | R | the MCP tool it names must answer with **one text block** holding `{"behavior": "allow"}` or `{"behavior": "deny", "message": …}` and **no `structuredContent`** (`FastMCP(structured_output=False)`), or Claude Code refuses the waiting call with `Permission prompt tool returned an invalid result` (`errors`, read 2026-11-14). Nothing answers a prompt without it or `can_use_tool`: from 2.1.326 some Bash and `bypassPermissions` calls ask, and are refused where no one can answer |
| `can_use_tool` | `CanUseTool \| None` | `None` | R | a callable the SDK calls when the permission flow resolves to a prompt; skipped for a call an `allowed_tools` entry, a settings allow rule or the mode approves (use a `PreToolUse` hook to check those, and reads inside the working directories). On **0.2.183 and earlier** a whole-tool rule in `updated_permissions` (`PermissionRuleValue(tool_name="WebSearch")`, no `rule_content`) goes out as `"ruleContent": null`; Claude Code rejected it and ignored every update in that response (measured 2026-11-17). **Fixed in 0.2.184** (`PermissionUpdate.to_dict()`, `types.py:148-232`): `ruleContent` omitted when `rule_content` is None, `destination` defaults to `"session"`, `ValueError` on a missing `rules`/`behavior`/`mode`/`directories` or an unknown `type`; an allow whose updates can't all be sent is still allowed with **none** applied and a warning logged (`types.py:304-312`). `rule_content=""` is still sent as `""` (measured 2026-11-21). From 0.2.191 a `PermissionResultDeny` with a blank `message` reaches Claude as `Permission to use <tool> has been denied.` (measured 2026-12-13). **Without it** (and without `--permission-prompt-tool`), outside `dontAsk` a call that would prompt is **denied** unless a rule or hook approves it: measured on 2.1.332 (2026-11-28), a `SystemMessage(subtype="permission_denied")`, an `is_error` tool result, and a `success` result whose `permission_denials` lists the call — no prompt, no hang |
| `ask_when_auto_mode_cannot_check` | `bool` | `False` | O | 0.2.194+, Claude Code 2.1.339+: where auto mode's check is missing (a gateway that drops it), the calls that need it go to `can_use_tool` with `ToolPermissionContext.auto_mode_unchecked=True` instead of being denied. Claude Code still denies some itself (the check timed out) and denies all once the session loads any custom auto mode block rule (Python page, 2026-12-20); an allow covers that call only (`updated_permissions` dropped). No effect without `can_use_tool`, so none in this plugin's runner. Turn it on only if a person answers |

## How it behaves

| Field | Type | Default | | Note |
|---|---|---|---|---|
| `system_prompt` | `str \| preset \| custom \| file \| None` | `None` | O | unset = the SDK's minimal prompt, not the `claude_code` preset |
| `permission_mode` | `PermissionMode \| None` | `None` | O | `default` `acceptEdits` `plan` (docs: "Claude explores and plans") `bypassPermissions` `dontAsk` `auto`; `dontAsk` = "Deny calls that would otherwise prompt" (Python page, 2026-11-21). `None` is **not** the same as `"default"` — see below |
| `agents` | `dict[str, AgentDefinition] \| None` | `None` | O | programmatic subagents; take precedence over `.claude/agents/*.md` of the same name. An `AgentDefinition`'s `mcpServers` are **added** to the servers it inherits (docs 2026-12-05) |
| `hooks` | `dict[HookEvent, list[HookMatcher]] \| None` | `None` | R | callables; the runner adds its capture and fault hooks here. `HookMatcher` fields: `matcher`, `hooks`, `timeout`, and from 0.2.177 `on_failure` (`"continue"`/`"block"`/`None`; `HOK011`, `hooks-catalog.md`). A `PreToolUse` callback returning `{}` makes no decision, so the normal permission flow applies. Keys are the ten Python events only: `PreSkillShellCommand` (2.1.332) is a settings-file event, and the SDK hooks page's `WorktreeCreate` (which must return `hookSpecificOutput.worktreePath`, 2026-11-28) is not a Python `HookEvent` either |
| `output_format` | `dict \| None` | `None` | O | only `{"type":"json_schema","schema":{...}}` is acted on |
| `verbatim_prompts` | `bool` | `False` | O | needs CLI 2.1.248+ |
| `sandbox` | `SandboxSettings \| None` | `None` | O | `ignoreViolations` is `dict[str, list[str]]` from 0.2.166 (`types.py:1353`), as the Python page now documents: each key matches part of a command or `*`, each value lists text to match in a violation line, and "A matching access is still blocked" — it filters the report only; `allowAllUnixSockets` also covers Linux VM sockets (`AF_VSOCK`); from **0.2.191** 13 keys are declared (`failIfUnavailable`, `filesystem`, `credentials`, `enableWeakerNetworkIsolation`, `allowAppleEvents`, `ripgrep` added; network `strictAllowlist`, `tlsTerminate`) and the option **merges into `settings`' `sandbox` block** key by key, the option winning, deny lists and credential entries combined (up to 0.2.190 it replaced the block; measured offline 2026-12-13); `allowNestedUserNamespaces` and `allowNewRepositories` are forwarded though undeclared; with `failIfUnavailable` set `query()` raises `ResultError` (reason in `errors`) when the sandbox can't start, except in an Anthropic-hosted environment, which starts with a warning and enforces no `filesystem`/`network` rules (docs 2026-11-17); `autoAllowBashIfSandboxed` defaults to **`False`** from SDK 0.2.182 / Claude Code 2.1.324 (it was `True`; the SDK docstring still says `True`): sandboxed Bash goes through the normal permission flow unless you set it, and auto mode ignores it from 2.1.345 |
| `plugins` | `list[SdkPluginConfig]` | `[]` | O | |

## Ceilings

| Field | Type | Default | | Note |
|---|---|---|---|---|
| `max_turns` | `int \| None` | `None` | O | count each turn with tool calls, plus one for the final text-only response; without it the run ends `error_max_turns` with no final response. Measured 2026-10-29: one needed tool call with `max_turns=1` → `subtype error_max_turns`, `stop_reason tool_use`, `is_error True`, `num_turns 2`, no final text. With streaming input the session stays alive past a cap result and "the max-turns count starts over" (`agent-sdk/configuration`, 2026-11-28) |
| `max_budget_usd` | `float \| None` | `None` | O | client-side estimate; counts subagent spend; ends the query with `error_max_budget_usd`. A **soft** cap: the estimate can pass the value, so leave headroom |
| `task_budget` | `TaskBudget \| None` | `None` | O | `{"total": <tokens>}`: the model sees what is left and paces itself (an API beta). It stops nothing, and a total that is too small makes the agent wrap up early (`agent-design/references/harness-pruning.md`) |
| `load_timeout_ms` | `int` | `60000` | O | |
| `max_buffer_size` | `int \| None` | `None` | O | longest single message the SDK accepts from the CLI, **in characters** (the docs; the SDK's error text says bytes); `None` = 1,048,576; longer raises `CLIJSONDecodeError … exceeded maximum buffer size`. A Read of a PDF of ~393 KB or a screenshot holds base64 twice and can reach it: set `64 * 1024 * 1024`. After the error `disconnect()` the client (Claude Code keeps running) and start a new one with the larger limit and `resume` set to the stored `session_id` (troubleshooting, 2026-12-01: "keep each user's session ID and resume with it"); `continue_conversation=True` only when the app runs one conversation at a time |

## Where it runs and what it loads

| Field | Type | Default | | Note |
|---|---|---|---|---|
| `cwd` | `str \| Path \| None` | `None` | R | the runner forces a fresh directory per run |
| `cli_path` | `str \| Path \| None` | `None` | R | the **only** way to use the PATH `claude` instead of the bundled binary |
| `settings` | `str \| None` | `None` | O | a path or inline JSON. Permission rules and most other lists **merge** with the user/project/local files; most single values override them; managed policy ranks higher (docs 2026-11-21). From 0.2.182 a path is read relative to `cwd` and settings that cannot be loaded raise `CLIConnectionError` at connect (a missing file used to be logged and skipped), and Claude Code 2.1.325 stops at start-up when settings that turn the sandbox on fail validation instead of running Bash unsandboxed. From 0.2.190 a relative path that starts with `-` is passed as `./<path>`, and `--settings` stays two arguments while most valued options travel as one `--flag=value` (measured argv, 2026-12-05) |
| `setting_sources` | `list[SettingSource] \| None` | `None` | O | `user` `project` `local`. Unset behaves like the CLI: everything loads. `[]` disables those three; managed policy and `~/.claude.json` are still read (`claude-code-features`, 2026-11-28) |
| `add_dirs` | `list[str \| Path]` | `[]` | O | |
| `env` | `dict[str, str]` | `{}` | O | **merged** into the inherited environment in Python (replaced, in TypeScript). Cannot remove an inherited variable. `API_TIMEOUT_MS` here is "how long each request attempt can wait for response headers" (default `600000`, `0` = no limit on 2.1.305+), not a cap on a streaming response. A loaded settings file's `env` block can override these values (Python page, 2026-12-13): use `setting_sources=[]` |
| `client_app` | `str \| None` | `None` | O | 0.2.181+: your app's label (`"my-app/1.0.0"`), sent on API requests; sets `CLAUDE_AGENT_SDK_CLIENT_APP` for the subprocess and wins over a value in `env`; must be valid in an HTTP header (a character above U+00FF stops every request); `""` sends none. With neither set, a subscription-signed-in session sends the installed distribution's name once a qualifying Claude Code exists ("No released Claude Code qualifies yet"); API-key, Bedrock, Vertex, Foundry and telemetry-off sessions send nothing (`types.py:3126`) |
| `extra_args` | `dict[str, str \| None]` | `{}` | O | raw CLI flags; `await-initialize`: see `resume`; with `sandbox` set, `extra_args["settings"]` is used when `settings` is unset and never sent as a second `--settings` (0.2.191+) |
| `user` | `str \| None` | `None` | O | the OS user the CLI runs as; it keeps the parent's groups and environment, `HOME` included (Python page, 2026-11-28) |

## Sessions

| Field | Type | Default | | Note |
|---|---|---|---|---|
| `continue_conversation` | `bool` | `False` | R | as `resume`: a deferred tool call runs again unless `env` sets `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` (2.1.328; Claude can still repeat the call; ignored in a settings `env`). With `session_store` set, 0.2.191+ no longer sends `--continue`: the store decides, and an empty one starts fresh |
| `resume` | `str \| None` | `None` | R | a session that ended `tool_deferred_unavailable`: resumed with a prompt, the prompt by default doesn't reach Claude and the call stays pending (docs 2026-11-17; before 2.1.319 it was answered without the tool); "drop the call" to go on without it. Pass `mcp_servers`, `settings`, `tools`, `allowed_tools` and `disallowed_tools` again: the CLI restores none of them (`sessions`, 2026-11-21; `context-and-settings.md`). **On 0.2.190 a call that your `PreToolUse` hook deferred ran again before the SDK had registered that hook** (measured 2026-12-08). **0.2.191+** passes `--await-initialize` itself on a resume with the bundled CLI and keeps an empty prompt stream's input open while the run is under way: measured 2026-12-13 on 0.2.193, the deny held in 3 of 3 and an `allow` on an empty stream ran. With `cli_path` set to another CLI (2.1.261+) still pass `extra_args={"await-initialize": None}`; sent twice it is harmless. Details: `hooks-catalog.md` |
| `resume_session_at` | `str \| None` | `None` | R | |
| `resume_drops_turn` | `str \| None` | `None` | R | |
| `fork_session` | `bool` | `False` | R | |
| `session_id` | `str \| None` | `None` | R | |
| `session_store` | `SessionStore \| None` | `None` | R | an object; mirrors transcripts, not `CLAUDE.md` |
| `session_store_flush` | `SessionStoreFlushMode` | `"batched"` | O | or `"eager"` |
| `wait_for_background_agents` | `bool` | `False` | R | 0.2.194+, Claude Code 2.1.284+: `receive_response()` reads on past the first result until Claude Code reports idle, yielding the turns (and `ResultMessage`s) a background subagent's report starts. No limit while a background subagent or workflow the SDK saw start is running; otherwise `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` (10 min, `0` = none; the clock stops while `can_use_tool` answers). Ends early when you send another prompt after your answer arrived; ignores background Bash; no effect with `CLAUDE_CODE_BG_TASKS_REPORT_RUNNING=0` or `CLAUDE_CODE_SDK_READS_SESSION_STATE=0`; every prompt then goes out with a `uuid`; `query()` ignores it. SDK source and CHANGELOG, not on the Python page as of 2026-12-20. Runner-owned here: several results per prompt |
| `enable_file_checkpointing` | `bool` | `False` | R | required by `rewind_files()`. In `-p`/SDK sessions a `fileCheckpointing` setting is ignored unless managed settings set it to `false`, which then keeps checkpointing off whatever this says (2.1.331+, settings page 2026-11-28) |

## What you see of the run

| Field | Type | Default | | Note |
|---|---|---|---|---|
| `include_partial_messages` | `bool` | `False` | O | |
| `include_hook_events` | `bool` | `False` | O | emits nothing unless a hook is actually registered |
| `forward_subagent_text` | `bool` | `False` | O | |
| `stderr` | `Callable[[str], None] \| None` | `None` | R | a callable |
| `debug_stderr` | `Any` | `sys.stderr` | R | **deprecated and no longer read by the transport** |

## Two carve-outs the tables cannot hold

**`permission_mode=None` does not mean `"default"`.** With the mode unset the CLI resolves it: `permissions.defaultMode` from a
settings file where one applies, otherwise the built-in default. On Claude Code **2.1.285–2.1.301** a session that fetched no
feature flags (third-party provider or gateway, telemetry off) could start in **`auto`**, where broad allow rules such as a bare
`Bash` are dropped; the docs now say "In Claude Code v2.1.302 or later, `claude -p` and Agent SDK runs with no permission mode
set start in Manual mode" (`default`). A session in `auto` that `set_model()`s to a model without auto support drops to
`default` (2.1.299+); from 2.1.307 `set_model()` waits up to 15 s for the API to confirm the model, and `set_model()` with no argument switches to Claude Code's default model. Pass `"default"` or `"dontAsk"`
explicitly — `lint_agent.py` reports the omission as `OPT013`; this plugin's runner supplies `"dontAsk"` when it is unset.

**Network paths are outside the allow system** (2.1.292+): a UNC or `/net` read has its own check that no allow rule,
`PreToolUse` `"allow"` or classifier bypasses, and `dontAsk` **denies** it (`agent-harness/references/permission-model.md`).

## Reading the result: `stop_reason` before `is_error`

`ResultMessage.is_error` is always `True` on the `error_*` subtypes. "On `subtype="success"` it is `True` in three cases. Check
`stop_reason` to tell them apart": **`"refusal"`** (the model declined; the text is in `result`, or in the preceding
`AssistantMessage` when `result` is empty), **`"tool_deferred_unavailable"`** (a deferred tool was gone on resume; see
`hooks-catalog.md`), and any other value — an error reported in place of a model response (read `terminal_reason`, `result`,
`api_error_status`). So check `stop_reason`, then `terminal_reason`, then `subtype`: a refusal's `terminal_reason` "can read
`"completed"` or `"api_error"`". A single-shot `query()` then raises `ResultError` (its `.data` is the raw result); the docs
branch `if e.data.get("stop_reason") == "refusal":` before `elif e.terminal_reason == "api_error":`. A declined run has no
`structured_output`. A failed API request (sign-in, rate limit) also ends as `success` with `is_error: true`, and `result` then
holds the error text, possibly empty (agent-loop and headless pages, 2026-12-20; a rejected API key gave `Invalid API key · Fix
external API key` on 2.1.353, measured 2026-12-20): read `is_error` before `result`. A crash can end with no result at all. No
lint rule checks this; review it by hand.

## Not fields: two functions and two result keys

- `fork_session(session_id, directory=None, up_to_message_id=None, title=None)
  -> ForkSessionResult` copies a transcript into a new session; `ValueError` for
  a malformed UUID, an empty session or an unknown `up_to_message_id`,
  `FileNotFoundError` for a missing session. A fork carries **no file
  checkpoints from before it**, so `rewind_files()` cannot reach back past it.
  Distinct from the `fork_session: bool` option, which forks on resume.
- `ClaudeSDKClient.get_context_usage() -> ContextUsageResponse` includes the
  data `/context` shows: `categories`, `totalTokens`, `maxTokens`,
  `rawMaxTokens`, `percentage`, `model`, `isAutoCompactEnabled`, `memoryFiles`,
  `mcpTools`, `agents`, `gridRows`, plus optional `autoCompactThreshold`,
  `deferredBuiltinTools`, `systemTools`, `systemPromptSections`, `slashCommands`,
  `skills`, `messageBreakdown`, `apiUsage` — an **unbilled** off-stream request.
- `ModelUsage` rows in `ResultMessage.model_usage` carry `costBasis`
  (`list` | `managed` | `unknown`, Claude Code 2.1.246+) and `thinkingTokens`
  on the wire, and **neither is on the 0.2.189 TypedDict** — read both with
  `.get()`. Measured 2026-10-11: `costBasis == "list"` on an API key, and the
  dict held two models (the agent's and the CLI's background Haiku 5.5).
- `credential_expires_at` (Claude Code 2.1.318 changelog; not in the docs) is in
  `claude -p --output-format json` results only when a stored claude.ai sign-in
  is in use (absent with an API key, measured 2026-11-04). It is **not** a
  `ResultMessage` field: the SDK's parser drops unknown result keys. That JSON
  has no `permission_mode` key either; the mode is in the stream `init`.

## Built-in tool output: the shapes moved

A `PostToolUse` `updatedToolOutput` must match the tool's own shape or it is
rejected and the original kept. **Edit** returns `filePath`, `oldString`,
`newString`, `originalFile`, `structuredPatch`, `userModified`, `replaceAll`,
`gitDiff` (no `message`, `replacements`, `file_path`); **Write** `type:
"create"|"update"`; **Monitor** adds `keptInSandboxByCheck` (`bool | None`, Python page 2026-11-28); **Read** branches on `type` under `file` (from 2.1.317 an
unchanged file is read again, not stubbed); **Glob** and **Grep** carry counts
and `filenames`; the Python docs page lists every shape.

## Literals worth memorising

- `PermissionMode`: `default`, `acceptEdits`, `plan`, `bypassPermissions`,
  `dontAsk`, `auto` — six.
- `SettingSource`: `user`, `project`, `local` — three. `EffortLevel`: `low`,
  `medium`, `high`, `xhigh`, `max` — five.
- `HookEvent` (Python): `PreToolUse`, `PostToolUse`, `PostToolUseFailure`,
  `UserPromptSubmit`, `Stop`, `SubagentStop`, `PreCompact`, `Notification`,
  `SubagentStart`, `PermissionRequest` — ten. **Not** `SessionStart`/`SessionEnd`.
  Only `PreCompact` lacks a `hookSpecificOutput` type (0.2.166+).
- `SdkBeta`: `context-1m-2025-08-07` — one. `SessionStoreFlushMode`: `batched`, `eager`.
- Result `subtype`: `success`, `error_max_turns`, `error_during_execution`,
  `error_max_budget_usd`. `terminal_reason`: `completed`, `max_turns`,
  `aborted_streaming`, `aborted_tools`, `api_error`. `stop_reason` (on
  `success`): `end_turn`, `tool_use`, `tool_deferred`, `refusal`,
  `tool_deferred_unavailable`, …

## Deprecated (still accepted), and what is not there

Deprecated: `max_thinking_tokens` (use `thinking`), `debug_stderr` (the
`stderr` callback), `"Skill"` in `allowed_tools` (the `skills` option).
`temperature`, `top_p` and `max_tokens` are not options in either language; set
`effort` or a spend cap, or call the Messages API. There is no state store:
nothing among the 52 fields or the seven message types carries agent state, so
assert state through files, `structured_output` or mock call records.

## Released in 0.2.166 (gate as "0.2.166+")

0.2.166 added richer hook inputs, 13 more `*HookSpecificOutput` types (21 in
all) and a documented init shape; `ClaudeAgentOptions` is exactly these 52 (49 before 0.2.181,
50 before 0.2.194) fields. Guard those names on 0.2.140–0.2.165. **`SystemInitData`** types
`SystemMessage.data` for `system`/`init`: `claude_code_version`, `cwd`, `tools`,
`mcp_servers`, `model`, `permissionMode`, `apiKeySource`, `skills`, `plugins`,
`fast_mode_state?` (`off`/`cooldown`/`on`), `fast_mode_disabled_reason?`
(`sdk_opt_in_required` measured) and `capabilities?`, among others. Use `capabilities` to **feature-detect instead of
comparing versions**, ignoring unknown strings: CLI 2.1.353 sends 33 (2.1.346: 27; added
`ask_remote_control_permission_v1`, `mcp_set_servers_starts_in_v1`, `rewind_if_unanswered_v1`,
`rewind_refuse_if_open_elsewhere_v1`, `rewind_replaces_restart_v2`, `voice_call_talk_line_v1:next`; measured 2026-12-20); CLI 2.1.337 sends 25 (`comment_images_v1` and
`file_attachments_keep_existing_v1` added, `silent_resend_files_v1` gone, measured 2026-12-05: 33 init keys through the SDK, 32
from `-p`, no `keep_alive` line); CLI 2.1.334 sends 24 (the undocumented `lifecycle_idle_v1` added, measured 2026-12-01; 2.1.333 still 23); CLI 2.1.332 sends 23 (`mcp_call_soft_error_result_v1` added, measured 2026-11-28); CLI 2.1.330 sends 22 (`get_usage_detached_v1` and `withdrawn_tools_v1` added, measured 2026-11-21), 2.1.326 and 2.1.327 send 20 (`silent_resend_files_v1` added, measured 2026-11-17), 2.1.325 sends 19 (2.1.319 and 2.1.321 send 15), adding the undocumented
`mcp_call_check_permissions_v1` (recorded, never required) to the 14 that 2.1.316 and 2.1.318 sent (the `interrupt_*_v1` four, `msg_lifecycle_v1`,
`request_marker_lists_v1`, `ask_user_question_unanswered_v1`,
`lifecycle_wakeup_source_v1`, `sdk_mcp_tools_list_changed`, `sdk_mcp_manifests`,
`mcp_read_resource_v1`, `mcp_tool_ui_meta_v1`, `ui_surface_v1`,
`mcp_call_result_not_for_model_v1`); 2.1.310 sent 13. Read every key with
`.get()`: CLIs also send undeclared keys (`original_cwd`, `memory_paths`,
`view_mode`, `ultrathink_available` from 2.1.316, `ultrathink_typed_raises` from
2.1.318, `additional_directories` and, after a uuid-stamped prompt, `user_message_uuids` on 2.1.326, `served_by_anthropic` on 2.1.330, `sandbox_enabled` on 2.1.332, and from 2.1.333 an ISO `written_at` timestamp on `init` and
`result`). Don't pin `tools`, `agents` or `plugins`: they are flag-gated, and on the same 2.1.332 binary `WebFetch` and a
`web-fetch` agent came and went between 2026-11-28 and 2026-12-01 (`agent-harness/references/subagent-design.md`).

---

Sources: `claude-agent-sdk` 0.2.200, installed at
`site-packages/claude_agent_sdk/types.py:2601-3142` (the 52 fields in
declaration order), `:25` `PermissionMode`, `:30` `SdkBeta`, `:33`
`SettingSource`, `:37` `EffortLevel`, `:148` `PermissionUpdate`, `:333` `HookEvent`, `:913` `on_failure`, `:1962`
`ResultMessage`, `:2471` `ThinkingConfig`;
<https://code.claude.com/docs/en/agent-sdk/python#claudeagentoptions> (also
`ResultMessage.is_error`, `ResultError`, `API_TIMEOUT_MS`), `_errors.py:56`
(`ResultError`), the Claude Code `CHANGELOG.md` (2.1.305, 2.1.307, 2.1.317 Read stub),
<https://code.claude.com/docs/en/agent-sdk/custom-tools#control-tool-access>,
<https://code.claude.com/docs/en/agent-sdk/permissions#allow-and-deny-rules>,
<https://code.claude.com/docs/en/agent-sdk/configuration#load-settings-files>,
<https://code.claude.com/docs/en/agent-sdk/agent-loop#turns-and-budget> (the
`max_turns` "+1" rule), <https://code.claude.com/docs/en/agent-sdk/configuration>
(`set_model()` with no model; 2026-11-28, the max-turns reset),
<https://code.claude.com/docs/en/hooks> (the `-p` PermissionRequest denial, 2026-11-28),
<https://code.claude.com/docs/en/agent-sdk/session-storage>,
<https://code.claude.com/docs/en/permission-modes>,
<https://code.claude.com/docs/en/permissions#network-paths>,
<https://code.claude.com/docs/en/agent-sdk/permissions> (auto mode and
`set_model()`), <https://code.claude.com/docs/en/headless> (`init.capabilities`),
<https://code.claude.com/docs/en/settings-reference> (`sandbox.filesystem.denyWrite`,
`sandbox.failIfUnavailable`, `sandbox.ignoreViolations`); the Python page's
`SandboxIgnoreViolations` and `thinking.display` text read 2026-11-08;
<https://claude.dev/blog/spending-your-effort/> ("Using Claude Code: Spending your effort",
2026-09-25, what effort buys); `types.py:1728`
`SystemInitData`, `:1710` `FastModeState`, `:1714` `FastModeDisabledReason`,
`:1353` `SandboxIgnoreViolations`, `:1368` `SandboxSettings`. The
`max_turns=1 -> num_turns=2` result was measured by this plugin on 2026-09-30;
`costBasis`, `thinkingTokens` and the two-model `model_usage` 2026-10-11 (SDK
0.2.165, CLI 2.1.294); the init keys, capabilities and fast-mode values
2026-10-17 to 2026-11-02 (CLI 2.1.292–2.1.316) and 2026-11-04 (CLI 2.1.318, with
the `-p` JSON keys); the CHANGELOG 2.1.318 (`credential_expires_at`). Re-read 2026-10-11 against claude-agent-sdk 0.2.165 / Claude Code 2.1.296 docs; re-read 2026-10-24 against claude-agent-sdk 0.2.174 / Claude Code 2.1.310 docs (line numbers re-pinned); `max_turns=1` re-measured 2026-10-29; `[1m]` from the 2.1.311 changelog.
Line numbers re-pinned to 0.2.178 on 2026-11-04, 0.2.182 on 2026-11-14, 0.2.183 on 2026-11-17 and 0.2.187 on 2026-11-21 (identical in 0.2.189), 0.2.190 on 2026-12-05 (+1 from 2569; `_internal/transport/subprocess_cli.py` and the
v0.2.190 release, and the `main` commit `6a1d71e` for `continue_conversation`); 25 capabilities on 2.1.337 (2026-12-05); 15 capabilities measured on 2.1.319 (2026-11-08) and 2.1.321, 19 on 2.1.325 (2026-11-14), 20 on 2.1.326/2.1.327 (2026-11-17), 22 on 2.1.330 (2026-11-21), 23 on 2.1.332 and the default-mode denial (2026-11-28); the `PermissionUpdate` dicts measured on 0.2.183 (2026-11-17) and 0.2.187 (2026-11-21), <https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.184>; <https://code.claude.com/docs/en/agent-sdk/python> ("Agent SDK reference - Python", 2026-11-21, `skills`, rules merge, `dontAsk`), <https://code.claude.com/docs/en/agent-sdk/skills> ("Extend agents with skills", 2026-11-21), <https://code.claude.com/docs/en/agent-sdk/hooks> ("Intercept and control agent behavior with hooks", 2026-11-21, `{}`), <https://code.claude.com/docs/en/sessions> ("Manage sessions", 2026-11-21), <https://code.claude.com/docs/en/env-vars> ("Environment variables", 2026-11-21, `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME`); <https://code.claude.com/docs/en/agent-sdk/troubleshooting#large-tool-calls-and-results> (`max_buffer_size`).
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs (v0.2.191: the resume fix, `continue_conversation` with a store, the blank
deny, the `sandbox` merge and keys; init 27 capabilities on 2.1.346). Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs (the
two 0.2.194 fields from the SDK source, CHANGELOG and Python page; agent-loop and headless pages for the error `success`; init 33 capabilities).
