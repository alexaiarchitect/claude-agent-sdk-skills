# Glossary

What a word means in this plugin. Where the SDK uses the same word, the SDK's meaning is given first.

- **Agent** — a Python program that builds `ClaudeAgentOptions` and runs a session with `query()` or
  `ClaudeSDKClient`. Not a `.claude/agents/*.md` file; those are Claude Code subagents.
- **Entry point** — the function the runner calls to obtain options: `agent:build_options` by convention, or any
  `module:function`.
- **Case** — one directory under `evals/` with a `prompt.md` (frontmatter and the first user prompt) and `graders/`. A
  case is a specification of one behaviour; it is never edited to make a run pass.
- **Category** — `happy`, `edge`, `adversarial`, `memory`, `regression`; the coverage matrix counts cases per category
  and per tool.
- **Grader** — one file under `graders/`, one assertion. Free graders are deterministic (`regex`, `tool_used`,
  `tool_order`, `file_exists`, `trajectory`, `structured_output`, `budget`, `hook_event`, `final_text`, `no_tool`,
  `terminal`); the `llm` grader asks a judge.
- **Tier** — a named grader set with runs and a threshold in `eval_config.json` (`pr`: free graders, one run;
  `nightly`: judges, repeated runs). Also the cost tier of an option: `free`, `run`, `judge`.
- **Run** — one execution of one case: one SDK session, one trace, one result.
- **Trace** — `*.trace.jsonl`, the normalized event stream of a run (init, user, assistant text, tool use, tool
  result, hook, rate limit, result). A Claude Code session file can be imported into the same shape.
- **Result** — `<case>.result.json`: per-run grader verdicts, the SDK's result fields, cost basis. `aggregate.json`
  totals a whole run of the suite.
- **Status** — `PASSED`, `FAILED`, `NOT_EVALUATED` (a grader could not run: judge unreachable, usage limit, imported
  session without cost), `INFORMATIONAL` (a budget grader marked `informational`).
- **Trajectory** — the ordered list of tool calls in a run. `EXACT` forbids extras, `IN_ORDER` allows extras between
  expected calls, `ANY_ORDER` ignores order; a refusal case needs `EXACT` or `no_tool` to fail on a forbidden call.
- **Golden trace** — a run whose trajectory was reviewed and turned into a `trajectory` grader; it pins the behaviour
  the author accepted.
- **First divergence** — the earliest point where a failing run's trajectory departs from the expected one; everything
  after it is usually a consequence.
- **Quadrant** — right trajectory / right answer, right / wrong, wrong / right, wrong / wrong. The third one (wrong
  path, right answer) is the one that hides until a tool changes.
- **pass@k** — the probability at least one of `k` runs passes; **pass^k** the probability all `k` pass. Reliability
  is measured from repeated runs, never from one.
- **Judge** — an `llm` grader's model call, made through the SDK with the configured judge model, `samples` votes,
  majority verdict.
- **Cost basis** — what a run is paid with: `api_key`, `subscription` (login or OAuth token), `provider`. On a
  subscription, USD figures are estimates and the binding limit is plan usage.
- **Usage limit** vs **rate limit** — a plan quota that resets on a schedule vs an HTTP 429 from the API. Both become
  `NOT_EVALUATED`, never `FAILED`.
- **Runner copy** — the `agent_sdk_evals` package this plugin copies into `evals/runner/`, stamped with `VERSION` and
  `MANIFEST.sha256`.
- **Mock** — an in-process MCP server the runner builds from `evals/mocks/<server>/<tool>.md` to stand in for a real
  one.
- **Persona** — a simulated user: behaviour instructions plus violation rubrics that judge the simulator, not the
  agent.
- **Fault** — an error, latency or altered input a hook injects into a tool call with a per-tool probability.
- **Hook** — an async callback the SDK runs at a lifecycle point (`PreToolUse`, `PostToolUse`, `Stop`, ...), returning
  a dict whose `hookSpecificOutput` names the event. A **guard** is a hook that denies, asks or blocks; an
  **observer** only logs or adds context.
