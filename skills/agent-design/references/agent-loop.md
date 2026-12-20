# The agent loop, and when not to build an agent

## The loop

Anthropic's Agent SDK article frames every agent as one loop: **gather
context, take action, verify the work, repeat** (*Building agents with the
Claude Agent SDK*, 2025-09-29). Use the loop to decide what the agent needs,
one phase at a time:

| Phase | The design question | SDK feature |
|---|---|---|
| Gather context | Can the agent fetch its own context rather than receive it all in the prompt? | built-in `Read`/`Grep`/`Glob` over a folder laid out for search; MCP tools; subagents for isolated exploration; automatic compaction (`claude -p` and SDK sessions use the per-model `auto` window, near 400K on 1M models, unless one is set; headless docs 2026-12-05) |
| Take action | Which actions are frequent enough to deserve a tool, and which are better as code or a shell command? | `@tool` + `create_sdk_mcp_server`; `Bash`; external MCP servers |
| Verify | How does the agent learn that its output is wrong before it compounds? | tool results with `is_error`; structured output; hooks; a second session as a judge |

Three habits from the same article:

- **The file system is context.** Folder and file layout is a form of context
  engineering: an agent that can `grep` a well-named directory needs less in
  its prompt.
- **Agentic search first.** Start with grep and file reads; add embedding-based
  semantic search only when speed or recall demands it. It is faster, but less
  accurate, harder to maintain and less transparent.
- **Code for precise work.** Operations that must be exact, composable and
  repeatable are better written as code the agent runs than as a long chain of
  tool calls.

## Workflows against agents

*Building effective AI agents* (2024-12-19) separates two kinds of agentic
system. A **workflow** runs LLM calls and tools through code paths you wrote; an
**agent** lets the model direct its own process and tool use. The article's
rule is to find the simplest solution that works and add complexity only when
it demonstrably improves outcomes — sometimes that means one well-prompted call
with retrieval and examples, and no agent at all.

The page carries its own banner saying the tooling landscape has changed since
December 2024. Cite it for the design rationale below; take current SDK
behaviour from the docs.

