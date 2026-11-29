# Hooks: all ten Python events, and what each one may return

The Python SDK's `HookEvent` literal has exactly **ten** values. The TypeScript SDK has about thirty. A `hooks={"SessionStart":
...}` key in Python is not an error — it is simply never called (`HOK020`).

| Event | When it fires | Distinctive input fields | `hookSpecificOutput` |
|---|---|---|---|
| `PreToolUse` | a tool call is requested, before it runs | `tool_name`, `tool_input`, `agent_id`/`agent_type` inside a subagent | `permissionDecision` (`allow`/`deny`/`ask`/`defer`), `permissionDecisionReason`, `updatedInput`, `additionalContext`; it doesn't fire for a skill's injected `` !`cmd` `` lines (see `PreSkillShellCommand` below), and from 2.1.332 an `ask` reason shows on Read/Grep/Glob/Edit/Write prompts too |
| `PostToolUse` | the tool returned | `tool_name`, `tool_input`, the result | `additionalContext`, `updatedToolOutput` (any tool), `updatedMCPToolOutput` (**MCP tools only — not deprecated**; prefer `updatedToolOutput`, which works for all tools). A **managed-settings** `PostToolUse` hook also runs after some failed calls in the main conversation, with `tool_response` the error text as a string: handle both (hooks page, 2026-11-21) |
| `PostToolUseFailure` | the tool raised or errored | as above plus the failure | `additionalContext`; it can't rewrite the result, so the failing output reaches Claude unchanged (hooks page, 2026-11-17) |
| `UserPromptSubmit` | a user turn is submitted — **and a turn Claude Code starts on its own**: a scheduled task or `/loop` iteration firing, a background subagent reporting back to its parent, a cross-session message arriving in the main conversation | the prompt | `additionalContext` |
| `Notification` | the agent emits a status message | `message` | `additionalContext` |
| `SubagentStart` | a subagent begins | `agent_id`, `agent_type` (required here) | `additionalContext`; for the built-in `web-fetch` subagent only managed-settings hooks run, so match `WebFetch` in `PreToolUse`/`PostToolUse` (hooks page, 2026-11-28) |
| `SubagentStop` | a subagent finishes | `agent_id`, `agent_type`, `stop_hook_active` | `additionalContext` (typed from 0.2.166); managed-settings hooks only for `web-fetch`; from 2.1.331 a hook reading the transcript waits for the final reply, as `Stop` does |
| `Stop` | the agent is about to stop | `stop_hook_active` | `additionalContext` (typed from 0.2.166) |
| `PreCompact` | compaction is about to run | — | **none**; from 2.1.334 the reason of a callback that blocks compaction is kept (changelog 2.1.334) |
| `PermissionRequest` | a call needs a permission decision | `tool_name`, `tool_input` | `decision` (a dict); `behavior: "allow"` can't approve what a deny rule refuses unless a mod overrides the rule; permission updates carry `rules` as `{toolName, ruleContent?}` — `Bash(npm test)` is `{"toolName": "Bash", "ruleContent": "npm test"}`, `Bash` or `Bash(*)` has no `ruleContent`, and an **MCP allow rule with a `ruleContent` matches nothing** (hooks page, 2026-11-10). In a `-p`/SDK run outside `dontAsk` with no `can_use_tool` callback and no `--permission-prompt-tool`, a call that would prompt is **denied** unless a rule or hook approves it, and exit 2 is no decision on this event (hooks page, 2026-11-28) |

`PreCompact` is the only Python event with no `hookSpecificOutput` **type at all**. `Stop` and `SubagentStop` gained one in
0.2.166 (`hookEventName` plus `additionalContext`; the dict shape works on older SDKs too). **Blocking a stop is still a common
field**: `decision: "block"` with `reason` sends the agent back to work; `continue_: False` with `stopReason` ends the turn. A
`Stop` hook that runs the tests when Claude finishes, or a `/goal` of a passing suite, is how the Claude Code team puts cheap
checks first (claude.dev, 2026-11-16; a team practice, not an SDK feature). A check that demands `hookSpecificOutput` on
`PreCompact`, or rejects it on `Stop`, is wrong. `updatedToolOutput` must match the tool's own output shape, or the original is
kept (from 2.1.334 a **managed** `PostToolUse` rewrite the tool can't use gives Claude an error instead, changelog 2.1.334); it "works for built-in and MCP tools in both SDKs" (SDK hooks page, 2026-11-10), and a Cowork cloud session ignores it for
`AskUserQuestion` and `ExitPlanMode`.

`permissionDecision: "defer"` is not a quieter deny; it "requires non-interactive mode with the `-p` flag" and a single tool
call (with several calls in one turn it is ignored with a warning). It ends the turn with **`stop_reason: "tool_deferred"`** and
`deferred_tool_use` populated. If the tool is gone on resume the hook does not fire, and from **2.1.319** a prompt sent while
the call is pending does not reach Claude: the run exits 1 and `result` starts `<tool> isn't available, so its deferred call
didn't run.` Resume with a prompt and `CLAUDE_CODE_DROP_UNAVAILABLE_DEFERRED_TOOL=1` to drop the call (first result
`stop_reason: "tool_deferred_unavailable"`), or set `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` in the launch environment
(2.1.328; ignored in a settings `env`) to skip it. Branch on `stop_reason` before `is_error`.

