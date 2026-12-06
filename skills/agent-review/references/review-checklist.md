# Review rules

Every check `lint_agent.py` performs: what triggers it, why it matters, and the
source you can check it against. Ids are stable across releases, so a skill may
branch on them and a test may assert them.

## Entry point and structure (`AGT00x`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `AGT000` | **error** | a module could not be parsed | the reviewer reads source; what it cannot parse it cannot judge |
| `AGT001` | **error** | no `ClaudeAgentOptions` anywhere | there is no agent here: an Agent SDK agent is a module that builds options and runs a session |
| `AGT002` | warn | several SDK modules and no `build_options()` | the entry point is a guess. Name it in `evals/eval_config.json` (`agent: "module:function"`) or `AGENT_ENTRY` |
| `AGT003` | warn | every `ClaudeAgentOptions(...)` is inside `main()` | the options exist only for that process. Nothing can obtain them, so every eval override becomes a source edit, and the static review can only see the literals |
| `AGT004` | warn | `query()` called with no `options` | the session runs on SDK defaults: no model pinned, no tool restriction, no ceilings, and the host machine's settings and `CLAUDE.md` loaded |

## Legacy names and deprecated fields (`AGT03x`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `AGT030` | **error** | `import claude_code_sdk` or `ClaudeCodeOptions` | the package and the class were renamed. `tools`, `setting_sources`, `max_budget_usd`, `agents`, `skills`, `effort` and `output_format` exist only on `ClaudeAgentOptions` |
| `AGT031` | warn | `max_thinking_tokens` | deprecated; use `thinking={"type": "adaptive"}`. On newer models the old field is read as on/off only |
| `AGT031` | warn | `debug_stderr` | deprecated **and no longer read by the transport**, so it captures nothing. Use the `stderr` callback |

## Model policy (`AGT01x`, `OPT012`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `AGT010` | warn | a model id written as a literal in the options | dated ids are retired and the agent stops working on a date nobody wrote down. `os.getenv("CLAUDE_MODEL", "...")` is **not** a finding: the default is graded, the pattern is not |
| `AGT011` | warn | a **deprecated** id (a committed retirement date) or a retirement-eligible one | there is a clock on it, and for a deprecated id the message carries the date — `claude-opus-4-5-20251101` and the dateless `claude-opus-4-5` (deprecated 2026-11-23) retire **2027-01-22**. A deprecated id with no announced date gets none: since 0.2.10 `claude-mythos-preview` reads "deprecated since 2026-06-09, retirement date not yet announced". See [model-policy.md](model-policy.md) for whose clock |
| `AGT012` | **error** | a retired id | requests fail outright. Since 2026-11-30 that includes `claude-sonnet-4-5-20250929` and `claude-sonnet-4-5`, retired on the Claude API that day; the message adds that Amazon Bedrock (`bedrock-runtime`) still serves them as deprecated |
| `OPT012` | warn | no `model` and no `fallback_model` | the session starts on Claude Code's default. Measured on the build machine: the CLI default (`claude-fable-5-1`) cost about 4x what Sonnet cost for the same trivial prompt, and a model that can change under you makes results incomparable |
| `SUB002` | warn / **error** | an `AgentDefinition` pins a retiring / retired id | same clock, one level down |

## Credentials (`AGT02x`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `AGT020` | **error** | a string starting `sk-ant-`, or a literal assigned to `ANTHROPIC_API_KEY` / `CLAUDE_CODE_OAUTH_TOKEN` | rotate it. The SDK never reads a credential from your code: the bundled CLI takes it from the subprocess environment |
| `AGT021` | info | no `.env.example` | nothing tells the next person which variables the agent needs, or that leaving the key unset runs on the subscription |

