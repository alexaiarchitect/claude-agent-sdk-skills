# Cost controls for a hosted agent

## The shape of the bill

Token cost dominates infrastructure cost by an order of magnitude or more. A minimally provisioned container is roughly $0.05/hour; one long
agent session can spend dollars. So the controls that matter are the ones on the loop, not the ones on the instance.

Four of them, in the order they bite.

## 1. `max_turns`

The turn ceiling. Size it as the docs say: count each turn with tool calls, plus one for the final text-only response — without that extra
turn the run ends with `error_max_turns` and no final response (measured 2026-10-29: `max_turns=1` with one tool call needed gave no answer
at all). Two more things to know:

- it is **not** a hard stop on assistant turns. Measured: `max_turns=1` produced `num_turns=2`, `subtype="success"` — a
  synthetic `StructuredOutput` round-trip counted as a turn without tripping the limit.
- so assert the limit *fired* with `terminal_reason == "max_turns"` or `subtype == "error_max_turns"`, never with
  `num_turns <= max_turns`.

For an ephemeral container it is also what makes the container exit rather than loop.

**Effort is a cost lever too.** Thinking tokens bill as output. Set `effort` per agent, or `CLAUDE_CODE_EFFORT_LEVEL` in `env`, which
outranks the option; with nothing set, Opus 5.5, Sonnet 5.5 and Haiku 5.5 run at `medium` in Claude Code
(`agent-harness/references/context-and-settings.md` has the order). Anthropic's notes on Claude Code's `/effort` (Shihipar, 2026-09-25;
`effort` is the SDK side of it) find that higher effort mostly buys verification and edge-case testing: it pays on tasks with many hidden
edge cases and does not fix a wrong approach, and with a detailed spec outputs converge across levels. So raise effort for the checking
step, not for every turn.

**Price the task, not the token.** Osmani's breakdown of Claude Code costs on Opus 5.5 (2026-09-25; its prices are a snapshot, not repeated
here) puts a task's cost at turns × resent context (mostly cache reads) plus output, thinking included: "A turn costs more than the tokens
it adds, because it resends everything before it." Fewer turns is the cheapest saving, so give the agent a way to check its own work (a
test, a build); raise `effort` before moving to a bigger `model`, and do not carry an effort level across models, since levels mean
different amounts of thinking per model (the Sonnet 5.5 guide of 2026-09-28 says the same: re-run the effort sweep); put search and
log-reading subagents on a smaller `agents[*].model`. Measure on your own task: run it per setting and compare `num_turns`, output tokens,
cache-read share and `total_cost_usd`.

## 2. `max_budget_usd`

The spend ceiling, and the only one that bounds a subagent tree. It counts the call's own spend, subagent requests included, and totals
restored from a resumed session do not count. At the cap Claude Code does three things: refuses to spawn more subagents (`Budget limit
reached`), stops background subagents still running, and ends the turn that reached the cap with `subtype="error_max_budget_usd"` (the docs'
per-turn wording, 2026-12-05).

It is a **soft cap.** The figure it compares against is the running client-side estimate, and that estimate can pass the value before the
query stops — the docs say so in as many words and tell you to leave headroom. Treat `max_budget_usd` as the point at which the run is wound
up, not as a figure the bill cannot exceed: set it above what you can afford to spend, not equal to it. For a scheduled agent, start the cap
at three to five times a normal run's cost and tighten it from real runs (Martin, Avilla, 2026-10-08, about Managed Agents, where the cap
pauses a run); in the SDK the run ends, so a cap set too low reads as a short, quiet result.

