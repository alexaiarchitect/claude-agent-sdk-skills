# The permission model: seven steps, six modes, two layers

## The evaluation order

When Claude requests a tool, Claude Code checks the call at these steps; each step can decide the call, send it to
`can_use_tool`, or pass it on. Knowing the order is the difference between a restriction that works and one that only looks
like it does. Step 7 exists only when a **mod** is installed (2.1.292+), a plugin class this plugin does not cover.

| # | Step | What it can do |
|---|---|---|
| 1 | **Hooks** | a `PreToolUse` hook can deny outright or pass the call on. An `allow` here does **not** skip steps 2 and 3, and cannot approve an `rm`/`rmdir` targeting a critical path |
| 2 | **Deny rules** | from `disallowed_tools` and the settings files the SDK loads. A match blocks the call **even in `bypassPermissions`**. A bare-name rule (`"Bash"`) removed the tool from context before this step, so only scoped rules (`"Bash(rm *)"`) are evaluated here |
| 3 | **Ask rules** | from `settings.json`. A match falls through to `can_use_tool` even in `bypassPermissions`. `AskUserQuestion` and MCP tools whose server sets `requiresUserInteraction` always land here; in `dontAsk` mode they are **denied** instead, "because that mode turns each prompt into a denial" |
| 4 | **Permission mode** | `bypassPermissions` approves each call that reaches this step unless it is one of the **actions no mode auto-approves** (below); `acceptEdits` approves file operations inside the working directories; "In `plan` mode, some calls reach your callback, and when auto mode is available, others go to its classifier instead"; in `default` and `dontAsk` the call goes on to the allow rules |
| 5 | **Allow rules** | from `allowed_tools` and `settings.json`. A match approves. Calls a tool approves on its own — a read inside the working directory, a read-only Bash command — resolve here with no rule. **A read from a network path is the exception**: it has its own check that no allow rule, no `PreToolUse` `"allow"` and no classifier can bypass: a UNC (`\\server\share`) or `/net` read always prompts and is denied in `dontAsk` (mount the share and pass `--add-dir`) |
| 6 | **`can_use_tool`** | the call resolved to a prompt: no earlier step decided it. In `dontAsk` this step is skipped and the call is denied |
| 7 | **A mod's `tool.check`** | only when a mod is installed (2.1.292+). It answers **after** the rules and the `PreToolUse` hooks and can replace their answer: it overrides ask rules, a blocking `PreToolUse` hook and the auto-mode classifier. It cannot override a blocking hook that came from **managed settings**, and deny rules beat a mod only under managed settings or a Team/Enterprise sign-in — a session on an API key or a long-lived `CLAUDE_CODE_OAUTH_TOKEN` "isn't using that login, even when that login is stored". A mod still cannot bypass a prompt for a tool that needs user interaction |

**What skips `can_use_tool`.** The SDK calls it when the flow resolves to a prompt, and skips it for "A call that an
`allowed_tools` entry or a settings allow rule approves" and "A call the permission mode approves, such as a file edit in
`acceptEdits` mode". "To check those calls, use a `PreToolUse` hook, which runs for them too" (`hooks-catalog.md`); a hook
deny applies even in `bypassPermissions`. A scoped allow rule such as `Bash(npm test *)` approves its matches; other `Bash`
calls that need approval fall through to the permission mode. With the sandbox's `allowUnsandboxedCommands`, "some skip your
`can_use_tool` handler" (`agent-sdk/python`, 2026-12-05): an allow rule such as `Bash(curl *)` approves them first.

