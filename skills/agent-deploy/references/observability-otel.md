# Observability: OpenTelemetry from a subprocess you do not control

## Where the telemetry comes from

The SDK produces **no telemetry of its own**. The Claude Code CLI it spawns is instrumented — spans around each
model request and tool execution, metrics for token and cost counters, structured log events for prompts and
tool results — and it exports **directly to your collector**. The SDK's job is to pass configuration through.

That configuration is environment variables, which you can set in two places:

| Where | When |
|---|---|
| the process environment (shell, container, orchestrator) | production. Every `query()` picks it up with no code change |
| `ClaudeAgentOptions.env` | when different agents in one process need different settings. In Python `env` **merges** into the inherited environment; in TypeScript it replaces it |

## Turning it on

Three independent signals, each with its own switch and exporter. Nothing is exported until
`CLAUDE_CODE_ENABLE_TELEMETRY=1` — **exporters alone do nothing**, which is `HST030`'s warning case.

| Signal | Contains | Enable with |
|---|---|---|
| Metrics | counters for tokens, cost, sessions, lines of code, tool decisions | `OTEL_METRICS_EXPORTER` |
| Log events | one record per prompt, API request, API error, tool result | `OTEL_LOGS_EXPORTER` |
| Traces (beta) | spans per interaction, model request, tool call and hook | `OTEL_TRACES_EXPORTER` **plus** `CLAUDE_CODE_ENHANCED_TELEMETRY_BETA=1` |

```bash
CLAUDE_CODE_ENABLE_TELEMETRY=1
CLAUDE_CODE_ENHANCED_TELEMETRY_BETA=1     # traces only
OTEL_TRACES_EXPORTER=otlp
OTEL_METRICS_EXPORTER=otlp
OTEL_LOGS_EXPORTER=otlp
OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
OTEL_EXPORTER_OTLP_ENDPOINT=http://collector.example.com:4318
```

