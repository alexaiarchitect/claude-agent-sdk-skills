# `setting_sources`, `CLAUDE.md`, and what isolation actually costs

## The default is "behave like the CLI"

When `setting_sources` is not passed, `query()` reads the same filesystem configuration the Claude Code CLI reads: **user, project and local
settings, `CLAUDE.md` files, and `.claude/` skills, agents and commands.** Right for a coding tool on a developer's machine; wrong for an
eval, a CI job or a hosted agent, whose result then depends on whose machine it ran on.

| Value | Loads |
|---|---|
| not passed | user + project + local, `CLAUDE.md`, `.claude/` skills/agents/commands |
| `["user", "project"]` | those two tiers only |
| `[]` | none of the three |
| not passed **but `skills` is set** | user and project only — set it explicitly to keep local |

`"local"` reads `<cwd>/.claude/settings.local.json`, which "can also load from the repository's root" when `cwd` is inside a git repository;
project `settings.json` loads from `<cwd>/.claude/` with no parent-directory fallback.

## The measurement

Measured by this plugin on 2026-09-30, SDK 0.2.162 with bundled CLI 2.1.285, the same trivial prompt ("Reply with exactly: ready"), same
model (`claude-sonnet-5-5`), same machine:

| Configuration | Cache-creation tokens | Cost |
|---|---|---|
| default `setting_sources` | 21 503 | **$0.0870** |
| `setting_sources=[]`, `tools=[]`, `strict_mcp_config=True` | 111 | **~$0.0050** |

**About 17x**, entirely in ambient configuration arriving as cache-creation tokens. On a suite of a hundred cases that is no rounding error,
and it is why this plugin's runner forces `setting_sources=[]` and `strict_mcp_config=True` unless a case overrides them.

## `[]` is not full isolation

With `setting_sources=[]` the measured run **still** loaded 18 builtin-plugin skills, 2 builtin plugins (`cc-plugin-agents-md`,
`cc-plugin-telemetry`), and the managed `claude.ai Claude Docs` MCP server. What the option covers is user, project and local settings and
`CLAUDE.md` — nothing else; managed policy and `~/.claude.json` are still read (`claude-code-features`, 2026-11-28).

Read regardless of the option:

| Input | How to disable |
|---|---|
| managed policy settings (MDM plist, registry, managed settings file) | remove them from the host; server-managed settings are controlled by an organisation Owner and cannot be disabled from the SDK |
| `~/.claude.json` global config | relocate with `CLAUDE_CONFIG_DIR` in `env`; its MCP servers load only with `"user"` (user scope) or `"local"` (local scope) in `setting_sources` (features page, 2026-12-20) |
| builtin plugins and their skills | not controllable from the options object |
| ambient MCP servers and claude.ai connectors | `strict_mcp_config=True` |
| auto memory at `~/.claude/projects/<project>/memory/` | `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` in `env` |

With `permissions.blockWritesOutsideWorkingDirectories` on (2.1.314+, see `permission-model.md`) this project's auto-memory `.md` files stay
writable, but an `autoMemoryDirectory` chosen by repository settings is refused. So the isolation recipe is three things, not one:

```python
ClaudeAgentOptions(
    setting_sources=[],
    strict_mcp_config=True,
    env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
         "CLAUDE_CONFIG_DIR": per_tenant_config_dir},
    cwd=per_session_directory,
)
```

**Values in `env` — and in a settings file's `env` block — are not shell-expanded.** `"$HOME/.cache"`, `"~/state"` and `"${TMPDIR}/x"` reach the
subprocess literally: expand in Python and pass an **absolute** path (`str(Path.home() / ".cache" / tenant)`). A loaded settings
file's `env` block can override the `env` option (Python page, 2026-12-13): one more reason for `setting_sources=[]`.

**What the subprocess does not inherit.** `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` governs a published list: `ANTHROPIC_API_KEY`,
`AWS_SECRET_ACCESS_KEY`, `CLAUDE_CONFIG_DIR` and anything matching the credential name/value patterns are removed from commands Claude runs,
while `GITHUB_TOKEN`, `GH_TOKEN`, `GH_ENTERPRISE_TOKEN`, `GITHUB_ENTERPRISE_TOKEN`, `HTTP_PROXY`/`HTTPS_PROXY` and `GIT_CONFIG_*` are kept.
A hook or test that needs the key must get it explicitly.

