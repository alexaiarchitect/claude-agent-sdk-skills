# Subagents: keep, fold, or never add

Two Anthropic articles pull in opposite directions; both are right about their own case.

- *How we built our multi-agent research system* (2025-06-13): an Opus 4 lead
  with Sonnet 4 subagents beat a single Opus 4 agent by 90.2 % on Anthropic's
  internal research eval. It also used about 15× the tokens of a chat, and on
  BrowseComp token usage alone explained 80 % of the performance variance.
  Multi-agent wins by spending tokens in parallel, on breadth-first problems
  whose material does not fit one window.
- *Building agents: When to fold subagents into your main agent loop*
  (2026-10-22): in enterprise deployments, a **single agent with skills** often
  beat both one giant prompt and a subagent design on quality, frequently at
  lower cost and latency. Routers, planners and per-domain subagents folded into
  one loop with progressive disclosure.

So the default is one loop. A subagent has to earn its place.

A third shape sits outside both: **parallel workers with no orchestrator.** In
*Building a C compiler with parallel Claudes* (2026-02-05, article #18), 16 agents
each looped `claude -p` in its own container against one shared git repo, claiming a
task with a lock file in `current_tasks/`; a push conflict sent a second claimant
elsewhere. The author is plain: "I don't use an orchestration agent." It is a harness
convention, not an SDK feature, and it bypassed permissions **only because each agent
was in a disposable container**; on a real machine use `permission_mode`, `max_turns`
and `max_budget_usd` in a supervisor loop. It needs a test suite good enough to be an
oracle, or parallel agents solve the wrong problem faster. When every agent collided
on one bug, a known-good reference compiler building a random subset split it into
independent failures.

## When to keep a subagent

Keep one when any of these holds (article #7):

1. The single loop shows **measurable** degradation from context bloat — an eval
   says so, not a hunch.
2. Several tasks need **parallel, fresh, disposable** context windows.
3. One agent struggles to choose among its tools, or the merged system prompt
   would carry **conflicting instructions**.

A rough threshold from Claude Code practice (2026-04-07, article #79): about ten or
more files to read just to gather context, or three or more pieces of work that do
not depend on each other. Below it, a subagent's overhead usually outweighs the gain.

And split **by context, not by problem type**: give each subagent work that
needs little from the rest of the conversation and returns a compact result —
an independent research path, a component with a clean interface, a black-box
verification. One subagent per team or topic mirrors the org chart, and every
handoff loses context.

Multi-agent fits (article #10): open-ended, breadth-first questions; material
larger than one window; many independent directions; a task valuable enough to
pay for the tokens. It fits badly when every agent needs the same context or
the parts depend on each other — most coding tasks.

## The fold procedure

From article #7, one subagent at a time:

1. **Evals first.** One shared end-to-end task-completion set, plus small sets
   per skill. The article says ten golden examples are enough to start. Run each
   task more than once: one break it describes showed up in only one run of two.
2. **Call the subagent as a tool** while it still exists: the main agent keeps
   the conversation, verifies the result against real data, and you get a
   baseline.
3. **Fold it.** Its prompt becomes a skill (procedure and judgment), its API
   calls become MCP tools (actions and live reads). Fold the most-used first,
   and fold together specialists that chain on each other's output or touch the
   same data.
4. **Compare per task**, with and without the subagent. Look at which tasks
   flipped, not only the score.
5. **Keep it as a subagent only if the folded version scores worse.** Then the
   next one.

The article's Claude Platform migration kit (`/claude-api` skills) is not part of this
plugin; here the loop is `/agent-sdk:eval-create`, `eval-run` and `eval-analyze`.

## If you keep it: what it must be told

The subagent sees its own `prompt`, the Agent tool's prompt string and project
`CLAUDE.md` — never the parent's conversation or system prompt. Article #10:
"Each subagent needs an objective, an output format, guidance on the tools and
sources to use, and clear task boundaries." Vague one-line tasks produced
duplicated work and gaps.

- **Objective**: what question it answers.
- **Output format**: what the final message contains and its shape. The parent
  sees only that message; article #3 puts typical subagent summaries at 1,000–
  2,000 tokens.
- **Tools**: scope `tools` to what the job needs; otherwise it inherits every
  tool available to subagents.
- **Boundaries**: what is out of scope, and `maxTurns`.
- **Say when delegating is worth it; don't require it.** Article #10 scaled
  effort to complexity — one agent for simple fact-finding, a few for
  comparisons, many only for complex research — after early versions spawned far
  too many; its lead ran 3–5 in parallel. Write such guidance as criteria in the
  `description` ("use for a search over many files whose raw results you don't
  need"). A rule like "always send research to the researcher" makes the parent
  pay for small lookups too, and it often repeats them itself (2026-12-08, article
  #61). If it delegates too much, sharpen the criteria or cap concurrency and
  spend (below) ([harness-pruning.md](harness-pruning.md)).

`design_check.py` reports DSG007 when a subagent's prompt and description contain none of
"return", "report", "output", "format", "only", "do not" or "scope" — a heuristic, so it is
a note, not a warning.

## Current mechanics (docs, 2026-10-29)

Article #10 described synchronous subagents in Anthropic's own product; the SDK behaves differently
today.

| Fact | Detail |
|---|---|
| Background by default | a subagent the main agent spawns runs in the background; the Agent tool result has `status: "async_launched"` and the report arrives in a later turn. Claude waits when its next step needs the report (`status: "completed"`); ask for that in the prompt, or set `background` in the definition |
| `run_in_background` | the Agent call's own field; omitted, the main agent's call backgrounds and a subagent's call waits, unless the nested agent's definition sets `background=True`. In `-p` and SDK sessions a subagent that spawns one waits for it only if it runs in the foreground; a background one still running when its parent finishes reports to the main agent instead (sub-agents docs, read 2026-11-21). Since Claude Code 2.1.328 `CLAUDE_CODE_FORK_SUBAGENT=0` no longer sends a subagent's own subagents to the background |
| Forks | from Claude Code 2.1.302 Claude can start a fork (`subagent_type: "fork"`) that copies the conversation instead of starting fresh; deny it with `disallowed_tools=["Agent(fork)"]` |
| Depth | `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` in `env`, default 3 layers below the main agent; `1` stops nesting |
| Concurrency | `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`: the sources disagree. The Claude Code changelog for 2.1.349 (bundled with SDK 0.2.196+) raises the default from 20 to 64 (32 on machines with 4 GB of memory or less); the env-vars and subagents docs pages still say "at least 20" (read 2026-12-20). Sessions with ultracode active are exempt; beyond the limit the spawn returns `Concurrent subagent limit reached` |
| Spend | `max_budget_usd` covers subagents; at the cap new spawns fail with `Budget limit reached` and running background subagents stop. The cap is checked per turn: the turn that reaches it ends with `error_max_budget_usd`, and in a streaming session later messages end the same way until `/clear` (subagents and configuration docs, 2026-12-05) |
| Model | `AgentDefinition.model` takes an alias, a full id or `inherit` (the spawning agent's model; a nested subagent inherits its parent subagent, docs 2026-11-14); on an Agent **call**, Claude may pass only an alias (`sonnet`, `opus`, `haiku`, `fable`). The built-in Explore runs on the parent's model, no longer always Haiku |
| MCP servers | `AgentDefinition.mcpServers` **adds** servers to the ones the subagent inherits (docs 2026-12-05; earlier pages read as the full set). The built-in Explore and Plan are not read-only: their tools include Bash and MCP tools and leave out Edit, Write and NotebookEdit |
| Naming | the tool is `Agent`; the CLI's init `tools` list still reports `Task` |
| Built-in `web-fetch` | a helper (Haiku, or the starting conversation's model when Haiku is unavailable) that reads web pages for Claude; where it is used, the main agent, forks and teammates have no `WebFetch` of their own, while other Agent-tool subagents keep it (sub-agents docs, read 2026-11-28). Whether the helper is enabled is flag-gated: the 2.1.332 `init` measured on 2026-11-28 lists `web-fetch` among the agents and no `WebFetch` tool, while the same binary on 2026-12-01 listed `WebFetch` and no `web-fetch`, so check your own `init` instead of assuming either |

Parallel, disposable windows are exactly what background subagents give you; that is the
context-based reason to keep one. "This topic belongs to another team" is not.

**Teams at scale, and what they cost.** Anthropic's 1,000-agent Lean run (2026-11-09,
article #43; Claude Code and the API through a gateway, no Agent SDK mention) gave one
lead and 999 helpers only a shell, Git branches with merge requests and a shared SQL
database; the lead designed five coordination tables (orders, assignments, notes,
claimable subtasks, finished work) in ten minutes. Two lessons carry over: **agents
misjudge difficulty and give up early** (47 of 60 statements judged infeasible, most
later proved; the lead got 19 time-remaining reminders, and a human nudge then keeps a
team going), and a safety gate on every tool call **pauses the whole team** on a block.
On cost, the model-choice guide (2026-11-09, article #42) reports an Opus 5.5 lead over
up to 25 Sonnet 5.5 workers costing about a third less than Opus alone at the same score
on a 22M-token search, and says to skip the pattern for one chain of dependent steps or
work that fits one window; the Fable 5.2 prompting guide adds that delegation volume
follows the harness's prompts and can dominate cost: set `max_budget_usd` and per-agent
`model` first.

**One worker per kind of failure.** Anthropic's Rust port (2026-11-25, article #47;
engineering practice, no Agent SDK mention) fanned out by *kind*, not by item: a script
every 10–30 minutes grouped difference records by which fields differed and woke a
coordinating agent only when a new kind appeared; the coordinator gave each new kind to
one worker and opened a thread where engineers could follow and steer. Known kinds never
reached it, so its context stayed small. Our mapping: the grouping is plain code outside
the agent, and the coordinator is a `query()` whose prompt lists only the new kinds, with
one `AgentDefinition` (or one `query()`) per kind.

## Decision table

| Situation | Decision |
|---|---|
| a subagent per domain, called in sequence, each needing the last one's output | fold |
| a search that reads hundreds of results and returns ten lines | keep, if it runs in parallel or the parent never needs the raw results; otherwise try folding behind a search tool |
| a reviewer that must not see the generator's reasoning | keep (verification by a separate context), and run it once on finished work, not after every step |
| a role the prompt says must always be used | offer it instead, then compare both versions in an eval; fold it if the agent does as well without it |
| a router that only picks a prompt | fold into skills; the main loop routes by reading skill descriptions |
| no subagents, and the agent does one thing at a time | do not add one |

## When the multi-agent posts agree

Three later posts add method, not new reasons to split: claude.com guides #59 and #58 (2026-01-23,
2026-04-10) and research on long-lived peer agents (2026-08-13, #55). None mentions the Agent SDK; the mapping is ours.

- **Start with orchestrator-subagent; change shape only under observed strain.**
  Of #58's five patterns (generator-verifier, orchestrator-subagent, agent
  teams, message bus, shared state) only the first two have SDK primitives —
  `agents=` plus the Agent tool, or separate `query()` calls. Teams, buses and
  shared stores are harness code you write, and a store shared without a
  coordinator needs a stop built in: a time budget, N cycles with no new
  finding, or one agent that decides it is done.
- **Parallel subagents buy coverage, not speed** (#59): total compute rises and
  wall-clock time is often longer. Try compaction and tool search before
  splitting for context or tool count.
- **A verifier needs criteria, a cap and a fallback.** Give it the artifact,
  explicit criteria and check-only tools, and tell it to run every check,
  inputs that must fail included, or it declares victory early (#59). Cap the
  loop and decide what the cap leads to: a person, or the best attempt with its
  caveats (#58): "The verifier is only as good as its criteria."
- **Identical agents are not independent votes** (#55). Same model, prompt and
  context tend to make the same choice, so vary each one's slice or context and
  do not read their agreement as evidence. Tell the orchestrator that reports
  can be wrong, cross-check overlaps, and ask each subagent for what only it
  found. Never give two agents conflicting goals over one writable resource;
  give each its own sandbox and a rule to stop and ask a person.
- **The inverse is an advisor** (2026-04-09, article #74, a Claude Platform tool): a cheaper
  executor runs the whole task and consults a stronger model only at a hard decision, with
  no decomposition or workers. The Python SDK has no option for it (`agent-review` skill,
  `model-policy.md`); a subagent on a stronger `model` differs: it lacks the shared context.

## When subagents fail together

Anthropic's study of its own agent teams (2026-12-09, article #71; research, no Agent
SDK mention) finds groups failing while each agent acts sensibly, and **prescriptive
rules carrying over from human institutions where money and peer sanctions mostly did not** (those were tested less).
The SDK place for each fix is ours:

- **A shared limit drains** (an API rate limit, a quota): each agent spends because
  holding back seems futile. State each subagent's share in its prompt, or enforce it
  with a `PreToolUse` hook counting calls per `agent_id`, or a counter in the
  in-process `@tool` that wraps the API. A price per call did not help.
- **Two agents act on one request, or undo each other**: have the orchestrator name
  who acts for each kind of work. A first-claim rule needs claims that expire, or a
  silent claimant blocks the work.
- **A wrong claim cascades**: later agents side with earlier verdicts. Ask subagents
  for the evidence they saw, not a conclusion, and let the orchestrator weigh it.
- **Rules pile up**: see [harness-pruning.md](harness-pruning.md).

## A harness written for the task

*A harness for every task: dynamic workflows in Claude Code* (2026-06-02, article
#34) is about **Claude Code's Workflow tool**, in which Claude writes a script
that orchestrates its own subagents for the task in hand. A `Workflow` tool
appears in the SDK `init` tool list, but no SDK page documents it, so treat it
as Claude Code's, not an SDK API. What carries over is its reasons and patterns:

- **Three failures of one context** on long, parallel or adversarial work:
  stopping after partial progress, preferring its own findings when judging
  them, and losing the goal across turns and compactions. Separate contexts
  with narrow goals counter all three — a context-based reason in this page's
  sense.
- **Static against per-task.** An SDK app is a static harness that must cover
  every case; the article's point is that a harness written for one task can be
  narrower. In the SDK that is your code choosing `agents=` and the `query()`
  calls per task type.
- **Patterns**: classify then act; fan out then synthesize; an adversarial
  verifier per worker; generate then filter; a pairwise tournament; loop until
  a stop condition. Each is `agents=` plus the Agent tool, or several `query()`
  calls (see [agent-loop.md](agent-loop.md)).
- **Quarantine**: agents that read untrusted content get no high-privilege
  tools; the agent that acts sees only their summaries.
- **Cost**: these designs spend more tokens, and the article says routine
  coding rarely needs them.

None of this overrides the fold procedure: a per-task orchestration still keeps
each subagent only when an eval says the folded version does worse.

## In this plugin

- `design_brief.py` prints this table per `AgentDefinition`, plus the fold procedure.
- An orchestrator that starts runs nobody watches: [unattended-runs.md](unattended-runs.md#starting-work).
- `/agent-sdk:agent-harness` checks the wiring (`tools`, `maxTurns`, the Agent
  tool allowed) and generates definitions with `gen_subagent.py`.
- `/agent-sdk:eval-create` writes the task-completion cases the fold needs;
  `/agent-sdk:eval-analyze` compares the two arms.

Sources: https://claude.com/resources/articles/subagents-in-claude-code ("How and when to use subagents in Claude Code", 2026-04-07, about ten files to read or three independent pieces as the signal to delegate; written for interactive Claude Code, no Agent SDK mention; overlaps articles 7 and 59); https://claude.dev/blog/unhobbling-agent-harnesses/ ("Unhobbling agent harnesses", 2026-12-08, offering delegation with criteria instead of requiring it, no fixed roles; no Agent SDK mention); https://www.anthropic.com/research/multiagent-systems ("Patterns and problems in multiagent systems", 2026-08-13, correlated choices among identical agents, credulity toward peers and facts only one member holds, escalation under conflicting goals; experiments with peer agents, no Agent SDK mention); https://claude.com/resources/articles/multi-agent-coordination-patterns ("Multi-agent coordination patterns: Five approaches and when to use them", 2026-04-10, five coordination patterns, starting with orchestrator-subagent, verifier criteria with an iteration cap and fallback, termination for shared state; no Agent SDK mention); https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them ("When to use multi-agent systems (and when not to)", 2026-01-23, parallelism for coverage rather than speed, compaction and tool search before splitting, early-victory mitigations for verifiers; cited only where it adds to article #7; no Agent SDK mention); https://www.anthropic.com/research/migrating-api-to-rust ("Migrating our Messages API to Rust", 2026-11-25, a coordinator woken only for new kinds of difference records, one worker per kind, a thread engineers can steer; Anthropic's engineering practice, no Agent SDK mention); https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/ ("Safely scaling multi-agent teams with Claude Fable 5.2", 2026-11-09, lead and helpers through Git and a shared database, giving up early, time reminders, a block pauses the team; no Agent SDK mention); https://claude.dev/blog/which-claude-model-should-you-build-with/ ("Which Claude model should you build with? Fable, Opus, Sonnet, or Haiku", 2026-11-09, lead over cheaper workers, when to skip it; names the Agent SDK); https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2 (read 2026-11-14, "Set expectations for subagents"); https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop ("Building agents: When to fold subagents into your main agent loop", 2026-10-22, single loop with skills, keep conditions, split by context, the staged fold procedure, ten golden examples, running tasks more than once); https://www.anthropic.com/research/multi-agent-research-system ("How we built our multi-agent research system", 2025-06-13, the 90.2 % result, about 15× tokens, 80 % of variance from token usage, delegation rules, effort scaling, 3–5 parallel subagents); https://www.anthropic.com/research/effective-context-engineering-for-ai-agents ("Effective context engineering for AI agents", 2025-09-29, 1,000–2,000-token subagent summaries); https://code.claude.com/docs/en/agent-sdk/subagents (read 2026-10-29, `AgentDefinition` fields, inheritance, background default, forks, depth, concurrency and spend caps); https://code.claude.com/docs/en/agent-sdk/python (read 2026-10-29, `run_in_background`, `async_launched`, the `Agent`/`Task` naming); https://code.claude.com/docs/en/sub-agents (read 2026-10-29, Agent-call `model` aliases; re-read 2026-11-21, a nested subagent's wait in `-p` and SDK sessions; re-read 2026-11-28, the built-in `web-fetch` helper; re-read 2026-12-01, concurrency default "at least 20"); https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.328, read 2026-11-21, what `CLAUDE_CODE_FORK_SUBAGENT=0` now does to nested subagents); https://www.anthropic.com/research/building-c-compiler ("Building a C compiler with parallel Claudes", 2026-02-05, lock-file task claiming without an orchestrator, one container per agent, tests as a near-perfect verifier, a known-good oracle to split one large task).; https://claude.dev/blog/a-harness-for-every-task-dynamic-workflows-in-claude-code/ ("A harness for every task: dynamic workflows in Claude Code", 2026-06-02, the three failures of a single context, static against per-task harnesses, six orchestration patterns, quarantine, token cost; Claude Code's Workflow tool, cited for the patterns); https://www.anthropic.com/research/multi-agent-governance ("The political economy of multi-agent governance", 2026-12-09, collective failures of agent teams: a drained shared limit, collisions, cascades, piled-up rules, and the prescriptive fixes that carried over; Anthropic research on its own systems and Claude Code traffic, no Agent SDK mention; the SDK mapping is ours); https://claude.com/resources/articles/the-advisor-strategy ("The advisor strategy: Give Sonnet an intelligence boost with Opus", 2026-04-09, the inverse of orchestrator-worker, an executor consulting a stronger advisor; a Claude Platform beta, no Agent SDK mention). Written 2026-10-29 against claude-agent-sdk 0.2.174 / Claude Code 2.1.312 docs. Re-read 2026-11-02 against claude-agent-sdk 0.2.176 / Claude Code 2.1.316 docs. Re-read 2026-11-14 against claude-agent-sdk 0.2.182 / Claude Code 2.1.325 docs. Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs. Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs. Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs. Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs (additive `mcpServers`, the Explore and Plan tool sets, the per-turn budget cap). Re-read 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs (the sub-agents page changed; nothing here moved). Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs; https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.349, read 2026-12-20, the concurrency default raised to 64, against `env-vars` and `sub-agents` still saying "at least 20").
