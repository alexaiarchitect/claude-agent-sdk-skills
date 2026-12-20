# MCP: in-process, stdio, HTTP — and what an eval needs

## The naming rule everything depends on

A tool from an MCP server reaches the model as **`mcp__<server>__<tool>`**, where `<server>` is the key in the `mcp_servers` dict (or in
`.mcp.json`) with any `.` or space turned into `_`, and `<tool>` is the name the server advertises. A plugin's server takes the scoped form
`plugin_<plugin>_<server>`. Change the key and every `allowed_tools` entry, every grader and every trajectory changes with it.

An `mcp__x__` prefix with no server `x` is `MCP001`: an allow rule that can never match, so the tool it was meant to approve prompts or is
denied instead. Nothing warns at run time.

## Three transports

| Kind | You have | Config |
|---|---|---|
| **in-process** | `@tool` functions in your own code | `create_sdk_mcp_server(name=..., version=..., tools=[...])`, and the returned object goes in `mcp_servers` |
| **stdio** | a command to run | `{"command": "npx", "args": [...], "env": {...}}` |
| **http / sse** | a URL | `{"type": "http" \| "sse", "url": ..., "headers": {...}}` |

In `.mcp.json` and other JSON config, `"streamable-http"` is accepted as an alias for `"http"`; the SDK's own `McpHttpServerConfig` declares
only `"http"`, so use that in code.

A server declared in a **plugin manifest** also accepts `requestTimeout` — a positive integer in milliseconds, default **60000**, needing
Claude Code **2.1.288+**. It is a manifest field, not a `ClaudeAgentOptions` one: there is no per-server timeout among the 52 options, so an
SDK-configured server that is slow has to be wrapped or replaced by a mock instead.

**API, CLI or MCP?** Anthropic's guide to reaching production systems (2026-04-22) sorts them by how many agents share the integration. A
direct API call (one of your own `@tool` functions) is enough for one agent and one service; each further pair repeats the auth and the
descriptions. A CLI run through `Bash` is quick where there is a shell and a filesystem, with credentials in a file on disk. A remote MCP
server costs more up front and pays off when several agents, hosts or clients need the same system behind auth.

### In-process is the one to prefer

No subprocess, no port, no network, no install — and the handler is ordinary Python your tests can call directly.

```python
@tool("reserve_book", "Reserve one copy of a title for a member",
      {"title": str, "member_id": str})
async def reserve_book(args: dict[str, Any]) -> dict[str, Any]:
    ...
    return {"content": [{"type": "text", "text": "Reserved Dune for member-42."}]}
```

- `tool(name, description, input_schema)` returns an `SdkMcpTool`. The schema may be a `{param: type}` dict, a `TypedDict`
  class, or a full JSON Schema dict; `Annotated[str, "..."]` adds a per-parameter description. **Optional inputs (0.2.198):** in a
  module with `from __future__ import annotations` (or a `typing.TypedDict` on Python 3.10) up to 0.2.197 sent `NotRequired` keys as
  required and ignored `Required` under `total=False`; now both are read from the resolved hints, so read `NotRequired` keys with
  `.get()` (measured offline 2026-12-20: `required` was `["limit", "path"]` on 0.2.193, `["path"]` on 0.2.200). Pre-approve an SDK tool
  by its full name `mcp__<server>__<tool>`.
- The handler must be `async`, and returns `{"content": [{"type": "text", "text": ...}], "is_error"?: True}`. Content items may
  be `text`, `image` (`data` + `mimeType`), `resource_link` or a text `resource`; binary resources and unknown types are
  **dropped with a warning**.
- Arguments are validated against the schema before the handler runs. An invalid input and a raised exception both come back to
  Claude as an error result, and the loop continues — so how you report an error decides what Claude reads, not whether the
  query fails.
- Prefer returning `{"is_error": True}` with a sentence the model can act on over raising: an exception's message reaches Claude
  as raw text.