Caveat that matters for reporting: `total_cost_usd` is a **client-side estimate** from a bundled price table, unless an administrator's
`modelPricing` table (managed settings; 2.1.334 adds `cacheWrite5m`, `cacheWrite1h` and `longPrompt` keys) is in effect; for authoritative
billing the cost-tracking page now points to `costs#manage-costs-for-your-organization` (docs read 2026-11-04), and says not to bill end
users from these fields. On a subscription it is an API-equivalent figure, not a bill — the real ceiling there is the plan's usage limits;
Claude Code's own `/cost` line now says `Estimated cost` (`costs`, 2026-11-28). Each `model_usage` row also carries `costBasis` — `list`
(the public price list), `managed` (a `modelPricing` table) or `unknown`, needing Claude Code **2.1.246+**. It is not on the 0.2.200
`ModelUsage` TypedDict, so read it with `.get()`; measured 2026-10-11 on an API key it was `"list"` on every row. A cost figure reported
without its basis is not comparable between two accounts. The Python page (2026-12-13) now says only that **some** helper calls outside the
query pipeline, such as token counting, are left out of `model_usage` (it no longer names the permission classifier), and from 2.1.345 a
message flagged as cryptanalysis switches model on its own, and Claude Code can switch to a model it picks when the provider
refuses the session's model (`model-config`, read 2026-12-20; 2.1.285+; `Switched to <fallback> because <model> is not available`; `CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK=1` fails
instead), so a row can name a model nobody chose (`agent-review/references/model-policy.md`). **One call, several results** (cost-tracking
page, 2026-12-20): in single-message mode background work still running after the final turn can add a further result, and with
`wait_for_background_agents` a `ClaudeSDKClient` read can too. `total_cost_usd` and `model_usage` are running totals for the call, so keep
the **last nonzero** value and never sum results; `usage.output_tokens` is per turn, so sum it. If Claude Code stops background subagents at
its wait cap (stderr `Background tasks still running`), the last result can leave out what they spent.

And it is **cumulative per session**, not per turn. Measured across two turns of one `ClaudeSDKClient` session: `0.004991` then `0.0061734`.
To get a per-turn figure, diff consecutive `ResultMessage`s; to get a session figure, take the last one. Summing them double-counts.

## 3. Subagent caps

Claude decides when to spawn a subagent and how many, and a subagent can spawn its own. Three limits, two of them environment variables:

| Limit | Set with | Default | At the limit |
|---|---|---|---|
| depth | `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` in `env` | 3 layers (`1` stops your subagents spawning any) | the bottom layer does the work itself |
| concurrency | `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` in `env` | at least 20 at once per the docs (2026-12-20); 64 (32 on a machine with at most 4 GB of memory) per the 2.1.349 changelog: the sources disagree | refuses to spawn; Claude receives `Concurrent subagent limit reached` as the tool result |
| spend | `max_budget_usd` | none | as above |

In Python, `env` merges into the inherited environment. Opus 5 delegates more readily than earlier models, so these matter most on Opus runs
(`HST012`); `CLAUDE_CODE_SUBAGENT_EFFORT` sets the default effort subagents run at when nothing nearer names one
(`agent-harness/references/subagent-design.md`). A long supervised loop is priced by its iterations times its sub-agents: the Claude Docs
team, running a Claude Code session as a "chaos loop" coordinator for about two weeks with around 11 sub-agents at a time, put its inference
at roughly $125,000 at Fable 5.2 list price and estimated, without running it, $3,000–10,000 for a two-week push on a small stack (Nair,
2026-11-17; their Claude Code practice, not an SDK figure).

## 4. Cache TTL

Prompt caching is automatic; you do not configure it. `usage` reports it as two fields: `cache_creation_input_tokens` (charged above
standard input) and `cache_read_input_tokens` (charged below). Measured on 2.1.332 (2026-11-28), the Python `ResultMessage.usage` also
carries `cache_creation` with `ephemeral_5m_input_tokens` and `ephemeral_1h_input_tokens` (`model_usage` rows:
`cacheCreationEphemeral5mInputTokens`/`…1h…`; only the TS reference documents them): that split is how to check which TTL your writes
actually got.

The lever is the TTL. Your own turns default to a **5-minute** TTL when you authenticate with an API key or run on a cloud provider. A
workload of many short sessions against the same system prompt, more than five minutes apart, pays full input price every time.