## The callback contract

```python
async def cb(input_data, tool_use_id, context) -> dict: ...
```

- **`async def`, always.** The SDK awaits it; a plain `def` raises when the event fires (`HOK001`).
- **Three parameters, always.** `input_data` (a TypedDict per event, sharing `session_id`, `cwd`, `hook_event_name`),
  `tool_use_id` (`str | None`, which correlates `PreToolUse` with `PostToolUse` for the same call), and `context` — in Python
  a `HookContext` with one key, `signal`, documented as "reserved for future abort signal support. Currently always None."
- **`return {}` makes no decision**: on `PreToolUse` the normal permission flow applies, so `{}` never approves a call (the
  SDK hooks page, 2026-11-21: "no decision, normal permissions apply"). Returning `None` is a *failure* (`on_failure` below).
- **An `updatedInput` replaces the whole input.** A tool result saying a hook `returned updatedInput that failed schema
  validation` or `that the tool refused` means the hook dropped fields: copy the unchanged `tool_input` fields in.
- **The common top-level fields are accepted on every event**: `continue_`, `stopReason`, `decision`, `reason`,
  `systemMessage`, `suppressOutput` (which "Has no effect", docs 2026-11-17); `{"continue_": False, "stopReason": "..."}` ends
  the turn, but it **doesn't block a `PreToolUse` call** — also return `permissionDecision: "deny"` — and doesn't apply when
  the permission check refuses the call (hooks page, 2026-11-17).
- **Return `{"async_": True, "asyncTimeout": 30000}`** to let the agent proceed without waiting (trailing underscore: the SDK
  converts `async_`/`continue_` on the wire). An async output cannot block, modify or inject: logging only.

## Registering them

```python
options = ClaudeAgentOptions(
    hooks={"PreToolUse": [HookMatcher(matcher="Bash", hooks=[gate, audit])]},
    include_hook_events=True,
)
```

`HookMatcher` is a dataclass with four fields: `matcher: str | None`, `hooks: list[HookCallback]`, `timeout: float | None` and,
from **0.2.177**, `on_failure: Literal["continue", "block"] | None` (next section; below 0.2.177 passing it is a `TypeError`).
**There is no `probability` field**: randomness goes inside the callback, with a seeded RNG.

**Released in 0.2.166 (gate as "0.2.166+").** The pinned 0.2.189 (bundled CLI 2.1.332) has all of this; on 0.2.140–0.2.165
read with `.get()`: inputs `prompt_id`, `effort` (`{level: str}`; `$CLAUDE_EFFORT` in command hooks), `duration_ms`
(`PostToolUse`/`PostToolUseFailure`), `last_assistant_message`/`background_tasks`/`session_crons` (`Stop`/`SubagentStop`). 12
of the 21 exported `*HookSpecificOutput` types are for events Python can't register (`SessionStart`, `PermissionDenied`, …), so
`HOK020` still fires on those; from 0.2.169 `SessionStart` and `Setup` events are emitted regardless of `include_hook_events`.