- Annotations: `readOnlyHint`/`idempotentHint` decide which HTTP calls are retried (2.1.307). `destructiveHint: true` matters to
  the TypeScript `permission_policy: "always_ask"` (TypeScript-only, v0.3.301+): under `auto` or `plan` set it explicitly so
  those calls still reach `canUseTool`, because unset counts as `false` there. In Python the hint is advisory; gate a
  destructive tool with `can_use_tool` or a `PreToolUse` hook.

### Writing the tools themselves

Anthropic's tool-writing guidance (2025-09-11) in brief, with the current mechanics from the docs:

- **Few, deliberate tools.** Search over list (`search_contacts`, not `list_contacts`); group tools around **intent**, not
  endpoints, so a multi-step operation is one tool (`schedule_event` instead of list-users + list-events + create-event); give
  each tool one clear purpose — overlapping tools are the commonest failure.
- **Namespace by service and resource** (`library_books_search`, `library_loans_create`): the `mcp__<server>__` prefix separates
  servers, not resources within one.
- **Return high-signal fields** (names over opaque UUIDs) and offer a `response_format` enum (`"concise"`/`"detailed"`) when IDs
  are only sometimes needed. Claude Code limits MCP output to **25,000 tokens** by default (`MAX_MCP_OUTPUT_TOKENS`; text over
  50,000 characters is saved to a file), so paginate, filter or truncate with defaults, and when you truncate say how to narrow
  the next call.
- **Actionable errors** (what to change, an example of valid input) and **unambiguous parameter names** (`user_id`, not `user`).

The code-execution alternative (2025-11-04): present servers as code APIs the agent calls from scripts, so definitions load on demand and
intermediate data stays out of the window — the article cites one workflow dropping from 150,000 to 2,000 tokens — at the price of running
agent-written code in a sandbox with resource limits and monitoring (`secure-deployment.md`). The
2026-04-22 guide puts the same idea on the server side for a service with hundreds of operations: a search tool and an execute
tool whose script runs in the server's sandbox, so only the result returns; give it a scoped credential.

The advanced-tool-use article (2025-11-24) adds three Messages API features. The **Tool Search Tool** pays off past roughly 10 tools or 10K
tokens of definitions ("Keep your three to five most-used tools always loaded, defer the rest"), and search matches names and descriptions,
so write them to be found. **Tool Use Examples** (1–5 realistic `input_examples` per tool) fix parameter formats a schema cannot express.
**Programmatic Tool Calling** has Claude call tools from a script so only the final output enters context. The article predates the SDK's
tool search, which is **on by default** for remote and in-process SDK MCP tools (`ENABLE_TOOL_SEARCH`; `auto` defers once deferrable
definitions reach 10 % of the context window; up to five tools loaded per search): an SDK agent does not set `defer_loading` itself.
`input_examples` and Programmatic Tool Calling have no `ClaudeAgentOptions` field in 0.2.182 or later (checked to 0.2.189); the
code-execution pattern above, or a custom tool that aggregates server-side, is the SDK analogue. For a design review of a tool set,
`/agent-sdk:agent-design`.

### Errors and status

`ToolResultBlock.is_error` is `None` on success, not `False` (measured): test truthiness, never `is False`. Per-server connection state
comes from `ClaudeSDKClient.get_mcp_status()`; `get_server_info()` does **not** carry an `mcp_servers` key.

## Ambient servers, and why `strict_mcp_config` matters

Unless `strict_mcp_config=True`, a session also loads project `.mcp.json`, user settings, plugin-provided servers and claude.ai connectors.
Measured on the build machine, a run with `setting_sources=[]` still had the managed `claude.ai Claude Docs` MCP server attached; only
`strict_mcp_config=True` dropped it. In `-p` and SDK sessions connectors rank above plugin-provided servers (`mcp`, 2026-11-28).