**Telemetry off is not free of consequences.** A session that does not fetch the interactive feature flags (telemetry disabled, a third-party
provider, a gateway token) could start in **`auto`** on Claude Code 2.1.285–2.1.301 when `permission_mode` was unset (from v2.1.302 such runs "start
in Manual mode"), so a deployment with telemetry off passes `permission_mode` explicitly; from 2.1.328 an SDK session in that state ends the turn when
closed with a question open.

Two cost fields worth exporting beside the token counters: every `model_usage` row carries `costBasis` (`list` | `managed` | `unknown`, Claude Code
2.1.246+) and `thinkingTokens`, neither of which is on the 0.2.200 `ModelUsage` TypedDict — read both with `.get()`. A dashboard that charts cost
without the basis cannot tell a list-price estimate from a negotiated one, and `model_usage` routinely holds more than one model (measured 2026-10-11:
the agent's Sonnet 5.5 plus the CLI's background `claude-haiku-5-5`), so aggregate per model rather than taking the first row.

Event fields added recently, worth a column in the collector (from the changelog; the monitoring page now documents the `tool_decision` ones and those
from 2.1.310):

| Event | Field | Since |
|---|---|---|
| `api_request` | `cache_creation_5m_tokens`, `cache_creation_1h_tokens` (cache writes split by lifetime) | 2.1.300 |
| `tool_decision` | `classifier_verdict`, `permission_mode` (tell an auto-mode classifier decision from a permission rule) | 2.1.301 |
| `tool_decision` | `classifier_category` (the built-in rule a classifier block matched, and from 2.1.323 the **policy** it matched; needs `OTEL_LOG_TOOL_DETAILS=1`) | 2.1.301, fixed 2.1.302 |
| trace spans | GenAI semantic-convention attributes such as `gen_ai.provider.name`, `gen_ai.conversation.id`, `gen_ai.tool.name`, `error.type` | 2.1.300 |
| `claude_code.llm_request` spans | `gen_ai.usage.*`, `gen_ai.response.model`, `gen_ai.operation.name`; `gen_ai.usage.input_tokens` already counts what the cache read and wrote, so don't add those again (changelog only) | 2.1.331 |
| `assistant_response` | also a message Claude sent through a tool (`SendUserMessage`), carrying `tool_use_id`, logged only while response text is included; `OTEL_LOG_ASSISTANT_RESPONSES=1` keeps such text in `tool_input` instead of its length | 2.1.332 (docs 2026-11-28) |
| `tool_decision` | `decision: "cancelled"` (Claude Code stopped waiting for a permission decision and did not run the call; `source` such as `user_abort`) | documented 2026-10-24 |
| `tool_result`, `tool_decision` | `request_id` (the API request the call came from; from 2026-11-28 the docs say it covers Code Mode code too) | documented 2026-10-24 |
| every event | `agent_id` (the subagent that raised it) and `parent_agent_id` (the agent that spawned or last resumed it; absent when that is the main session) | 2.1.310 |
| `user_prompt` | `delivery.mode: "mid_turn"` (a prompt taken from the queue during a turn). It **repeats that turn's `prompt.id`**, so a join on `prompt.id` duplicates the turn's rows: join only `user_prompt` events without `delivery.mode` | 2.1.324 (docs 2026-12-08) |
| `api_request`, `claude_code.llm_request` spans | `ttft_ms` is the time to the **first stream event**, which comes before the first token: don't chart it as token latency | 2.1.268 on the event (docs 2026-12-08) |
| subagent finished | `total_tool_uses`, which excludes `SubagentHandback` calls (as the SDK's `totalToolUseCount`) | documented 2026-11-21 |

**Alert on `claude_code.tool_decision`.** Its `decision` (`accept`, `reject`, `cancelled`) and `source` say who settled each call; two `source` values
matter to an unattended agent: **`"config"`**, which Claude Code "also reports … when the permission prompt request itself fails" — a `can_use_tool`
callback or `--permission-prompt-tool` returning an invalid result, or the input stream closing while the request is pending; from 2.1.336 also when a
TypeScript callback or the prompt tool itself answers `decisionClassification: "config"` (docs 2026-12-08; no such field on Python's
`PermissionResultAllow`) — and **`"user_abort"`**, which in Agent SDK and `-p` sessions "includes interrupting the turn while a `canUseTool` or
`--permission-prompt-tool` permission request is pending" (treated as a reject). With `OTEL_LOG_TOOL_DETAILS=1` the event carries the command.

**`claude_code.safety_event` is withdrawn: sent 2.1.307–2.1.311, never from 2.1.312.** The monitoring page now says so (2026-11-12) and points
refused-call audits at `tool_decision` (`decision: "reject"`, `source: "hook"` for a hook refusal), which says a call was refused but not always which
check refused it; a collector fed by 2.1.307–2.1.311 sessions may still hold it (`decision` was `"sent_back"` when a hook blocked a result). The `-p
--output-format json` result's `safety_stops` count is a separate field, still present (measured `0` on 2.1.310, 2.1.312 and 2.1.318); from 2.1.316
the `-p` text output says why auto mode stopped a turn, and from 2.1.307 Desktop telemetry behind an apps gateway is accepted with
`OTEL_EXPORTER_OTLP_HEADERS` set.

2.1.312 details for dashboards: the `effort` attribute names **the level in force**; `mcp_server.name` reports the real name of fixed-URL plugin
servers from the official marketplace; with `prometheus` as the **only** metrics exporter the `USD`, `tokens` and `s` units are omitted (combined
exporters keep them). **2.1.317 additions (changelog):** `anthropic.plan`, `anthropic.seat_type`, `anthropic.provider` and `anthropic.custom_base_url`
on metrics, events and spans, so a collector can split usage by plan, seat or provider (and spot a custom base URL); exports behind a proxy that never
answers time out after 10 seconds (`OTEL_EXPORTER_OTLP_TIMEOUT`, up to 30) instead of hanging. The docs call the cost metrics approximations and send
billing questions to `costs#manage-costs-for-your-organization`.

**Docs read 2026-11-14:** the `OTEL_METRICS_INCLUDE_*` switches now govern metric **and event** attributes; `app.entrypoint`
(`OTEL_METRICS_INCLUDE_ENTRYPOINT=true`) distinguishes `sdk-py`, `sdk-ts`, `sdk-cli`, `cli`, `claude-desktop`, `claude-desktop-3p` and `remote*`, and
counting distinct `user.account_uuid` per entrypoint on `user_prompt` events is the documented active-user recipe; `query_source` adds
`plugin_model_complete`/`plugin_model_classify` for a mod's own model calls, which `/cost`, `--max-budget-usd` and the cost metrics now count
(2.1.321); `OTEL_EXPORTER_OTLP_PROTOCOL` defaults to `http/protobuf` for an `http(s)://` endpoint from 2.1.323 (set `grpc` for a 4317 endpoint);
**2.1.326 and the docs read 2026-11-17:** a `PreToolUse` hook in **managed** settings that refuses a call now leaves a `tool_decision` event and a
`permission_denials` entry; `api_request` from a third-party mod's `$.model` call carries `marketplace.name`, redacted to `"third-party"` unless
`OTEL_LOG_TOOL_DETAILS=1`; a Cowork cloud session holds export until its first turn. **2.1.327–2.1.330** (changelog, paraphrased): `/status` and
`claude doctor` say when an OTel exporter has no endpoint (2.1.328); one malformed `OTEL_RESOURCE_ATTRIBUTES` entry no longer drops the rest
(2.1.328); Code Mode runs with OTel events or metrics on (2.1.329). **Docs 2026-12-01 and 2.1.333:** a collector set in the Enterprise Admin Console
overrides the endpoint, protocol and gRPC-certificate variables, even a managed `OTEL_EXPORTER_OTLP_ENDPOINT` (it uses the `http/*` variables; trust a
private CA with `NODE_EXTRA_CA_CERTS`); from 2.1.331 such sessions show a **Telemetry** row in `/status`, and one starting `not sent to` isn't
exporting; Code Mode calls nest under the `REPL` tool span, and `new_context` is absent for `REPL`/`Poll`. 2.1.333 runs Code Mode with tracing on (a
span per tool call its code makes) and lets mods send `claude_code.plugin_event` records (changelog 2.1.333). **Docs 2026-12-05 and 2.1.335–2.1.336:**
the example endpoints are `https://`; `otelHeadersHelper` takes an absolute path or a shell command line; a cloud session's export only picks up a
changed network allowlist in a new session; the plugin event's `safe_mode` attribute now also fires for plugins that don't load; a
`classifier_category` names a policy or a built-in rule. 2.1.336 fixes metric temporality and `OTEL_RESOURCE_INCLUDE_HOST=0` handling; 2.1.335 reports
Bitbucket Cloud repositories as `bitbucket.org` in the repository attributes (changelog). **2.1.345–2.1.346 (changelog) and docs 2026-12-13:** spans
gain `error.type`, request settings and tool names, and a **failed turn now has span status error**, so an alert that counts error spans fires more
often (2.1.346); `OTEL_LOG_SYSTEM_PROMPTS=1` records custom and appended system prompts on spans, SDK sessions included (opt-in; changelog only);
`OTEL_LOG_TOOL_DETAILS=1` also names the tools offered to the model; through an LLM gateway `metadata.user_id` carries `cc_entrypoint`, the app in
use, unless `CLAUDE_CODE_ATTRIBUTION_HEADER=0`. 2.1.345 adds `canonical_model` (one name per model across providers), per-request cost and
context-window attributes, a plugin load-failure event, and stops active time counting while the machine sleeps. Docs:
`CLAUDE_CODE_OTEL_DIAG_STDERR=1` writes exporter errors (a Prometheus port collision) to stderr in `-p` and SDK sessions;
`CLAUDE_CODE_DISABLE_AGENT_PROGRESS_SUMMARIES=1` stops the subagent progress-summary requests (`query_source: agent_summary`); a custom
`OTEL_RESOURCE_ATTRIBUTES` key never replaces a built-in attribute except `client.platform` (self-hosted sessions, 2.1.345+) and the `vcs.*` ones. On
the API, a Message Batch now emits `anthropic.messages.create` spans for its requests (platform release notes 2026-12-10). **2.1.347–2.1.353
(changelog) and docs 2026-12-20:** from 2.1.349 `api_request` events also cover cancelled, failed and retried replies (`request_status` `cancelled` or
`failed`, with `output_tokens` possibly estimated) and background checks, and `cost_usd` is per attempt, so sum every event for a total. Dashboards
step up after the upgrade: drop `query_source` `model_validation`, `quota_check` and `verify_api_key` from request and user counts. Auto mode's own
classifier requests carry `query_source: "auto_mode"` (2.1.349, billing page); the main conversation's is `sdk` in Agent SDK and `-p` sessions. With
tracing on, an event carries the active span's `trace_id` and `span_id`, or, in an SDK or `-p` session with `TRACEPARENT` set and no span active, that
variable's IDs. `OTEL_LOG_TOOL_NAMES` logs MCP, skill and plugin names without inputs (2.1.352); third-party plugin and skill names now appear unless
`OTEL_LOG_TOOL_DETAILS=0` (2.1.348); `gen_ai.request.model` drops `[1m]`, `gen_ai.response.id` is the message ID, and HTTP exports retry an
unreachable collector (2.1.347).

**`OTEL_RESOURCE_INCLUDE_HOST=1`** (2.1.326+, documented 2026-11-21) adds `host.name` and `host.id` to the **resource block** of metrics, events and
traces — not to metric datapoints (Prometheus shows them as labels on `target_info`). It is read once at start-up and only from the shell, user or
managed settings: project and local settings are ignored (`/status` lists ignored variables), and a `0` in user or managed settings beats a `1` in the
shell. `host.id` is the OS machine ID, **not hashed**, and absent where unreadable; in a container `host.name` is the container's, so declare the host
in `OTEL_RESOURCE_ATTRIBUTES` (which also reaches datapoints). A per-signal endpoint must be a URL (`http://10.0.0.1:4317`, not `10.0.0.1:4317`). The
docs' privacy note: a host name often holds a person's name and the ID is lasting; set from managed settings, users get no notice, so tell them.

A low `OTEL_LOGRECORD_ATTRIBUTE_COUNT_LIMIT` pushed `tool_use_id`, `tool_source` and `tool_parameters` off `tool_decision` before 2.1.302. The
auto-mode classifier runs on Claude Sonnet 5 by default, and `CLAUDE_CODE_AUTO_MODE_MODEL` (2.1.302+, now on the env-vars and permission-modes pages)
picks another, so a classifier's tokens can show up under a model the agent never named (see `agent-harness/references/permission-model.md`).

## The spans

| Span | Wraps |
|---|---|
| `claude_code.interaction` | one turn of the agent loop, prompt to response |
| `claude_code.llm_request` | one call to the API, with model, latency, token counts |
| `claude_code.tool` | one tool invocation, with children `claude_code.tool.blocked_on_user` (the permission wait) and `claude_code.tool.execution` |
| `claude_code.hook` | one hook execution. Needs detailed beta tracing (`ENABLE_BETA_TRACING_DETAILED=1` and `BETA_TRACING_ENDPOINT`), which also changes where logs and traces go; the docs (2026-11-04) say to set it only for debugging, not in production (high export volume, content attributes outside the stable span schema) |

`llm_request`, `tool` and `hook` nest under the enclosing `interaction`. When the agent spawns a subagent, the subagent's spans nest under that Agent
call's `claude_code.tool.execution` span (docs 2026-12-20), so a whole delegation chain is one trace — which is the single most useful thing this
gives you for a multi-agent deployment.

Spans carry `session.id` by default, so several `query()` calls against one session filter into a timeline.

## Linking to your application

The SDK injects W3C trace context (`TRACEPARENT`/`TRACESTATE`) into the child process when an OpenTelemetry span is active in your app, so
`claude_code.interaction` becomes a child of your span and the agent run appears inside your trace rather than as a disconnected root. Event log
records carry the same context, so events join to spans. The CLI also sets `TRACEPARENT` for the Bash, hook and status-line commands it runs, so a
command's own spans nest under `claude_code.tool.execution`; by default only when `ANTHROPIC_BASE_URL` is unset or the Anthropic API, and
`CLAUDE_CODE_PROPAGATE_TRACEPARENT=1` extends it (and the `traceparent` header on model and `http`/`sse` MCP requests) to a proxy or a cloud provider
(docs 2026-12-20).

Setting `TRACEPARENT` explicitly in `options.env` skips auto-injection, if you need to pin a parent.

## Naming and attribution

By default `service.name` is `claude-code` (desktop Code tab sessions report `claude-code-desktop` from 2.1.332, changelog
only) — useless when several agents export to one collector. Override it:

```python
env={
    "OTEL_SERVICE_NAME": "reservations-agent",
    "OTEL_RESOURCE_ATTRIBUTES": "service.version=1.4.0,deployment.environment=production",
}
```

The CLI's identity attributes describe **your service's credential**, not the end user the agent acted for. To attribute per request, add the user and
tenant as resource attributes on each `query()` call, percent-encoding the values — `OTEL_RESOURCE_ATTRIBUTES` reserves commas, spaces and equals
signs.

The same variable carries cost-centre tags (`department=engineering,cost_center=eng-123`): Anthropic's guide to Claude Code costs on Google Cloud
(2026-10-27) tags every metric and event that way and charts usage and **estimated** cost by model, skill, plugin, agent and MCP server (real names on
those metrics need `OTEL_LOG_TOOL_DETAILS=1`, below). The guide is about interactive Claude Code behind the Claude apps gateway; an SDK app inherits
only this OTel side.

## Sensitive data: off by default, and keep it that way

Telemetry is structural: durations, model names, tool names always; token counts when the API
returned usage. **Content is not recorded by default.** Four opt-in variables add it:

| Variable | Adds |
|---|---|
| `OTEL_LOG_USER_PROMPTS=1` | prompt text on `user_prompt` events and the `interaction` span |
| `OTEL_LOG_TOOL_DETAILS=1` | tool input arguments — file paths, shell commands, search patterns — and real agent, skill, plugin and MCP server names on the cost and token metrics |
| `OTEL_LOG_TOOL_CONTENT=1` | a `tool.output` span event with file contents, Bash output and MCP/WebFetch/WebSearch results, truncated at 60 KB (`CLAUDE_CODE_OTEL_CONTENT_MAX_LENGTH`). Requires tracing |
| `OTEL_LOG_RAW_API_BODIES` | full Messages API request and response JSON, including the entire conversation history. `1` for inline, `file:<dir>` for untruncated on disk. Enabling it implies consent to everything the three above reveal |

Leave all four unset unless the pipeline is approved to store what the agent handles. For an agent that reads
customer data, the debugging value is real and the exposure is total; decide once, in writing.

## When OpenTelemetry is not the right answer

For an LLM-shaped view — prompts, completions, tool calls as first-class objects rather than spans — **OpenInference** publishes
`openinference-instrumentation-claude-agent-sdk` (Arize). It instruments the SDK from your side of the process boundary rather than reading the CLI's
export, so it sees what your code sees and nothing the subprocess does internally. The two are complementary: OTEL for operational health,
OpenInference (or Braintrust, Langfuse, LangSmith, MLflow) for trace inspection and eval tooling.

An agent that calls the Claude API or Managed Agents directly, rather than through the Agent SDK's CLI, is traced differently: the `anthropic` package
emits its own spans and the API can deliver server-side spans under the same `traceparent`. The Claude Cookbooks' OpenTelemetry tracing notebook walks
through that, and the Claude Platform's OpenTelemetry export is out of beta (release notes 2026-12-16); none of it applies to the CLI's export
described above.

This plugin's own runner writes `*.trace.jsonl` from the message stream, which is a third thing again: a
replayable artefact a grader can re-read offline with no collector involved.

## Telemetry the agent reads

Export is usually for people; the loop closes when the agent reads it too. The Claude Docs team's launch hardening ran a Claude Code session whose
every iteration was to "pick a scenario, run the harness, read the telemetry, propose a fix", with the metrics backend reachable through an MCP
server; the agent added whatever telemetry it found missing on each pass, and every database query reported its name and rows scanned against rows
returned, so a bad query showed up in the numbers (Nair, 2026-11-17; Claude Code practice, not an SDK feature). For an SDK agent the same shape is an
MCP tool over your metrics store, instrumentation the agent may extend in its own sandbox, and queries named and counted so its readings trace back to
code.

Sources: <https://code.claude.com/docs/en/agent-sdk/observability> (signal catalog, enabling export, span names, trace linking, tagging, end-user attribution, sensitive-data
flags), <https://code.claude.com/docs/en/monitoring-usage> (metric and event reference, traces beta, `claude_code.safety_event` withdrawn, `app.entrypoint` values, `query_source`,
`OTEL_EXPORTER_OTLP_PROTOCOL` default, read 2026-11-14; `tool_decision` `cancelled`, `config`, `user_abort`, `request_id`, `agent_id`/`parent_agent_id`, Prometheus units),
<https://code.claude.com/docs/en/agent-sdk/hosting#observability>, <https://code.claude.com/docs/en/env-vars>; <https://github.com/Arize-ai/openinference> (package
`openinference-instrumentation-claude-agent-sdk`); `anthropics/claude-cookbooks` `observability/opentelemetry_tracing.ipynb` at `a162e01` (Claude API and Managed Agents tracing);
<https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.300–2.1.336 as dated above);
<https://code.claude.com/docs/en/permission-modes#which-mode-a-non-interactive-run-starts-in> (why telemetry-off sessions could start in `auto` before v2.1.302; "Default classifier
model"), <https://code.claude.com/docs/en/agent-sdk/cost-tracking>; <https://claude.com/resources/articles/how-to-manage-costs-and-demonstrate-roi-for-claude-code-on-google-cloud>
("Manage costs and demonstrate ROI for Claude Code on Google Cloud", 2026-10-27, cost-centre tags in `OTEL_RESOURCE_ATTRIBUTES`, cost by skill, plugin, agent and MCP server); the
2.1.326 changelog (host attributes, managed-hook `tool_decision`, Cowork hold) and the monitoring page read 2026-11-17 (`marketplace.name` on mod calls);
<https://code.claude.com/docs/en/monitoring-usage> ("Monitoring", 2026-11-21, `OTEL_RESOURCE_INCLUDE_HOST` and its troubleshooting and privacy notes, `classifier_category`
policies, `total_tool_uses`; 2026-11-28, `assistant_response` with `tool_use_id`, Code Mode `request_id`; 2026-12-01, the Admin Console collector, `/status` Telemetry row, `REPL`
spans; 2026-12-05, `https` endpoints, `otelHeadersHelper`, the cloud allowlist restart, `safe_mode`; 2026-12-08, `delivery.mode`, `ttft_ms`, `decisionClassification`); the
2.1.327–2.1.332 changelog sections (2.1.331 `gen_ai.*` span attributes and 2.1.332 Desktop `service.name`, neither on the monitoring page);
<https://claude.dev/blog/chaos-loop-claude-docs-launch/> ("Using a "chaos loop" to harden the Claude Docs launch: 60 server errors across billions of requests", 2026-11-17,
telemetry the agent reads and extends, queries reporting rows scanned against returned); `claude-agent-sdk` 0.2.200 `_internal/transport/subprocess_cli.py` (env merge and
trace-context injection), `types.py:1936` (`ModelUsage`). The two-model `model_usage` and `costBasis: "list"` were measured by this plugin on 2026-10-11 against SDK 0.2.165 with
bundled CLI 2.1.294; `safety_stops` on 2026-10-24 on CLI 2.1.310. Re-read 2026-10-11 and 2026-10-24 (0.2.165 / 2.1.296, 0.2.174 / 2.1.310). Re-read 2026-11-28 against
claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs; re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs; re-read 2026-12-05 against claude-agent-sdk
0.2.190 / Claude Code 2.1.337 docs; re-read 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs; the 2.1.340–2.1.346 changelog sections, `monitoring-usage` and
`env-vars` (2026-12-13: custom attributes and `client.platform`, `CLAUDE_CODE_OTEL_DIAG_STDERR`, `CLAUDE_CODE_DISABLE_AGENT_PROGRESS_SUMMARIES`) and
<https://platform.claude.com/docs/en/release-notes/overview> (2026-12-10, Message Batch spans); re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs. The
2.1.347–2.1.353 changelog sections, `monitoring-usage` (2026-12-20: `request_status`, the upgrade step-up and its `query_source` filters, `trace_id`/`span_id` on events,
`CLAUDE_CODE_PROPAGATE_TRACEPARENT`, subagent spans under `tool.execution`), `auto-mode-classifier-billing` (2026-12-20, `query_source: "auto_mode"`) and the platform release notes
(2026-12-16, OpenTelemetry export out of beta); re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs.