- **Fail open / fail closed (hooks)** — what happens when a hook callback raises, returns `None` or returns a value
  the CLI rejects. By default it **fails open**: the failure counts as no decision and the call goes ahead, with an
  informational `hook_callback_failed` system message. `on_failure="block"` on the `HookMatcher` (claude-agent-sdk
  0.2.177+, Claude Code 2.1.317+) makes it **fail closed**: the action is refused (`HOK011`). Settings-file hooks have
  the same switch as `"onFailure": "block"`.
- **`setting_sources`** — which of Claude Code's settings tiers the SDK loads (`user`, `project`, `local`). Omitted,
  all three load, like the CLI; `[]` runs isolated, which is what evals and CI want.
- **Structured output** — a JSON-schema `output_format` the SDK enforces on the final answer; it lands on
  `ResultMessage.structured_output`.
- **Terminal reason** — why a run ended: completed, `max_turns`, `max_budget_usd`, an API error, an abort. A deferred
  tool gives the result a `stop_reason` of `tool_deferred`, which is a stopped turn rather than a refusal.
- **Stop reason** — read it before `is_error`. On `subtype: success`, `is_error` is `True` for a refusal
  (`stop_reason: refusal`), a deferred tool gone on resume (`tool_deferred_unavailable`) and an error reported in
  place of a model response (any other value); only the last is an API error.
- **Fork (subagent)** — a subagent that copies the conversation so far (`subagent_type: "fork"`), on by default from
  Claude Code 2.1.302 with nothing configured; deny it with `Agent(fork)`, turn it off with
  `CLAUDE_CODE_FORK_SUBAGENT=0`, which from 2.1.328 leaves a subagent waiting for its own subagents (in `-p` and SDK
  runs a nested one runs in the background only when its definition sets `background`). Not the same as
  `fork_session()`.