**A version trap.** In **Python SDK 0.1.59 and earlier** `setting_sources=[]` meant the same as omitting it, so nothing was isolated;
`OPT021` warns when a project pins such an SDK while passing `[]`.

## `settings` is a different option

`settings` takes a file path or an inline JSON string (TypeScript also accepts an object). From SDK 0.2.182 a path is read relative to
`cwd`, and settings that cannot be loaded or merged with `sandbox` raise `CLIConnectionError` at connect; Claude Code 2.1.325 likewise stops
at start-up when settings that turn the sandbox on fail validation. **Lists merge, single values override** (`agent-sdk/configuration`,
2026-11-21): "Permission rules and most other lists you pass add to those in user, project, and local settings files"; for most single
values yours win, and only managed policy ranks higher (the same rule as `--settings`). So `settings` supplies one known configuration on
top of the machine's; to suppress the machine's, use `setting_sources=[]`. **`sandbox` plus `settings`:** up to SDK 0.2.190 the `sandbox`
option replaced the whole `sandbox` block of `settings`; from 0.2.191 the two merge key by key, the option winning, with deny lists combined
(keys such as `sandbox.allowNestedUserNamespaces`: `secure-deployment.md`; measured offline 2026-12-13). In `-p` and SDK sessions
`fileCheckpointing` in settings is ignored unless managed settings set it to `false`, which keeps checkpointing off (2.1.331+, settings page
2026-11-28); otherwise `enable_file_checkpointing` decides.

Compaction keys are a common reason to pass `settings`, `idleCompaction` (default `true`) compacts a 200K+ token conversation left idle
about an hour — only in an **interactive** terminal, VS Code or desktop session with flags fetched, so an SDK run never idle-compacts.
`CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` moves the 200000 threshold (floor 100000), and `DISABLE_AUTO_COMPACT=1` turns off idle compaction
along with auto-compaction.