The matcher is compared against the tool name for tool events and the notification type for `Notification` (`permission_prompt`,
`idle_prompt`, `auth_storage_failure`, …, `plugin_notification` when a mod calls `$.ui.notify`); it is an exact string or a
regular expression, so an invalid pattern is a real error (`HOK003`). Omitting it fires on every occurrence. **Matchers on one
event are dispatched concurrently**: a callback must not assume another has already run.

**A `Bash` matcher also runs for Monitor commands, and the SDK hooks page now says so (2026-11-06):** on 2.1.314+ its callbacks
run on `PreToolUse` and `PermissionRequest` for shell commands Claude starts with the Monitor tool, which they "can deny but not
approve" (the changelog: hooks matching `Bash` also run on the Monitor tool's shell commands (2.1.314); they can block or ask,
not approve or rewrite them). To allow or rewrite a Monitor call, use a matcher that includes Monitor (`Bash|Monitor`, `.*`, or
none). In a settings hook's `if`, name `Monitor(tail *)`. A `PostToolUse` hook with a `Bash` matcher skips Monitor; from 2.1.329
a `Stop`/`SubagentStop` input's `background_tasks` lists a Monitor as `monitor`.

## Concurrency, precedence and timeouts

- When several hooks or rules apply: **deny beats defer beats ask beats allow**; one deny blocks the operation.
- A `PreToolUse` hook that returns `allow` does **not** skip the deny and ask rules that follow it, cannot approve an `rm`/
  `rmdir` of a critical path, and does not skip a **network-path** read's own check. From **2.1.325** a permission check that
  errors after the hook's `allow` is decided as if no hook had answered.
- An `mcp_tool` hook whose server answers with a message Claude Code cannot read (too large, or no text) gives **no
  verdict**: on `PreToolUse` the call is refused, elsewhere the error is non-blocking (an answer over 16 MiB is refused, 2.1.321).
- Default timeout: **600 seconds** for most events; Claude Code lowers it to **30** on `UserPromptSubmit`, `PreModelSwitch` and
  `PostModelSwitch` for every hook type, and an `agent` hook defaults to 60 (30 on `UserPromptSubmit`) (hooks pages,
  2026-12-01; `timeout=` on the `HookMatcher`). On
  `PreToolUse` an SDK callback that times out **blocks the tool call** and tells Claude the hook did not respond in time (before 2.1.210 a user rejection); on
  `PostToolUse` the result is kept; on `Stop`/`SubagentStop` a timeout is no decision. With `on_failure="block"` a timeout
  also blocks `PreCompact` and `Elicitation`; a `WorktreeCreate` timeout fails the creation either way, and that callback
  must return `hookSpecificOutput.worktreePath` (SDK hooks page, 2026-11-28).

## When a callback fails: `on_failure` (SDK 0.2.177+, CLI 2.1.317+)

A callback **fails** when it raises, returns `None` (a path with no `return`), or returns a value the CLI rejects. By default
(unset or `"continue"`) that is no decision: the action goes ahead and the app gets a `SystemMessage`
(`subtype="informational"`, `data["tag"] == "hook_callback_failed"`, "…Its answer was treated as empty."). So **a crashing
`PreToolUse` guard fails open** (measured on 2.1.318 and 2.1.319: the guarded `ls` ran), as Anthropic's enterprise security
guide (2026-11-23) also warns for Claude Code settings hooks, whose key is `onFailure`, not the SDK's `on_failure`.

`HookMatcher(matcher="Bash", hooks=[guard], on_failure="block")` blocks the action instead. Measured on 0.2.178 / 2.1.318 and,
byte for byte, on 0.2.179 / 2.1.319 (2026-11-08): the same informational message (the docs describe it only for the default
path) ends "onFailure is "block", so this failure counts as a block.", then an `is_error` tool result `PreToolUse:Bash hook
error: [callback]: failed; blocking because onFailure is "block"` without the guard's error text; the call lands in
`permission_denials`, Claude may retry it, and the result is still `subtype: "success"`.

- **`return {}` when the callback has no opinion**; with `"block"` a path with no `return` blocks. A guard that catches its
  own error and returns `{}` is not failing, so let the error propagate from a guard.
- `Stop`, `SubagentStop`, `TaskCompleted` and `TeammateIdle` ignore it; a `PermissionRequest` block counts only if it lands
  before `can_use_tool` answers; on `PostToolUse` the tool already ran, so Claude gets the failure as feedback.