**Skills from MCP servers are not supported in the Agent SDK.** Servers can ship skills beside their tools (`<server>:<skill>`; Claude Code
2.1.331+, claude.ai connectors 2.1.347+), generally available from 2.1.353, but the `mcp` page (2026-12-20) still rules out `claude -p`,
GitHub Actions and the Agent SDK, so an SDK agent gets only the server's tools.

For an eval that means: **the agent's tool surface depends on the machine** until you set it. Set both.

`tools=["Read"]` does not help here — measured, the init message listed `Read` plus every `mcp__claude_ai_Claude_Docs__*` tool. `tools`
governs built-ins only.

## Permission still applies

MCP tools need approval like any other. `acceptEdits` does **not** auto-approve them. `bypassPermissions` does, but approves nearly
everything else too. The proportionate answer is a glob in `allowed_tools`:

```python
allowed_tools=["mcp__library__*"]        # one server, every tool
allowed_tools=["mcp__library__lookup"]   # one tool
```

The SDK's MCP page (2026-12-05) puts it as: pre-approve with `allowedTools`, deny with `disallowedTools`. A glob is only honoured after a
literal, glob-free server segment. From Claude Code **2.1.299** a rule reaches only the server it names: `mcp__a` no longer allows a server
called `a__b` or `a_`, and a server whose normalised name contains `__` or ends in `_` must be written in the wildcard form with its whole
name (`mcp__reports__v2__*`). The same release scoped an agent's `tools:` list to the named server's tools.

Two kinds of tool escape the allow list entirely. A tool whose server sets `requiresUserInteraction`, and a connector tool an organisation
has set to `ask`, always reach the ask step however they are pre-approved — and in `dontAsk`, or a `-p` run with nothing to answer the
prompt, they are **denied** (docs 2026-11-21). An unattended suite that needs such a tool has to mock it. Sending a local file to a
claude.ai connector is for interactive local sessions only, and its first use per connector fails in `dontAsk` (`mcp`, 2026-12-08).

Claude Code trims MCP tool descriptions and server instructions to **4096** characters (**16384** for a tool loaded through tool search;
`CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` replaces both), so keep a server's usage rules near the top of its description.

**Behind an LLM gateway** (`ANTHROPIC_BASE_URL`), tool search is on by default, so Claude Code expects the gateway to forward
`defer_loading` tool fields and `tool_reference` blocks with the `anthropic-beta` header; an error naming either means the gateway drops
them (docs read 2026-11-04, which no longer offer `ENABLE_TOOL_SEARCH=false` as the workaround there). **A 401 from an HTTP server**: with a
stored refresh token Claude Code refreshes, reconnects and retries once; without one it connects once without the token and deletes the
rejected one. In a `claude -p` or SDK run on macOS, a request sent while the stored token could not be read fails with a stored-credentials
error. A plugin's `stdio` server also gets `CLAUDE_PROJECT_DIR` substituted, beside `CLAUDE_PLUGIN_ROOT` and `CLAUDE_PLUGIN_DATA`.

Fixes that an SDK agent can feel (Claude Code 2.1.305–2.1.346, changelog, paraphrased):

- **2.1.340–2.1.346**: a background MCP result over 50,000 characters goes to a file (raise it per tool with
  `anthropic/maxResultSizeChars`); tools refresh without `tools.listChanged`; `claude mcp get` prints `[REDACTED]` for secret
  headers and env values (scripts that read them break). Python's `toggle_mcp_server(name, False)` on a stdio, SSE or HTTP server
  saves the choice for the project, so later sessions there start without it (Python page, 2026-12-13); an idle call fails after
  30 minutes on stdio, five on remote servers (`CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT`; MCP page);
- **2.1.335–2.1.339**: OAuth access tokens are reused for half their lifetime instead of refreshed per request; tools from an
  HTTP server whose change-notification stream goes unacknowledged no longer arrive up to 25 s late; MCP-server skills survive a
  rate-limited start; after compaction on a third-party provider Claude still knows its loaded MCP tools; images in a failed
  tool result reach Claude (2.1.339);
