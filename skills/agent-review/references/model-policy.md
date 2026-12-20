# The model policy, and why it exists

## What the plugin grades

`lib/agent_sdk_skills/env.py:classify_model_id` puts every id it sees into one of eight grades. The grade decides the finding, not the
string.

| Grade | What it means | Finding |
|---|---|---|
| `pinned` | any other `claude-`/`*.anthropic.claude-` id: a dated snapshot, or a model newer than this plugin's lists | `AGT010` if it is a literal in the options |
| `alias` | `sonnet`, `opus`, `haiku`, `fable`, `best`, `default`, `opusplan` | none; the CLI resolves it at run time |
| `env` | read from the environment (`os.getenv`, `${VAR}`) | none for the pattern; the **default** is graded on its own |
| `current` | listed in `CURRENT_MODELS`: Sonnet 5.5, Opus 5.5, Fable 5.2, Fable 5.1 (legacy, still available), Haiku 5.5 | `AGT010` if it is a literal, nothing else |
| `deprecated` | listed in `DEPRECATED_MODELS`: deprecated upstream with a **committed** retirement date | `AGT011` warn with the date in the message (`SUB002` for a subagent) |
| `retiring` | listed in `RETIRING_MODELS`: past or within about 60 days of its "retirement not sooner than" date | `AGT011` warn (`SUB002` for a subagent) |
| `retired` | listed in `RETIRED_MODELS`, or a `claude-2`/`claude-3` id | `AGT012` error (`SUB002` error) |
| `unknown` | anything else: a string that is not a Claude id at all — a typo, or another provider's name | none, but the review says it could not grade it |

The lists live in `lib/agent_sdk_skills/__init__.py` and are re-pinned at each upstream sync from the deprecations page. **As of
2026-12-05** (the deprecations page marks Sonnet 4.5 retired on 2026-11-30, Opus 4.5 deprecated on 2026-11-23
and `claude-mythos-preview` deprecated on 2026-06-09 with its retirement "To be announced", and tells cloud-platform users to check which dates apply to them): Claude
Fable 5.2 launched on 2026-11-09 and joins the list; Fable 5.1 is a **legacy** model ("still available", retirement not sooner than
2027-09-01), so it stays `current`. The dates are the Claude API's (Claude Code uses it even on a Claude plan); on another platform or a
gateway they are that platform's. After a retirement the Messages API answers 404 `not_found_error`. "Default effort" below is the Claude
API's default from the models overview; Claude Code's own default differs for the 5.5 family (next section):