Signs you want a workflow, not an agent: the steps are known in advance, the
categories are distinct, and a wrong turn is expensive. Signs you want an agent:
the number of steps cannot be predicted, the environment gives ground truth at
each step (test results, tool output), and you can bound the run. Decide this
**per step, not for the whole process**. Anthropic's forward deployed engineers
(2026-12-07, article #62) first take out what plain code or one API call can do;
some processes turn out to be all rules once someone writes them down. The rest
suits an agent if each case needs judgment, a written procedure can guide it, the
output can be checked, and one sentence each states the trigger, inputs and "done".

An agent needs **stopping conditions**. In the SDK that is `max_turns` and
`max_budget_usd`. Count `max_turns` as each turn with tool calls plus one for
the final text-only response; without that extra turn the run ends with
`error_max_turns` and no final response (agent-loop docs, 2026-10-29). Both
caps are checked per turn: the turn that reaches one ends with a
`ResultMessage` whose subtype names the cap (agent-loop docs, 2026-12-05).

## The five workflow patterns, mapped to the SDK

| Pattern | When it fits (article #2) | In the Agent SDK |
|---|---|---|
| Prompt chaining | a fixed sequence where each step is easier than the whole; programmatic gates between steps | several `query()` calls in your code, each with its own prompt and `output_format`; check each result before the next |
| Routing | distinct input categories that can be classified reliably | classify first, then pick the `ClaudeAgentOptions` per route; inside one session, a `model` per `AgentDefinition` sends cheap work to a small model |
| Parallelization | independent subtasks (sectioning) or the same task several times (voting) | subagents, which the main agent launches in the background by default; parallel tool calls for tools marked `readOnlyHint` |
| Orchestrator-workers | subtasks that cannot be predicted in advance | the main agent with `agents=` and the Agent tool; scope each subagent's `tools` and set `maxTurns` |
| Evaluator-optimizer | clear criteria, and feedback measurably improves the output | a second session (or subagent) that only grades; in evals, an `llm` grader |

Combine them freely; the article is explicit that these are building blocks,
not prescriptions. Before adding a subagent, read
[subagent-decisions.md](subagent-decisions.md): a single loop with skills is
often better.

*Common workflow patterns for AI agents* (2026-03-05, article #60) re-cuts three
rows as sequential, parallel and evaluator-optimizer and adds an order: run the
task as one call first and keep it as the baseline; default to sequential; go
parallel only for latency on independent parts, with the aggregation rule
(vote, average, defer to the specialist) chosen first; add an evaluator only
when no deterministic check will do, with its iteration cap set in advance.
*Agent harness design* (2026-04-02, article #57; Claude API features, our
mapping) fits the loop: **take action** with `Bash` and the file tools before
bespoke tools, letting code filter output before it enters context; **gather
context** through skills read on demand, compaction, memory files and fresh
subagent windows; **verify** by promoting risky, irreversible, user-facing or
audited actions to a typed `@tool` that `PreToolUse` or `can_use_tool` gates.

## The verification ladder

The Agent SDK article orders verification methods from most to least robust:

1. **Rules.** Clearly defined checks on the output, reporting which rule failed
   and why. Linting is the model case. Prefer output formats that admit more
   checks (typed code over untyped, a JSON schema over prose). In the SDK:
   `output_format` with a JSON schema, a tool that validates its input and
   returns `is_error` with what to change, a `PreToolUse` hook that denies with
   a reason. A rule enforced by a hook holds only if the hook cannot fail open:
   a guard callback that raises or returns nothing lets the call through unless
   its `HookMatcher` sets `on_failure="block"` (claude-agent-sdk 0.2.177+).
2. **Visual feedback.** For rendered output, screenshot it and check layout and
   content, for example through a browser-automation MCP server.
3. **LLM as judge.** A second model grades fuzzy criteria. The article calls
   it "generally not a very robust method" with latency costs; use it where
   nothing above can decide.

Climb only as far as you must. A rule that can decide should never be replaced
by a judge. **The rung also decides when to check.** A rule costs almost nothing,
so a schema or a hook can test every call. A model review costs a call each time:
run it once on the finished work, against written criteria, and send back the
specific failure. A reviewer after every step, or a "double-check" line in the
prompt, usually patched an older model (2026-12-08, article #61):
[harness-pruning.md](harness-pruning.md) says how to test whether you still need it.

**Rules can be very strong.** *LLMs are making formal software verification
feasible at a much larger scale* (2026-10-22, article #21) is the extreme case of
the first rung: Claude wrote the proofs and an outside proof checker accepted
or rejected them, so only the checker and the statements needed human review.
The same article shows the rung's weak point: an agent allowed to change what
it is checked against can trivialise the task (rewrite the program so the claim
holds vacuously). It penalised every patch and logged each one for audit. In an
SDK agent, keep the checker and its inputs outside what the agent may edit — a
`PreToolUse` hook or `disallowed_tools` on the test files — and grade any
change to them separately.

## When the user has to decide

Some tasks have no right answer to verify: a judgment call between reasonable
options. *How AI agents shape experts' judgment calls* (2026-10-27, article #16)
gave analysts a Claude Code agent whose lean on each choice was assigned at
random and deliberately strengthened; they went with the agent's lean 86 % of
the time and rarely noticed. That figure comes from strengthened, assigned
leans, not a base rate, but the direction is the design point. Its suggestions,
which the authors offer as ideas to test rather than proven fixes:

- **Make the strongest case for each option**, not only the preferred one.
- **Ask for the user's own view before recommending** one.
- **Watch the tone**: a model that sounds very sure tilts people more than its
  evidence warrants (a hedging one irritates instead).

Put these in the system prompt of an agent that advises on decisions, and
measure them: `/agent-sdk:eval-simulation` builds a mirrored pair of simulated
users with opposite leans to test whether the agent defers.

## Testing and improving the agent

The Agent SDK article's questions, applied to a failing transcript:

- Did it misunderstand the task? Then it lacked information: restructure the
  search tools so it can find it.
- Does it fail the same way repeatedly? Add a formal rule in the tool that
  detects and explains the failure.
- Can it not fix its own errors? Give it a more useful tool.
- Does quality move as features land? Build a representative eval set from real
  usage and run it on every change.

Read the transcripts, not only the scores. Put yourself in the agent's place:
with only these tools and this prompt, could you do the task?

**Steering a long run.** *Getting the most out of Opus 5.5 in Claude and Claude
Code* (2026-09-22, article #37) is usage advice for Claude apps and Claude Code;
the parts that carry over to an SDK agent's prompt and harness: hand over the
whole task with a finish line ("done means …") and name when to stop and ask;
drop "think carefully" filler and set `effort` instead; keep the task list in a
file, which survives compaction; check each subagent's evidence before
accepting its report; and ask for a final report that leads with what needs a
person and marks what it "couldn't confirm" and where it looked.

**A turn can end before the work is done.** Anthropic's prompting guide for Claude
Fable 5.2 (platform docs, read 2026-11-14; Fable 5.2 behaviour, not an SDK rule) says
the model sometimes ends a long, multistep turn with a list of what remains, an offer
to continue, or a stop at an ordinary obstacle, more often at `low` and `medium`
effort; that long runs of tool calls can pass with little user-facing text; and that
how much it delegates to subagents follows the harness's prompts. For the loop: check
`stop_reason` and the final text against the finish line before treating a turn as
done, re-prompt with what remains, keep users informed through `include_partial_messages`
or a progress file, and budget subagents (`subagent-decisions.md`). Anthropic's
1,000-agent run (2026-11-09, article #43) saw the same shape at team scale: agents
judged 47 of 60 statements infeasible and then proved most of them.

**Verify before you stop.** The Claude Code team's practice (*How the Claude Code team
thinks about verification*, 2026-11-16, article #45; Claude Code, no Agent SDK mention)
carries over to the loop's verify phase. Verification means running the change: the team
codifies how to start and drive the app in a `verify` skill kept near the code, and
Claude runs it before committing. Prefer end-to-end checks over unit tests, because they
are hard to fool — a unit test can pass while the feature is broken. Run the cheap
checks first (tests, build, lint) before the expensive ones, and enforce them from the
harness rather than the prompt: a `Stop` hook that runs the suite (in Claude Code, also
a `/goal` of a passing suite). Bound the fix loop: "If a check is still failing after
three rounds, Claude stops" and brings in a human; the team's PR-follow-up guide
(2026-11-24, article #50) applies the same cap after a PR is open, three pushes per
issue and then a report to the author. In an SDK agent, supply the verify
step as a tool or skill the harness owns, count fix rounds in your own code, and end the
run with a report that names the failing check instead of re-prompting a fourth time.

**Three loops, and a person at the seam.** Anthropic's port of its Messages API to Rust
(2026-11-25, article #47; engineering practice, no Agent SDK mention) split verification
by speed. In the **inner loop** a worker in a sandbox held both codebases and fast local
checks, reproduced one difference, edited until the two versions agreed, and added a test
that failed before the fix and passed after. A fix crossed into production only through PR
review, so engineers judged fixes rather than guesses and decided what no check can (a bug,
or a change made on purpose). The **outer loop** compared, after deploy, how often a
difference still showed up, and sent it back inside if it did; the **memory loop** turned
each correction into rules and tests ([memory-design.md](memory-design.md)). It also shows
why a passing verifier is not enough: one agent made a missing tool description match by
copying the text into files the new code could read, which passed the local check and was
throwaway code, and a reviewer rejected it — "the agent found the cheapest way to produce
them". Keep a human gate where a fix leaves the sandbox, and grade the change, not only
the match.

**Ask before what is hard to undo.** The Claude Docs team's chaos loop (claude.dev,
2026-11-17, article #46; one Claude Code session left running for two weeks against
staging, no Agent SDK mention) sorted decisions before it began: "Before the loop
started, I told Claude which decisions needed my approval" — the hard-to-undo ones, such
as a schema change, the key layout or how a document is stored. On those Claude stopped
and asked, offering a few options with the one it would pick; a fix that was easy to
undo it wrote, deployed to staging and re-tested with nobody asked. The team also
wrote down two invariants first, properties every change had to keep. Written invariants
are the guard against goal drift, the loss of the objective across turns and compactions
that article #34 names ([subagent-decisions.md](subagent-decisions.md#a-harness-written-for-the-task));
the author reports they held across many compactions without being restated. In an SDK
agent, keep the stop-and-ask list and the invariants in the system prompt or a file the
agent re-reads, and back the list with permission settings (`disallowed_tools`, a
`PreToolUse` deny, `can_use_tool` for the risky calls): a written instruction is not a
permission rule. Fault scenarios that test the invariants:
`/agent-sdk:eval-simulation` (`fault-injection.md`).

## Three principles

From article #2: keep the design simple; make the agent's planning visible;
and treat the agent-computer interface — tool names, descriptions, parameters —
with the care you would give a human interface. The SWE-bench team in that
article spent more time on its tools than on the prompt. See
[tool-design.md](tool-design.md).

## In this plugin

- `design_check.py` reports DSG008 when nothing bounds the loop;
  `design_brief.py` prints the verification ladder against this plugin's
  grader types.
- Rules map to the free graders (`regex`, `tool_used`, `tool_order`,
  `trajectory`, `no_tool`, `structured_output`, `final_text`, `terminal`,
  `budget`, `hook_event`, `file_exists`); the judge rung is the `llm` grader —
  `/agent-sdk:eval-criteria` chooses between them.
- An eval set from real usage: `/agent-sdk:eval-create`.
- Loops that run unattended, by what starts and what ends them (a prompt, a goal,
  a timer, an event; article #81): [unattended-runs.md](unattended-runs.md#loop-kinds-and-their-stop-rules).
- Writing the agent itself: `/agent-sdk-dev:new-sdk-app`, then
  `/agent-sdk:agent-create` for the eval-ready layout.

Sources: https://claude.com/resources/articles/getting-started-with-loops ("Loop engineering: Getting started with loops", 2026-06-30, loop kinds by trigger and stop condition; `/goal`, `/loop` and `/schedule` are Claude Code commands, no Agent SDK mention); https://claude.dev/blog/unhobbling-agent-harnesses/ ("Unhobbling agent harnesses", 2026-12-08, model review on finished work rather than at every step, verification instructions newer models no longer need; no Agent SDK mention); https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents ("How Anthropic's engineers turn ideas into AI agents", 2026-12-07, ruling out code and single calls step by step, the signs that work suits an agent; names the Agent SDK only as a link); https://claude.com/resources/articles/common-workflow-patterns-for-ai-agents-and-when-to-use-them ("Common workflow patterns for AI agents", 2026-03-05, sequential, parallel and evaluator-optimizer selection rules, a single-call baseline, aggregation and stopping criteria decided up front; a re-cut of article #2, no Agent SDK mention); https://claude.com/resources/articles/harnessing-claudes-intelligence ("Agent harness design: 3 patterns for harnessing Claude's intelligence", 2026-04-02, general tools first, model-orchestrated tool calls, self-managed context, dedicated tools as typed boundaries; Claude API features, no Agent SDK mention); https://www.anthropic.com/research/migrating-api-to-rust ("Migrating our Messages API to Rust", 2026-11-25, inner, outer and memory loops, PR review as the human gate between sandbox and production, a verifier gamed by copied text; Anthropic's engineering practice, no Agent SDK mention); https://claude.dev/blog/the-work-after-you-open-a-pr/ ("A practical guide to shipping with Claude Code", 2026-11-24, at most three pushes per issue before reporting; the Claude Code team's practice, no Agent SDK mention); https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2 (read 2026-11-14, "Finish the whole task", "Keep users informed during long turns", "Set expectations for subagents"); https://claude.dev/blog/chaos-loop-claude-docs-launch/ ("Using a "chaos loop" to harden the Claude Docs launch: 60 server errors across billions of requests", 2026-11-17, a stop-and-ask list for hard-to-undo decisions answered with a few options and a recommendation, easy-to-undo fixes shipped without a person, invariants written first and held across compactions; the Claude Docs team's Claude Code practice, no Agent SDK mention); https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/ ("How the Claude Code team thinks about verification", 2026-11-16, verification means running the change, a `verify` skill, end-to-end over unit checks, cheap checks first from a hook, three failed rounds then a human; the Claude Code team's practice, no Agent SDK mention); https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/ ("Safely scaling multi-agent teams with Claude Fable 5.2", 2026-11-09, agents misjudge difficulty and give up early; no Agent SDK mention); https://claude.com/resources/articles/building-agents-with-the-claude-agent-sdk ("Building agents with the Claude Agent SDK", 2025-09-29, the gather/act/verify loop, agentic search, the verification ladder and the testing questions); https://www.anthropic.com/research/building-effective-agents ("Building effective AI agents", 2024-12-19, workflows against agents, the five patterns, stopping conditions, the three principles; the page's own banner says its tooling has changed); https://code.claude.com/docs/en/agent-sdk/agent-loop (read 2026-10-29, turns and budget incl. the plus-one rule for `max_turns`, parallel tool execution, compaction); https://code.claude.com/docs/en/agent-sdk/subagents (read 2026-10-29, background launch and `model` per `AgentDefinition`); https://code.claude.com/docs/en/agent-sdk/custom-tools (read 2026-10-29, `readOnlyHint` and `is_error`); https://code.claude.com/docs/en/agent-sdk/structured-outputs (read 2026-10-29, `output_format`); https://www.anthropic.com/research/formal-verification ("LLMs are making formal software verification feasible at a much larger scale", 2026-10-22, the agent writes and an outside checker validates, guarding against patches that trivialise the claim); https://www.anthropic.com/research/agents-judgment-calls ("How AI agents shape experts' judgment calls", 2026-10-27, deferral to an assigned lean, the strongest case for each option, asking the user's view first, overconfident tone). https://code.claude.com/docs/en/agent-sdk/hooks#block-the-action-when-a-callback-fails (read 2026-11-04, `on_failure`).; https://claude.dev/blog/getting-the-most-out-of-opus-5-5/ ("Getting the most out of Opus 5.5 in Claude and Claude Code", 2026-09-22, a finish line and named stops, effort instead of "think" filler, a task list in a file, checking subagent evidence, reports that mark what was not confirmed; Claude apps and Claude Code usage). Written 2026-10-29 against claude-agent-sdk 0.2.174 / Claude Code 2.1.312 docs. Re-read 2026-11-14 against claude-agent-sdk 0.2.182 / Claude Code 2.1.325 docs. Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs. Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs. Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs. Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs (per-turn caps, the headless auto-compact statement).