- **2.1.326–2.1.333**: `claude mcp add-json <name> -` takes the JSON on stdin; `mcp add`/`remove --scope project` keep
  `.mcp.json`'s other keys; a tool whose schema can't be sent is left out and Claude told (2.1.328); parallel calls no longer read
  another call's saved result; a remote tool no longer runs twice when a session is backgrounded (2.1.333);
- **2.1.305–2.1.332**: a TypeScript `setMcpServers` server beats a same-named user server; only read-only or idempotent HTTP tools
  are retried when a connection closes mid-call (2.1.307), so mark annotations honestly; a timed-out elicitation tells Claude not to
  repeat the call (2.1.310); an MCP tool called before it is loaded returns its input schema in the error (2.1.318).

With `MCP_PROTOCOL_NEGOTIATION` unset, Claude Code can skip asking a stdio server for 7 days (for example after the server exited when
asked); set it to `auto` to have an upgraded server asked sooner. `CLAUDE_CODE_CONFIG_LOCK_WAIT_MS` (2.1.318) is how long `claude mcp
add`/`remove` at `user` or `local` scope keep trying for the `~/.claude.json` lock (unset, about 10–20 s); the "was not saved" error now
names it, so a host that writes MCP config from parallel jobs can raise it (docs read 2026-11-08).

**Skipped servers are reported.** An `--mcp-config` entry that fails config validation is absent from `mcp_servers` and listed in
`mcp_server_errors` (`name`, `type` such as `unknown_type`/`invalid_config`/`reserved_name`, `message`) in `-p --output-format json` output
(omitted when empty, so a CI gate can fail on a non-empty array) and in the stream-json `system/init` event. **Reconnects:** after a
transient error Claude Code retries an HTTP or SSE server in the background for up to about half an hour, or about a day for some servers
(`/mcp` shows `retrying`); meanwhile an SDK session reports `failed` and can call `reconnect_mcp_server()`, and a `needs-auth` server needs
`claude mcp login <name>`. 2.1.353 reconnects an HTTP server that answers `Invalid session ID` after a restart and no longer fails a call
when only the notification stream dropped. `~/.claude.json` is read with any `setting_sources`, but its MCP servers load only with `"user"`
(user scope) or `"local"` (local scope) (features page,
2026-12-20). Parameter-scoped deny and ask rules for MCP tools: `permission-model.md` (pass them in `disallowed_tools`).

**MCP tasks.** The `mcp` page covers Agent SDK sessions in both languages: a call the server runs as a task becomes an MCP task only when,
among other conditions, the session has `CLAUDE_AUTO_BACKGROUND_TASKS=1`, `CLAUDE_CODE_DISABLE_MCP_TASK_BACKGROUND` is not `1` and
`CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS` is not `0`, with input kept open until the task ends (mcp page, 2026-12-20); cloud sessions get tasks
only where Anthropic turned them on. Claude Code 2.1.319 moves such a task to the background at once and tells Claude the result when it
finishes; `CLAUDE_CODE_DISABLE_MCP_TASK_BACKGROUND=1` makes it wait inside the tool call, and `CLAUDE_CODE_DISABLE_MCP_TASKS=1` turns tasks
off. Such a task starts a `TaskStarted` event with **`task_type: "mcp_task"`** (Python page, 2026-11-12); its `taskId` is at most 1,024
printable ASCII characters without spaces (128 before 2.1.332; `mcp`, 2026-12-05). The 2026-11-28 page no longer calls tasks a beta (still
2.1.304+) and lets a non-fork subagent's calls become tasks only in a flag-fetching interactive terminal (2.1.331); `-p` and SDK sessions
still cancel a task that asks for input unless an `Elicitation` hook answers, whatever the announcement's "generally available" (the apps)
suggests. **For a server you write** (docs 2026-11-21): keep a finished task's result for at least an hour, report `ttlMs` as your longest
run plus that retention (`5400000` for a 30-minute job; `null` for no limit), and send `pollIntervalMs` 10000–30000 for jobs over a minute,
2000 for shorter ones (outside the cloud Claude Code clamps it to 250–30000; 1000–30000 in cloud sessions, which track a task for seven
days). From 2.1.324 a person can answer a task's elicitation later; a headless run has nobody to answer, so keep elicitation out of such
servers. Since 2.1.317 a task answer may omit `createdAt`, `lastUpdatedAt` or `ttlMs`. A `claude -p` run does not wait for MCP work in the
background when it ends: a remote MCP task goes on, and the result of a call that automatic backgrounding moved is lost.

