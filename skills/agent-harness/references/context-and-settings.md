# `setting_sources`, `CLAUDE.md`, and what isolation actually costs

## The default is "behave like the CLI"

When `setting_sources` is not passed, `query()` reads the same filesystem configuration the Claude Code CLI reads: **user,
project and local settings, `CLAUDE.md` files, and `.claude/` skills, agents and commands.** Right for a coding tool on a developer's machine; wrong for an eval, a CI job or a hosted agent, whose result then depends on whose machine it ran on.

| Value | Loads |
|---|---|
| not passed | user + project + local, `CLAUDE.md`, `.claude/` skills/agents/commands |
| `["user", "project"]` | those two tiers only |
| `[]` | none of the three |
| not passed **but `skills` is set** | user and project only — set it explicitly to keep local |

`"local"` reads `<cwd>/.claude/settings.local.json`, which "can also load from the repository's root" when `cwd` is inside a
git repository; project `settings.json` loads from `<cwd>/.claude/` with no parent-directory fallback.

## The measurement

Measured by this plugin on 2026-09-30, SDK 0.2.162 with bundled CLI 2.1.285, the same trivial prompt ("Reply with exactly:
ready"), same model (`claude-sonnet-5-5`), same machine:

| Configuration | Cache-creation tokens | Cost |
|---|---|---|
| default `setting_sources` | 21 503 | **$0.0870** |
| `setting_sources=[]`, `tools=[]`, `strict_mcp_config=True` | 111 | **~$0.0050** |

**About 17x**, entirely in ambient configuration arriving as cache-creation tokens. On a suite of a hundred cases that is no
rounding error, and it is why this plugin's runner forces `setting_sources=[]` and `strict_mcp_config=True` unless a case
overrides them.

## `[]` is not full isolation

With `setting_sources=[]` the measured run **still** loaded 18 builtin-plugin skills, 2 builtin plugins (`cc-plugin-agents-md`,
`cc-plugin-telemetry`), and the managed `claude.ai Claude Docs` MCP server. What the option covers is user, project and local
settings and `CLAUDE.md` — nothing else; managed policy and `~/.claude.json` are still read (`claude-code-features`, 2026-11-28).

Read regardless of the option:

| Input | How to disable |
|---|---|
| managed policy settings (MDM plist, registry, managed settings file) | remove them from the host; server-managed settings are controlled by an organisation Owner and cannot be disabled from the SDK |
| `~/.claude.json` global config | relocate with `CLAUDE_CONFIG_DIR` in `env` |
| builtin plugins and their skills | not controllable from the options object |
| ambient MCP servers and claude.ai connectors | `strict_mcp_config=True` |
| auto memory at `~/.claude/projects/<project>/memory/` | `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` in `env` |

With `permissions.blockWritesOutsideWorkingDirectories` on (2.1.314+, see `permission-model.md`) this project's auto-memory
`.md` files stay writable, but an `autoMemoryDirectory` chosen by repository settings is refused. So the isolation recipe is
three things, not one:

```python
ClaudeAgentOptions(
    setting_sources=[],
    strict_mcp_config=True,
    env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
         "CLAUDE_CONFIG_DIR": per_tenant_config_dir},
    cwd=per_session_directory,
)
```

**Values in `env` — and in a settings file's `env` block — are not shell-expanded.** `"$HOME/.cache"`, `"~/state"` and
`"${TMPDIR}/x"` are passed through literally, so the subprocess sees a path that does not exist. Expand in Python and pass an
**absolute** path: `env={"CLAUDE_CONFIG_DIR": str(Path.home() / ".cache" / tenant)}`.

**What the subprocess does not inherit.** `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` governs a published list: `ANTHROPIC_API_KEY`,
`AWS_SECRET_ACCESS_KEY`, `CLAUDE_CONFIG_DIR` and anything matching the credential name/value patterns are removed from
commands Claude runs, while `GITHUB_TOKEN`, `GH_TOKEN`, `GH_ENTERPRISE_TOKEN`, `GITHUB_ENTERPRISE_TOKEN`,
`HTTP_PROXY`/`HTTPS_PROXY` and `GIT_CONFIG_*` are kept. A hook or a test that needs the key has to be given it explicitly.

**A version trap.** In **Python SDK 0.1.59 and earlier**, an empty list was treated the same as omitting the option, so `setting_sources=[]` did
not disable anything. The isolation silently did not happen and the run cost 17x more than it looked like it should. `OPT021`
warns when a project pins an SDK at or below that version while passing `[]`.

## `settings` is a different option

`settings` takes a file path or an inline JSON string (TypeScript also accepts an object). From SDK 0.2.182 a path is read
relative to `cwd`, and settings that cannot be loaded or merged with `sandbox` raise `CLIConnectionError` at connect; Claude
Code 2.1.325 likewise stops at start-up when settings that turn the sandbox on fail validation. **Lists merge, single values
override** (`agent-sdk/configuration`, 2026-11-21): "Permission rules and most other lists you pass add to those in user,
project, and local settings files"; for most single values yours win, and only managed policy ranks higher (the same rule as
`--settings`). So `settings` supplies one known configuration on top of the machine's; to suppress the machine's, use
`setting_sources=[]`. In `-p` and SDK sessions `fileCheckpointing` in settings is ignored unless managed settings set it to
`false`, which keeps checkpointing off (2.1.331+, settings page 2026-11-28); otherwise `enable_file_checkpointing` decides.