## Tool surface and permissions (`OPT00x`, `OPT06x`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `OPT001` | warn | `allowed_tools` set, `disallowed_tools` empty, `tools` not `[]` | **`allowed_tools` only pre-approves.** An unlisted tool stays in Claude's context and its call falls through to `permission_mode`. Removing a tool takes a bare name in `disallowed_tools`, or `tools=[]`. And no allow rule ever approves a read from a **network path** (a Windows UNC `\\server\share` path, or a macOS/Linux `/net` automount): that read gets its own check, which an allow rule, a `PreToolUse` `"allow"` return and the auto-mode classifier all fail to bypass (2.1.292+). `dontAsk` denies it outright; only `bypassPermissions` and the plan-mode bypass skip the check |
| `OPT002` | warn (**error** under `--strict`) | `permission_mode="bypassPermissions"` | approves everything that reaches the permission-mode step. Deny rules still apply; nothing else does. It is also one of the two modes that skip the network-path check |
| `OPT003` | info | allow/deny lists set but `tools` never set | the built-ins are still in context. `tools=[]` is what removes them; MCP tools are unaffected either way |
| `OPT004` | warn | `"Skill"` in `allowed_tools` | deprecated. The `skills` option limits the main agent's skills and adds the enabled ones to `allowed_tools` (docs 2026-11-21); with an explicit `tools` list, keep `"Skill"` there |
| `OPT013` | warn | `permission_mode` is not passed at all | the mode becomes whatever the CLI picks. A session that fetches feature flags starts in `default` (measured on 2.1.292 and 2.1.301); on Claude Code **2.1.285–2.1.301** one that fetches none — a third-party provider or gateway, telemetry off — could start in **`auto`**, where a classifier reviews each shell command and network request and a bare allow rule such as `Bash` no longer settles the call. The docs now state the rule: "In Claude Code v2.1.302 or later, `claude -p` and Agent SDK runs with no permission mode set start in Manual mode" (`default`; measured again on 2.1.310), and "Before v2.1.302, these runs could start in auto mode if they didn't fetch feature flags". A warn, because the behaviour depends on CLI version and environment. Pass `"default"` or `"dontAsk"` explicitly. This plugin's runner forces `"dontAsk"` when the agent leaves it unset and records `permission_mode_source: "runner-default"`, but the agent also runs outside the runner, so the finding stands |
| `OPT040` | warn | `agents` defined but neither `Agent` nor `Task` is available | Claude cannot delegate. The CLI reports the tool as `Task`, the docs and SDK call it `Agent`; a check has to accept both |
| `OPT060` | **error** | `permission_mode` is not one of the six literals | `default`, `acceptEdits`, `plan`, `bypassPermissions`, `dontAsk`, `auto` |
| `OPT061` | **error** | `effort` is not one of the five literals | `low`, `medium`, `high`, `xhigh`, `max` |

## Limits (`OPT01x`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `OPT010` | warn | no `max_turns` | a loop has no ceiling. Size it as the docs say: count each turn with tool calls, plus one for the final text-only response, or the run ends `error_max_turns` with no final response. It is not a hard stop on assistant turns: measured, `max_turns=1` produced `num_turns=2`. Assert on `terminal_reason == "max_turns"` or `subtype == "error_max_turns"` |
| `OPT011` | warn | no `max_budget_usd` | nothing stops a run that goes wrong expensively. The cap counts subagent requests too, refuses to spawn more subagents, and ends the query with `error_max_budget_usd`. It is a **soft cap**: the running estimate can pass the value before the query stops, so leave headroom instead of setting the exact figure you can afford |

## Context and settings (`OPT02x`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `OPT020` | warn when `.claude/` or `CLAUDE.md` exists, info otherwise | `setting_sources` not passed | the SDK default matches the CLI: user, project and local settings plus every `CLAUDE.md`. Measured on the build machine, the same prompt cost **17x** more with the default than with `setting_sources=[]` and `strict_mcp_config=True`, because ambient config landed in the cache-creation tokens. Evals and CI should pass `[]` |
| `OPT021` | warn | `setting_sources=[]` while the project pins `claude-agent-sdk <= 0.1.59` | on those releases an empty list was treated as unset, so the isolation silently does not happen |

## Prompt and structured output (`OPT03x`, `OPT05x`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `OPT030` | info | no `system_prompt` | the SDK's minimal default: tool calling and nothing else, with none of the `claude_code` preset's safety instructions. Correct for a thin tool-calling loop; not for an agent with a persona or a refusal rule. `claude -p` uses the preset, the SDK does not |
| `OPT031` | info | the `claude_code` preset with no `append` | the agent has Claude Code's instructions and none of its own. `append` adds yours and removes nothing |
| `OPT050` | **error** | `output_format` is not `{"type": "json_schema", "schema": {...}}` | the transport acts only on `type == "json_schema"`; any other type is dropped silently and `structured_output` stays empty |