- With `"block"` the session fails at startup with `CLIConnectionError` and no prompt sent: `does not honor` (CLI older than
  2.1.317: update it) or `did not register your hooks` (an already-running session: start a new one). The SDK does not
  validate the value; the CLI reads an unknown one as `"block"`.

Set `"block"` on guards (callbacks that deny, ask or gate), not on observers. `HOK011` flags a `PreToolUse`/`PermissionRequest`
guard without it (silent below a 0.2.177 pin); `gen_hook.py --purpose deny` emits it on those two events.

**`PreToolUse` `"ask"` in auto mode, and `SubagentHandback`.** In `auto` mode a hook's `"ask"` normally goes to the permission
prompt. Calls Claude Code's own checks flag too (protected paths, commands asking to run outside the sandbox) can be **denied by
the classifier before any prompt**, and **`SubagentHandback`** (delivers a subagent's report) gets no prompt and runs even if the
classifier objects. To stop a handback return `"deny"`: Claude Code tells the subagent, up to three times, that its report was not
delivered, then the subagent ends and the waiting conversation gets a note.

## Command and `http` hooks: three outcomes, not two

A hook in a settings file or a plugin manifest is a process or a request, so it reports through its exit code and stdout:

| Outcome | How | Effect |
|---|---|---|
| Success | exit **0** | stdout is read for field-setting JSON; the action proceeds |
| Blocking error | exit **2** | the action is blocked and stderr goes back to the model |
| Non-blocking error | any other exit code, or failing to start or to parse | the hook is ignored and the action proceeds — it **fails open** unless `onFailure: "block"` |

Exit 2 with JSON that sets `continue: false`: on `Stop`/`SubagentStop` the field wins and the turn ends; on `PreToolUse` the call
stays blocked either way (an `"allow"` in the JSON doesn't let it through); exit 127 (script missing) now says the check may not
have run (2.1.326); on `Stop`, `SubagentStop`, `TeammateIdle` and the like, exit 2 with blank stdout and `No such file` or
`can't open` (any case) in stderr counts as a missing script and doesn't block — to block, print `decision: "block"` JSON with
a `reason` and exit 0 (hooks page, 2026-12-01). A `prompt`/`agent` hook's `ok: true` leaves permission prompts in place. `TeammateIdle`/`TaskCompleted` take a top-level `decision: "block"` (keep working, task open) while `continue:
false` idles the teammate; `Setup` runs only `command` hooks and `SessionStart` `command` and `mcp_tool`; a `prompt`/`agent` hook
over 4,000,000 characters doesn't run, and outside Code Mode a `PreToolUse` one then doesn't block (use a command hook).
`StopFailure`: an HTTP 529 that ends the turn now matches `server_error`; the overload value left its matcher list (`rate_limit`,
`billing_error`, … unchanged). HTTP hooks: `allowedHttpHookUrls`/`httpHookAllowedEnvVars` cover org hooks when set in managed
settings, other hooks from any settings file (merged).

Stdout parses as JSON only when the **entire** output is one JSON object (from **2.1.295** it may be pretty-printed);
JSON-per-line output is plain text. **`PreCompact` stdout** is the exception: when the hook exits 0 and does not block, its
stdout becomes instructions for the compaction summary; its output is cut at 10,000 characters (2.1.314) per hook with a marker
(larger output used to make compaction fail or repeat), the one output not saved to a session file on overflow (2026-11-07).

`onFailure: "block"` (**2.1.295+**) on a `command` or `http` hook makes a failure (cannot start, exit other than 0 or 2, HTTP
error, timeout, unparseable output) fail the action the way exit 2 would; from **2.1.328** an `mcp_tool` hook takes it too (a
row in the MCP tool hook fields table), where an MCP failure is a server that isn't connected or a tool that returns an error,
and with `"block"` on `PreToolUse` or `UserPromptSubmit` a non-empty answer that is neither `{}` nor a hook-output field other
than `reason` also counts. It has **no effect** on `Stop`, `SubagentStop`, `TaskCompleted`, `TeammateIdle` or background
(`async`/`asyncRewake`) command hooks. SDK callbacks use `on_failure` (above; Python's `HookMatcher` is unchanged in 0.2.189).

## `PreSkillShellCommand`: settings-only and block-only (Claude Code 2.1.332)

It runs before a skill's (or a command's) injected `` !`cmd` `` line, after that line's permission check, in `bypassPermissions`
too. It is **not a Python `HookEvent`**: define it in a settings file or a plugin (matcher `Bash|PowerShell`; inputs
`tool_input.command`, `command_name`, `command_source`, `invoked_by`, whose `"user"` covers an SDK app). It **can only block**:
exit 2, `deny` or `decision: "block"` skips the line and the skill loads with `[not run: blocked by hook: <reason>]`; `ask`,
`defer` or an `updatedInput` count as deny; `continue: false` fails the skill; a failing hook lets the line run unless
`onFailure: "block"`. 2.1.331 and older ignore it: `Unknown hook event "PreSkillShellCommand" was ignored` (hooks page, 2026-11-28).

## Claude Code changes that reach hook authors (2.1.299–2.1.334)

- **2.1.327–2.1.330** (changelog, paraphrased): a managed `PostToolUse` result arrives once (2.1.328); in Code Mode an erroring
  `PreToolUse` hook stops refusing the script's call unless `onFailure: "block"` (2.1.329); 2.1.330 keeps a `SessionStart`
  hook's environment across `claude -p --continue`. **2.1.333**: an `asyncRewake` hook that keeps exiting 2 stops waking Claude
  after 8 in a row (the existing `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, default 8, now covers it; changelog 2.1.333).
- **A settings hook's `if`** (hooks guide, 2026-12-01) matches the command for Bash/PowerShell/Monitor, the path for
  Read/Edit/Write/NotebookEdit, `pattern` for Grep/Glob; for other tools give just the name and inspect the input in the script.
- **Skill-frontmatter hooks** don't run before the skill is invoked and are removed on exit or at `/clear`/`/resume` (hooks
  page, 2026-11-21); put a must-hold rule in settings or `hooks/hooks.json` (≤ 1,024 hooks, 16,384 matcher characters).