**TypeScript diverges, Python doesn't follow (0.2.200).** The TS SDK sends `mcpServers` in the initialize request by default from 0.3.333
(`mcpServersDelivery: 'initialize'`, breaking; `'argv'` for a CLI older than 2.1.326); Python 0.2.200 still passes servers as `--mcp-config`
plus the JSON, two arguments (`_internal/transport/subprocess_cli.py:920-934`; a path that starts with `-` is attached as
`--mcp-config=<path>`), so a very large inline config still lands in argv. TS 0.3.327 deprecates `createSdkMcpServer()` servers in an
agent's `mcpServers`; `archiveSession()` and `matchDeniedModels()` are TS-only, and so are 0.3.337's `built_in` flag on MCP server details
in hook inputs and the `api-request-route` session entries.

## Mocks, for evals

An eval that calls a real external server is testing the server. Replace it:

- the runner substitutes any server named in a case's `mocks` list with an in-process server built from
  `evals/mocks/<server>/<tool>.md`, so the tool **names stay identical** (`mcp__library__reserve` is
  still `mcp__library__reserve`) and a trajectory grader written against the real agent keeps working;
- one file per tool, carrying the schema it advertises, an optional `expect` guard on the input, a
  canned result body, and optional `error` and `latency_ms`;
- because the names are unchanged, a mock for a server the agent no longer has
  is a finding (`MCP020` in the simulation skill), not a silent no-op.

Deriving the mocks is mechanical: for in-process servers the `@tool` schemas are readable statically; for external servers the runner's
`list-tools` subcommand asks the server.

## Discovering what a server actually publishes

The `SystemMessage(subtype="init")` event lists the session's tools, including `mcp__` names, but only for servers that connected in time or
had a cached tool list; one still connecting "shows a `pending` status in the init message" — read `get_mcp_status()` rather than concluding
the tools do not exist. **How long the first turn waits** (`agent-sdk/mcp`,
2026-12-05): an HTTP/SSE server with a cached tool list, not at all; the server behind `permissionPromptToolName`, up to
`MCP_TIMEOUT` (30 s); other stdio/HTTP/SSE servers in `mcp_servers`, until each connects or fails; an in-process SDK server, until it lists
its tools; plugin and settings servers, up to 2 s if named (in `allowed_tools`) or `alwaysLoad`, else no wait.
`CLAUDE_CODE_MCP_STARTUP_WAIT_MS` (2.1.274+) caps the wait for stdio/HTTP/SSE servers wherever configured; `0` skips it. From a shell the
errors page (2026-12-01) checks the same way: run `claude -p … --output-format stream-json --verbose` and look for the server as `connected`
in `init`'s `mcp_servers`. `claude mcp add --web` (2.1.330+, a claude.ai login on Pro, Max or Ultra; 2.1.332+ on Team or Enterprise; `mcp`,
2026-12-05) adds a connector that lives on claude.ai, so `claude mcp remove` can't remove it — not a route for an API-key SDK host.