**`CLAUDE_CODE_AUTO_COMPACT_WINDOW`** sets how full the context gets before compaction: a token count of `100000` or more, `k`/`M` suffixes
allowed (the model's window caps it; the skill list is sent again after a compaction). **A 1M model no longer means a 1M window:** from
2.1.334 `auto` is 400K on most current 1M models (Fable, Sonnet 5+, Haiku 5.5, Opus 4.7+), so compaction runs near 367K (`model-config`; the
headless page: `-p` and Agent SDK sessions use `auto` unless a window is set). To keep 1M pass `env={"CLAUDE_CODE_AUTO_COMPACT_WINDOW":
"1000000"}` (it beats `/autocompact`, `--autocompact` and settings), `modelSettings.<model>.autoCompactWindow: 1000000` in `settings`, or
`extra_args={"autocompact": "1M"}` (0.2.190 sends it as `--autocompact 1M`, measured 2026-12-05); the flag overrides a window set in any
settings scope, managed included. From **2.1.311** a standard-context session over 200K tokens compacts instead of stopping; from 2.1.336 a
line says when automatic compaction gives up (`Could not compact`, `failure-shapes.md`).

## Context is a budget: compaction, notes, just-in-time loading

Anthropic's context-engineering guidance (2025-09-29) frames the window as "a finite resource with diminishing marginal returns": recall
degrades as tokens accumulate, so aim for the smallest set of high-signal tokens. Its long-horizon techniques map onto SDK knobs:

| Technique (article) | In an SDK agent (docs) |
|---|---|
| compaction, prompt tuned for recall first, then precision; clearing old tool results is the lightest form | `CLAUDE_CODE_AUTO_COMPACT_WINDOW` sets when; a `PreCompact` hook logs or adds what must survive; return less from your own tools |
| structured note-taking outside the window (progress files, to-do lists) | `CLAUDE.md` loaded through `setting_sources`; Claude Code's auto memory, which an SDK session inherits even with `setting_sources=[]` unless `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`; or a notes file the agent reads at start (`agent-design/references/memory-design.md`) |
| just-in-time retrieval: keep paths and queries, load data with tools on demand | Read/Grep/Glob or a search tool rather than pasting documents into the prompt; skills load their body only when used |

Tool-result clearing, the memory tool and **message threads** (article of 2026-11-02: later requests send only the new messages, a thread
expires 5 minutes after its last request, billing unchanged: a latency lever, not a cost lever, with median time to first token about 35 %
lower on 500K–1M-token requests in Claude Code) are Messages API features, not `ClaudeAgentOptions` fields. Claude Code skips a `CLAUDE.md`
over 4 MiB.

## What this means for each situation

| Situation | `setting_sources` |
|---|---|
| eval or CI run | `[]`, always, plus `strict_mcp_config=True`. A run that reads the developer's `CLAUDE.md` is not reproducible on another machine |
| hosted or multi-tenant agent | `[]`, plus a per-tenant `CLAUDE_CONFIG_DIR` and `cwd`, plus auto memory off — otherwise one tenant's files reach another tenant's session. From 2.1.347 a set `CLAUDE_CONFIG_DIR` also stops `~/.claude` instructions loading (the user tier is `CLAUDE.md` under that folder; before, the home `CLAUDE.md` still loaded; measured 2026-12-20 on 2.1.353) |
| a `cwd` the app does not trust (a repository a user picked) | `["user"]`, or `[]` to drop the account's hooks too: unset, `"project"` or `"local"` runs that directory's `SessionStart` hooks and can start its `.mcp.json` servers with no trust dialog (`agent-deploy/references/secure-deployment.md`) |
| a coding tool running on a user's own machine | leave it unset; loading their `CLAUDE.md` is the feature |
| an agent that genuinely needs project conventions | `["project"]`, and commit the `CLAUDE.md` it depends on so the dependency is visible |

**Which channel for which instruction.** Channels differ in when they load, whether they survive compaction and how much authority they
carry. What must never happen belongs in a hook or permission rule (`hooks`, `can_use_tool`, `disallowed_tools`), since a prompted rule can
give way in a long session or to injected text; a multi-step procedure in a skill (`skills`); standing facts such as build commands in
`CLAUDE.md` (via `setting_sources`); side work whose intermediate output you won't reuse in a subagent (`agents`); tone and format in an
appended system prompt (`system_prompt` preset plus `append`). The article is about interactive Claude Code; the option mapping is this
plugin's.

## Effort: which level a run gets

Claude Code resolves effort in this order, the first that applies winning: (1) `CLAUDE_CODE_EFFORT_LEVEL`; (2) a level picked in the session
(`/effort`, `/model`, `applyFlagSettings()`); (3) `--effort` (the SDK's `effort`); (4) settings — a per-model level or `effortLevel`, but a
top-level `effortLevel` in **user** settings is ignored for Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2 and newer (use project, local,
managed or the SDK's `settings`; 2026-12-05), and an Owner's **Always start with the default model and effort level** beats user, project
and local settings (2026-12-08); (5) the model default: `high`, except Fable 5.2 and the 5.5 models (`medium`) and Opus 4.7 (`xhigh`).
`CLAUDE_CODE_EFFORT_LEVEL=auto` or `unset` sends no level. So a variable in `env` beats the `effort` option; Bash subprocesses and hook
commands see `CLAUDE_EFFORT`. Subagents: `CLAUDE_CODE_SUBAGENT_EFFORT` third (`subagent-design.md`).

## Where state lives when nothing is configured

Three kinds of state sit on local disk and survive nothing:

| State | Default location |
|---|---|
| session transcripts | `~/.claude/projects/`, or `projects/` under `CLAUDE_CONFIG_DIR` |
| `CLAUDE.md` memory | `~/.claude/CLAUDE.md`, or `CLAUDE.md` under `CLAUDE_CONFIG_DIR` when set (user tier; from 2.1.347 the home one then stops loading: add `@~/.claude/CLAUDE.md` to keep it, `memory`, 2026-12-20); the working directory and the directories above it, **except the filesystem root** (project tier): with `cwd="/app"` in a container write `/app/CLAUDE.md`, because `/CLAUDE.md` is skipped (`memory`, 2026-12-08) |
| working-directory artifacts | the session's `cwd` |

A `SessionStore` adapter mirrors **transcripts only** — not memory files, not artifacts. To leave **no local transcript** from a fresh
session, set `CLAUDE_CONFIG_DIR` to a new, private temp directory in `env`. That directory holds no login, so a claude.ai sign-in or a user
`apiKeyHelper` fails with `Not logged in`: pass `CLAUDE_CODE_OAUTH_TOKEN` from `claude setup-token` (model requests only) or
`ANTHROPIC_API_KEY` in the SDK's `env`. The OAuth variables are ignored in a project or local settings file's `env` block. From 2.1.317 a
`claude -p` started inside a cloud or self-hosted runner session gets its own session id and transcript
(`CLAUDE_CODE_DISABLE_NESTED_SESSION_ID=1` restores the shared one).

**Resuming** (`sessions`, read 2026-11-21): Claude Code doesn't restore `--mcp-config`, `--plugin-dir`, `--add-dir`, `--settings`,
`--fallback-model` or the tool flags `--tools`/`--allowedTools`/`--disallowedTools` on `--continue`/`--resume` — an SDK app passes the same
options again. From 2.1.327 the file `/export <file>` names can't already exist. Two `claude -p` runs (or two SDK clients) resuming one
session at once write to one transcript and can lose messages: give each its own copy with `fork_session=True`; `-p --resume`/`--continue`
work again for a session whose saved name isn't text (2.1.336). `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` (2.1.328, launch environment
only) skips a deferred tool call on a `-p` resume; on 0.2.190 a resumed call could run **before your hooks existed**, fixed in 0.2.191 for
the bundled CLI (`hooks-catalog.md`). From 2.1.341 resumed `-p` sessions no longer miss earlier messages, and `claude -p` (rolling out)
stops before continuing a session another account or API key started: `--allow-account-switch` (`extra_args`) or setting
`CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG=1` allows the switch. **Run ends and start-up (changelog).** From 2.1.328 a `-p` or SDK session
downloads a managed-settings plugin in the background, so a brief run can finish **up to 30 s after** its result; from 2.1.333 `claude -p`
waits up to 30 s for a slow reader of piped output.

## Streaming input and matching results

A `ClaudeSDKClient` can take a new message while Claude is still working ("Send messages to a running agent", rewritten
2026-11-17). Run **one `receive_response()` loop per response**: each stops at the next `ResultMessage`, and in Python it yields
an error result without raising. A message sent during tool calls reaches Claude after them and is answered in the same response as the
earlier one (a new turn if the turn ended first), so one result can answer two prompts. `interrupt()` ends the response with
`error_during_execution`; messages sent before it still reach Claude afterwards. The session stays alive past a `max_turns` cap result and
"the max-turns count starts over" (`agent-sdk/configuration`, 2026-11-28). Find each result by `type`: a task notification can follow a
result and start another turn (headless, 2026-11-28). `origin` says only what *started* a turn: a prompt sent while an injected turn (a
background-task notification, a scheduled prompt) runs can be answered inside it, and that result carries the injected origin, and
`receive_response()` may stop at it (the SDK docstring says to read with `receive_messages()`). From **0.2.183** match by uuid instead: send
each prompt as a user-message dict with a fresh top-level `uuid` and look for it in the result.

```python
uid = uuid.uuid4().hex                     # never reuse one: the CLI can skip a uuid it has seen
async def one():
    yield {"type": "user", "message": {"role": "user", "content": text}, "parent_tool_use_id": None, "uuid": uid}
await client.query(one())
mine = uid == result.user_message_uuid or uid in (result.user_message_uuids or [])
```

Measured 2026-11-17 on CLI 2.1.326 and 2.1.327, and 2026-11-21 on 2.1.330: the uuid comes back verbatim in `user_message_uuid` and as
`user_message_uuids == [uid]` on the `ResultMessage` and the first `AssistantMessage` (`init` lists it too; again on 2.1.332, 2.1.333 and,
on 2026-12-05, 2.1.337); a plain-string prompt gets `None` for both. Per the docstrings it is set on error results too (check `is_error`
before treating the prompt as answered), the list holds at most 64, and an interrupted turn's list can be empty. This plugin's runner stamps
every prompt this way and keeps reading past results of injected turns (0.2.6), and from 0.2.7 its `.result.json` `result` block carries the
`user_message_uuid`/`user_message_uuids` it matched on. Set `max_buffer_size` (characters; `64 * 1024 * 1024`) before an agent reads PDFs or
screenshots, or one oversized message ends the stream with `CLIJSONDecodeError`; reconnect with `resume` and the stored session id
(troubleshooting, 2026-12-01; `continue_conversation=True` only for one conversation at a time). A `"uuid": null` input counts as no uuid
(changelog 2.1.334). After a `/clear` prompt, or a `ConversationResetMessage`, read the new `session_id` from the next `ResultMessage`
(`agent-sdk/python`,
2026-12-05; SDK docstring 0.2.195). **Forks** (`fork_session()`): from 0.2.195 a message containing U+2028, U+2029 or U+0085 is no
longer dropped, and from 0.2.198 a fork of a compacted session keeps what the compaction kept; forks made earlier are not repaired. 2.1.352
stops resumed headless and SDK sessions losing earlier conversation after an empty message.

## Hooks and subagents from the filesystem

`.claude/settings.json` hooks and `.claude/agents/*.md` subagents come through the same door. With `setting_sources=[]` they do not load
(`HOK030`, `SUB010`), and `--bare` skips even the SDK's own hook callbacks (headless, 2026-11-28; its list no longer names installed
plugins, 2026-12-05). Without `--bare`, `-p` runs a project's hooks and `.mcp.json` servers even in an untrusted folder. If they are part of
the agent, move them into the `hooks` and `agents` options, where an eval can see them.

**Plugins and skills.** A plugin passed in `plugins` loads at session start; to apply a change without a new session, "The Python SDK
doesn't expose an equivalent method; send `/reload-plugins` as a prompt in the session instead" (`agent-sdk/plugins`, read 2026-11-08). A
plugin that only a project's `.claude/settings.json` enables is **not installed** by that file: each clone runs `claude plugin install
<name>@<marketplace> --scope project` (or `CLAUDE_CODE_SYNC_PLUGIN_INSTALL=1` for one `-p` run); a marketplace plugin with no
`enabledPlugins` entry at any scope stays off (settings page, 2026-12-01). A plugin fetched during a headless first start may load only at a
later start or a reload (changelog 2.1.335). `attributionProject` (2.1.305+) is in `eval-ci/references/subscription-and-secrets.md`. A
skill's `paths` globs stay relative to the primary working directory after a `cd` (skills page, 2026-11-21), and its `model` frontmatter
applies only to a `/name` run: "When Claude runs the skill, the session keeps its model" (2026-11-28). Anthropic's notes on how the Claude
Code team uses skills (2026-06-03, Claude Code material) carry over: write the description for when to trigger the skill, and grow a gotchas
section from observed failures. A long `skills` list costs little until a skill fires: names and descriptions load at start-up (roughly a
hundred tokens each, article 82's figure), the body when the skill is used, its files or script output only when read.

Sources: <https://code.claude.com/docs/en/agent-sdk/claude-code-features> ("Use Claude Code features in the SDK", 2026-12-08, parent directories; 2026-11-28, what `settingSources: []` still reads,
`settings.local.json` from the repository root, auto memory), <https://code.claude.com/docs/en/agent-sdk/configuration> ("Configure your agent", 2026-11-28, max-turns reset; lists merge),
<https://code.claude.com/docs/en/headless> ("Run Claude Code programmatically", 2026-12-05, "Change when a session compacts", `--bare` without plugins, untrusted-folder hooks; 2026-11-28, results by
type), <https://code.claude.com/docs/en/skills> (2026-11-28, `model` frontmatter), <https://code.claude.com/docs/en/agent-sdk/hosting#multi-tenant-isolation>,
<https://code.claude.com/docs/en/agent-sdk/session-storage>, <https://code.claude.com/docs/en/agent-sdk/troubleshooting> (2026-12-01, resume after a buffer overflow),
<https://code.claude.com/docs/en/agent-sdk/python> (2026-12-13, settings `env` over the option; 2026-12-05, `/clear`), <https://code.claude.com/docs/en/model-config> ("Model configuration",
2026-12-08, the Owner's default level; 2026-12-05, user-settings `effortLevel`, `--autocompact` over managed settings; 2026-12-01, "Compaction near 400K on a 1M model"; effort order),
<https://code.claude.com/docs/en/memory> (2026-12-08, the filesystem root is skipped; 2026-12-05, 4 MiB), <https://code.claude.com/docs/en/agent-sdk/migration-guide> (0.1.59),
<https://code.claude.com/docs/en/env-vars> ("Environment variables", 2026-11-21, deferred-tool and compaction variables, the scrub table, unexpanded `env` values),
<https://code.claude.com/docs/en/settings-reference> (2026-12-05, the `/config` Auto-compact window row; 2026-12-01, `enabledPlugins`; 2026-11-28, `fileCheckpointing`; `#idlecompaction`), the Claude
Code CHANGELOG (2.1.304–2.1.346 entries as dated above); <https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more> ("Steering Claude Code: when to use
CLAUDE.md, skills, hooks, and subagents", 2026-06-18, which channel carries which instruction by load time, compaction and authority; written for interactive Claude Code, no Agent SDK mention);
<https://code.claude.com/docs/en/agent-sdk/plugins> ("Reload plugins in a running session", read 2026-11-08); <https://claude.com/resources/articles/message-threads> ("Make long-running agents faster
with message threads", 2026-11-02, threads, 5-minute expiry, unchanged billing, the ~35 % TTFT figure); <https://platform.claude.com/docs/en/build-with-claude/message-threads> (beta header, expiry,
ZDR); <https://www.anthropic.com/research/effective-context-engineering-for-ai-agents> ("Effective context engineering for AI agents", 2025-09-29, context as a finite resource, compaction,
note-taking, just-in-time retrieval); <https://claude.dev/blog/lessons-from-building-claude-code-how-we-use-skills/> ("Lessons from building Claude Code: How we use skills", 2026-06-03, descriptions
written for triggering, gotchas); <https://code.claude.com/docs/en/sessions> ("Manage sessions", 2026-11-28, `/export`; 2026-11-21, flags to pass again, concurrent resumes); `claude-agent-sdk`
0.2.200 `types.py:2963` (`setting_sources`), `:2734` (`settings`), `:2647` (`strict_mcp_config`), `:2725` (`cwd`), `:1590-1604` (`MessageOrigin`), `:1647-1656`
(`AssistantMessage.user_message_uuid(s)`), `:1962-2021` (`ResultMessage`, the uuid fields at `:2001-2021`); the uuid echo measured by this plugin on 2026-11-17 (CLI 2.1.326, 2.1.327), 2026-11-21
(2.1.330), 2026-11-28 (2.1.332), 2026-12-01 (2.1.333) and 2026-12-05 (0.2.190, 2.1.337). The 17x cost figure and the list of what still loaded under `setting_sources=[]` were measured by this plugin
on 2026-09-30. Re-read 2026-10-11 and 2026-10-24 (0.2.165 / 2.1.296, 0.2.174 / 2.1.310).
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs. Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs (`memory` and
`agent-sdk/hosting`, the `CLAUDE_CONFIG_DIR` user tier; `agent-sdk/claude-code-features`, `~/.claude.json` servers; `agent-sdk/secure-deployment`, untrusted working directories; commits `ad9a695`
and `9f55f01`, forks); <https://claude.com/resources/articles/building-agents-with-skills-equipping-agents-for-specialized-work> ("Building agents with Agent Skills", 2026-01-22, the three
disclosure tiers and their rough token costs; overlaps articles 5 and 35).