- **`PermissionDenied` `reason`** (log it from a settings hook): a classifier verdict names the policy or rule in brackets
  (`[Destructive or Unwanted Actions]`), a no-verdict denial starts `Auto mode could not evaluate this action`, and an
  unavailable classifier reads `Classifier unavailable`. From 2.1.331 `retry: true` lets Claude repeat only a user's call.
- **2.1.325–2.1.332**: several `PreToolUse` hooks keep each other's `updatedInput`; compaction hooks get `agent_id`/`agent_type`
  for a subagent; a hook log over about 50,000 characters is shortened (changelog).
- **Prompt and agent hooks run at most 24 at a time per session, plus at most 12 that have waited longer than their event's
  timeout; a `timeout` under 1 second counts as 1 second** (changelog 2.1.312; the hooks page still says "If more than 12 of
  them are prompt or agent hooks, 12 of those run at once"). **`SubagentStop` fires once per subagent (2.1.311)**. Background a
  long-running program with output redirected, or a non-async hook waits up to 10 seconds (hooks page 2026-11-10).
- **`updatedInput` in auto mode (docs 2026-11-04)**: with no `permissionDecision` the changed call can be denied (`a hook
  changed this call's input after auto mode reviewed it`); settings `command` hooks may still change Bash, Edit, Write calls.
- **`@` mentions bypass `PreToolUse`**; a `Read` deny rule still applies, and `CLAUDE_CODE_DISABLE_FILE_MENTIONS=1` makes hooks run.

## Mods: hooks shipped inside a plugin

Claude Code 2.1.287+ has a third kind of hook. A **mod** is a plugin whose behaviour lives in one JavaScript or TypeScript
module, loaded once and kept in the session with its own state (Osmani, 2026-10-01, Claude Code material). An SDK app that
loads such a plugin through `plugins` gets its mods, but your own hooks stay `HookMatcher` callbacks. A guard mod reads command
text, so `$(…)`, aliases and scripts get past it — "It's a safety net, not a permission system": use deny rules for a hard
block (step 7 of `permission-model.md`). From 2.1.321 a mod's own `$.tool.call`/`$.mcp.call` raise no permission prompt (deny
rules still apply), and no mods load in `dontAsk`.

## The one thing hooks are uniquely good for