## Hooks (`HOK0xx`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `HOK001` | **error** | a callback is not `async def`, or does not take three parameters | the SDK awaits `cb(input_data, tool_use_id, context)` |
| `HOK002` | **error** | a callback returns a dict the SDK does not read — no `hookSpecificOutput` **and** a key outside the common fields — or a `hookSpecificOutput` whose `hookEventName` is not the event it is registered on | nothing in that dict reaches the decision. Not flagged: `return {}` — no decision, so the normal permission flow applies (SDK hooks page, 2026-11-21); a callback that returns `{}` on purpose relies on the rules, the mode and `can_use_tool` to decide — and a return made only of common top-level fields (`continue_`, `stopReason`, `decision`, `reason`, `systemMessage`, `suppressOutput`, `async_`), which every event accepts — that is how a hook halts a turn (and how a `Stop`/`SubagentStop` hook blocks a stop). `continue_: False` alone does **not** block a `PreToolUse` call (the hooks docs, 2026-11-17): a reviewer checks that a guard also returns `permissionDecision: "deny"`. Only `PreCompact` has no `hookSpecificOutput` type and is skipped; `Stop` and `SubagentStop` take `additionalContext` (typed from 0.2.166) |
| `HOK003` | **error** | the matcher is not a valid regular expression | it can never match |
| `HOK010` | warn | a `PreToolUse` deny with no `permissionDecisionReason` | the reason is the only thing the model reads; without it the agent is told no and cannot correct |
| `HOK011` | warn | a `PreToolUse` or `PermissionRequest` guard (a callback that denies, asks or blocks) whose `HookMatcher` has no `on_failure="block"`; not reported when the project pins claude-agent-sdk below 0.2.177 | the guard **fails open**: a callback that raises, returns `None` (a path with no `return`) or returns a value the CLI rejects counts as no decision, and the call goes ahead (measured on 2.1.318 and 2.1.319). `on_failure="block"` (0.2.177+, Claude Code 2.1.317+) refuses it instead. Return `{}` where the guard has no opinion and let errors propagate. `Stop`, `SubagentStop`, `TaskCompleted`, `TeammateIdle` ignore the option; on `PermissionRequest` a block counts only before `can_use_tool` answers; an old CLI makes connecting raise `CLIConnectionError` (`does not honor`) |
| `HOK020` | **error** | an event the Python SDK does not have, e.g. `SessionStart` | the Python `HookEvent` literal has **ten** values. `SessionStart` and `SessionEnd` are TypeScript-only, even though a `SessionStartHookSpecificOutput` type exists in Python. Settings-file-only events get their own text: `Interrupt` (Claude Code 2.1.335+, fires on an interrupted turn) is not in the Python literal as of 0.2.190 |
| `HOK030` | info | hooks in `.claude/settings.json` while `setting_sources` excludes `project` | they do not load in an SDK run. Usually what an eval wants, and moving a hook into the `hooks` option no longer costs fail-closed behaviour: an SDK `HookMatcher` can block on failure too, with `on_failure="block"` (0.2.177+, 2.1.317+; `HOK011`). A settings-file `command` or `http` hook that must not fail open can set `onFailure: "block"` (2.1.295+), which turns a failure to start, a non-0/2 exit, an HTTP error, a timeout or unparseable output into a block — it does nothing on `Stop`, `SubagentStop`, `TaskCompleted`, `TeammateIdle` or background (`async`/`asyncRewake`) command hooks |

## MCP servers and tools (`MCP0xx`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `MCP001` | **error** | an `mcp__<server>__` prefix in `allowed_tools` with no such server | the rule can never match. Tool names are `mcp__<server>__<tool>`, where `<server>` is the key in `mcp_servers` with `.` and spaces turned into `_`. From 2.1.299 an MCP rule reaches only the server it names; approve a whole server with `mcp__<server>__*`, the only form that works for a name containing `__` |
| `MCP002` | warn | a stdio server's `command` is not on this machine's PATH | the server fails to connect and its tools are absent from the init message. Pass `--no-path-check` when reviewing for a different machine |
| `MCP010` | warn | a `@tool` schema that is not a readable dict of types, a missing description, or a non-async handler | the description and schema are the whole of what the model is told; arguments are validated against the schema before the handler runs |

## Read by hand: no lint id

