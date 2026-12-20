# Tool design

A tool is a contract between deterministic code and a model that reads it
fresh every time. *Writing effective tools for AI agents* (2025-09-11) argues
for designing tools for agents rather than wrapping APIs for developers — and
notes that agent-friendly tools usually turn out friendlier to people too.
*Building effective AI agents* (2024-12-19, Appendix 2) says to give tool
definitions as much care as the prompt.

## The DSG rules and why

`design_check.py` reports these. Thresholds are heuristics from the articles,
not SDK limits.

| Id | Trigger | Why it matters |
|---|---|---|
| DSG001 | a tool with no description, or under 40 characters | the model picks tools from descriptions; describe each as you would to a new hire — when to use it, what it returns, input formats, how it differs from its neighbours |
| DSG002 | a parameter named `id`, `user`, `data`, `input`, `value`, `item` or `obj` | the model fills arguments by name; article #4's example is `user_id`, not `user` |
| DSG003 | `list_*`, `get_all_*`, `fetch_*`, `dump_*` with no `limit`/`page`/`offset`/`query`/`filter`-like parameter | agents have little context and memory is cheap: prefer `search_contacts` to `list_contacts`; any large response needs pagination, filtering or truncation with a default |
| DSG004 | four or more tools on one server sharing no name part | namespacing by service and resource (`asana_search`, `asana_projects_search`) helps the model tell tools apart; the SDK's `mcp__<server>__` prefix separates servers, not resources |
| DSG005 | two tools with the same action on the same thing (`find_book`, `search_books`, a bare `lookup`) | overlapping tools split the model's choice; consolidate or make each purpose distinct |
| DSG006 | more than 30 tool definitions reachable | article #7: tool choice tends to degrade past 30–50 definitions in the system prompt |

DSG007 and DSG008 are about subagents and long runs: see
[subagent-decisions.md](subagent-decisions.md) and
[long-running-harness.md](long-running-harness.md).

Thirty is the low end of #7's range on purpose: it is a warning, not a limit.
Tool search defers MCP schemas by default, which removes their token cost; it
does not make overlapping tools distinct once loaded.

**Where search pays off, and what it does not fix.** *Introducing advanced tool
use for Claude* (2025-11-24, article #20) puts the break-even for on-demand tool
loading lower than DSG006: about **10 tools or 10K tokens of definitions**, or
several MCP servers; below that, or for tools used every session, keep them
loaded — its advice is to keep the three to five most-used tools always loaded
and defer the rest. That is a different claim from #7's 30–50 (the point where
choice degrades), so DSG006 stays at 30. The article predates the SDK's
default: in the Agent SDK tool search is **on by default** and defers MCP and
in-process SDK MCP schemas itself, loading up to five matches per search;
`ENABLE_TOOL_SEARCH` tunes it (`auto` waits until deferrable definitions reach
10 % of the context window). You do not set `defer_loading`. Search matches
names and descriptions, so DSG001 and DSG004 matter more with it on, not less.

Two more features from the same article are **Messages API betas with no
`ClaudeAgentOptions` field** in 0.2.178: *Tool Use Examples* (`input_examples`,
one to five realistic calls per tool, for formats and parameter correlations a
schema cannot express) and *Programmatic Tool Calling* (Claude writes code that
calls tools, and only the final output enters context). In the SDK, put one or
two example calls in the tool description instead, and get the PTC effect from
a consolidated tool that aggregates server-side or the code-execution pattern
of article #6.

## Choosing tools

