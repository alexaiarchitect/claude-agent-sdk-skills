# Hosting: the subprocess model, and four session patterns

## Everything follows from one fact

`query()` does not call an API. It spawns a separate `claude` CLI process and talks to it over stdio. That subprocess owns a shell, a
working directory, and a JSONL transcript on local disk.

```
client → your app → (stdio) → claude CLI subprocess → HTTPS → api.anthropic.com
                                     ↓
                               local disk
```

Consequences, all of which shape the deployment:

- **one session is one subprocess.** N concurrent sessions is N process trees,
  each with its own transcript file. Concurrency on a host is bounded by RAM,
  not by request rate.
- **they inherit your application's working directory** unless you pass a
  distinct `cwd` per session. In a shared container that is how one tenant's
  artefacts land in another tenant's view (`HST022`).
- **state is local and ephemeral.** Nothing below survives a restart, a
  scale-down, or a move to another node:

  | State | Default location |
  |---|---|
  | session transcripts | `~/.claude/projects/`, or `projects/` under `CLAUDE_CONFIG_DIR` |
  | `CLAUDE.md` memory | `~/.claude/CLAUDE.md` (user); the working directory and those above it, but never the filesystem root (project): in an image with `WORKDIR /app`, copy it to `/app/CLAUDE.md`, not `/CLAUDE.md` (`memory`, 2026-12-08) |
  | working-directory artefacts | the session's `cwd` |

  A `SessionStore` adapter mirrors **transcripts only** — not memory files, not
  artefacts. Those need a volume or an object-store sync. On a multi-tenant host give each
  tenant its own store location, for example its own key prefix in the adapter (`hosting`, 2026-11-28).
- **the agent does not listen on the network.** Your application exposes the
  port and calls the SDK internally.

## Four session patterns

| Pattern | Container lives | Good for | Needs |
|---|---|---|---|
| **Ephemeral** | one task | bug-fix runs, document extraction, media transforms | a one-shot entrypoint reading the task from an environment variable; `max_turns` so the container exits |
| **Long-running** | indefinitely, many sessions at once | email triage, chat bots, anything serving continuous traffic | `ClaudeSDKClient` held open per session; a load balancer pinning each session to one container by consistent hashing on `session_id`; RAM sized for peak concurrent sessions |
| **Hybrid** | per burst, hydrating from a store | project managers, deep research, support agents that resume across hours | a `SessionStore` — **required**, not optional: shutting down without one loses the transcript |
| **Multi-agent** | one container, several agents | fan-out work | subagent depth and concurrency caps, and a spend cap |

Ephemeral is the default answer. Reach for long-running only when the latency of a cold start is the problem, because everything else about
it — pinning, eviction, memory growth — is harder.

## Patterns from Anthropic's own agent infrastructure

These write-ups describe how Anthropic hosts agents; they are design rationale, and the SDK mechanics that implement them are in the docs.

- **Decouple the brain from the hands** (Managed Agents, 2026-04-08). Keep three things apart: the
  **session**, a durable, append-only event log that lives outside the context window; the
  **harness**, the loop calling Claude, kept stateless so a crashed one resumes from the log by
  session id; and the **sandbox**, called like any other tool through an `execute(name,
  input)`-style interface, so a dead container is a retryable tool error rather than a lost session.
  Provision sandboxes **lazily**, only when a tool call needs one (the article reports large
  time-to-first-token gains). **Credentials never inside the sandbox**: wire them into the resource
  at setup, or keep them in a vault and reach external services through a proxy that adds them per
  call. In SDK terms: a `SessionStore` (or the transcript under a per-session `CLAUDE_CONFIG_DIR`)
  is the log, resume is `resume=<session_id>`, the egress proxy holds the credentials
  (`secure-deployment.md`). Claude Code's own cloud sessions apply the same shape (Osmani,
  2026-10-06; about Claude Code, which an SDK app does not run in): a fresh, disposable VM per task,
  the GitHub token held outside it by a proxy, a network level per environment (None, Trusted,
  Custom, Full: "Pick the narrowest network level that works."), and all outbound traffic through a
  proxy that logs hostnames.