| Check | Why |
|---|---|
| result handling tests `is_error` or `subtype` without consulting `stop_reason` (on a `ResultMessage`, or `ResultError.data`) | a refusal or deferred-tool result reports `is_error=True` with `subtype="success"`. Branch on `stop_reason` first — `"refusal"` (the model declined), `"tool_deferred_unavailable"` (a deferred tool was gone on resume) — then `terminal_reason`, then `subtype`; a refusal's `terminal_reason` can read `"completed"` or `"api_error"`, so it is not an API error to retry. The docs' pattern: `if e.data.get("stop_reason") == "refusal":` before `elif e.terminal_reason == "api_error":`. `lint_agent.py` has no rule that reads result-handling code, so this one is a reviewer's |
| an allow rule broad enough to run arbitrary code: `Bash(python:*)`, `Bash(node:*)`, a bare `Bash` | Anthropic's enterprise security guide for coding agents (2026-11-23) warns against exactly this, and subagents inherit the parent's rules, so one broad rule reaches every delegate. Scope the rule to the command you mean |
| an irreversible action (a production migration, an IAM or credential change, infrastructure definitions) that no person approves | the same guide: when an action can't be undone and one mistake costs more than reviewing every instance, require human approval — in the SDK a `can_use_tool` that asks a person, never `allowed_tools` |
| design questions: are the tools well shaped (names, descriptions, parameters, list-versus-search, too many definitions), should a subagent exist at all or be folded into the main loop, will a long run outgrow its context | these are judgements about design, not wiring, and no `OPT`/`SUB` rule makes them. Hand them to `/agent-sdk:agent-design`, which reads the same source, reports `DSG0xx` findings with the Anthropic article and doc page behind each, and writes nothing |

**Is this structure still needed?** Harness code often patches a weakness of an
older model (*Unhobbling agent harnesses*, 2026-12-08). Source cannot show whether the
current model still has that weakness, so put these to the author as questions, not
as findings, and never advise deleting something without an eval run:

| You see | Ask |
|---|---|
| "double-check your work", "think step by step", IMPORTANT or MUST in a prompt or tool description | Which failure did this fix, and on which model? Would `effort` do the job? |
| a hook that calls a model on every tool call, or a reviewer subagent after every stage | Does it judge safety or quality? A safety gate stays. Could a quality review run once, on the finished work? |
| a prompt that says a subagent must always be used, or one subagent per team | Does the agent do worse when the subagent is only offered? |
| a fixed list of steps in the prompt | Does the order matter? If it does, why is it not enforced in a tool or a hook? |
| a `task_budget`, `max_turns` or countdown with a round number | How much do successful runs use on this model? Does the agent know about a timeout in the host code? |
| an agent that runs unattended | How does it tell someone that a file is missing or a credential is refused? |

Permission rules, required approvals and hard limits are not candidates. How to
test a removal, and what to keep: `/agent-sdk:agent-design` (`harness-pruning.md`).

## Subagents (`SUB0xx`)

| Id | Severity | Trigger | Why |
|---|---|---|---|
| `SUB001` | info | an `AgentDefinition` with no `tools` | it inherits every tool available to subagents. Tool restriction is one of the four reasons to delegate at all |
| `SUB003` | warn | an `AgentDefinition` with no `maxTurns` | the parent's `max_turns` does not cap a subagent, and each subagent's requests count toward the query's `total_cost_usd` |
| `SUB010` | info | `.claude/agents/*.md` present while `setting_sources` excludes `project` | those files do not load. Programmatic `agents` entries take precedence over files of the same name anyway |

## Reading the severities

- **error** — the SDK rejects it, ignores it, or acts on it in a way that makes
  the run mean something other than what you wrote.
- **warn** — it runs today, and either misleads or stops running on a date.
- **info** — worth knowing; no action implied.

A clean review is not a guarantee the agent works: it is a guarantee that these
specific things are not wrong. `load_agent.py` proves it imports and shows what
the computed values came out as; evals prove it behaves.

**When the reviewer is itself an agent.** A review agent run over this checklist
tends to over-engineer: Anthropic's source-control team found adversarial review
by Claude effective but myopic, and engineers had to steer it away from
defending against hypothetical concerns (such as heavy validation of a trusted
internal service). Ask a reviewer agent to tie each finding to a rule id or a
concrete failure, and have a human review the **intent** of the change rather
than re-litigating every line.

**Keep a reviewer agent honest.** The Claude Code team posts an AI review finding only after a
separate group of verifier agents votes it real, and scores its reviewer against an eval built
from past incident and revert PRs plus PRs known to be clean, counting the reports that would
have led to a harmful change (Osmani, Westlee Lunt, Wang, 2026-10-15; Claude Code's own
process, not something the SDK provides). For an agent that applies this checklist, that means a second
pass that confirms each finding before it is reported, and a case set of reverted bugs and
known-clean agents (`/agent-sdk:eval-create`).

---