`can_use_tool` runs only when the evaluation flow resolves to a prompt. A call that `allowed_tools`, a `permissions.allow`
setting or the mode approves skips it — and so does a read inside the working directories — while `PreToolUse` sees those calls
too ("To check calls that run without your callback … use a `PreToolUse` hook", `user-input`, 2026-11-21). So **a guard that
must cover them belongs in a `PreToolUse` hook**, as this plugin's runner does; a hook deny applies even in `bypassPermissions`.
Measured: `include_hook_events=True` alone emits no `HookEventMessage`.

## Hooks in `.claude/settings.json`

Command hooks in a settings file load only when `setting_sources` includes `project` (or `user`/`local`). An eval with
`setting_sources=[]` will not run them, usually correctly; `HOK030` reports the situation rather than judging it. Frontmatter
hooks in a **project subagent** file run only after the workspace trust dialog was accepted for the folder the file came from,
and "a `-p` session doesn't count as accepting it" — do not rely on them in a headless run.

**Bare mode runs no hooks.** `claude -p --bare` skips hook discovery, hooks passed with `--settings` or in a flag-loaded plugin,
and from the 2026-11-28 headless page Agent SDK hook callbacks too: don't use bare mode for a run that needs a hook.

Sources: <https://code.claude.com/docs/en/agent-sdk/hooks> ("Intercept and control agent behavior with hooks", 2026-11-28,
`WorktreeCreate`; 2026-11-21, `{}` as no decision, `updatedInput`; matchers, the Monitor rule, inputs and outputs, async output,
timeouts, "Block the action when a callback fails"), <https://code.claude.com/docs/en/hooks> ("Hooks reference", 2026-11-28,
`PreSkillShellCommand`, the `-p` PermissionRequest denial, web-fetch subagent hooks; 2026-11-21, `mcp_tool` `onFailure`,
skill-hook removal, managed `PostToolUse`, denial `reason` forms, `monitor` tasks; 2026-11-17, `continue`, exit 2 with JSON,
`suppressOutput`, `StopFailure`, `TeammateIdle`, HTTP allowlists; 2026-11-14, JSON output, "PreCompact output", deferred tools,
permission-update `rules`; `#pretooluse`: `@` mentions, `"defer"`, auto-mode `ask`, `SubagentHandback`, frontmatter-hook trust),
2026-12-01: hook-type timeouts, the missing-script heuristic, `ok: true`, the `if` table in the hooks guide),
<https://code.claude.com/docs/en/agent-sdk/permissions#how-permissions-are-evaluated>, <https://code.claude.com/docs/en/headless>
(bare mode), <https://code.claude.com/docs/en/skills> ("Extend Claude with skills", 2026-11-21, must-hold rules), the `env-vars`
and `errors` pages, <https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.299–2.1.334 as dated above), the SDK
`CHANGELOG.md` (0.2.169; 0.2.177 `on_failure`); <https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents>
("The enterprise guide to securing coding agents", 2026-11-23, Claude Code hooks fail open unless `onFailure` blocks);
<https://claude.dev/blog/getting-started-with-claude-code-mods/> ("Getting started with Claude Code mods", 2026-10-01, mods as
hooks shipped in plugins, a guard mod as a safety net);
<https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/> ("How the Claude Code team thinks about
verification", 2026-11-16, a `Stop` hook or `/goal` running the tests as cheap checks first); `claude-agent-sdk` 0.2.189
`types.py:324-337` (`HookEvent`, ten literals), `:339-549` (hook input types), `:551-765` (`hookSpecificOutput` per event),
`:768-855` (`HookJSONOutput`), `:858` (`HookContext`), `:868` (`HookCallback`), `:880` (`HookMatcher`), `:904` (`on_failure`),
`:2637-2648` (concurrent dispatch), `:2660-2666` (`include_hook_events`), `:2292-2381` (`CanUseToolShadowedWarning`), `:654`
(`StopHookSpecificOutput`), `:665` (`SubagentStopHookSpecificOutput`), `:339` (`HookEffort`). Measured by this plugin: both
`on_failure` paths on 0.2.178 / 2.1.318 (2026-11-04) and 0.2.179 / 2.1.319 (2026-11-08). Lines renumbered to 0.2.183 on 2026-11-17
and to 0.2.187 on 2026-11-21 (+38, the `PermissionUpdate` fix); identical in 0.2.189.
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs; re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