**Actions no mode auto-approves** (`permission-modes`), `bypassPermissions` included: tools matched by an explicit ask rule
(though a `permissions.ask` match can still run when a `PermissionRequest` hook or a mod allows it, or by sandbox auto-allow outside
`auto`: from 2.1.345 auto mode checks sandboxed Bash like any command, so a bare `Bash` ask rule asks for every call);
connector tools the organization set to `ask`; tools that require user interaction (`AskUserQuestion`, MCP tools marked
`requiresUserInteraction`); recognized critical-path `rm`/`rmdir` removals, "which no allow rule or `PreToolUse` hook
`"allow"` approves, and Bash commands flagged `Dangerous rm operation not ruled out`"; the cross-session messaging safeguards;
and reads or writes outside the working directories while `blockReadsOutsideWorkingDirectories` (2.1.257+) or
`blockWritesOutsideWorkingDirectories` (2.1.314+) is on. Writes to a protected path are **not** on the list:
`bypassPermissions` approves them, `acceptEdits` does not. Under `bypassPermissions` in the SDK, org-`ask` connectors,
user-interaction tools, critical-path removals and `Dangerous rm` commands reach `can_use_tool`.

## The two layers, and the mistake everyone makes

`tools` and bare-name `disallowed_tools` change **availability** — whether the tool is in Claude's context at all.
`allowed_tools` and scoped `disallowed_tools` change **permission** — whether a call is approved once Claude attempts it.

| Option | Layer | Effect |
|---|---|---|
| `tools=["Read", "Grep"]` | availability | only those built-ins are in context; unlisted built-ins are removed. **MCP tools are unaffected** |
| `tools=[]` | availability | every built-in is removed; Claude can use only your MCP tools |
| `allowed_tools=["Read"]` | permission | `Read` runs without a prompt. **Every other tool is still there** and falls through to the permission mode |
| `disallowed_tools=["Bash"]` | availability | the `Bash` definition is removed from the request; Claude cannot attempt it |
| `disallowed_tools=["Bash(rm *)"]` | permission | `Bash` stays available; calls matching `rm *` *as written* are denied in every mode. `/bin/rm` is not matched |
| `disallowed_tools=["*"]` | availability | every tool definition is removed. `"mcp__*"` removes every MCP tool |

So `OPT001` — an allow list with no deny list — is a warning about a belief, not a syntax error: the author believed they had restricted the
agent, and they had not. **Rules you pass add to the files' rules:** permission rules in `allowed_tools` or `settings` merge with those in
the user, project and local settings files the session loads; for most single values `settings` wins, and managed policy beats most
programmatic options (`agent-sdk/python`, 2026-11-21). Rules from every level and the command line are combined (`permissions`, 2026-12-01);
a deny anywhere wins, and a managed deny can't be lifted by `--allowedTools`. Choose the files with `setting_sources`; an `allowed_tools`
list never removes an allow a loaded file grants. From 2.1.333 `--allowedTools`/`--tools` must be one comma-joined value (changelog 2.1.333;
the Python SDK joins them; 0.2.190 sends `--allowedTools=Read,Glob` as one argument); an old tool name or a bare `*` there stopped the
launch until 2.1.337.

**Check the parameters Claude sends** before writing a scoped rule: run `claude -p "<a prompt that needs the tool>"
--output-format stream-json --verbose` and read the `input` of the `tool_use` block whose `name` is that tool.

Allow rules accept a tool-name glob **only after a literal `mcp__<server>__` prefix**: `mcp__github__get_*` works, `mcp__*`
and `*` are ignored and approve nothing.
**MCP rules name one server exactly.** `mcp__<server>__*` approves that server and no other (`mcp__a` does not allow `a__b`);
`<server>` is the normalised name (`.` and spaces become `_`; plugin servers are `mcp__plugin_<plugin>_<server>__*`), and a name
containing `__` or ending in `_` needs the wildcard form. As a **deny or ask** rule, `mcp__reports` also covers `reports__v2`.