- `ENABLE_PROMPT_CACHING_1H=1` requests a 1-hour TTL on cache writes in both buckets; 1-hour writes cost more, so it
  pays only when the gaps really are longer than five minutes. Per bucket instead: `CLAUDE_CODE_PROMPT_CACHE_TTL` (your
  turns) and `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL` (everything else), each `5m` or `1h`, both over the first.
- On a Claude subscription within the plan's included usage your own turns get the 1-hour TTL without setting anything;
  it drops to 5 minutes on usage credits (`promptCacheTtl: "1h"` keeps it). The costs page now links to the
  prompt-caching page for "which lifetime your requests get": read that page, not a remembered number.

**The cache-read price moved, and which price you see depends on the CLI.** The pricing page (2026-12-20) gives a cache read as "0.025x to
0.1x" of base input: 0.1x by default, **0.05x on Opus 5.5 and Sonnet 5.5** (**$0.10/Mtok** for Sonnet 5.5), 0.025x on Fable and Mythos 5.1
and 5.2. The 2.1.301 and 2.1.310 bundled CLIs charge exactly that (measured 2026-10-17 and 2026-10-24); the 2.1.294 bundled with 0.2.165
charged **$0.20/Mtok** (2026-10-11). So a cost table names the CLI it ran on, and a cache-heavy total recorded on 2.1.294 or earlier changes
on a newer CLI.

**Keep the cache prefix stable.** The cache matches a request's prefix: system prompt and tools first, then the turns. Claude Code's own
lessons (Shihipar, 2026-04-30, about Claude Code on the Messages API) follow from that: put static content first and send changes (time,
changed files) as messages, not prompt edits; don't switch models or add and remove tools mid-session ("adding or removing a tool
invalidates the cache for the entire conversation"), and defer tools through tool search instead; compact with the same prompt and tools so
the summary reuses the prefix; and watch the cache hit rate. In the SDK the prefix is `system_prompt`, `tools`/`allowed_tools`, MCP servers,
`model` and loaded settings, so changing them between turns of one session, or `set_model()` midway, breaks it (our inference). "The prompt
cache belongs to the model that wrote it" (Osmani, 2026-11-09, article #42): the first turn on a new model pays the cache write for the
whole conversation, so switch at a natural break — compact first, or start a fresh session with a short plan — and know that a move down a
tier drops the earlier model's thinking blocks (readable downward only; the request still succeeds). Whether an effort change also breaks
the cache depends on the surface: Claude Code on an API key or subscription keeps it on the newest models, Bedrock, Agent Platform and
gateways clear it, and on the Messages API a top-level effort change invalidates it.

**Message threads cut latency, not cost.** A Messages API feature with unchanged billing that nothing documents for the Python SDK
(`context-and-settings.md`): leave it out of a cost model.

## The cheapest optimisation is not a cap at all

Measured on the build machine, same prompt, same model, same host:

| Configuration | Cache-creation tokens | Cost |
|---|---|---|
| default `setting_sources` | 21 503 | $0.0870 |
| `setting_sources=[]`, `tools=[]`, `strict_mcp_config=True` | 111 | ~$0.0050 |