- **Memory across sessions** (Martin, 2026-11-06; experiments on Claude Managed Agents with a
  mounted memory directory, compared with Claude Code's auto memory; the article never mentions the
  SDK). The method transfers — notes written as predictions of what a later session needs, a small
  top layer loaded at start, an offline pass that checks notes against transcripts — but the mounted
  directory is a Managed Agents feature (Managed Agents can now run self-hosted, 2026-11-12, and its
  **Dreams** consolidation is a research preview that supports Fable 5.2). An SDK session inherits Claude Code's auto memory
  (`~/.claude/projects/<project>/memory/`) unless `env` sets `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, so
  a multi-tenant host turns it off and gives a memory folder it designs its own volume
  (`../../agent-design/references/memory-design.md`).
- **Production lessons from the research system** (2025-06-13). Agents are stateful and errors
  compound, so **resume from a checkpoint** where the error happened rather than restart; tell the
  agent a tool is failing and let it adapt; deploy with **rainbow deployments** — shift traffic
  gradually while old and new versions both run, so in-flight sessions finish on the code they
  started on; and keep **full tracing** of decisions and tool calls without reading conversation
  contents (`observability-otel.md`).
- **Unattended scheduled agents** (Martin, Avilla, 2026-10-08; a Managed Agents and `ant` CLI reference implementation, so the
  patterns transfer, not the tooling). Give each source its own **bookmark** (the newest item read) instead of a fixed time
  window, so a late run leaves no gap and an early one repeats nothing. "Report a failed read as unreadable, never as a quiet
  day", and keep that source's bookmark. Count an action as done only when the **destination confirms it** (check first whether
  today's post already exists), and move bookmarks and the ledger only after that, so a re-run is idempotent. Give the agent
  scoped, read-only credentials kept out of the sandbox (the article uses a vault; in the SDK, a host proxy that injects them) and
  cap each run's spend: the article's cap pauses a Managed Agents run, while `max_budget_usd` **ends** an SDK run with
  `error_max_budget_usd` (`cost-controls.md`). For a webhook- or timer-driven agent that never stops, Anthropic's always-on guide
  (Hu, 2026-11-13) routes every trigger into an inbox a run drains, with timers writing inbox events instead of starting runs
  (`../../agent-design/references/long-running-harness.md`).

## Provisioning

| Concern | Starting point |
|---|---|
| Runtime | Python 3.10+; both SDKs bundle a native Claude Code binary, so no separate Node.js is needed for the spawned CLI. **Claude Code 2.1.339+ on Linux** (bundled from SDK 0.2.193) needs a stack limit of 540 KB or more (macOS too) and may not start under `vm.overcommit_memory=2` or some `ulimit -d` limits below 7 GB (2.1.340 fixes the crash of x64 Linux containers on Apple-silicon Macs): start the CLI once in the real container before you ship it. With the Bash sandbox on, 2.1.345–2.1.346 run Linux's system `bwrap`/`socat` and keep Claude Code's own program read-only, so install or update Claude Code or the SDK outside the sandbox (`secure-deployment.md`) |
| Resources | **1 GiB RAM, 5 GiB disk, 1 CPU per agent** — a floor for a freshly started instance, not a ceiling. Memory grows with session length and tool activity (2.1.332 trimmed start-up memory for `-p` and SDK sessions) |
| Scaling | `agents per host = (host RAM − overhead) / per-session RAM ceiling`. Measure the ceiling by running a representative session to your target length and recording peak RSS |
| Network out | HTTPS to `api.anthropic.com`, or your provider's regional endpoint; plus whatever your MCP servers need. In production, route it through an egress proxy that allowlists domains, injects credentials and logs |
| Network in | an HTTP or WebSocket port on your application, behind a gateway that authenticates. The agent should receive pre-authenticated requests and never validate user tokens itself |
| Updates | the bundled CLI is pinned to the SDK package version, so updating the SDK is how you update the CLI. **Patch releases can include breaking changes** (hosting page, 2026-12-20): read the SDK and Claude Code changelogs before each update. Example: 0.2.194 bundles 2.1.347, where read-only Bash with shell syntax starts needing your permission and a set `CLAUDE_CONFIG_DIR` stops `~/.claude` instructions loading |

## Cost, in proportion

Token cost typically dominates container cost by an order of magnitude or more: a minimally provisioned container runs roughly $0.05/hour,
while one long agent session can spend dollars. Optimise the ceilings and the isolation before you optimise the instance type.

Two figures to date rather than quote. `max_budget_usd` is a **soft** cap: the running estimate can pass the value before the query stops,
so the instance budget needs headroom above it. And the cache-read price depends on which CLI the image carries: the list price for a Sonnet
5.5 cache read is **$0.10/Mtok**, which CLI 2.1.301 and 2.1.310 charged (measured 2026-10-17 and 2026-10-24), while the 2.1.294 bundled with
0.2.165 charged **$0.20/Mtok** (2026-10-11). Pin the SDK version in the image and record it beside any cost figure.

A host that embeds Claude Code and routes the model provider itself sets `CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST`: Claude Code then ignores
the provider, endpoint and credential variables in settings files and the model-selection keys in managed settings. Large requests are
gzip-compressed from 2.1.300 (`CLAUDE_CODE_GZIP_REQUEST_BODIES=0` for a proxy that cannot decompress). Compaction fixes worth a CLI floor
when a `SessionStore` resumes sessions across containers: 2.1.300 (resume after compaction lost messages), 2.1.304 and 2.1.310 (less memory
and a sooner first request on large compacted sessions), 2.1.311 (a standard-context request past 200K tokens compacts and continues).

**Bedrock, Vertex, Foundry and gateways (from the changelog).** From 2.1.311 Claude Code there loads model settings from a signed file on
downloads.claude.ai (`CLAUDE_CODE_MODEL_CATALOG=off` for an image without that egress); a model name it does not recognise gets the shorter
system prompt (`CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT=0` keeps the full one). **2.1.327–2.1.339:** `CLAUDE_STREAM_IDLE_TIMEOUT_MS` extends the
five-minute connection cap behind gateways, custom base URLs and cloud providers; **an SDK session on a third-party provider, or with
telemetry or feature flags off, ends the turn when it is closed with a question still open** (2.1.328); a gateway's
429 for a reached spend limit carries `error.details.error_code: spend_limit_reached`; `awsCredentialExport` gives up after 10 minutes;
after a server error on Vertex or Foundry `claude -p` uses the whole retry limit (2.1.339). **2.1.340–2.1.346:** `customHeadersHelper`
(settings) adds headers for a gateway that needs a short-lived token (`CLAUDE_CODE_CUSTOM_HEADERS_HELPER_TTL_MS`, five minutes); gateway
requests carry `cc_entrypoint` in `metadata.user_id` (`CLAUDE_CODE_ATTRIBUTION_HEADER=0` omits it); a command `timeout` over 10 minutes is
no longer cut short (2.1.346). **2.1.347–2.1.353:** gateway requests carry one more beta header (2.1.347; a proxy that refuses it with a 403
broke every message until 2.1.348); with `ANTHROPIC_AUTH_TOKEN` and a custom base URL, `x-api-key` is now set only by `ANTHROPIC_API_KEY`,
`apiKeyHelper` or a custom header (2.1.353: set one if the proxy answers 401); a turn whose model the gateway refuses moves to the previous
model, and `Switched to <fallback> because <model> is not available` can happen without a configured chain
(`CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK=1` fails instead; `../../agent-review/references/model-policy.md`); Opus 4.1 retirement
warnings. **Platform (2026-12-18):** the API's TLS certificates move to P-384 keys and TLS 1.3 will be required: a gateway or proxy on TLS
1.2 without P-384 should enable TLS 1.3 now, and pinned certificates need checking. **Release notes:** Sonnet 4.5 is retired everywhere
except Amazon Bedrock (`bedrock-runtime`), where the `sonnet` alias still resolves to it; Claude Managed Agents is in beta on Amazon Bedrock
(2026-12-01); a Terraform provider is in beta (2026-12-03); and Claude Enterprise **inference hooks** gained file checks in beta
(2026-12-04) — the server-side layer Anthropic's honeytokens post builds on, which an SDK host can only approximate with its own hooks
(`secure-deployment.md`); Managed Agents can call an OAuth-protected MCP server under their own identity with **workload authorization
grants** (beta on request, 2026-12-08). **2026-12-09:** Managed Agents custom tools take a permission policy (`auto`, the server checks each
call; `always_ask`), a self-hosted agent can be paused, and a session created with `async_tools: {"type": "enabled"}` (beta) keeps working
and answering while its tool calls run; it stays `running` meanwhile, so runtime is billed even while a call waits on you. The Agent SDK has
no such switch (`../../agent-design/references/tool-design.md`). An Enterprise Admin Console OTLP endpoint overrides the host's
OpenTelemetry variables (`observability-otel.md`).

**Claude Models on Google Cloud (Anthropic managed)** — a new provider page, read 2026-11-17 — is the Claude API run by Anthropic and
reached through your Google Cloud project, distinct from Google Cloud's Agent Platform. It needs Claude Code 2.1.307+ (any current SDK's
bundled CLI), Application Default Credentials or `GOOGLE_APPLICATION_CREDENTIALS` with the `roles/claude.user` role, and in the SDK's `env`:
`CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD=1`, `ANTHROPIC_GOOGLE_CLOUD_PROJECT`, `ANTHROPIC_GOOGLE_CLOUD_WORKSPACE_ID` (`wrkspc_…`), optionally
`ANTHROPIC_GOOGLE_CLOUD_LOCATION` (default `global`), `ANTHROPIC_GOOGLE_CLOUD_BASE_URL` for a gateway and
`CLAUDE_CODE_SKIP_ANTHROPIC_GOOGLE_CLOUD_AUTH=1` when the gateway attaches credentials. Defaults are Opus 5.5, Sonnet 5.5 and Haiku 4.5 (pin
`model` anyway); fast mode, Remote Control, cloud sessions, claude.ai connectors and server-managed settings are unavailable;
`allowedProviders` names it `"anthropicGoogleCloud"`.

**When agents are the main clients of your repository.** Anthropic's source-control team reports that agents and jobs became nearly all of
its monorepo's clients (merges grew more than tenfold in four months) and drew three lessons that carry over to any fleet of coding agents:
a merge queue behind a **global lock** does not scale, so invest in post-merge and pre-deploy automated testing instead; expose every
source-control query an agent needs (history, blame, file at a revision) as an **API**, so a job often needs no checkout at all; and expect
many short, always-online clients rather than a few long-lived ones. Its system is internal; the lessons are what to borrow.

## Known limitations worth planning around

- Local disk is the default for every kind of state, and it is not durable.
- A **background Bash command** in an unattended session can run far longer than a foreground one:
  default **1800000 ms**, ceiling **7200000 ms** (Claude Code **2.1.285+**), and
  `BASH_DEFAULT_TIMEOUT_MS`/`BASH_MAX_TIMEOUT_MS` above their defaults raise both; from 2.1.336
  `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` raises the background default in SDK and cloud sessions (changelog only). Size the
  container's lifetime and its token budget for that, not for the 600000 ms foreground cap.
- **Start-up and shutdown (2.1.335–2.1.336, changelog):** plugins downloaded on a first headless launch (`-p`, SDK) may load
  only at a later start, so bake them into the image; a SIGTERM'd `claude -p` keeps the running command's result; `-p` no
  longer waits 30 s at exit on an unreachable plugin registry; a message sent just before a stop is no longer lost from SDK
  sessions; long `-p` and SDK sessions use less memory.
- `permission_mode` left unset could start a headless session that fetches no feature flags in
  **`auto`** on 2.1.285–2.1.301, where broad allow rules are dropped; from 2.1.302 such runs "start
  in Manual mode" (`default`), where an unapproved call is denied. Pass it explicitly.
- A session pinned to a container dies with it unless a `SessionStore` is configured. From **2.1.316** shell commands are no
  longer left running on macOS and Linux when Claude Code exits by itself; on an older CLI, reap them with the container.
- **A full disk is now a failed run.** From **2.1.317** (and 2.1.330 when output went to a file) `claude -p` prints an
  error and exits 1 (text and json output) when a full disk or quota loses its
  transcript or `~/.claude.json` writes; before, it exited 0 (full NFS exports
  may still be missed). Treat exit 1 as a failure and size the state volume.
- **`~/.claude.json` on a shared or read-only volume.** From **2.1.318** unattended runs (`claude -p`, SDK apps) stop
  rewriting it when nothing in it changed, and a non-interactive launch no longer replaces one that is not valid JSON with
  defaults: a corrupted file now stops the job. The `errors` page (read 2026-11-05) says such a start "exits with code 1 each
  time until you repair the file"; so does a `-p` run whose organization settings cannot load.
- **A stored claude.ai sign-in ends on a date.** `claude auth status --text` (2.1.318+) prints `Sign-in
  ends: between <date> and <date>` — the login can end up to three days before the later one — and when
  the later date is under 10 days away a `claude -p` text run prints `Warning: this sign-in` on stderr
  (`authentication`, 2026-11-21; absent with an API key, measured 2026-11-21). From **2.1.330** an
  organization managed in the **Enterprise Admin Console** can be signed in with `claude auth login`,
  which applies the organization's settings and its cloud provider or gateway; managed
  `enforceAnthropicSignIn` (2.1.329) requires a claude.ai or Admin Console sign-in
  (`secure-deployment.md`). `claude -p` JSON carries `credential_expires_at` (2.1.318), and from 2.1.332
  `claude auth login` exits 1 when it can't save the login. Another reason a hosted agent runs on an API key.
- **A store resume keeps the OS login** (0.2.191+): the SDK sets `CLAUDE_SECURESTORAGE_CONFIG_DIR` unless you did, so the
  resumed CLI still finds a macOS keychain sign-in; the redacted `.credentials.json` copy stays for older CLIs (`c80cb8b`).
- **A cancelled close used to leave Claude Code running.** Up to 0.2.195 a raw asyncio cancellation of `disconnect()`/`close()`
  (`asyncio.wait_for`, a cancelled task) got past the SDK's shield and skipped stopping the CLI; from 0.2.196 (#1632) it is stopped
  anyway, the cancellation can take about 10 seconds, and a second cancel stops it at once (not measured here).
- `SessionStore` mirror writes are best-effort: when a batch cannot be
  delivered the SDK drops it, emits a `{"type": "system", "subtype":
  "mirror_error"}` message and continues. Alert on those if durability matters.

## Where to start

The hosting cookbook has deployable code for local Docker, Modal and Kubernetes. Choose a session pattern here, a deployment target there,
and run `deploy_check.py` before you build the image.

---

Sources: <https://code.claude.com/docs/en/agent-sdk/hosting> (the subprocess model, state on local disk, the four session patterns, provisioning, resources, network, scaling, cost, known
limitations), <https://code.claude.com/docs/en/agent-sdk/session-storage> (SessionStore, dual-write, `mirror_error`), <https://code.claude.com/docs/en/agent-sdk/sessions>,
<https://code.claude.com/docs/en/agent-sdk/quickstart> (the install note about the bundled binary), <https://code.claude.com/docs/en/agent-sdk/python#bash> (the background-command limit),
<https://code.claude.com/docs/en/permission-modes>, <https://platform.claude.com/docs/en/about-claude/models/overview> (cache-read percentages); `claude-agent-sdk` 0.2.200
`_internal/transport/subprocess_cli.py:501` (`_find_cli`, CLI discovery), `types.py:2725` (`cwd`), `:3090` (`session_store`), `:2685` (`max_budget_usd`), `:2654` (`permission_mode`);
<https://code.claude.com/docs/en/claude-models-on-google-cloud-anthropic-managed> (read 2026-11-17), <https://code.claude.com/docs/en/model-config> (that provider's defaults), the
`settings-reference` page (`allowedProviders`); <https://code.claude.com/docs/en/env-vars> (`CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST`), <https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md>
(2.1.300–2.1.346 as dated above); <https://code.claude.com/docs/en/settings-reference> and <https://code.claude.com/docs/en/env-vars> (2026-12-13, `customHeadersHelper` and its TTL);
<https://claude.com/resources/articles/async-tools> ("Keep agents working while they wait for tools", 2026-12-09, async tools on the Messages API and, in beta, in Managed Agents; a product update, no
Agent SDK mention); <https://platform.claude.com/docs/en/managed-agents/async-tools> (read 2026-12-13, the `async_tools` session setting), <https://platform.claude.com/docs/en/about-claude/pricing>
(read 2026-12-13, runtime while a session with async tools stays `running`), the platform release notes (2026-12-09, permission policies, pausing an agent);
<https://code.claude.com/docs/en/agent-sdk/hosting> ("Hosting the Agent SDK", 2026-11-28, per-tenant `SessionStore` storage); <https://claude.com/resources/articles/building-always-on-agents>
("Building always-on agents", 2026-11-13, the inbox pattern); <https://code.claude.com/docs/en/authentication> ("Authentication", 2026-11-21, `Sign-in ends`, the `-p` warning, Enterprise Admin
Console sign-in), <https://code.claude.com/docs/en/settings-reference> ("All settings", 2026-11-21, `enforceAnthropicSignIn`); <https://www.anthropic.com/research/managed-agents> ("Scaling Managed
Agents with stable interfaces", 2026-04-08, session log outside the context window, stateless harness, sandbox as a tool, credentials outside the sandbox, lazy provisioning);
<https://www.anthropic.com/research/multi-agent-research-system> ("How we built our multi-agent research system", 2025-06-13, resume from checkpoints, rainbow deployments, tracing without contents);
<https://www.anthropic.com/research/redesigning-source-control> ("Redesigning source control at Anthropic", 2026-10-13, agents as the main repository clients, post-merge testing over global locks,
source-control queries as APIs); Claude Code `CHANGELOG.md` 2.1.316 (shell commands on self-exit), 2.1.317 (`-p` exit 1 on lost writes) and 2.1.318 (`~/.claude.json` handling, sign-in expiry);
<https://code.claude.com/docs/en/errors> (`claude -p` exit 1 on a broken `~/.claude.json` or unloaded organization settings); <https://claude.dev/blog/building-effective-agent-automations/>
("Building effective agent automations", 2026-10-08, per-source bookmarks, failed reads, destination-confirmed completion, scoped read-only credentials, a per-run budget cap);
<https://www.anthropic.com/research/components-of-agent-memory> ("The components of agent memory", 2026-11-06, notes as predictions, a small injected top layer, consolidation; Managed Agents
experiments); <https://code.claude.com/docs/en/agent-sdk/claude-code-features> (auto memory in SDK sessions), <https://code.claude.com/docs/en/memory> ("How Claude remembers your project",
2026-12-08, the filesystem root is skipped); <https://claude.dev/blog/claude-code-in-the-cloud/> ("Claude Code in the cloud: a field guide to cloud sessions", 2026-10-06, a disposable VM per task,
network levels, a hostname-logging egress proxy). The $0.20/Mtok cache-read price of the bundled CLI 2.1.294 was measured by this plugin on 2026-10-11, the $0.10/Mtok of 2.1.301 on 2026-10-17 and of
2.1.310 on 2026-10-24. <https://platform.claude.com/docs/en/release-notes/overview> (2026-12-08: workload authorization grants; 2026-12-05: the 2026-12-03 Terraform provider and 2026-12-04
inference-hook file checks; 2026-12-01: Managed Agents on Bedrock, the 2026-11-30 Sonnet 4.5 retirement; 2026-11-12: self-hosted Managed Agents, Dreams on Fable 5.2).
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs. Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs
(<https://code.claude.com/docs/en/agent-sdk/hosting> 2026-12-20, patch releases can break; the 2.1.347–2.1.353 changelog; <https://github.com/anthropics/claude-agent-sdk-python/commit/c3ed7cf>
(cancelled close, v0.2.196, read 2026-12-20); the platform release notes, 2026-12-18, P-384 and TLS 1.3).