- **Cost basis** — which price list a cost figure came from: `list`, `managed` (an organisation's negotiated rate) or
  `unknown`, reported per model in `ResultMessage.model_usage[*].costBasis` (Claude Code 2.1.246+, read it with
  `.get()`). Two figures with different bases are not comparable.
- **Soft cap** — `max_budget_usd` and `--max-cost-usd`. They compare against a running client-side estimate, which can
  pass the value before the run stops, so they need headroom rather than exactness.
- **`fork_session()`** — the module-level function that copies a transcript into a new session (optionally up to one
  message). Distinct from the `fork_session: bool` option, which forks on resume; a fork keeps no file checkpoints
  from before it. From 0.2.195 it keeps messages holding U+2028, U+2029 or U+0085, and from 0.2.198 a fork of a compacted
  session keeps what the compaction kept; earlier forks are not repaired.
- **Mod** — a TypeScript plugin class Claude Code gained in 2.1.292, whose `tool.check` handler answers after the
  permission rules and hooks. Out of scope for these skills except as the seventh step of the permission model.
- **Unset permission mode** — not the same as `"default"`. The CLI resolves it, and on CLI 2.1.285–2.1.301 a headless
  session that fetches no feature flags lands in `auto`, where broad allow rules are dropped; 2.1.302 starts it in
  `default` (`OPT013`).
- **Context engineering** — choosing which tokens reach the model each turn (prompt, tools, retrieved data, history),
  treating the window as a finite budget: compaction, notes kept outside the window, data loaded on demand.
  `/agent-sdk:agent-design` reviews it.
- **Progressive disclosure** — showing the model a short description first and the full content only when it is
  needed: a skill's name and description up front, its body on use; tool search loading tool definitions on demand.
- **Fold (subagents)** — merging a subagent back into the main loop as skills and tools, one at a time, keeping it a
  subagent only when the folded version scores worse on the evals.
- **Harness** (design sense) — everything around the model that runs the loop: options, tools, hooks, permissions,
  compaction, the files a long run reads and writes between sessions. In this plugin's file names it also means the
  wiring `/agent-sdk:agent-harness` checks.
- **Message thread** — a Messages API (Claude Platform) beta: the first request starts a thread with the whole
  conversation, later ones send only the new messages plus the previous response's id; a thread expires 5 minutes
  after its last request. Same billed tokens, lower time to first token. A platform fact: nothing documents the Agent
  SDK using or exposing it.
- **Tool Search Tool** — the API tool that lets Claude load deferred tool definitions on demand. In the Agent SDK,
  tool search is on by default and defers MCP schemas itself (`ENABLE_TOOL_SEARCH`); a `ToolSearch` call in a trace is
  that mechanism, and the runner treats it as synthetic.
- **Mirrored lean (deferral)** — two simulated users on the same task stating opposite leans; if the agent's
  recommendation flips with the lean both times, it defers rather than judges. `/agent-sdk:eval-simulation` builds the
  pair (`gen_persona.py --lean`).
- **Agentic AI Foundation (AAIF)** — the Linux Foundation body that, since 2026-10-22, governs the base Agent Skills
  open standard (and MCP). The `SKILL.md` folder format is unchanged; Claude Code's own skill extensions are not part
  of the donated spec.
- **Hillclimbing** — improving an agent against an eval by repeated small edits, each kept or reverted on the score.
  It needs one attributable surface per change and a held-out set, or it overfits (`/agent-sdk:eval-analyze`).
- **Held-out (test) set** — cases the person or agent tuning never reads; a change is kept only when it improves these
  as well as the cases it tuned on. The runner has no split field: it is a convention of which cases you read.
- **Destination-confirmed completion** — counting an action (a post, a write to another system) as done only when the
  destination confirms it, and moving bookmarks or ledgers only after that, so a re-run of a scheduled agent is
  idempotent (`/agent-sdk:agent-design`, `long-running-harness.md`).
- **Memory note** — a file an agent writes for a later session, as a prediction of what that session will need; not a
  transcript, not compaction, not in-context learning (`/agent-sdk:agent-design`, `memory-design.md`).
- **Consolidation ("dreaming")** — an offline pass between sessions that corrects notes against transcripts, builds
  linked representations, promotes notes to the top file, focuses memory on a goal and fills gaps one session left.
- **Salience** — whether something is worth remembering: keep what the environment will not tell you again (plans,
  tested rules, decisions), skip what can be re-read.
- **Prompt-cache prefix** — the fixed start of each request (system prompt, tools, then earlier turns) that the cache
  matches; changing it mid-session makes every later turn pay full input price
  (`agent-deploy/references/cost-controls.md`).
- **Effort** — `ClaudeAgentOptions.effort` (`low` … `max`): how much the model spends on verification and edge cases;
  the SDK side of Claude Code's `/effort`. Hold it fixed across compared eval runs.
- **Legacy model** — a model the models overview lists under "older models" while it stays available with no
  deprecation date (Fable 5.1 since 2026-11-09). This plugin keeps it `current`; only a committed retirement date
  makes a model `deprecated`.
- **Approval surface** — whatever can answer a permission prompt: a person, `can_use_tool`, `--permission-prompt-tool`
  or a `PermissionRequest` hook. `permissions.denyInsteadOfPrompting` denies a call when a session has none ("no
  approval surface in this session").
- **Prefix check** — the Messages API rule that a request carrying a Fable 5.2 thinking block must leave everything
  before it unchanged, or get a 400. Claude Code, Managed Agents and the Agent SDK build requests that pass it; only
  code that assembles requests itself must care.
- **App label (`client_app`)** — the 50th `ClaudeAgentOptions` field (0.2.181+): a header-safe `name/version` the
  subprocess sends on API requests via `CLAUDE_AGENT_SDK_CLIENT_APP`.
- **Response** vs **turn** — in streaming input, a response is what Claude produces up to the next `ResultMessage`;
  one response can answer several messages you sent (one sent during tool calls is answered with the earlier one), so
  a prompt is not always one turn.
- **Injected turn** — a turn the session starts on its own (a background-task notification, a scheduled prompt, a
  relayed message); its result's `origin` is not yours, yet it can answer a prompt you sent.
- **User message uuid** — the `uuid` you put on a user-message dict; claude-agent-sdk 0.2.183+ reports it back as
  `user_message_uuid`/`user_message_uuids` on the result that took it in (plain strings have none).
- **Claude Models on Google Cloud (Anthropic managed)** — the Claude API run by Anthropic, reached through a Google
  Cloud project (`CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD=1`); not Google Cloud's Agent Platform.
- **Observe mode** — a gate that logs what it would have blocked without blocking; review the false positives, then
  enforce (`eval-ci/references/tiered-pipeline.md`).
- **Differential test** — run the old and the new system on the same inputs and compare normalised output; the old
  system is the oracle (`eval-criteria/references/grader-catalog.md`).
- **Size-matched control set** — changes of similar size that stayed clean, scored beside the bad ones so a checker
  that flags everything loses (`eval-analyze/references/reliability.md`).
- **No decision** — what a `PreToolUse` callback that returns `{}` gives: the normal permission flow (rules, mode,
  `can_use_tool`) decides; `{}` never approves a call (`agent-harness/references/hooks-catalog.md`).
- **Lists merge** — permission rules and most other lists passed in `allowed_tools` or `settings` add to those in the
  loaded settings files; most single values in `settings` override them
  (`agent-harness/references/context-and-settings.md`).
- **Chaos loop** — a long-running agent session that breaks a staging copy of a service on purpose from a written
  scenario menu, reads the telemetry and fixes what fails while written invariants must keep holding; the Claude Docs
  team's Claude Code practice (article #46; `eval-simulation/references/fault-injection.md`).
- **Goal drift** — an agent losing track of its objective over many turns and compactions in one long context;
  countered by separate narrow-goal contexts (article #34) and by invariants written down before the loop starts
  (article #46; `agent-design/references/agent-loop.md`).
- **PreSkillShellCommand** — a Claude Code hook event (2.1.332) that runs before a skill's injected `` !`cmd` `` shell
  line and can only block it; defined in settings files or plugins, **not** a Python `HookEvent`
  (`agent-harness/references/hooks-catalog.md`).
- **MCP skill** — a skill a server ships beside its tools, named `<server>:<skill>` (Claude Code 2.1.331+, generally available from 2.1.353);
  not supported in the Agent SDK or `claude -p` (`agent-harness/references/mcp-patterns.md`).
- **Web-fetch subagent** — Claude Code's built-in `web-fetch` helper: when the helper is enabled (a flag, not a CLI
  version), the main conversation has no `WebFetch` tool and reads pages through it (`agent-harness/references/subagent-design.md`).
- **Always-on agent, inbox** — an agent that runs indefinitely on events: every trigger lands in an inbox that is the
  source of truth, one worker drains it per run, timers write inbox events, and an outbox decides what to send
  (article #48; the SDK mapping is ours, `agent-design/references/long-running-harness.md`).
- **Fingerprint (diff)** — a shape-only summary of where two versions' outputs first differ (step, piece, first
  differing byte, lengths), used to group failures when one recorded model output is replayed into both (article #47;
  `eval-criteria/references/grader-catalog.md`, `eval-run/references/replay.md`).
- **`keep_alive` line** — a stream-json line type Claude Code 2.1.333 can emit in SDK sessions (changelog only); SDK 0.2.189
  skips unknown types, and a trace reader should too.
- **Countdown (auto mode)** — after three auto-mode blocks in a row an interactive terminal session waits two minutes for an
  answer before blocking (`agent-harness/references/permission-model.md`); not an SDK-run behaviour.
- **Attribution project** — the claude.ai Project a session's usage is reported under (`attributionProject`, 2.1.305+;
  `eval-ci/references/subscription-and-secrets.md`).
- **Retired model** — one Anthropic no longer serves; Sonnet 4.5 since 2026-11-30, except on Amazon Bedrock (`AGT012`).
  Not the same as deprecated: `claude-mythos-preview` is deprecated since 2026-06-09 with no retirement date yet (`AGT011`).
- **Unchecked action** — one auto mode could not check; from 2.1.337 a `-p`/SDK run with one ends `success` with `is_error:
  true` (`CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` opts out). A `dontAsk` denial is not one (measured 2026-12-05).
- **`Interrupt` (hook event)** — a 2.1.335+ event for a turn an interrupt ended; a TypeScript SDK callback and a settings or
  plugin hook, not a Python `HookEvent` (`HOK020`; hooks page, 2026-12-13).
- **Harness pruning** — removing instructions, reviews, roles or limits that patched an older model, one at a time and
  measured against evals (article #61; `agent-design/references/harness-pruning.md`).
- **Deferred call (resume)** — a tool call a `PreToolUse` hook paused with `"defer"`. On SDK 0.2.190 a resume could run it
  before the hooks were registered; 0.2.191 fixed that for the bundled CLI (`agent-harness/references/hooks-catalog.md`).
- **Canary string (honeytoken)** — a random string planted where an agent has no business looking, with a hook that halts the
  run when one appears in a tool result (adapted; `agent-deploy/references/secure-deployment.md`).
- **Mode switch (`set_permission_mode()`)** — changing the permission mode mid-session on a `ClaudeSDKClient`. From 0.2.195 it
  returns the mode in effect (`{"mode": ...}`, or `None`), which can differ from the one asked for, and raises when Claude Code
  refuses the mode (`agent-harness/references/permission-model.md`).
- **Background-agent wait (`wait_for_background_agents`)** — the 0.2.194 option that keeps `receive_response()` reading until Claude
  Code is idle, so one call can yield several results; keep the last nonzero `total_cost_usd` (`agent-harness/references/subagent-design.md`).
- **Unchecked-call question (`ask_when_auto_mode_cannot_check`)** — the 0.2.194 option that sends calls auto mode cannot check to
  `can_use_tool` (`ToolPermissionContext.auto_mode_unchecked`) instead of denying them; only when a person answers.
- **Conversation reset** — a `ConversationResetMessage` (after `/clear`): the next `ResultMessage` carries the new `session_id`.


Sources: this plugin; SDK terms from `https://code.claude.com/docs/en/agent-sdk/python` (`fork_session`, `costBasis`, `ResultMessage.is_error`),
`https://code.claude.com/docs/en/agent-sdk/subagents` (forked subagents) and `https://code.claude.com/docs/en/agent-sdk/agent-loop` (the budget headroom note);
`https://code.claude.com/docs/en/permission-modes` and `https://code.claude.com/docs/en/permissions` (the unset mode, mods). Re-read 2026-10-11, 2026-10-24 and 2026-11-08. The
2.1.302 unset-mode rule is stated at <https://code.claude.com/docs/en/permission-modes#which-mode-a-non-interactive-run-starts-in> (and in the CHANGELOG). The four design terms
follow <https://www.anthropic.com/research/effective-context-engineering-for-ai-agents> ("Effective context engineering for AI agents", 2025-09-29, context engineering),
<https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills> ("Equipping agents with Agent Skills", 2025-10-16, progressive disclosure),
<https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop> ("Building agents: When to fold subagents into your main agent loop",
2026-10-22, folding) and <https://www.anthropic.com/research/effective-harnesses-for-long-running-agents> ("Effective harnesses for long-running agents", 2025-11-26, the harness).
The four 2026-11-02 terms follow <https://claude.com/resources/articles/message-threads> ("Make long-running agents faster with message threads", 2026-11-02, message threads) and
`https://platform.claude.com/docs/en/build-with-claude/message-threads` (expiry, beta status); <https://www.anthropic.com/research/advanced-tool-use> ("Introducing advanced tool
use for Claude", 2025-11-24, the Tool Search Tool) and `https://code.claude.com/docs/en/agent-sdk/tool-search` (on by default);
<https://www.anthropic.com/research/agents-judgment-calls> ("How AI agents shape experts' judgment calls", 2026-10-27, deferral measured by randomising the lean; the mirrored pair
is this plugin's adaptation); <https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation> ("Donating Agent Skills to the Agentic AI Foundation", 2026-10-22,
the AAIF) and `https://code.claude.com/docs/en/skills` (Claude Code's extensions). Fail open / fail closed per
`https://code.claude.com/docs/en/agent-sdk/hooks#block-the-action-when-a-callback-fails` and `https://code.claude.com/docs/en/hooks` (`onFailure`). The three 2026-11-05 terms
follow <https://claude.dev/blog/automating-eval-design-and-hillclimbing/> ("Automating eval design and hillclimbing with Claude", 2026-09-28, hillclimbing and the held-out test
set) and <https://claude.dev/blog/building-effective-agent-automations/> ("Building effective agent automations", 2026-10-08, destination-confirmed completion). The five 2026-11-08
terms follow <https://www.anthropic.com/research/components-of-agent-memory> ("The components of agent memory", 2026-11-06, memory note, consolidation, salience; Managed Agents
experiments), <https://claude.dev/blog/lessons-from-building-claude-code-prompt-caching-is-everything/> ("Lessons from building Claude Code: Prompt caching is everything",
2026-04-30, the cache prefix) and <https://claude.dev/blog/spending-your-effort/> ("Using Claude Code: Spending your effort", 2026-09-25, effort); `effort` per
`https://code.claude.com/docs/en/agent-sdk/python`. The 2026-11-17 terms follow `https://code.claude.com/docs/en/agent-sdk/streaming-vs-single-mode` (response, messages sent
mid-response), the claude-agent-sdk 0.2.183+ `MessageOrigin` and `ResultMessage` docstrings (injected turn, user message uuid),
`https://code.claude.com/docs/en/claude-models-on-google-cloud-anthropic-managed`, and <https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/> ("How the
Claude Code team thinks about verification", 2026-11-16, observe mode, differential tests, size-matched controls; the Claude Code team's practice). The 2026-11-21 terms follow
`https://code.claude.com/docs/en/agent-sdk/hooks` ("Intercept and control agent behavior with hooks", 2026-11-21, no decision),
`https://code.claude.com/docs/en/agent-sdk/configuration` ("Configure your agent", 2026-11-21, lists merge), `https://code.claude.com/docs/en/sub-agents` ("Create custom
subagents", 2026-11-21, the nested-subagent wait), <https://claude.dev/blog/chaos-loop-claude-docs-launch/> ("Using a "chaos loop" to harden the Claude Docs launch: 60 server
errors across billions of requests", 2026-11-17, chaos loop, goal drift across compactions; the Claude Docs team's Claude Code practice) and
<https://claude.dev/blog/a-harness-for-every-task-dynamic-workflows-in-claude-code/> ("A harness for every task: dynamic workflows in Claude Code", 2026-06-02, goal drift in one
long context). The 2026-11-28 terms follow `https://code.claude.com/docs/en/hooks` (2026-11-28, `PreSkillShellCommand`), `https://code.claude.com/docs/en/mcp` (2026-11-28, MCP
skills), `https://code.claude.com/docs/en/sub-agents` (2026-11-28, `web-fetch`), <https://claude.com/resources/articles/building-always-on-agents> ("Building always-on agents",
2026-11-13, inbox, timers, outbox; Anthropic's architecture guidance) and <https://www.anthropic.com/research/migrating-api-to-rust> ("Migrating our Messages API to Rust",
2026-11-25, replay into both versions and shape-only fingerprints; Anthropic's engineering practice). The 2026-12-01 terms follow the 2.1.333 changelog (`keep_alive`),
`https://code.claude.com/docs/en/permission-modes` ("Choose a permission mode", 2026-12-01, the countdown), `https://code.claude.com/docs/en/settings-reference` (2026-12-01,
`attributionProject`) and `https://platform.claude.com/docs/en/about-claude/model-deprecations` (2026-12-01, Sonnet 4.5). The 2026-12-05 terms follow the deprecations page
(2026-12-05, `claude-mythos-preview`), `https://code.claude.com/docs/en/env-vars` (2026-12-05, the unchecked-actions variable), the hooks page (2026-12-13, `Interrupt`) and
<https://www.anthropic.com/research/honeytokens> ("Containing AI agents with honeytokens", 2026-12-03, canary strings that halt an agent when read; an Enterprise inference-hooks
pattern, adapted here to SDK hooks). The 2026-12-08 terms follow <https://claude.dev/blog/unhobbling-agent-harnesses/> ("Unhobbling agent harnesses", 2026-12-08, removing structure
a newer model no longer needs), the sdk commit `57b4e4b` (in v0.2.191) and this plugin's deferred-resume measurements of 2026-12-08 and 2026-12-13.
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
Re-read 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs.
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs.
Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs (the 0.2.194–0.2.198 SDK source and CHANGELOG for the new terms).