Sources: <https://code.claude.com/docs/en/agent-sdk/permissions>,
`.../agent-sdk/hooks`, `.../agent-sdk/mcp`, `.../agent-sdk/custom-tools`,
`.../agent-sdk/subagents`, `.../agent-sdk/configuration`,
`.../agent-sdk/claude-code-features`, `.../agent-sdk/modifying-system-prompts`,
`.../agent-sdk/structured-outputs`, `.../agent-sdk/agent-loop`,
`.../agent-sdk/migration-guide`, `.../agent-sdk/python`;
`claude-agent-sdk` 0.2.190 `types.py:25` (`PermissionMode`), `:37`
(`EffortLevel`), `:324` (`HookEvent`), `:768-855` (`HookJSONOutput`), `:868`
(`HookCallback`), `:880` (`HookMatcher`), `:904` (`on_failure`, the field `HOK011`
reads), `:2450` (the `Skill` deprecation), `:2484` (`permission_mode`, the field
`OPT013` reads), `:2611` (`debug_stderr`), `:2814` (`max_thinking_tokens`),
`:2430-2903` (the 50 fields); `__init__.py:267` (`SdkMcpTool`);
<https://code.claude.com/docs/en/agent-sdk/hooks#block-the-action-when-a-callback-fails>
(`HOK011`);
<https://platform.claude.com/docs/en/about-claude/model-deprecations>;
<https://code.claude.com/docs/en/permission-modes#which-mode-a-non-interactive-run-starts-in>
(the rule behind `OPT013`, "Tool calls denied in `claude -p` and Agent SDK runs"),
<https://code.claude.com/docs/en/agent-sdk/python> (`ResultMessage.is_error`,
`ResultError`: the `stop_reason`-first order),
<https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.302 unset
mode, 2.1.299 MCP rule scoping), <https://code.claude.com/docs/en/permissions#mcp>,
<https://code.claude.com/docs/en/permissions#network-paths>,
<https://code.claude.com/docs/en/hooks> (`onFailure`). The 17x and 4x cost
figures and the `max_turns=1 -> num_turns=2` result were measured by this plugin
against SDK 0.2.162 with bundled CLI 2.1.285; re-read 2026-10-11 against
claude-agent-sdk 0.2.165 / Claude Code 2.1.296 docs; re-read 2026-10-24 against
claude-agent-sdk 0.2.174 / Claude Code 2.1.310 docs, with the line numbers above
re-pinned to 0.2.174 (`types.py` gained one line, at 2558, in 0.2.169).
<https://code.claude.com/docs/en/agent-sdk/agent-loop#turns-and-budget> (the
`max_turns` "+1" rule);
<https://www.anthropic.com/research/redesigning-source-control> ("Redesigning
source control at Anthropic", 2026-10-13, reviewer agents that over-engineer
against hypothetical concerns; humans review intent);
<https://claude.dev/blog/solving-code-review-at-anthropic/> ("How the Claude Code team does
code review", 2026-10-15, verifier agents that vote before a finding is posted, an
incident-derived eval and known-clean inputs). Line numbers above
re-pinned to 0.2.178 on 2026-11-04 (`types.py` gained 13 lines for `on_failure`: +11 from line 855,
+13 from 2321); 0.2.179's `types.py` is byte-identical, so they held; 0.2.182 added `client_app` and 21
lines, so they were renumbered again on 2026-11-14; 0.2.183 added the `user_message_uuid` fields and 51 lines
(renumbered 2026-11-17); 0.2.184's `PermissionUpdate` fix added 38 lines above them (renumbered 2026-11-21); 0.2.189
is identical; 0.2.190 added one line at 2568, so lines from 2569 moved +1 (renumbered 2026-12-05). <https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents> ("The enterprise guide to
securing coding agents", 2026-11-23, allow rules that run arbitrary code, human approval for irreversible costly actions).
<https://code.claude.com/docs/en/hooks#json-output> (`continue` and `PreToolUse`); <https://code.claude.com/docs/en/agent-sdk/hooks>
("Intercept and control agent behavior with hooks", 2026-11-21, `{}` as no decision).
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs (Sonnet 4.5 retired 2026-11-30 except on Bedrock).
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs (`claude-mythos-preview` deprecated, retirement date to be announced).
<https://claude.dev/blog/unhobbling-agent-harnesses/> ("Unhobbling agent harnesses", 2026-12-08, the questions about structure that
may have outlived its model; no Agent SDK mention).
Re-read 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs (the hooks, permissions and permission-modes pages changed; nothing here moved).