- **General first, narrow with a reason.** A capable model does more with one
  general tool it knows well (a shell, SQL over a database) than with ten
  single-purpose ones, because their authors had to foresee every use
  (2026-12-08, article #61). Build a narrow tool when it **enforces a boundary**
  (a refund with an upper limit, a write that needs approval), when you need typed
  arguments to gate, log or show, or when an eval shows that it helps.
- **A general tool needs its own boundary**: run the shell in a sandbox, give the
  SQL tool a read-only or scoped credential. General means a wide range of uses, not a
  bare `Bash` entry in `allowed_tools`.
- **Fewer, higher-impact tools.** Do not wrap every endpoint. Build a few tools
  for the workflows your eval tasks need, then grow.
- **Consolidate.** One tool can do what three calls would: `schedule_event`
  instead of `list_users`, `list_events`, `create_event`; `get_customer_context`
  instead of three getters. Call patterns in transcripts show what to merge.
- **Group by user intent**, not one tool per API (article #7).
- **Tool, MCP server or skill.** A tool is a fixed function whose description sits in
  context on every turn; an MCP server gives access to a system; a skill gives the
  know-how to use it and costs little until it fires (2026-01-22, article #82). Code
  the agent keeps rewriting belongs in a script inside a skill: it runs, and only its
  output enters the context ([context-engineering.md](context-engineering.md)).

**Design from the model's seat.** *Seeing like an agent: how we design tools in
Claude Code* (2026-04-10, article #31) describes how the Claude Code team shapes
its own tools: to the model's abilities, learned by reading its outputs. Its
lessons, as method rather than Claude Code's tool list:

- **One goal per tool**, which a general tool also has: run this command, run this
  query. Questions bolted onto a plan-approval tool confused the model; parsing a
  free-text format was unreliable; a dedicated tool with structured input worked.
- **Revisit tools when the model changes.** A to-do tool with periodic reminders
  that once helped later held a stronger model to its list
  ([harness-pruning.md](harness-pruning.md) has the procedure).
- **Let the agent build its own context** with search tools rather than
  pre-indexed retrieval.
- **The bar for a new tool is high**: each is one more option to weigh. Try
  progressive disclosure (a skill's bundled files) or a subagent that searches
  in its own window and returns only the answer first.

## Returning context

- Return **high-signal fields**: names over UUIDs, `file_type` over
  `mime_type`. Resolve opaque ids into something the model can reason about.
- **Match the format to the reader.** A program gets structured output
  (`output_format`, `structuredContent`); a person gets something readable.
  *Using Claude Code: The unreasonable effectiveness of HTML* (2026-05-20,
  article #33, the author's own practice in Claude Code) argues that HTML gets
  read where long Markdown does not.
- Offer a **`response_format`** parameter (`"concise"` / `"detailed"`) when
  follow-up calls sometimes need ids. Article #4 measured a concise response at
  about a third of the detailed one's tokens.
- **Paginate, filter, truncate**, with sensible defaults. When you truncate,
  say how to narrow the search.
- **Make errors actionable.** Say what to change and give a correct example,
  not a code or a traceback. In the SDK, return `{"content": [...], "is_error":
  True}` with that message; an uncaught exception also reaches the model, but
  only as its raw message.

**The output cap, today.** The SDK applies Claude Code's MCP output limits: a
successful text result over 25,000 tokens is saved to a file and replaced by
an error naming the path, so the agent can read it back in parts; text over
50,000 characters is saved regardless; `MAX_MCP_OUTPUT_TOKENS` changes the
token limit. Article #4 states the same 25,000-token default as of 2025; cite
the docs for the current numbers. A `list_*` tool that can cross this line
turns a lookup into a recovery.

## Writing descriptions and schemas

- Make implicit context explicit: query syntax, niche terms, how resources
  relate.
- Use **unambiguous parameter names** and strict input types. Article #4
  reports state-of-the-art SWE-bench results from refining tool descriptions
  alone.
- **Poka-yoke** the arguments (article #2): change them so mistakes are
  harder — the SWE-bench agent was made to take absolute paths after relative
  ones caused errors.
- Pick formats a model writes easily: close to natural text, no line counts or
  escaped code inside JSON.

## `@tool` in the Python SDK

- `@tool(name, description, input_schema)` then `create_sdk_mcp_server(name=...,
  tools=[...])`; the model sees `mcp__<server>__<name>`.
- The schema is a `{"param": type}` dict or a full JSON Schema; use JSON Schema
  for enums, optional fields and descriptions per parameter. Make a parameter
  optional in the schema and default it in the handler. A `TypedDict` schema has
  its `Required`/`NotRequired` keys honoured from claude-agent-sdk 0.2.198 (#1663):
  before, `NotRequired` keys came out required under `from __future__ import
  annotations` or a Python 3.10 `TypedDict`. Read optional keys with `.get()`.
- **Annotations** via `annotations=ToolAnnotations(...)`: `readOnlyHint` (default
  false) lets the tool run in parallel with other read-only calls;
  `destructiveHint` (default true), `idempotentHint` and `openWorldHint` are
  metadata. In Python they are informational: `destructiveHint` matters only
  for TypeScript's `always_ask` policy under `auto`/`plan`, and Python has no
  `permission_policy` — gate a destructive tool with `can_use_tool` or a
  `PreToolUse` hook. Annotations are not enforcement; keep them true to the
  handler.
- Return `structuredContent` for a machine-readable result.

## Slow tools

A tool that takes minutes (a test run, a build, a job on another system) holds the turn: Claude
sees no other result until it returns. The Agent SDK offers four ways around that, none of them
the API's async tools. Use one only when Claude has other work for the meantime (article #70).

| Slow work | In the Agent SDK (0.2.200) | Notes |
|---|---|---|
| a shell command | `Bash` with `run_in_background: true` | `timeout` becomes the background limit: 1800000 ms by default, 7200000 ms ceiling (foreground stays at 600000); a value over 10 minutes is honoured in SDK runs from Claude Code 2.1.346. A task notification arrives when it ends; check-ins while it runs cost turns. An SDK session ends its background commands once the host process is gone |
| a stream of events | `Monitor` (`command` or `ws`) | one event per stdout line or WebSocket frame, so Claude reacts without polling; same permission rules as Bash |
| a long subtask | a background subagent | the main agent's Agent call backgrounds by default; `agent-harness/references/subagent-design.md` "Who waits" has the rules; `-p` and SDK runs wait for background subagents up to `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` (10 minutes) |
| your own job | two in-process `@tool` functions: `start_job` returns a job id at once, `job_status(job_id)` returns progress or the result | the SDK awaits an `@tool` handler until it returns, so a handler that runs for minutes blocks the turn. Make `start_job` return the running job for a repeated input rather than starting a second one |

**From claude-agent-sdk 0.2.194** (`cbb3dae`): `ClaudeAgentOptions.wait_for_background_agents=True`
makes `ClaudeSDKClient.receive_response()` keep yielding, including the `ResultMessage`s of the turns
Claude runs when a background subagent finishes, until Claude Code reports it is idle. There is no
time limit while a background subagent or workflow the SDK saw start is running; anything else ends
the wait after `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` with no new turn (10 minutes by default, `0`
for none), a clock that stops while `can_use_tool` is answering. The wait ends early if you send
another prompt after your answer arrived, and does nothing with `CLAUDE_CODE_BG_TASKS_REPORT_RUNNING=0`
or `CLAUDE_CODE_SDK_READS_SESSION_STATE=0`. It does not wait for background Bash, `query()` ignores
it, and it needs Claude Code 2.1.284+; each prompt is then sent with a `uuid` so results can be
matched to prompts. Several results can arrive for one prompt: `total_cost_usd` is a running total,
so keep the last nonzero one and never sum. Source: SDK source and CHANGELOG (0.2.194); not on the
Python docs page as of 2026-12-20. Before 0.2.194, keep reading past the first result yourself; this
plugin's runner drains such extra results (`MAX_FOREIGN_RESULTS`) and does not let a case set the option.

**API async tools, outside the SDK.** In a loop of your own on the Messages API, a slow custom
tool can be answered at once with a `tool_result` whose `status` is `"running"` (put the job id in
its content); Claude goes on working, and a later `user` message carries the final result. Declare
the `wait_20261101` tool so Claude can wait when it has nothing else to do; your code answers those
calls and enforces any time limit, since the API keeps no clock. Models: Opus 4.8 and newer; on the
Claude API, `capabilities.async_tools.supported` in the Models API says whether a model qualifies,
and a request carrying the wait tool or a running result for one that does not gets a 400. Keep
the tool defined on every later request, and make a repeated call safe, because Claude may call
again instead of using the late result. Managed Agents turns this on per session (`async_tools:
{"type": "enabled"}`, beta). The Agent SDK exposes none of it: 0.2.200 has no
`wait_20261101` and no running status on a tool result, because Claude Code runs the tool loop.

## Evaluation-driven iteration

Article #4's loop: **prototype, evaluate, improve, repeat.**

1. Prototype quickly and try the tools yourself through the agent.
2. Generate many realistic eval tasks, some needing several — even dozens of —
   tool calls. A single obvious lookup is a weak task.
3. Pair each with a verifiable outcome; avoid verifiers so strict they reject a
   correct answer over formatting.
4. Collect more than accuracy: tool calls per task, tokens, runtime, tool
   errors. Redundant calls point at pagination; invalid-parameter errors point
   at descriptions.
5. Read the raw transcripts — what the agent leaves out of its own explanation
   often matters most.
6. Keep a **held-out set** so the tools are not tuned to the training tasks.

## In this plugin

- `design_check.py` and `design_brief.py` (this skill) for DSG001–DSG006.
- `/agent-sdk:agent-harness` for wiring: `mcp__` prefixes that name no server,
  `@tool` schemas that do not parse, stdio commands missing from PATH.
- `/agent-sdk:eval-create` and `/agent-sdk:eval-review` (`crosscheck_tools.py`)
  for tasks that exercise each tool; `/agent-sdk:eval-analyze` for tool-call
  counts and cost per task.

Sources: https://claude.com/resources/articles/building-agents-with-skills-equipping-agents-for-specialized-work ("Building agents with Agent Skills", 2026-01-22, skills against MCP servers and tools, a script in a skill returning only its output; overlaps articles 5 and 35); `claude-agent-sdk` 0.2.198 (#1663, `tests/test_tool_schema_future_annotations.py`: `Required`/`NotRequired` read from resolved hints); https://claude.dev/blog/unhobbling-agent-harnesses/ ("Unhobbling agent harnesses", 2026-12-08, general tools with simple interfaces, narrow tools kept for a boundary or a tested gain; no Agent SDK mention); https://www.anthropic.com/research/writing-tools-for-agents ("Writing effective tools for AI agents", 2025-09-11, choosing and consolidating tools, namespacing, response_format, pagination and truncation, actionable errors, parameter names, evaluation-driven iteration with held-out tasks); https://www.anthropic.com/research/building-effective-agents ("Building effective AI agents", 2024-12-19, Appendix 2: tool definitions as prompts, formats, poka-yoke); https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop ("Building agents: When to fold subagents into your main agent loop", 2026-10-22, the 30–50 tool-definition range, grouping by intent); https://www.anthropic.com/research/code-execution-with-mcp ("Code execution with MCP for efficient agents", 2025-11-04, filtering large results in code); https://code.claude.com/docs/en/agent-sdk/custom-tools (read 2026-10-29, `@tool`, optional parameters, annotations, `is_error`, `structuredContent`, TypeScript-only `permission_policy`); https://code.claude.com/docs/en/agent-sdk/mcp (read 2026-10-29, tool naming and the 25,000-token / 50,000-character output limits); https://code.claude.com/docs/en/agent-sdk/tool-search (read 2026-10-29 and 2026-11-02, on by default, `ENABLE_TOOL_SEARCH`, `auto` at 10 %, up to five tools per search); https://www.anthropic.com/research/advanced-tool-use ("Introducing advanced tool use for Claude", 2025-11-24, the ~10-tool / ~10K-token threshold for tool search, three to five tools kept loaded, Tool Use Examples, Programmatic Tool Calling).; https://claude.dev/blog/seeing-like-an-agent/ ("Seeing like an agent: how we design tools in Claude Code", 2026-04-10, tools shaped to the model's abilities, one goal per tool, revisiting tools per model generation, search over pre-indexing, a high bar for new tools; Claude Code's own tools, cited for the method); https://claude.dev/blog/using-claude-code-the-unreasonable-effectiveness-of-html/ ("Using Claude Code: The unreasonable effectiveness of HTML", 2026-05-20, HTML for a human reader; the author's opinion).; https://claude.com/resources/articles/async-tools ("Keep agents working while they wait for tools", 2026-12-09, async tools on the Messages API and in Managed Agents, worth using only when Claude has other work meanwhile; a product update, no Agent SDK mention); https://platform.claude.com/docs/en/agents-and-tools/tool-use/async-tools (read 2026-12-13, when async tools pay off, availability); https://platform.claude.com/docs/en/agents-and-tools/tool-use/make-tool-calls-async (read 2026-12-13, running results, the `wait_20261101` tool, the application enforcing time limits, keeping the tool defined, repeated calls); https://platform.claude.com/docs/en/managed-agents/async-tools (read 2026-12-13, the `async_tools` session setting, beta); https://platform.claude.com/docs/en/about-claude/models/overview (read 2026-12-13, `capabilities.async_tools`, the 400 for an unsupported model); https://code.claude.com/docs/en/agent-sdk/python (read 2026-12-13, `Bash` background `timeout` default and ceiling, `Monitor` sources, task notifications); https://github.com/anthropics/claude-agent-sdk-python/commit/cbb3dae (released in v0.2.194, read 2026-12-20, the `wait_for_background_agents` docstring); https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.346, read 2026-12-13, a `timeout` over 10 minutes no longer cut short in SDK runs). Written 2026-10-29 against claude-agent-sdk 0.2.174 / Claude Code 2.1.312 docs. Re-read 2026-11-08 against claude-agent-sdk 0.2.179 / Claude Code 2.1.319 docs. Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs (new "Slow tools" section). Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs (`wait_for_background_agents` released in 0.2.194, `TypedDict` inputs fixed in 0.2.198).
