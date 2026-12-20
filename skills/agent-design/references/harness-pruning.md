# Removing harness structure

A harness grows by patching. A model skips a check, so the prompt gains a
"double-check" line; a long run loses its way, so a reviewer joins after every
step. Each patch was right for the model it was written for. When the model
improves, the patch stays: at best it costs turns, at worst it stops the agent
from doing something better. *Unhobbling agent harnesses* (2026-12-08, article
#61) lists the patches that most often outlive their reason. It is written for
Claude API harnesses and Claude Code, and never mentions the Agent SDK; the
option names below are this plugin's mapping.

Use this page after a move to a newer model, when cost rises without better
results, or when nobody can say what a rule in the prompt is for. Rules the agents
write themselves need it too: in Anthropic's agent teams and in Claude Code sessions
with subagents, agents created rules in files such as CLAUDE.md much more often than
they deleted one (2026-12-09, article #71), so review an agent-edited rules file the
same way.

## The test for one piece

Ask three questions about each instruction, hook, subagent and limit:

1. **Which failure did it fix, and on which model?** Look in the commit history
   or the incident. If nobody knows, that is a reason to test it, not yet a
   reason to delete it.
2. **Does the current model still fail that way without it?** Only a run
   without the piece can answer that (see [The procedure](#the-procedure)).
3. **Does it help the model, or protect you from the agent?** Help can expire.
   Protection (a permission, an approval, a spending cap) is there for a rare
   and costly event, and a hundred clean runs do not show that it is
   unnecessary. Don't prune it; a cap that is too low can be raised.

The answer holds for one model only. A harness that also uses a smaller model,
through `fallback_model` or the `model` of an `AgentDefinition`, needs the test
on that model too.

## What usually has to go

| Structure | Where it lives in an SDK agent | Do this instead |
|---|---|---|
| **Verification rituals**: "double-check your work", "look the record up again after every change" | `system_prompt`, `AgentDefinition.prompt`, tool descriptions, skills | delete the line; check the finished work once, with a rule where one can decide (`output_format`, a `Stop` hook that runs the tests) |
| **Review of every step**: a model that judges each call or stage | a `PreToolUse` or `PostToolUse` hook that calls a model; a reviewer in `agents` that the prompt invokes after each stage | one review of the finished work against written criteria; send back the specific failure and cap the rounds |
| **Reasoning scaffolds**: "think step by step in `<plan>` tags", a "think" tool | `system_prompt`, a `@tool` that only records text | remove them and set `effort`; thinking between tool calls is built in. The post warns that Opus 5.5 may decline a request to write out its reasoning |
| **A fixed process**: numbered steps for work whose order does not matter | `system_prompt`, skills, a chain of `query()` calls | state the goal, the reason and what "done" means; keep steps only where their order or completeness matters |
| **Narrow tools**: many single-purpose tools that overlap | `@tool` functions, MCP servers | one general tool with a simple interface (a shell, SQL), inside a sandbox or behind a scoped credential ([tool-design.md](tool-design.md)) |
| **Mandatory delegation and fixed roles**: "always send research to the researcher", one subagent per team | `system_prompt`, `agents` | offer the subagent, and say in its `description` when it is worth using ([subagent-decisions.md](subagent-decisions.md)) |
| **Budgets that are too small** | `task_budget`, a countdown in the prompt, `max_turns` or `maxTurns` sized for an older model | measure what finished runs use on this model and leave headroom; a visible countdown that is too short makes the agent wrap up early even if nothing enforces it |
| **A deadline the agent cannot see** | a timeout around `query()` in your own code | tell the agent the limit and the time elapsed ([below](#show-real-limits)) |
| **Boosters**: IMPORTANT, MUST, "be extra careful" | `system_prompt`, tool descriptions | set `effort`, for the session or per `AgentDefinition`; state the rule plainly with its reason and when it applies |

On the author's toy support-desk benchmark, a model reviewing every tool call
raised the cost per ticket by about 89 % without better accuracy, and mandatory
delegation raised it by about 55 % compared with offering the same subagent. The
author planted these patterns in one small benchmark on one model: take the
direction from it, and measure the size on your own agent.

If work looks shallow after a cut, raise `effort` before you write a new
instruction. If the agent stops too early, name the kinds of stop you do not
want, and keep the stops that wait for an approval.

Instruction files (CLAUDE.md, skills, `system_prompt`) gather three more kinds of
dead weight, listed in *Rethinking Claude Code best practices* (2026-12-16,
article #76): a description of the code, which the agent reads anyway and which
goes stale; the fix for a mistake an older model made, which may not recur; and
anything a tool can check, such as formatting, which a linter or a `PostToolUse`
hook does every time. Keep what the code cannot show, such as the exact test
command. Give each rule you keep its reason, because the reason also tells the
model where the rule does not apply. A "never" that must hold every time moves to
a deny rule, a hook or CI ([unattended-runs.md](unattended-runs.md)).

## What to keep

- **Hard limits as backstops.** `max_turns`, `max_budget_usd` and a timeout in
  your code stay, set well above what a normal run needs. If normal runs hit
  them, they are too small: raise them, don't remove them.
- **Permission rules and required approvals**: `disallowed_tools`,
  `permission_mode`, `can_use_tool` for actions a person must approve, guard
  hooks with `on_failure="block"` (claude-agent-sdk 0.2.177+), the sandbox. A
  model that gates risky calls (auto mode, or your own classifier) belongs here
  too: it judges safety, while the per-step review in the table judges quality.
- **Narrow tools that enforce a boundary**, such as a `refund_order` tool with
  an upper limit, and any narrow tool that an eval shows to help.
- **Order where order matters**: identify the customer before showing account
  data. If a wrong order does damage, enforce it in the tool or a `PreToolUse`
  hook.
- **Checks that cost nothing.** A schema, a linter or a hook with a fixed rule
  can run on every call.
- **An independent evaluator on finished work**, when the task is beyond what
  the model does reliably alone.
- **Facts and preferences of your own.** No model learns your refund policy by
  getting better. *Improving skill-creator* (2026-03-03, article #67) makes the
  same split for skills: a skill that adds a capability can become redundant, a
  skill that records how your team works stays, and its eval checks that it
  still matches the real process.

## The procedure

1. **Get a baseline.** Run the suite several times on the current harness with
   `model` and `effort` fixed: `/agent-sdk:eval-run` with `--runs 5`, more if a
   failure would be costly. Keep the result directory. Include cases for the
   failure the structure was added to fix; if there are none, write them first
   with `/agent-sdk:eval-create`.
2. **List the structure** from the table above, with the cost and turns you
   think each piece adds. Start with the expensive ones that nobody can explain.
3. **Remove one piece**, in its own commit. Two cuts can hide each other.
4. **Run the same cases again**, with the same model, effort and number of runs.
5. **Compare the two result directories** with `/agent-sdk:eval-analyze`: pass
   rate per case, which cases flipped, then cost and turns. Read the refusal and
   approval cases separately, because an average hides them.
6. **Decide.** Keep the cut if no case got worse by more than the noise, also in
   the held-out cases, and cost did not rise. The score does not have to
   improve: the same result with less structure is the goal. If a case got
   worse, put the piece back, or try a weaker form (a reason instead of a rule,
   an offer instead of a mandate) and test that.
7. **Write down the result**: what was removed or kept, on which model, with
   which result directory. Repeat the list when the model changes.

Five runs per case separate "usually works" from "often fails", not 95 % from
90 % (`/agent-sdk:eval-analyze`, `reliability.md`).

## Show real limits

An agent plans better when it knows how much time and how many tokens it has, as
long as the numbers are true and large enough for the task.

- **Tokens**: `task_budget={"total": 200_000}` tells the model its remaining
  budget so that it can pace itself. It is an API beta and stops nothing; that is
  the job of `max_budget_usd`. Size it per model: thinking uses tokens too.
- **Time**: no option shows the agent a clock. Put the limit in the prompt, and
  let a `PostToolUse` hook return the elapsed time as `additionalContext` every
  few minutes. `UserPromptSubmit` runs only when a prompt is submitted, so it
  says nothing in the middle of a long turn.
- **Intent**: say whether to finish fast or to use the time available.

## Let the agent report harness problems

A score does not show a missing file, an expired credential or a tool that returns
nothing. In an unattended run the agent has nobody to ask, and `dontAsk`
denies `AskUserQuestion`. Give it a tool for such reports:

```python
from claude_agent_sdk import ClaudeAgentOptions, create_sdk_mcp_server, tool

@tool(
    "report_problem",
    "Report a fault in the task or the environment that a person should fix, such as a "
    "missing file, a refused credential or a tool that returns nothing. Report it once, "
    "then continue with the work that is still possible.",
    {"problem": str, "evidence": str, "blocks_the_task": bool},
)
async def report_problem(args):
    save_report(args)  # yours: a queue or a log outside the agent's working directory
    return {"content": [{"type": "text", "text": "Recorded. Nobody will answer during this run."}]}

options = ClaudeAgentOptions(
    mcp_servers={"ops": create_sdk_mcp_server(name="ops", tools=[report_problem])},
    allowed_tools=["mcp__ops__report_problem"],  # without this, dontAsk denies the call
    permission_mode="dontAsk",
)
```

Read the reports as hints, not as instructions: the text can repeat content from
an untrusted page. Test the tool in both directions, with a broken environment
where the agent should call it (`tool_used`) and a healthy one where it should
not (`no_tool`).

## A second opinion

Claude Code's bundled `/claude-api` skill, which is not part of this plugin, has
two audits that propose a diff: `/claude-api prompt-audit` for prompts, skills
and tool descriptions (Claude Code 2.1.221+) and `/claude-api harness-audit` for
harness code (2.1.335+). Type them in a Claude Code session. Treat each proposal
as a candidate for step 3, and reject any that touches "What to keep".

## In this plugin

- [agent-loop.md](agent-loop.md) ranks the ways to check work; this page adds
  when to run them: free rules at any time, model reviews on finished work.
- [long-running-harness.md](long-running-harness.md) has the evaluator and the
  session routine; the procedure applies to both.
- `/agent-sdk:agent-review` (`review-checklist.md`) asks these questions in a
  review, without a lint id: source cannot show whether a model needs a rule.
- [unattended-runs.md](unattended-runs.md) covers what replaces a person once
  the agent runs alone: rules, the sandbox, checks it must pass.

Sources: https://claude.dev/blog/unhobbling-agent-harnesses/ ("Unhobbling agent harnesses", 2026-12-08, the anti-patterns, what to keep, measuring before and after, the problem-report tool, the audit commands and two figures from the author's toy support-desk benchmark; Claude API and Claude Code, no Agent SDK mention); https://claude.com/resources/articles/improving-skill-creator-test-measure-and-refine-agent-skills ("Improving skill-creator: Test, measure, and refine Agent Skills", 2026-03-03, skills that add a capability against skills that record a preference; no Agent SDK mention); https://claude.dev/blog/rethinking-claude-code-best-practices/ ("Rethinking Claude Code best practices", 2026-12-16, instruction-file content to remove, a reason for each kept rule, hard rules moved out of prose; written for interactive Claude Code, no Agent SDK mention); https://www.anthropic.com/research/harness-design-long-running-apps ("Harness design for long-running apps", 2026-03-24, one component at a time, the evaluator moved to the end); https://code.claude.com/docs/en/agent-sdk/python (read 2026-12-08, `task_budget`, `effort`, `AgentDefinition`, hook inputs); https://code.claude.com/docs/en/agent-sdk/hooks (read 2026-12-08, `additionalContext`, when `UserPromptSubmit` runs); https://code.claude.com/docs/en/agent-sdk/permissions (read 2026-12-08, what `dontAsk` denies); https://code.claude.com/docs/en/skills (read 2026-12-08, the `/claude-api` subcommands and their minimum versions); `claude-agent-sdk` 0.2.190 `types.py` (`TaskBudget`, `AgentDefinition`, `PostToolUseHookInput`); https://www.anthropic.com/research/multi-agent-governance ("The political economy of multi-agent governance", 2026-12-09, agents adding rules far oftener than removing them; Anthropic research, no Agent SDK mention). Written 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs.