| Id | Status |
|---|---|
| `claude-sonnet-5-5` | current; this plugin's default and judge default. $2 / $10 per Mtok, 1M context, default effort `high` |
| `claude-opus-5-5` | current. $4 / $20, 1M, `medium` |
| `claude-fable-5-2` | current (launched 2026-11-09). $8 / $40, cache reads $0.20, 1M, 128k output, API default effort `high` (Claude Code: `medium`); needs Claude Code **2.1.321+**; what the `fable` alias resolves to from 2.1.321 (Fable 5 in Claude apps gateway sessions); fast mode on the Anthropic API; retirement not sooner than 2027-11-09 |
| `claude-fable-5-1` | current but **legacy** (still available): $10 / $50, 1M, `high`; retirement not sooner than 2027-09-01. A `claude-fable-5-1` saved in user settings moves to the `fable` alias on Pro, Max and Ultra at the first run of 2.1.321+; project, local and managed settings keep it |
| `claude-haiku-5-5` | current, and the **cheap judge option**. From $0.10 / from $0.50, 1M by default on every plan (no `[1m]` suffix), default effort `medium`, adaptive reasoning that cannot be turned off. The `haiku` alias resolves to it on the Anthropic API from Claude Code **2.1.293** (Bedrock, Vertex, Foundry and Claude Platform on AWS still get Haiku 4.5). "From" is literal: **it costs more per token once a prompt passes 100K tokens** |
| `claude-sonnet-4-5-20250929`, `claude-sonnet-4-5` | **retired 2026-11-30** on Anthropic-operated platforms (deprecated 2026-09-30; the dateless id is included), replacement `claude-sonnet-5-5` → `retired` (`AGT012` error; its message gives the 2026-11-30 date and the Amazon Bedrock `bedrock-runtime` exception). The Claude API returns an error for every request (release notes, 2026-11-30); Claude Code shows one starting `There's an issue with the selected model`, background tasks included. The deprecations page: "It is available as a deprecated model on Amazon Bedrock (`bedrock-runtime`)", where the `sonnet` alias still resolves to it. Agent Platform, Foundry, Claude Platform on AWS and Claude Models on Google Cloud retired it too; before 2.1.332 the `sonnet` alias (and Foundry's default) still resolved to Sonnet 4.5 on Agent Platform and Foundry — history now (`model-config`, 2026-12-01) |
| `claude-haiku-4-5-20251001` | retirement "not sooner than" 2026-10-15 → `retiring`. The date passed on 2026-10-15 with no announcement: the deprecations page still lists it **Active** with that date, so it stays `retiring` rather than `retired` until the page says otherwise |
| `claude-opus-4-5-20251101`, `claude-opus-4-5` | **deprecated 2026-11-23, retires 2027-01-22** ("This retirement includes `claude-opus-4-5`", the dateless id), replacement `claude-opus-5-5` → `deprecated` (the dated id is also within this plugin's 60-day `retiring` window) |
| `claude-mythos-preview` | **deprecated since 2026-06-09, retirement date not yet announced** (deprecations page, 2026-12-05) → `deprecated` (`AGT011` warn). Before 0.2.10 this plugin listed it as retired by mistake |
| every `claude-3-*`, `claude-opus-4-*` (4.0/4.1), `claude-sonnet-4-20250514` | `retired` (Sonnet 4 is "retired, except on Claude Models on Google Cloud (Google managed)" — the 2026-12-05 models overview no longer names Bedrock). Claude Code on the Anthropic API now runs an Opus 4 or 4.1 id on the model `opus` resolves to (`model-config`, 2026-11-17), so such a pin silently changes model rather than failing |

**Effort and names in Claude Code (docs read 2026-10-29, re-read 2026-11-21).** When nothing sets effort, Claude Code uses `high` except on
Fable 5.2, Opus 5.5, Sonnet 5.5 and Haiku 5.5 (`medium`) and Opus 4.7 (`xhigh`); `CLAUDE_CODE_EFFORT_LEVEL` outranks the `effort` option
(order in `agent-harness/references/context-and-settings.md`). So an agent on `claude-sonnet-5-5` with no `effort` runs at `medium` through
the SDK although the API default is `high` — set `effort` if a comparison depends on it. From **2.1.311** model names drop the `[1m]` suffix
where it has no effect; the suffix is still accepted. From **2.1.312** automatic model switches after a flagged message also cover model
names Claude Code does not recognise; `CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK=1` turns those switches off. **An organisation's effort cap**
(`model-config`, 2026-11-21): `Your organization limits effort for <model>` means Claude Code runs a lower level (ask an admin to raise it,
then restart), so an eval's recorded `effort` can be lower than the one it asked for; `API Error: 400 Invalid effort level` means update to
2.1.314+ and drop any `output_config.effort` from `CLAUDE_CODE_EXTRA_BODY`. **Subagents** take the first of `CLAUDE_CODE_EFFORT_LEVEL`, the
spawning subagent's `effort` or a turn-only level (a skill's `effort`), `CLAUDE_CODE_SUBAGENT_EFFORT`; with none, the session's level on the
session's model, otherwise that model's saved level or default (`agent-harness/references/subagent-design.md`). Set `effort` on an
`AgentDefinition` whose `model` differs. `CLAUDE_CODE_DISABLE_ULTRATHINK=1` (2.1.316+) turns the `ultrathink` keyword off. **`effortLevel`
in user settings** is ignored for Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2 and newer (settings reference, 2026-12-05): pass `effort` or
project settings.

**2.1.327–2.1.337 (changelog, paraphrased).** The `max_tokens` over-limit retry was put back in 2.1.330; unrecognised "sonnet"/"haiku" names
get the shorter system prompt (`CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT=0` restores the full prompt for all models); a skill's `model` leaves
subagents and compaction on the session's model; 2.1.336 `/model` hides retired models except the one in use; 2.1.337 `--model default` in
headless runs on Bedrock Mantle no longer fails without the newest Opus. 2.1.332 makes `--model default` step down to an available older
model, and moves third-party aliases: `opus` is Opus 5.5 everywhere; `sonnet` is Sonnet 5.5 on Agent Platform and Foundry, Sonnet 5 on
Bedrock Mantle, still Sonnet 4.5 on Bedrock (alias table unchanged on 2026-12-05). A retiring model gets a startup warning; JSON and
stream-json readers check `modelUsage` instead (`model-config`, 2026-12-05). A prefix `availableModels` entry `claude-sonnet-5` lets an
unpinned `sonnet` run Sonnet 5.5; a Team plan's `availableModels` also limits Cowork, which answers `Your organization's settings don't
allow this model here`. The errors page (2026-11-28): "An alias resolves to a default model that can change over time"; on a third-party
provider pin a version. **Retries and consent.** `CLAUDE_CODE_MAX_RETRIES` is capped at 15; the retry watchdog stops on a spend-limit 429,
exhausted usage credits or `x-should-retry: false` (`errors`, 2026-11-28). A Fable consent prompt mid-session ends the turn or continues on
the default model; an SDK app must answer before the `dialogExpiry` deadline or the turn ends.

**Fast mode on Opus 4.8** (deprecated 2026-10-30 in 2.1.316) was removed on **2026-11-30** (release notes): a `speed: "fast"` request to
`claude-opus-4-8` now returns an error and does **not** fall back to standard Opus 4.8, which itself stays available. The settings reference
(2026-12-01) lists fast mode on the Anthropic API for Fable 5.2, Opus 5.5 and Opus 5 (pricing adds Mythos 5.2; 2.1.322 added it on Vertex).
Migrate to Opus 5.5 to keep the speedup; an agent that pins Opus 4.8 with fast mode on (`fast_mode_state` in the init message) is already
broken. Plan lists in the docs include the **Ultra** plan (Pro, Max, Ultra, Team, Enterprise); nothing in this policy differs by plan. From
2.1.330 `claude -p` on Agent Platform honours a `fastMode` setting when `ANTHROPIC_MODEL` or a settings file supplies the model, and bills
it.

**Aliases moved in 2.1.321** (`model-config` version table, read 2026-11-14): `fable` resolves to Fable 5.2 (Fable 5 in Claude apps gateway
sessions) and **`best` resolves to the same model as `opus`** — earlier versions used the Fable model where Fable was available. An agent
that pins `best` or `fable` changed model on 2026-11-09 without a change in its repository; pin ids when results must stay comparable.

**Sonnet 5.5 or Opus 5.5.** Anthropic's Sonnet 5.5 guide (2026-09-28, written for the Messages API) puts Sonnet 5.5 on well-scoped work
"when the task has a clear spec and a way to check the result", and Opus 5.5 on long-horizon work that needs careful judgment; effort levels
are recalibrated per model, so re-run an effort sweep rather than carry a level over. Its Opus 5.5 companion (2026-09-22, Claude apps and
Claude Code) adds: give the whole task with a finish line, drop "think carefully" lines in favour of `effort`, and check a subagent's
evidence before accepting its report. In the SDK these map to `model`, `effort` and the prompt; none of it changes the grades above. **With
each new model, sweep every effort level again on your own tasks** and keep the lowest setting that still meets your quality bar, scoring
cost, time and run-to-run variance next to accuracy (article 77, customer stories cited for method only: several teams found the new model
at a lower setting matched the old one at a higher one).

**Which model to build with** (Osmani, 2026-11-09, article #42; it names the Agent SDK): start most work on Opus 5.5 at `medium`; move down
to Sonnet 5.5 for well-scoped work and to Haiku 5.5 for classification, routing and subagent side tasks; move up to Fable 5.2 for the
hardest technical projects or long unattended runs, or when Opus 5.5 at `high` still falls short. Before changing model, give the agent a
way to verify its own work (a test, a build, a script), then raise effort one level before moving up a model — past `high`, one more level
can cost as much as a bigger model. Price the hardest tasks in a set, which carry most of the spend. The platform's what's-new page adds
that **nothing changes when Claude Code, Claude Managed Agents or the Agent SDK build the requests**: the Fable 5.2 prefix check (a 400 when
anything before a Fable 5.2 thinking block changed) and thinking-block binding concern code that assembles Messages API requests itself. Its
prompting guide describes Fable 5.2 behaviour, not SDK behaviour; `agent-design/references/agent-loop.md` carries the parts a loop must
handle (a turn can end before the work is done).

Haiku 5.5 is named as the cheap judge, not made the default: `DEFAULT_MODEL` and `DEFAULT_JUDGE_MODEL` both stay `claude-sonnet-5-5`, so a
suite's scores stay comparable with the ones already recorded. Pick Haiku 5.5 per grader when the rubric is a yes/no check on short output.

Whose policy is which matters. **Deprecations and retirement dates are Anthropic's**, published on the deprecations page; a `deprecated`
grade therefore carries a real date. **The 60-day warning window is this plugin's**, so a `retiring` finding is advice with a date attached,
not a defect.

## Why a hardcoded id is a warning and not a style note

A dated id is a promise with an expiry. When it passes, requests fail and the agent stops working on a date nobody wrote down in the
project. The fix is one line:

```python
model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
```

That makes the id a deployment decision instead of a source constant, and it lets an eval run pin the same model the production agent uses
without editing code. The reviewer treats the env default as the id to grade, so a stale default is still caught.

## Why "no model at all" is worse than a hardcoded one

Nothing in the Agent SDK defaults the model. With `model` unset, the session starts on **Claude Code's default for the account** — Opus 5.5
on every plan and on the API unless a model is saved in the account's user settings (`model-config`, read 2026-11-14) — which can change
under you without any change in your repository. From 2.1.326 the `/model` picker's "Default" row names that plan default. A resumed session
keeps the model it was saved on unless an alias variable, a retired or excluded model or a provider deployment id intervenes
(`model-config`, 2026-11-17).

Measured on the build machine, with no `--model` and no `model` option:

| Run | Model reported | Cost for "reply with exactly: ready" |
|---|---|---|
| `claude -p` (no `--model`), API key, Claude Code 2.1.322, 2026-11-10 | `claude-opus-5-5` | $0.0667 |
| `claude -p --model claude-sonnet-5-5`, same day | `claude-sonnet-5-5` | $0.0331 |
| `claude -p` (no `--model`), subscription auth, 2026-10-11 | `claude-fable-5-1` | $0.3397 — the model recorded on that account, not a default |
| SDK `query()`, `model="claude-sonnet-5-5"`, default `setting_sources` | `claude-sonnet-5-5` | $0.0870 |
| SDK `query()`, `model="claude-sonnet-5-5"`, `setting_sources=[]`, `tools=[]`, `strict_mcp_config=True` | `claude-sonnet-5-5` | $0.0050 |

About 2x between the inherited default and an explicit Sonnet with an API key (4x on the subscription run), and 17x again between an
unisolated and an isolated run. That is why `OPT012` is a warning rather than a note: an unpinned model costs more, and two runs of the same
eval may not even be comparable.

## The model you asked for is not the only model billed

`ResultMessage.model_usage` carries a row per model the session billed, and the CLI bills its own background work there. On the 2026-09-30
runs (bundled CLI 2.1.285) the second row was `claude-haiku-4-5-20251001` — a **retiring** id, and not something the agent asked for.
Re-measured 2026-10-11 on SDK 0.2.165 with bundled CLI **2.1.294**, the second row is `claude-haiku-5-5`: 1192 input and 26 output tokens,
`costUSD` $0.0001322, which is exactly $0.10 and $0.50 per Mtok. So 2.1.294 already routes background work to Haiku 5.5, and 2.1.301 and
2.1.310 do too (measured 2026-10-17 and 2026-10-24: 1179 in / 19 out, again exactly $0.10 and $0.50 per Mtok). The agent's own Sonnet 5.5
cache reads are priced at the list **$0.10/Mtok** by the 2.1.301 and 2.1.310 estimates; 2.1.294 charged $0.20 (history, see
`agent-deploy/references/cost-controls.md`). Consequences for a review and for graders:

- a retiring or deprecated id appearing in `model_usage` is **not** a finding;
  only an explicitly configured one is;
- "which model actually answered" is `AssistantMessage.model`, not
  `model_usage.keys()`;
- `model_usage` routinely holds **more than one model**, so read it with a loop,
  never `next(iter(...))`, and a per-model budget assertion has to allow the
  background model;
- each row also carries `costBasis` (`list` | `managed` | `unknown`, Claude Code
  2.1.246+) and `thinkingTokens`, neither of which is on the 0.2.200
  `ModelUsage` TypedDict — read both with `.get()`;
- from 2.1.345 a message the safeguards flag as cryptanalysis switches model on its own (Fable 5.2 → 5.1,
  Opus 5.5 → Opus 5; changelog, paraphrased), so a row can name a model nobody configured: not a finding either.

## Subagent models

An `AgentDefinition.model` takes an alias, a full id, or `'inherit'`. Omitted, Claude Code picks from the subagent model order. `'inherit'`
means the model of the agent that spawned this one — a nested subagent inherits its parent subagent, not the main conversation (docs
2026-11-14) — and the built-in Explore subagent runs on the parent's model (Fable → Opus on the API), no longer always on Haiku
(`agent-harness/references/subagent-design.md`). `'inherit'` is usually the right answer for an eval: it keeps one variable in the
experiment instead of two. A pinned dated id in a subagent is the same clock as `AGT011`, reported as `SUB002`.

## Fallbacks

`fallback_model` (a single id, or a comma-separated chain) switches when the primary is overloaded. The primary is retried at the start of
each user turn, so a session returns to it once an outage passes. For evals, a fallback makes a run less likely to fail and less likely to
be comparable — record which model answered, or leave `fallback_model` unset in the eval configuration. In `auto` mode, and in plan mode
while the classifier reviews commands, Claude Code skips fallback entries auto mode doesn't support (`model-config`, 2026-11-17): keep one
supported model in the chain.

## The advisor strategy

A cheaper executor (Sonnet or Haiku) runs the whole task and consults a stronger advisor (Opus) only at a decision it cannot settle; the
advisor reads the same context and answers with a plan, a fix or a signal to halt, and it never calls tools or writes user-facing output
(the inverse of orchestrator-worker). On the Messages API it is a beta server tool, `advisor_20260301`, with `max_uses` capping calls. In
Claude Code the `advisorModel` setting and the `--advisor` flag are **deprecated and turn off starting January
2027** (settings and CLI reference, 2026-12-20; `CLAUDE_CODE_ENABLE_DEPRECATED_ADVISOR=1` keeps it, 2.1.353); keep the pattern on the
Messages API. The Python SDK has no option for it; its `ServerToolName` literal lists `advisor` for a `ServerToolUseBlock` (`types.py:1471`
on 0.2.200), not measured through the SDK (a `settings` value or `extra_args` would be the route to try). Compare the pair against each
model alone on your own eval set before adopting it. A provider that refuses the session's model makes Claude Code switch to one it picks
(`Switched to <fallback> because <model> is not available`), with no configured chain (`model-config`, read 2026-12-20; the opt-out variable needs 2.1.285+);
`CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK=1` makes the request fail instead, and the chain applies to subagents (`model-config`,
2026-12-20). Sonnet 4.6 left the `/model` list on Pro, Max and Ultra on 2026-12-17 (`--model claude-sonnet-4-6` still works), and
2.1.353 warns about Opus 4.1 (retired on the Claude API 2026-08-05, on Bedrock 2027-01-08). The pricing and costs pages now say to start
with Opus and step down to a lower effort or a smaller model, comparing cost per completed task (2026-12-13).

## What the SDK does not have

`temperature`, `top_p` and `max_tokens` have no fields on `ClaudeAgentOptions` in either language. Use `effort` (`low`, `medium`, `high`,
`xhigh`, `max`) or a spend cap instead (a managed `lockedEffortLevel`, 2.1.340, locks the level for an organization). Calling the Messages
API directly is no longer an escape for the sampling knobs: the deprecations page says `temperature`, `top_p` and `top_k` are "Removed in
API version `2026-10-21`" (a 400 error; earlier API versions return it for a non-default value on Claude 4.7 and later models), so code that
still sends them — a hand-written judge, say — must drop them.

The models overview adds a capability to read before turning thinking off: each model's `capabilities` includes
`thinking.types.between_tools` (whether it accepts `thinking: {type: "between_tools"}`); for Sonnet 5.5 the Models API reports it `true` and
`thinking.types.disabled.supported` `false`. The SDK's `ThinkingConfig` has no `between_tools` variant at 0.2.200.

Sources: <https://platform.claude.com/docs/en/about-claude/model-deprecations> (lifecycle table; the parameter table for API version `2026-10-21`),
<https://platform.claude.com/docs/en/about-claude/models/overview> (`thinking.types.between_tools`), <https://code.claude.com/docs/en/agent-sdk/configuration#choose-a-model>,
<https://code.claude.com/docs/en/model-config#default-model-setting>, <https://code.claude.com/docs/en/agent-sdk/subagents#agentdefinition-configuration>,
<https://code.claude.com/docs/en/agent-sdk/cost-tracking>, <https://code.claude.com/docs/en/model-config> (effort resolution and per-model defaults, `[1m]` variants, Haiku 5.5 pricing),
<https://code.claude.com/docs/en/env-vars>, the Claude Code CHANGELOG (2.1.311–2.1.346 as named; 2.1.340 `lockedEffortLevel`, 2.1.345 the cryptanalysis switch);
<https://claude.com/resources/articles/the-advisor-strategy> ("The advisor strategy: Give Sonnet an intelligence boost with Opus", 2026-04-09, a cheaper executor consulting a stronger advisor,
`advisor_20260301`, `max_uses`; a Claude Platform beta, no Agent SDK mention; its benchmark figures are for 4.6-era models and are not cited), <https://code.claude.com/docs/en/settings-reference> and
<https://code.claude.com/docs/en/cli-reference> (2026-12-13, `advisorModel`, `--advisor`), <https://code.claude.com/docs/en/costs> and <https://platform.claude.com/docs/en/about-claude/pricing>
(2026-12-13, start with Opus); <https://code.claude.com/docs/en/settings-reference> (fast-mode models); <https://code.claude.com/docs/en/model-config> (v2.1.321 rows: `fable` → Fable 5.2, `best` →
`opus`; Fable 5.2 default effort; the saved `claude-fable-5-1` move; read 2026-11-14), <https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2> (read 2026-11-14: prices, 1M/128k,
adaptive thinking always on, the prefix check, "nothing changes" for Claude Code, Managed Agents and Agent SDK requests),
<https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2> (read 2026-11-14), <https://www.anthropic.com/claude-fable-and-mythos-5-2> ("Introducing Claude
Fable 5.2 and Claude Mythos 5.2", 2026-11-09, launch page), <https://claude.dev/blog/which-claude-model-should-you-build-with/> ("Which Claude model should you build with? Fable, Opus, Sonnet, or
Haiku", 2026-11-09, the model ladder, effort before model, self-verification first, price the hardest tasks; names the Agent SDK); <https://claude.dev/blog/building-with-claude-sonnet-5-5/>
("Building with Claude Sonnet 5.5", 2026-09-28, Sonnet versus Opus, per-model effort sweep); <https://claude.dev/blog/getting-the-most-out-of-opus-5-5/> ("Getting the most out of Opus 5.5 in Claude
and Claude Code", 2026-09-22, a finish line, effort over "think" lines, checking subagent evidence); `claude-agent-sdk` 0.2.200 `types.py:2699` (`model`), `:2705` (`fallback_model`), `:3059`
(`effort`), `:1936` (`ModelUsage`), `:2471-2484` (`ThinkingConfig`); the Claude Code `CHANGELOG.md` 2.1.326 (`/model` "Default"). The cost table was measured by this plugin on 2026-09-30 against SDK
0.2.162 (bundled CLI 2.1.285) and system CLI 2.1.274, on a Claude Max subscription with no API key set; the two-model `model_usage` figures were measured 2026-10-11 on SDK 0.2.165 (bundled CLI
2.1.294) with `ANTHROPIC_API_KEY` set, again on 2026-10-17 on SDK 0.2.168 (bundled CLI 2.1.301) and on 2026-10-24 on SDK 0.2.174 (bundled CLI 2.1.310). Re-read 2026-10-11 against claude-agent-sdk
0.2.165 / Claude Code 2.1.296 docs; re-read 2026-10-24 against claude-agent-sdk 0.2.174 / Claude Code 2.1.310 docs; line numbers re-pinned to 0.2.178 on 2026-11-04, to 0.2.182 on 2026-11-14, to
0.2.183 on 2026-11-17, to 0.2.187 on 2026-11-21 and to 0.2.190 on 2026-12-05; <https://platform.claude.com/docs/en/about-claude/model-deprecations> ("Model deprecations", 2026-11-28, Opus 4.5
deprecated 2026-11-23 and retiring 2027-01-22, the 404 after retirement; 2026-11-21, the dateless `claude-sonnet-4-5`), <https://code.claude.com/docs/en/model-config> ("Model configuration",
2026-11-28, the 2.1.332 alias table, Sonnet 4.5 on Agent Platform and Foundry, `availableModels` prefixes, the Fable consent prompt; 2026-11-21, organisation effort limits, `400 Invalid effort
level`), <https://code.claude.com/docs/en/errors> (2026-11-28, retry cap and watchdog, alias advice), <https://code.claude.com/docs/en/sub-agents> ("Create custom subagents", 2026-11-21, subagent
effort order), the 2.1.327–2.1.332 changelog sections; <https://platform.claude.com/docs/en/release-notes/overview> (2026-12-01: the 2026-11-30 entries, Sonnet 4.5 retired on the Claude API and fast
mode removed for Opus 4.8); the deprecations page, `model-config` (Cowork allowlist) and the settings reference (`fastMode`) re-read 2026-12-01; the deprecations page (`claude-mythos-preview`),
models overview (Sonnet 4), `model-config` (retiring-model warnings) and settings reference (`effortLevel`) re-read 2026-12-05. Model ids and prices unchanged on 2026-11-08, 2026-11-17, 2026-11-21
(the dateless Sonnet 4.5 id added), 2026-11-28 (Opus 4.5 dates), 2026-12-01 (Sonnet 4.5 retired except on Bedrock) and 2026-12-05; Fable 5.2 added and the default-model row re-measured with an API
key (2.1.322) on 2026-11-10.
Model ids and prices unchanged on 2026-12-13. Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs. Re-read 2026-12-20 against
claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs (the advisor deprecation in `cli-reference`/`settings-reference`, `model-config` on access fallback and Sonnet 4.6, the 2.1.353 changelog);
<https://claude.com/resources/articles/how-teams-evaluate-new-models> ("How six teams evaluate new models", 2026-12-17, re-run the effort sweep with each new model and keep the lowest
setting that meets the bar; customer stories, cited for method only, no figures).