**17x**, all of it ambient configuration being turned into cache-creation tokens on every run. And separately, `claude -p` with no `--model`
runs on the account's default or saved model: with an API key on Claude Code 2.1.322 (2026-11-10) that was `claude-opus-5-5` at $0.0667,
**2x** an explicit Sonnet ($0.0331); on subscription auth in
2026-10-11 it was `claude-fable-5-1` at $0.3397, 4x. Pin the model and isolate the run before tuning anything else.
Price the hardest tasks in a set, which carry most of the spend (two of 20 problems carried 43 % in one of Anthropic's runs, #42). An
**advisor** (a cheaper executor consulting a stronger model at hard decisions) bills the advisor's tokens at its own rates and reports them
separately, so it can undercut running the strong model throughout: cap the calls (`max_uses` on the API) and check the per-model usage
rather than assume the saving (#74, a Messages API pattern; the Python SDK has no option for it). In Claude Code the advisor (`--advisor`,
`advisorModel`) is **deprecated and turns off starting January 2027** (cli and settings references, 2026-12-20;
`CLAUDE_CODE_ENABLE_DEPRECATED_ADVISOR=1` keeps it, 2.1.353).

## Caps at a gateway, in front of the agent

`max_budget_usd` caps one query. A fleet-wide ceiling belongs in front of the agent. Anthropic's guide to Claude Code costs on Google Cloud
(2026-10-27) is about interactive Claude Code behind the Claude apps gateway, but its pattern carries over: the gateway sets **spend caps
per user, IdP group or organisation** by day, week or month (group and organisation caps are per-developer defaults, not a shared pool),
warns in the CLI past 75 % and again past 95 %, and at the cap "returns 429 until the period resets or an admin raises the cap"; **model
allowlists per IdP group** are enforced server-side, and it argues that cost per task, not price per token, is the number to track. An SDK
process behind such a gateway sees the 429 as an API error, not the 75/95 % warnings, so handle it as a rate-limit failure rather than a
crash; from 2.1.333 its body carries `error.details.error_code: spend_limit_reached` (changelog 2.1.333).

## Subscription versus API billing

| | API key | Subscription (login or `CLAUDE_CODE_OAUTH_TOKEN`) |
|---|---|---|
| What pays | the API account, per token | the plan's usage limits |
| `total_cost_usd` | an estimate of the bill | an API-equivalent estimate; not billed |
| Real ceiling | your spend | session and weekly usage limits, distinct from HTTP 429s |
| Hosted use | **required** | not permitted for third-party products without prior approval |

`init.data["apiKeySource"]` is the authoritative read-back of which credential the subprocess actually chose — `"none"` on all three
measured subscription runs. It is the cheapest signal there is for stamping a cost basis on a result.

## Two time limits that are not budgets

A **background Bash command** has its own ceiling: with `run_in_background` the `timeout` defaults to **1800000 ms** (30 minutes), ceiling
**7200000 ms** (2 hours); foreground commands stay capped at 600000 ms. `BASH_DEFAULT_TIMEOUT_MS` and `BASH_MAX_TIMEOUT_MS` above their
defaults apply **in unattended sessions only**, and a ceiling above two hours also raises the background limit, so setting them high
lengthens how long a background command may burn tokens. A command still running gets periodic check-ins (`Background command
"<description>" is still running`), each a turn that costs tokens; stop it from `/tasks` to end them (`costs`, 2026-12-01). From 2.1.349 a
cloud, `-p` or SDK session can keep waiting on, or resume, a command that reached the two-hour limit, so the limit no longer ends a long job
by itself.

**Retries** cost money too. `CLAUDE_CODE_MAX_RETRIES` is capped at 15, and the watchdog stops retrying on a spend-limit 429, exhausted usage
credits or `x-should-retry: false` (2.1.311+, `errors` 2026-11-28). `CLAUDE_CODE_RETRY_WATCHDOG_MAX_WAIT_MS` caps how long the watchdog
waits on a stalled request; `CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS` ends a request at a usage limit that resets too far away,
and `CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS` (2.1.305, `60000`–`10800000`) sets how often it checks whether that limit lifted
early; `CLAUDE_CODE_OVERLOADED_RETRY_BASE_DELAY_MS` and `CLAUDE_CODE_OVERLOADED_RETRY_MAX_DELAY_MS` bound overload backoff (not under the
watchdog), and `CLAUDE_CODE_NONSTREAMING_TIMEOUT_RETRIES` bounds retries of a timed-out non-streaming request. Also set
`CLAUDE_CODE_WEB_SEARCH_REFILLS_PER_HOUR` deliberately if the agent searches: the default is **100 interactive but 0 non-interactive**
(**2.1.290+**), so a headless deployment gets no refills unless you ask for them.

Watch for `RateLimitEvent`. Measured, it fires on **every** run, not only near a limit, carrying `status` (`allowed`, `allowed_warning`,
`rejected`), `rate_limit_type` (`five_hour`, `seven_day`, `seven_day_opus`, `seven_day_sonnet`, `overage`), `utilization` and `resets_at`,
plus a `raw` dict with per-window figures. Only `rejected` means work stopped; `allowed_warning` is information. From 2.1.312 Claude Code's
own messages call the `five_hour` window the "5-hour limit" (formerly "session limit"), so match on `rate_limit_type`, not on message text.

From **2.1.311** a standard-context session whose request runs over 200K tokens compacts and continues instead of stopping, so a run that
used to fail cheaply now keeps spending: keep `max_budget_usd`. **Smaller levers, 2026-11-17 and 2026-11-21.** A `fallback_model` chain in
`auto` mode skips models auto mode doesn't support, so the cheap fallback you listed may never run; compaction in plan mode uses the model
answering (2.1.326), which can cost more with `opusplan`; Claude Code's own auto-mode classifier requests count toward token usage on
Enterprise plans (docs 2026-12-01), but only where the server's free check doesn't reach the session and the API still accepts them
(2026-12-08, `permission-model.md`); the auto-compact window takes any count of 100000 tokens or more (docs 2026-11-21; the 1M cap is gone),
so a larger window means more context resent per turn; from 2.1.334 the default `auto` window on most 1M models is 400K, and the headless
page now says `-p` and SDK sessions use it (2026-12-05; `context-and-settings.md`), so a 1M setting costs more per turn. From 2.1.336 the
status line's `used_percentage` counts against the auto-compact window (as `/context` does), a line says when automatic compaction gives up
(`Could not compact`: the run keeps paying for a full window), and `/model` hides retired models except the one in use. The `max_tokens`
retry was dropped in 2.1.329 and restored in 2.1.330. Fast mode on the Anthropic API now covers Fable 5.2, Opus 5.5 and Opus 5 (Opus 4.8's
was removed on 2026-11-30, `model-policy.md`). On an API key, new accounts get no free credits and the minimum purchase is $5 (pricing,
2026-12-01). `max_buffer_size` costs client memory and `CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION=1` (2.1.331) costs bytes, not tokens.

For the developer's own sessions on a Pro, Max, Ultra, Team or Enterprise plan, `/usage` lists **Recommendations** (`f` applies them) and,
from 2.1.311, **large prompt-cache misses**: an interactive view, but its rows name the ambient costs (oversized `CLAUDE.md`, many MCP
tools) that `setting_sources=[]` removes from an agent.

Sources: <https://code.claude.com/docs/en/agent-sdk/cost-tracking> (token usage, totals, cache tokens, the 1-hour TTL and its controls),
<https://code.claude.com/docs/en/agent-sdk/agent-loop> (`#turns-and-budget`, `#budget-headroom`),
<https://code.claude.com/docs/en/agent-sdk/subagents#cap-subagent-depth-concurrency-and-spend> (2026-12-05, the per-turn cap), <https://code.claude.com/docs/en/headless>
(2026-12-05, compaction), <https://code.claude.com/docs/en/errors> (2026-12-05, `Could not compact`; 2026-11-28, the retry cap and watchdog stops),
<https://code.claude.com/docs/en/agent-sdk/hosting#cost>, <https://code.claude.com/docs/en/costs> (2026-12-01, background check-ins; 2026-11-28, `Estimated cost`; `/usage`
recommendations, the fix shortcut, cache misses, `modelPricing`, `#manage-costs-for-your-organization`), <https://code.claude.com/docs/en/agent-sdk/python#bash> (the
background-command limit), <https://code.claude.com/docs/en/model-config> (effort order and defaults), <https://code.claude.com/docs/en/env-vars> ("Environment variables",
2026-11-28, `CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION`; 2026-11-21, `CLAUDE_CODE_SUBAGENT_EFFORT`, the auto-compact window), the `permission-modes` page (classifier billing,
2026-12-01), `auto-mode-classifier-billing` (2026-12-08), <https://code.claude.com/docs/en/agent-sdk/python> (2026-12-13, "some" helper calls);
<https://claude.com/resources/articles/the-advisor-strategy> ("The advisor strategy: Give Sonnet an intelligence boost with Opus", 2026-04-09, advisor tokens billed and reported
separately, `max_uses`; a Claude Platform beta, no Agent SDK mention); <https://platform.claude.com/docs/en/about-claude/models/overview> (the cache-read percentages),
<https://platform.claude.com/docs/en/about-claude/pricing> (2026-12-01, no free credits, $5 minimum, fast-mode models),
<https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.301–2.1.346 as named above); `claude-agent-sdk` 0.2.200 `types.py:2679` (`max_turns`), `:2685`
(`max_budget_usd`), `:1962-2021` (`ResultMessage`), `:1936` (`ModelUsage`), `:2052` (`RateLimitInfo`; `:2046` is `RateLimitType`);
<https://claude.com/resources/articles/message-threads> ("Make long-running agents faster with message threads", 2026-11-02, unchanged billing) and
<https://platform.claude.com/docs/en/build-with-claude/message-threads>;
<https://claude.com/resources/articles/how-to-manage-costs-and-demonstrate-roi-for-claude-code-on-google-cloud> ("Manage costs and demonstrate ROI for Claude Code on Google Cloud",
2026-10-27, gateway caps, warnings, 429, allowlists, cost per task); <https://claude.dev/blog/building-effective-agent-automations/> ("Building effective agent automations",
2026-10-08, a per-run budget cap at 3–5× a normal run, then tightened); <https://claude.dev/blog/lessons-from-building-claude-code-prompt-caching-is-everything/> ("Lessons from
building Claude Code: Prompt caching is everything", 2026-04-30, prefix order, no mid-session model or tool changes); <https://claude.dev/blog/spending-your-effort/> ("Using Claude
Code: Spending your effort", 2026-09-25, effort); <https://claude.dev/blog/what-a-task-costs-on-opus-5-5/> ("What a task costs on Opus 5.5", 2026-09-25, cost per task; no prices
copied); <https://claude.dev/blog/building-with-claude-sonnet-5-5/> ("Building with Claude Sonnet 5.5", 2026-09-28, per-model effort, the API effort/cache rule);
<https://claude.dev/blog/which-claude-model-should-you-build-with/> ("Which Claude model should you build with? Fable, Opus, Sonnet, or Haiku", 2026-11-09, the cache belongs to the
model, price the hardest tasks; names the Agent SDK); <https://claude.dev/blog/chaos-loop-claude-docs-launch/> ("Using a "chaos loop" to harden the Claude Docs launch: 60 server
errors across billions of requests", 2026-11-17, the loop's cost and the small-stack estimate). The default-model row was re-measured with an API key on 2026-11-10. The 17x and 4x
figures, the cumulative-cost behaviour, the `max_turns=1 → num_turns=2` result and the `RateLimitEvent` shape were measured by this plugin on 2026-09-30 on a Claude Max
subscription with no API key set; `costBasis` and the $0.20/Mtok cache-read price of the bundled CLI 2.1.294 were measured 2026-10-11 with `ANTHROPIC_API_KEY` set, the $0.10/Mtok
of the bundled CLI 2.1.301 on 2026-10-17 and of 2.1.310 on 2026-10-24, and the `usage` cache-creation split on 2026-11-28 (2.1.332).
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs. Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs
(<https://code.claude.com/docs/en/agent-sdk/cost-tracking> 2026-12-20, several results per call; <https://platform.claude.com/docs/en/about-claude/pricing> 2026-12-20, cache-read multipliers;
<https://code.claude.com/docs/en/cli-reference> and <https://code.claude.com/docs/en/settings-reference> 2026-12-20, the advisor deprecation; the 2.1.347–2.1.353 changelog).