Compaction keys are a common reason to pass `settings`, so know their reach. `idleCompaction` (default `true`) compacts a 200K+
token conversation left idle about an hour — but only in an **interactive terminal session**, the VS Code chat panel or the
desktop app, with feature flags fetched, so an SDK run never idle-compacts. `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` moves the
200000 threshold (floor 100000), and `DISABLE_AUTO_COMPACT=1` turns off idle compaction along with auto-compaction.

**`CLAUDE_CODE_AUTO_COMPACT_WINDOW`** sets how full the context gets before compaction: a token count of `100000` or more (docs
2026-11-21; the upper bound is gone, the model's context window still caps it). From 2.1.304 it takes `k`/`M` suffixes and warns
on a value it can't use; after a compaction Claude is sent the skill list again. From **2.1.311** a standard-context session
whose request runs over 200K tokens compacts and continues instead of stopping with "Usage credits required for 1M context";
from 2.1.327 a compaction right after an output-limit cut keeps that reply's tool call, and 2.1.328 rebuilds the system prompt
at auto compaction.

## Context is a budget: compaction, notes, just-in-time loading

Anthropic's context-engineering guidance (2025-09-29) frames the window as "a finite resource with diminishing marginal
returns": recall degrades as tokens accumulate, so aim for the smallest set of high-signal tokens. Its long-horizon techniques
map onto SDK knobs:

| Technique (article) | In an SDK agent (docs) |
|---|---|
| compaction, prompt tuned for recall first, then precision; clearing old tool results is the lightest form | `CLAUDE_CODE_AUTO_COMPACT_WINDOW` sets when; a `PreCompact` hook logs or adds what must survive; return less from your own tools |
| structured note-taking outside the window (progress files, to-do lists) | `CLAUDE.md` loaded through `setting_sources`; Claude Code's auto memory, which an SDK session inherits even with `setting_sources=[]` unless `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`; or a notes file the agent reads at start (`agent-design/references/memory-design.md`) |
| just-in-time retrieval: keep paths and queries, load data with tools on demand | Read/Grep/Glob or a search tool rather than pasting documents into the prompt; skills load their body only when used |

Tool-result clearing and the memory tool the article names are Messages API features, not `ClaudeAgentOptions` fields (design
review: `/agent-sdk:agent-design`). **Message threads are a Messages API fact, not an SDK option** (article of 2026-11-02):
later requests carry only the new messages plus the previous response's id, a thread expires 5 minutes after its last request,
and billed tokens do not change, so it is a latency lever, not a cost lever (median time to first token about 35 % lower on
500K–1M-token requests in Claude Code); nothing says whether an SDK session uses them. `sandbox.allowNestedUserNamespaces`
(2.1.305+, user or managed scope) lets sandboxed Linux/WSL2 commands create user namespaces, and "you turn off a security
boundary" (`secure-deployment.md`); `sshHostCommands` is Desktop-only.

## What this means for each situation

| Situation | `setting_sources` |
|---|---|
| eval or CI run | `[]`, always, plus `strict_mcp_config=True`. A run that reads the developer's `CLAUDE.md` is not reproducible on another machine |
| hosted or multi-tenant agent | `[]`, plus a per-tenant `CLAUDE_CONFIG_DIR` and `cwd`, plus auto memory off — otherwise one tenant's files reach another tenant's session |
| a coding tool running on a user's own machine | leave it unset; loading their `CLAUDE.md` is the feature |
| an agent that genuinely needs project conventions | `["project"]`, and commit the `CLAUDE.md` it depends on so the dependency is visible |

## Effort: which level a run gets

Claude Code resolves effort in this order, the first that applies winning: (1) `CLAUDE_CODE_EFFORT_LEVEL`; (2) a level picked in
the session (`/effort`, the `/model` picker, `applyFlagSettings()`); (3) `--effort` (the SDK's `effort` option); (4) settings —
a saved per-model level or `effortLevel`, precedence at `modelSettings`; (5) the model default: `high`, except Opus 5.5, Sonnet
5.5 and Haiku 5.5 (`medium`) and Opus 4.7 (`xhigh`). `CLAUDE_CODE_EFFORT_LEVEL=auto` or `unset` sends no level. A variable in
`env` therefore beats the `effort` option; Bash subprocesses and hook commands see the level as `CLAUDE_EFFORT`. Subagents have
their own order, with `CLAUDE_CODE_SUBAGENT_EFFORT` third (`subagent-design.md`).

## Where state lives when nothing is configured

Three kinds of state sit on local disk and survive nothing:

| State | Default location |
|---|---|
| session transcripts | `~/.claude/projects/`, or `projects/` under `CLAUDE_CONFIG_DIR` |
| `CLAUDE.md` memory | `~/.claude/CLAUDE.md` (user tier), the working directory (project tier) |
| working-directory artifacts | the session's `cwd` |

A `SessionStore` adapter mirrors **transcripts only** — not memory files, not artifacts. To leave **no local transcript** from a
fresh session, set `CLAUDE_CONFIG_DIR` to a new, private temp directory in `env`. That directory holds no login, so a claude.ai
sign-in or a user `apiKeyHelper` fails with `Not logged in`: pass `CLAUDE_CODE_OAUTH_TOKEN` from `claude setup-token` (model
requests only) or `ANTHROPIC_API_KEY` in the SDK's `env`. The OAuth variables are ignored in a project or local settings file's
`env` block. From 2.1.317 a `claude -p` started inside a cloud or self-hosted runner session gets its own session id and
transcript (`CLAUDE_CODE_DISABLE_NESTED_SESSION_ID=1` restores the shared one).

**Resuming** (`sessions`, read 2026-11-21): Claude Code doesn't restore `--mcp-config`, `--plugin-dir`, `--add-dir`, `--settings`,
`--fallback-model` or the tool flags `--tools`/`--allowedTools`/`--disallowedTools` on `--continue`/`--resume` — an SDK app passes
the same options again. From 2.1.327 the file `/export <file>` names can't already exist. Two `claude -p` runs (or two SDK
clients) resuming one session at once write to one transcript and can lose messages: give each its own copy with
`fork_session=True`. `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` (2.1.328, launch environment only; ignored in a settings `env`)
skips a deferred tool call on a `-p` resume — Claude can still repeat it. 2.1.330 keeps a `SessionStart` hook's environment
variables across `claude -p --continue`; 2.1.327 stopped headless sessions losing stored messages on resume after a killed run
re-sent a message with the same uuid (this plugin's runner never reuses one).
**Run ends and start-up (changelog, paraphrased).** From 2.1.328 a `-p` or SDK session downloads any managed-settings plugin kept in its own git repository in the background, for the next session, so a brief run can finish **as much as 30 seconds after** its result. A `claude -p` whose output file sat on a full disk exits 1 with an error from 2.1.330 (it exited 0 in silence).
From 2.1.327 a bare `host:port` in `https_proxy` no longer stops a session started without a terminal (SDK, cron);
`CLAUDE_CODE_DISABLE_PROXY_SCHEME_REPAIR=1` restores the refusal, and `claude -p` no longer hangs on a stalled model-settings
fetch (it waits 10 s). Behind a proxy that truncates compressed replies, `CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION=1` (2.1.331;
ignored in project and local settings) asks for uncompressed ones.

## Streaming input and matching results

A `ClaudeSDKClient` can take a new message while Claude is still working ("Send messages to a running agent", rewritten
2026-11-17). Run **one `receive_response()` loop per response**: each stops at the next `ResultMessage`, and in Python it yields
an error result without raising. A message sent during tool calls reaches Claude after them and is answered in the same response
as the earlier one (a new turn if the turn ended first), so one result can answer two prompts. `interrupt()` ends the response
with `error_during_execution`; messages sent before it still reach Claude afterwards. The session stays alive past a `max_turns`
cap result and "the max-turns count starts over" (`agent-sdk/configuration`, 2026-11-28). The headless page (2026-11-28) now
says to find each result by `type`, because a task notification can follow a result and start another turn. From 2.1.332, where
flags aren't fetched, a mid-turn message counts as the user's on Opus 4.8+, and relayed text should be marked `isSynthetic:
true` (changelog; only the TS SDK types it).
`origin` says only what *started* a turn: a prompt sent while an injected turn (a background-task notification, a scheduled
prompt) runs can be answered inside it, and that result carries the injected origin, and `receive_response()` may stop at it
(the SDK docstring says to read with `receive_messages()`). From **0.2.183** match by uuid instead: send each prompt as a
user-message dict with a fresh top-level `uuid` and look for it in the result.

```python
uid = uuid.uuid4().hex                     # never reuse one: the CLI can skip a uuid it has seen
async def one():
    yield {"type": "user", "message": {"role": "user", "content": text}, "parent_tool_use_id": None, "uuid": uid}
await client.query(one())
mine = uid == result.user_message_uuid or uid in (result.user_message_uuids or [])
```

Measured 2026-11-17 on CLI 2.1.326 and 2.1.327, and 2026-11-21 on 2.1.330: the uuid comes back verbatim in `user_message_uuid`
and as `user_message_uuids == [uid]` on the `ResultMessage` and the first `AssistantMessage` (`init` lists it too; again on
2.1.332, 2026-11-28); a plain-string prompt gets `None` for both. Per the docstrings it is set on error results too (check
`is_error` before treating the prompt as answered), the list holds at most 64, and an interrupted turn's list can be empty. This
plugin's runner stamps every prompt this way and keeps reading past results of injected turns (0.2.6), and from 0.2.7 its
`.result.json` `result` block carries the `user_message_uuid`/`user_message_uuids` it matched on. Set `max_buffer_size`
(characters; `64 * 1024 * 1024`) before an agent reads PDFs or screenshots, or one oversized message ends the stream with
`CLIJSONDecodeError` (`agent-review/references/options-reference.md`).

## Hooks and subagents from the filesystem

`.claude/settings.json` hooks and `.claude/agents/*.md` subagents come through the same door. With `setting_sources=[]` they
do not load (`HOK030`, `SUB010`), and `--bare` skips even the SDK's own hook callbacks (`headless`, 2026-11-28). That is usually correct; if they are genuinely part of the agent, move them into the `hooks`
and `agents` options, where they travel with the code and an eval can see them.

**Plugins and skills.** A plugin passed in `plugins` loads at session start. To apply a change to its skills, commands, agents or
hooks without a new session, the TypeScript SDK has `reloadPlugins()`; "The Python SDK doesn't expose an equivalent method; send
`/reload-plugins` as a prompt in the session instead" (`agent-sdk/plugins`, read 2026-11-08). A plugin that only a project's
`.claude/settings.json` enables is **not installed** by that file: each clone runs `claude plugin install <name>@<marketplace>
--scope project` (or `CLAUDE_CODE_SYNC_PLUGIN_INSTALL=1` for one `-p` run). A skill's `paths` globs stay relative to the primary
working directory after a `cd` into one of its subdirectories (skills page, 2026-11-21), and its `model` frontmatter applies only
to a `/name` run: "When Claude runs the skill, the session keeps its model" (skills page, 2026-11-28). Anthropic's notes on how
the Claude Code team uses skills (2026-06-03, Claude Code material) carry over to skills an SDK agent loads: write the description
for when to trigger the skill, and grow a gotchas section from observed failures.

Sources: <https://code.claude.com/docs/en/agent-sdk/claude-code-features> ("Use Claude Code features in the SDK", 2026-11-28, what
`settingSources: []` still reads; `#control-filesystem-settings-with-settingsources` and its "What settingSources does not
control" table, `settings.local.json` from the repository root, auto memory regardless of `settingSources`),
<https://code.claude.com/docs/en/agent-sdk/configuration> ("Configure your agent", 2026-11-28, max-turns reset; 2026-11-21, lists
merge; `#load-settings-files`), <https://code.claude.com/docs/en/headless> (2026-11-28, results found by type, `--bare` and SDK
callbacks), <https://code.claude.com/docs/en/skills> (2026-11-28, `model` frontmatter),
<https://code.claude.com/docs/en/agent-sdk/hosting#multi-tenant-isolation>,
<https://code.claude.com/docs/en/agent-sdk/session-storage> (`CLAUDE_CONFIG_DIR` temp directory and its credentials),
<https://code.claude.com/docs/en/model-config> (effort resolution order and defaults; values and warnings for
`CLAUDE_CODE_AUTO_COMPACT_WINDOW`), <https://code.claude.com/docs/en/agent-sdk/migration-guide> (the 0.1.59 empty-list behaviour),
<https://code.claude.com/docs/en/memory>; <https://code.claude.com/docs/en/env-vars> ("Environment variables", 2026-11-28,
`CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION`; 2026-11-21, `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME`,
`CLAUDE_CODE_DISABLE_PROXY_SCHEME_REPAIR`, the auto-compact window; the scrub table, unexpanded `env` values,
`DISABLE_AUTO_COMPACT`, `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS`), <https://code.claude.com/docs/en/settings>,
<https://code.claude.com/docs/en/settings-reference> (2026-11-28, `fileCheckpointing`; `#idlecompaction`,
`#variables-claude-code-ignores-in-env`, `permissions.blockWritesOutsideWorkingDirectories` and what stays writable),
<https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.304–2.1.317 entries as dated above; 2.1.326 settings
and errors; 2.1.327–2.1.332 run-end, resume, proxy, compression, `isSynthetic` and compaction items);
<https://code.claude.com/docs/en/agent-sdk/plugins> ("Reload plugins in a running session", read 2026-11-08);
<https://claude.com/resources/articles/message-threads> ("Make long-running agents faster with message threads", 2026-11-02,
threads, 5-minute expiry, unchanged billing, the ~35 % TTFT figure);
<https://platform.claude.com/docs/en/build-with-claude/message-threads> (beta header, expiry and deletion, ZDR);
<https://www.anthropic.com/research/effective-context-engineering-for-ai-agents> ("Effective context engineering for AI agents",
2025-09-29, context as a finite resource, compaction tuned for recall then precision, note-taking, just-in-time retrieval);
<https://claude.dev/blog/lessons-from-building-claude-code-how-we-use-skills/> ("Lessons from building Claude Code: How we use
skills", 2026-06-03, descriptions written for triggering, gotchas); <https://code.claude.com/docs/en/plugins/loading> ("Enabled in
project settings but not installed", read 2026-11-14); <https://code.claude.com/docs/en/agent-sdk/streaming-vs-single-mode> (read
each response, interrupt, messages sent during tool calls; read 2026-11-17), <https://code.claude.com/docs/en/sessions> ("Manage
sessions", 2026-11-28, `/export`; 2026-11-21, flags to pass again incl. the tool flags, concurrent resumes); `claude-agent-sdk`
0.2.189 `types.py:2759` (`setting_sources`), `:2564` (`settings`), `:2477` (`strict_mcp_config`), `:2555` (`cwd`), `:1397-1411`
(`MessageOrigin`), `:1451-1460` (`AssistantMessage.user_message_uuid(s)`), `:1766-1824` (`ResultMessage`, the uuid fields at
`:1805-1824`); the uuid echo measured by this plugin on 2026-11-17 (0.2.183, CLI 2.1.326 and 2.1.327), 2026-11-21 (0.2.187, CLI
2.1.330) and 2026-11-28 (0.2.189, CLI 2.1.332). The 17x cost figure and the list of what still loaded under `setting_sources=[]`
were measured by this plugin on 2026-09-30. Re-read 2026-10-11 and 2026-10-24 (0.2.165 / 2.1.296, 0.2.174 / 2.1.310).
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.