**"`Write(path)`, `Glob(path)`, and `Grep(path)` rules don't match"** (the permissions page's heading, 2026-11-06). Claude Code checks file
permissions against `Edit(path)` and `Read(path)` rules only: a path rule for Write, NotebookEdit, legacy MultiEdit, Glob or Grep is
accepted but never matches — "A `Grep(docs/**)` deny rule doesn't stop Grep from searching `docs`". Write `Edit(docs/**)` for the writing
tools and `Read(docs/**)` for Glob and Grep (a bare tool name still matches every call of that tool). `Read(path)` **deny** rules are
applied best-effort to Grep, Glob, `@file` mentions and the context a connected IDE shares; as an **ask** rule, `Read(docs/**)` prompts when
Claude calls Grep or Glob on a matching path, but not when a search of a directory above it returns matching files. In
`allowed_tools`/`disallowed_tools`, `//path` is an absolute path and a single `/path` is a path inside the session's working directory.
`Edit(//secrets/**)` blocks writes under `/secrets` from Claude's file tools and, in a Bash command Claude Code can analyze, from `tee` and
`> file` redirection, but not from a script that opens the file itself: use the sandbox for enforcement by the operating system. **`Edit(*)`
stops at the working directories** (2.1.317+, permissions page 2026-11-28): `Edit(*)`, `Write(*)` or `NotebookEdit(*)` pre-approves the tool
only inside them, the bare name (`Edit`) also covers paths outside, and `Read(*)` adds nothing to Read's default; before 2.1.317 `(*)` meant
the bare name.

## The six modes

| Mode | What it does |
|---|---|
| `default` | "Prompts before most edits, shell commands, and network requests"; reads inside the working directories and other no-approval actions such as starting a subagent run; a call that needs approval and matches no allow rule reaches `can_use_tool`. A file-tool read **outside** them needs approval |
| `dontAsk` | "Converts any permission prompt into a denial, without calling `canUseTool`". "Use when: you run a headless agent and want a hard deny for each call that would otherwise prompt." "Most calls" that allow rules or a `PreToolUse` hook approve still run (docs 2026-11-28), as do **file reads inside the working directories**; the built-in `web-fetch` subagent starts in it when allow rules cover every URL; a network-path read is denied, as are ask-rule matches, `AskUserQuestion`, org-`ask` connector tools and tools marked `_meta["anthropic/requiresUserInteraction"]`. Don't rely on it to stop a mod's own tool calls |
| `acceptEdits` | file edits and the Bash commands `mkdir`, `touch`, `rm`, `rmdir`, `cp`, `sed` inside the working directories are auto-approved (`touch` only with plain file paths: an option, a glob or a `timeout 5`/`LANG=C` prefix prompts). **From 2.1.340 every `mv` asks** (changelog; measured 2026-12-13 on 2.1.346: `mv` reached `can_use_tool`, `cp` and `mkdir` did not; the docs' lists still name it), so a `-p`/SDK run in this mode needs an allow rule such as `Bash(mv *)`. **Does not auto-approve MCP tools** |
| `bypassPermissions` | approves every call that reaches step 4 except the actions no mode auto-approves. Deny rules still apply; `allowed_tools` doesn't constrain it, so unlisted tools are approved too. Under managed `disableBypassPermissionsMode`, Claude Code now **ignores** `--dangerously-skip-permissions` and opens in another mode (was: refused); as `defaultMode` in a project's `.claude/settings.json` it, like `"auto"`, doesn't take effect (docs 2026-12-05) |
| `plan` | "Claude explores and plans". Edits with Claude's file tools outside protected paths, and `AskUserQuestion`, reach `can_use_tool` even when an allow rule matches or a hook returns `allow`. When auto mode is available, shell commands, web fetches, web searches and read-only MCP calls that no allow rule approves go to its classifier instead (on by default; `useAutoModeDuringPlan: false` turns it off). Hook approvals in plan mode: apart from `ExitPlanMode`, a hook's `"allow"` has **no effect** on a call that is not read-only; its `updatedInput` still applies. Approving a plan moves a person's oversight from each step to the whole strategy, and they can still interrupt while it runs (Anthropic, 2026-04-09) |
| `auto` | a model classifier reviews actions such as shell commands and network requests before they run, allowing or blocking each one it reviews. It does **not** decide a network-path read; other reads outside the working directories run without a prompt by default, in every kind of session from 2.1.339, unless `permissions.blockReadsOutsideWorkingDirectories` is `true` (docs 2026-12-08). Broad allow rules such as a bare `Bash` are dropped in this mode. A Claude in Chrome action an allow rule matches can still go to the classifier in Manual, `acceptEdits` and `dontAsk` too (docs 2026-11-28) |

`dontAsk` is the right default for an unattended run: it never blocks waiting for an answer that will not come, and it fails closed.
`bypassPermissions` fails open, which is `OPT002`. `permissions.denyInsteadOfPrompting` (Claude Code 2.1.319+; on the settings page since
2026-11-10, user/managed scope or a `--settings` file, never a repository) denies a call that would wait on a prompt and lets the turn
continue, in `-p`, terminal, VS Code and Desktop sessions, subagents and agent teams. It **skips `can_use_tool` and
`--permission-prompt-tool`** (approve from a `PermissionRequest` hook instead), drops `AskUserQuestion`, `EnterPlanMode` and `ExitPlanMode`,
and cancels MCP elicitation unless an `Elicitation` hook answers; a `permission_denied` message's `decision_reason` reads "no approval
surface in this session; permission request denied automatically", and in auto mode the turn ends as `error_during_execution` after 20
refusals in a row. An SDK app that answers prompts in code leaves the key unset; "`dontAsk` is a permission mode of its own, while this key
works with the permission mode you're in" (permissions page, 2026-11-17).

**Leaving `permission_mode` unset is a decision too, and its answer depends on the CLI version.** With the mode `None` the CLI resolves it:
`permissions.defaultMode` from a settings file where one applies, otherwise the built-in default. The docs: "In Claude Code v2.1.302 or
later, `claude -p` and Agent SDK runs with no permission mode set start in Manual mode" (shown as `default`), and "Before v2.1.302, these
runs could start in auto mode if they didn't fetch feature flags" — the **2.1.285–2.1.301** window measured by this plugin; Anthropic's
enterprise security guide (2026-11-23) also lists headless `-p` and the Agent SDK as starting in Manual. In `default` a call that needs
approval is **denied** unless an allow rule, hook, `can_use_tool` or `--permission-prompt-tool` approves it — measured on 2.1.332
(2026-11-28): no prompt, no hang, a `SystemMessage(subtype="permission_denied")`, a tool result `Claude requested permissions to write to
<path>, but you haven't granted it yet.`, the run goes on, and `ResultMessage.permission_denials` lists the call; in `auto` broad allow
rules are dropped, so a bare `Bash` entry quietly stops pre-approving. Pass `"default"` or `"dontAsk"` explicitly: the linters report the
omission as **`OPT013`** (warn), and this plugin's runner forces `"dontAsk"`. Managed settings block auto mode with
`permissions.disableAutoMode: "disable"`; server-side classifier review needs Claude Code 2.1.278+ in `-p` and VS Code sessions, 2.1.281+ in
Agent SDK and desktop sessions; an `auto` session that `set_model()`s to a model without auto mode drops to `default`; from 2.1.314 a file
excluded by `setting_sources` no longer supplies auto-mode rules or saved permission consents.

**Auto mode's check is moving to the server (docs 2026-12-08, changelog 2.1.339).** Where the server's review does not reach a session
(usually a gateway or proxy drops it), "Claude Code can fall back to its own classifier requests", but the API may already refuse those, and
2.1.339 warns that this built-in check is ending, with a second warning for hooks that rewrite tool input. `CLAUDE_CODE_AUTO_MODE_SERVER=0`
only stops Claude Code asking the server, and the docs no longer offer it as a remedy. The remedy is a gateway that forwards the
`anthropic-beta` header and the `safeguards` field and returns `safeguard_results`; until then switch out of `auto`. From 2.1.339 a session
where a person can answer is asked in more of these cases instead of refused; a `-p` or SDK run has nobody to ask, so give it allow rules
for what it must do and run it in `dontAsk`. TypeScript 0.3.339 can send such calls to the callback (`askWhenAutoModeCannotCheck`). Python
gets `ask_when_auto_mode_cannot_check=True` and `ToolPermissionContext.auto_mode_unchecked` (`ae0240b`, unreleased on `main` as of
2026-12-13; Claude Code 2.1.339+): no effect without `can_use_tool`, so set it only when a person answers; an allow covers that one
call (`updated_permissions` dropped); auto-mode deny rules and a failed or timed-out check still refuse. 0.2.193 has neither.

**Changelog, paraphrased (2.1.319–2.1.346).** From 2.1.325 an unavailable `auto` starts in Manual; keep the sandbox or `tools` as the hard
boundary. **2.1.326 asks more, and refuses where no one can answer** (some Bash, over-long values, `.credentials.json` writes); 2.1.327
moved the working-directory boundary. **Auto mode** (2.1.340–2.1.346): it blocks browser and simulator MCP actions its check flags even
when a rule allows them; it ignores an `allow` from a hook in a skill, command or subagent (settings and plugin hooks still approve;
permissions page "Hook approvals in auto mode"); it checks Claude's edits to scripts your `PreToolUse`/`PermissionRequest` hooks run.

**Unchecked actions fail the run (2.1.337).** When auto mode's check could not run for an action (no check in the session, or no verdict), a
`-p` or SDK run ends with a `success` result whose `is_error` is `true`, and `-p` exits 1; `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1`
in the launch environment (the SDK's `env`) keeps `is_error` false (env-vars, 2026-12-05). TypeScript marks such a denial
`auto_mode_unchecked`; Python types `permission_denials` as `list[Any]`, so the key passes through. In this plugin's 2026-12-05 probe a real
`dontAsk` denial left `is_error` false (the runner's `dontAsk` default was unaffected) and `auto` never hit it.

**Subagent inheritance:** "The subagent inherits `plan`, `acceptEdits`, `auto`, or `bypassPermissions` from the main session,
and under a `default`- or `dontAsk`-mode main session it runs in the mode you set." Rules are inherited too, so a broad
top-level allow rule reaches every delegate. **Plan mode pins a subagent**: under a plan-mode parent, a subagent set to
`acceptEdits` still runs in plan mode. Claude Code never applies a `bypassPermissions` value from an `AgentDefinition`
(2.1.267+) unless the parent already runs that way, and applies `"auto"` only when auto mode is **available to that subagent**.
**The classifier's model:** "By default, classifier requests go to Claude Sonnet 5" (an unavailable choice falls back to the
session's model); `CLAUDE_CODE_AUTO_MODE_MODEL` takes a full model id, ignored for Opus 5, Sonnet 5.5, Opus 5.5 or a
policy-excluded model; if the provider can't serve it, each checked action is denied.

**Critical paths are a best-effort check.** No allow rule or hook `"allow"` approves an `rm`/`rmdir` "whose target it recognizes as a
critical path" (root, home, working directory): "a permission gate, not a sandbox". But "the check can miss some commands": a missed command
gets no special handling, so an allow rule, `bypassPermissions` or sandbox auto-allow (`sandbox.autoAllowBashIfSandboxed`, default
**`false`** from 2.1.324 / SDK 0.2.182; ignored in `auto` from 2.1.345) approves it. A recursive `rm` on a **mounted drive** (`/Volumes/…`, `/media/<user>/…`,
`/mnt/<name>`, WSL `/mnt/c/…`) is handled the same way, reason `Dangerous rm operation on mounted drive path: <path>` (2.1.304;
`CLAUDE_CODE_DISABLE_MOUNTED_DRIVE_RM_PROMPT=1` from the launch environment only). **Critical-path removals in `-p` and SDK runs:** such a
removal, or a Bash command flagged `Dangerous rm operation not ruled out`, is **denied in `auto`**; in
`default`/`acceptEdits`/`bypassPermissions` your `can_use_tool` or `--permission-prompt-tool` decides (`decisionReason` starts with
`Dangerous rm`), with neither it is denied unless a `PermissionRequest` hook allows it, and `dontAsk` denies.
`CLAUDE_CODE_DISABLE_DANGEROUS_RM_TIMEOUT=1` hands these to the classifier in `auto`; `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS=1`
(2.1.311+) runs them unprompted in `bypassPermissions` only; both are read from the launch environment (the SDK's `env`), never a settings
file.

**Sandbox interplay.** The sandbox docs are split (2026-12-13): `sandbox-setup` (modes, auto-allow, the unsandboxed retry),
`sandbox-reference` (approvals by mode, hidden credentials, per-command domains), `sandbox-troubleshooting`. A `sandbox` option merges
into `settings`' block key by key from SDK 0.2.191 (`secure-deployment.md`); nothing sandboxed may modify the `--mcp-config` file;
sandbox protections also cover a worktree entered by `claude -p --resume` or `--continue` (2.1.314). **Writes outside the working
directories (2.1.314+):** `permissions.blockWritesOutsideWorkingDirectories: true` makes `Write`, `Edit` and `NotebookEdit` refuse such
paths "in every permission mode, including `bypassPermissions`"; it doesn't limit shell commands, MCP tools or hook programs (use the
sandbox). While on, `EnterWorktree`/`ExitWorktree` are removed and settings files are refused; a `true` in any loaded file applies; a
cloud session might not apply it. Let one directory through with `/add-dir`, `--add-dir` (the SDK's `add_dirs`) or
`additionalDirectories`: "No allow rule lets Claude's file tools through either block."

**Auto mode, by design and by the docs.** Anthropic's write-up (2026-03-25): three tiers (a safe-tool allowlist plus your narrow allow
rules, in-project file edits, a transcript classifier, "reasoning-blind by design", for the rest); a block returns as a tool result and
Claude continues; 3 consecutive or 20 total blocks escalate; it reports a 0.4 % false-positive rate and a 17 % miss rate. The docs: a `-p`
run without `--permission-prompt-tool` skips the blocked action, "Claude keeps working. Claude Code doesn't stop the run."; with no verdict
the action is blocked (2.1.314) and Claude Code "can stop the turn after ten responses in a row with no verdict"; `hard_deny` rules block
first (auto-mode config, 2026-12-05). **2.1.326:** HIPAA organizations start in auto (`-p` and SDK runs stay `default`); a matching allow
rule or `PreToolUse` `"allow"` lets a `SendMessage` skip review; Claude Code's own classifier requests count toward token usage on
Enterprise plans, where the API still accepts them; a managed `autoMode.environment` without `"$defaults"` replaces every built-in entry in
Agent SDK apps too. **Countdown (2026-12-01, interactive only):** three blocks in a row start `Claude Code will automatically block this
request`, a two-minute window (allowed reads in between don't reset the run).

**Around `auto`, not instead of it** (Anthropic, 2026-08-07, interactive teams; the method carries over): deny rules for the worst
commands underneath the classifier; a `permissions.ask` rule (answered in `can_use_tool`) for anything that reaches other people; no
live-infrastructure tools in an unattended run, which has no hand to approve each call.

## `can_use_tool` versus a hook

`can_use_tool` is `async def can_use_tool(tool_name, input_dict, context)` returning `PermissionResultAllow(updated_input=...,
updated_permissions=...)` or `PermissionResultDeny(message=..., interrupt=...)`. A blank `message` is sent as `Permission to use <tool>
has been denied.` from 0.2.191 (the API refuses an empty error result; measured on 0.2.193 for Bash, 2026-12-13).

It is a **prompt handler**, not an observer: a call an allow rule or the mode approved skips it (above). Setting it alongside a
bare `allowed_tools` entry or `bypassPermissions` raises a `CanUseToolShadowedWarning` at connect. A `PermissionResultAllow`
with **more than 4,096 `updated_permissions` items** is invalid and the call is denied (each `PermissionUpdate` and each entry
in its `rules` or `directories` counts). A tool-level `permission_policy` (`always_ask`/`always_deny`) is TypeScript-only (Agent
SDK v0.3.301+); in Python gate such a tool with a scoped `allowed_tools` plus `can_use_tool`, or a `PreToolUse` hook. In `auto`
or `plan` mode, set `destructiveHint: true` in a custom tool's annotations so the classifier can't approve its calls in place of
your callback.

To see or gate **every** call, rule- and mode-approved ones included, use a `PreToolUse` hook. (A hook that returns `allow` skips
`can_use_tool` for that call, so the two are alternatives, not layers.) A guard hook fails open when it crashes unless its matcher sets
`on_failure="block"` (0.2.177+, CLI 2.1.317+; `HOK011`); on `PermissionRequest` that block counts only if the failure lands before
`can_use_tool` answers. Checks that error after a hook's `allow` (2.1.325) and a mod's unprompted `$.tool.call` are in `hooks-catalog.md`.
Input a `PermissionRequest` hook rewrote that then fails the check is asked again, or refused where nobody can answer. The docs' "Precedence
among rules, hooks, and mods" section is the table above in prose (a mod's `tool.check` is also keyed on a `managed-mcp.json` file since
2026-11-10). An allow rule for an MCP tool is written **without a specifier**: `mcp__srv__tool` matches, `mcp__srv__tool(x)` and a
`ruleContent` in a permission update match nothing (docs 2026-11-10). **Whole-tool rules in `updated_permissions`, fixed in 0.2.184:** on
SDK 0.2.183 and earlier `PermissionRuleValue(tool_name="WebSearch")` serialises as `{"toolName": "WebSearch", "ruleContent": null}`; Claude
Code rejected that and ignored **every** update in the same response (measured 2026-11-17). From 0.2.184 `PermissionUpdate.to_dict()`
(`types.py:148-232`) omits `ruleContent` when `rule_content` is None, defaults `destination` to `"session"`, and raises `ValueError` on an
unknown `type` or a missing `rules`/`behavior`, `mode` or `directories`. If one update can't be sent (an echoed `context.suggestions` item
included), the call is still allowed, with **none** applied and a warning logged (`types.py:296-304`). `rule_content=""` is still sent as
`"ruleContent": ""` (measured on 0.2.187); use `None` for the whole tool.

**Canary tripwire, adapted from Anthropic's honeytokens post.** A deny rule on a path stops a `Read` but not a `grep -r` that
prints what is inside, so add detection: plant short random canary strings where the agent has no business looking and let a
`PostToolUse` hook end the turn (`continue_: False`, `on_failure="block"`) when one appears in a tool result. The post's
tripwire runs in Claude Enterprise inference hooks on every prompt; an SDK hook sees tool results only (`secure-deployment.md`).

## Choosing, in one paragraph

Decide availability first: `tools=[]` plus in-process MCP tools is the smallest agent you can build, and the easiest to
evaluate, because the trajectory can only contain names you defined. Then pre-approve exactly those names in `allowed_tools`.
Then pick `dontAsk` so nothing waits. Then add a `PreToolUse` hook if you need an audit trail or a rule the allow list cannot
express. Scoped deny rules are for the narrow case where a tool must stay available but one shape of call must not.

Sources: <https://code.claude.com/docs/en/agent-sdk/permissions> (evaluation order, what skips `can_use_tool`, rules, modes, subagent inheritance, `Dangerous rm` in the callback),
<https://code.claude.com/docs/en/agent-sdk/python> ("Agent SDK reference - Python", 2026-12-05, `allowUnsandboxedCommands`; 2026-11-21, rules merge, the 4,096-item limit),
<https://code.claude.com/docs/en/agent-sdk/custom-tools> (`destructiveHint`, `permission_policy`), <https://code.claude.com/docs/en/agent-sdk/typescript> (2026-12-08, `askWhenAutoModeCannotCheck`,
`autoModeUnchecked`; 2026-12-05, `auto_mode_unchecked`), <https://code.claude.com/docs/en/permission-modes> ("Choose a permission mode", 2026-12-08, reads outside the working directories, a blocked
server review; 2026-12-05, project-file modes; 2026-12-01, the countdown; 2026-11-28, `dontAsk` "Most calls"; `#which-mode-a-non-interactive-run-starts-in`, critical paths, mounted drives, **Recently
blocked**, "Actions no mode auto-approves"), <https://code.claude.com/docs/en/auto-mode-classifier-billing> ("Auto mode classifier request charges", 2026-12-08, refused fallback requests, what a
gateway must forward), <https://code.claude.com/docs/en/permissions> ("Configure permissions", 2026-12-01, rules combined, deny precedence; 2026-11-28, `Edit(*)`; 2026-11-08, the
`Write`/`Glob`/`Grep` heading; `#precedence-among-rules-hooks-and-mods`, `#hook-approvals-in-plan-mode`), <https://code.claude.com/docs/en/settings-reference> ("All settings", 2026-12-08,
`blockReadsOutsideWorkingDirectories`; 2026-12-05, `disableBypassPermissionsMode`; 2026-11-21, `blockWritesOutsideWorkingDirectories`, `sandbox.autoAllowBashIfSandboxed`;
`#permissions-denyinsteadofprompting`), <https://code.claude.com/docs/en/env-vars> (2026-12-08, `CLAUDE_CODE_AUTO_MODE_SERVER`; 2026-12-05, `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR`),
<https://code.claude.com/docs/en/auto-mode-config>, <https://code.claude.com/docs/en/hooks> (the `-p` PermissionRequest denial), <https://code.claude.com/docs/en/sandbox-setup> and
<https://code.claude.com/docs/en/sandbox-reference> (2026-12-13, "Approvals while sandboxing is on"), the Claude Code CHANGELOG (2.1.319–2.1.346; 2.1.340 `mv`),
<https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.184>, commits `767883a` (blank deny, v0.2.191) and `ae0240b` (unreleased on `main` as of 2026-12-13);
<https://www.anthropic.com/research/trustworthy-agents> ("Trustworthy agents in practice", 2026-04-09, plan approval as oversight of the strategy rather than of each step);
<https://claude.com/resources/articles/auto-mode-in-production> ("Running auto mode in production", 2026-08-07, deny rules underneath, people-facing sends and live infrastructure kept out);
<https://www.anthropic.com/research/claude-code-auto-mode> ("How we built Claude Code auto mode", 2026-03-25, tiers, reasoning-blind classifier, thresholds, error rates);
<https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents> ("The enterprise guide to securing coding agents", 2026-11-23, headless runs default to Manual, subagents inherit
rules); <https://www.anthropic.com/research/honeytokens> ("Containing AI agents with honeytokens", 2026-12-03, canary strings that halt an agent when read; an Enterprise inference-hooks pattern,
adapted here to SDK hooks); `claude-agent-sdk` 0.2.193 `types.py:25` (`PermissionMode`), `:138` (`PermissionRuleValue`), `:148` (`PermissionUpdate`), `:296` (`PermissionResultAllow`), `:308`
(`PermissionResultDeny`), `:319` (`CanUseTool`), `:2477-2566` (`CanUseToolShadowedWarning`), `:2618-2637`, `:2669` (`permission_mode`), `:905` (`on_failure`); `to_dict()` measured on 0.2.183 and
0.2.187; <https://code.claude.com/docs/en/agent-sdk/hooks#block-the-action-when-a-callback-fails>; the `mv` ask in `acceptEdits` measured 2026-12-13; the unset-mode `default` measured on 2026-10-17, 2026-10-24 and 2026-11-02, the default-mode denial
on 2026-11-28, the unchecked-action probe on 2026-12-05, the blank deny on 2026-12-13 (0.2.193 / 2.1.346).
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs.