Sources: <https://code.claude.com/docs/en/agent-sdk/mcp> ("Connect to external tools with MCP", 2026-12-05, the first-turn wait table, `pending`, `CLAUDE_CODE_MCP_STARTUP_WAIT_MS`,
`allowedTools`/`disallowedTools`; naming, transports, error handling), <https://code.claude.com/docs/en/agent-sdk/custom-tools> (the `@tool` contract, content types, annotations, TypeScript-only
`permission_policy`), <https://code.claude.com/docs/en/mcp> ("Connect Claude Code to tools via MCP", 2026-12-13, timeouts and the idle limit; 2026-12-08, file transfers; 2026-12-05, `--web` on
Team/Enterprise, `taskId` length; 2026-12-01, `claude mcp add --web`; 2026-11-28, skills from MCP servers, task conditions, connector ranking; 2026-11-21, day-long retries, `add-json -`,
`ttlMs`/`pollIntervalMs`, connector `ask` tools; 2026-11-08, the 7-day negotiation skip; output limits, `mcp_server_errors`, gateways, 401 reconnects),
<https://code.claude.com/docs/en/settings-reference> (`disableDirectMcpSkills`), <https://code.claude.com/docs/en/headless> (`mcp_server_errors`),
<https://code.claude.com/docs/en/plugins/manifest-reference#mcpservers> (`requestTimeout`, `CLAUDE_PROJECT_DIR`), <https://code.claude.com/docs/en/permission-modes>,
<https://code.claude.com/docs/en/permissions#mcp> (rule syntax), <https://code.claude.com/docs/en/env-vars>, <https://code.claude.com/docs/en/errors> (the `init` MCP check, 2026-12-01),
<https://code.claude.com/docs/en/agent-sdk/python> (2026-12-13, `toggle_mcp_server`; `mcp_task`), <https://code.claude.com/docs/en/agent-sdk/tool-search>, the Claude Code CHANGELOG (2.1.299–2.1.346
MCP entries as dated above), the TypeScript SDK `CHANGELOG.md` 0.3.325–0.3.337 (TS-only items); <https://claude.com/resources/articles/skills-over-mcp-tasks-and-more> ("MCP servers can now ship
skills, run tasks, and more with Claude", 2026-11-24, skills shipped by servers, tasks and elicitation in the apps);
<https://claude.com/resources/articles/building-agents-that-reach-production-systems-with-mcp> ("Building agents that reach production systems with MCP", 2026-04-22, API, CLI or MCP, intent-grouped
tools, a code-taking surface for very large APIs); <https://www.anthropic.com/research/writing-tools-for-agents> ("Writing effective tools for AI agents", 2025-09-11, search over list, consolidation,
namespacing, `response_format`, truncation, actionable errors, parameter names); <https://www.anthropic.com/research/code-execution-with-mcp> ("Code execution with MCP for efficient agents",
2025-11-04, the code-API trade-off and its 150,000→2,000-token example); <https://www.anthropic.com/research/advanced-tool-use> ("Introducing advanced tool use for Claude", 2025-11-24, the Tool
Search Tool thresholds, Tool Use Examples, Programmatic Tool Calling); `claude-agent-sdk` 0.2.200 `__init__.py:276` (`SdkMcpTool`), `:286` (`tool`), `:506-544` (content items), `:546`
(`create_sdk_mcp_server`), `types.py:1462` (`ToolResultBlock`), `:2639` (`mcp_servers`), `:2647` (`strict_mcp_config`), `client.py:517` (`get_mcp_status`), `:586` (`get_server_info`); this plugin's
`.dev/CONTRACTS.md` §2 for the mock format. The `is_error is None`, ambient-connector and `tools=["Read"]` observations were measured by this plugin on 2026-09-30. Re-read 2026-10-11 and 2026-10-24
(0.2.165 / 2.1.296, 0.2.174 / 2.1.310 docs).
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs. Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs
(<https://code.claude.com/docs/en/mcp> 2026-12-20, MCP skills generally available and still not in the SDK, task input; `agent-sdk/claude-code-features`, `~/.claude.json` servers;
<https://github.com/anthropics/claude-agent-sdk-python/commit/9f55f01> (optional tool inputs, v0.2.198, read 2026-12-20); the 2.1.347–2.1.353 changelog).
