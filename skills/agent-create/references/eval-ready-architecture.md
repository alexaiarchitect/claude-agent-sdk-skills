# What makes an Agent SDK agent evaluable

An agent that works is not the same thing as an agent you can test. The
difference is five properties, and none of them is about the agent's quality:
they are about whether a second program can obtain the agent, run it, and get
the same answer twice.

This is why `/agent-sdk:agent-create` never writes the agent. The app is the
easy part and the official `agent-sdk-dev` plugin already writes one. What is
usually missing is the seam.

## 1. Injectable options

The runner has to *obtain* `ClaudeAgentOptions` before the session starts, so
it can override the model, narrow the tools, cap the budget and force the
isolation defaults. That is only possible when the options are built by
something a second process can call:

```python
def build_options() -> ClaudeAgentOptions:      # injectable
    return ClaudeAgentOptions(model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"), ...)

async def main() -> None:                        # NOT injectable
    options = ClaudeAgentOptions(...)            # exists only inside this process
```

The second shape is `AGT003`. Everything downstream inherits the problem: a
case cannot pin a model, so results drift with the CLI's default; a case cannot
narrow the tools, so an adversarial case cannot prove the agent *chose* not to
call something it was never offered.

Several modules that each build options, and none named `build_options`, is
`AGT002` — the same problem with a different cause. Name the entry point in
`evals/eval_config.json` and it goes away.

## 2. Deterministic tools

A grader compares a run against an expectation. If the tool underneath returns
a different answer each time, the comparison measures the backend. Two ways
out, and they compose:

* **In-process tools over fixed data.** `@tool` functions over a dict or a
  SQLite file in the run's working directory. This is what the plugin's own
  fixture agent does.
* **Mocks.** `evals/mocks/<server>/<tool>.md` replaces a server with canned
  answers for the duration of a case. Use these for anything you do not own:
  a payment API, a search index, another team's service.

A case that talks to production is not an eval; it is a smoke test with a
grader attached, and it will fail on the day the backend is slow.

## 3. A stable entry point

`agent:build_options` — module, colon, function. It is written down in one
place (`evals/eval_config.json`), overridable per case (`agent:` in the
frontmatter) and per environment (`AGENT_ENTRY`). See
[entry-point-convention.md](entry-point-convention.md).

## 4. Isolation

By default the SDK loads the developer's user, project and local settings and
their `CLAUDE.md`, exactly as the CLI does. That makes a run depend on the
machine it ran on — and it is expensive: with ambient settings loaded, the
measured cost of the same case was 17x. The runner therefore forces
`setting_sources=[]` and `strict_mcp_config=True` unless a case explicitly
overrides them, and records the choice in the trace's `init` event.

This is not full isolation. Builtin plugins and their skills still load, and so do
managed policy settings and the global `~/.claude.json` (claude-code-features docs,
read 2026-11-28); a case that depends on one is still machine-dependent. What it buys is that two
developers running the same suite compare the same thing.

## 5. A pinned model

`CLAUDE_MODEL` in `.env`, read by `build_options()` and by the config's
`"model": "${CLAUDE_MODEL:-claude-sonnet-5-5}"`. Without it the SDK inherits
Claude Code's default, which is not the same model on every machine or in every
week, and a suite that silently changes model is a suite whose regressions are
uninterpretable.

## 6. A way for the agent, and the suite, to check the work

Anthropic's Agent SDK write-up (2025-09-29) frames every agent as a loop of
gather context → take action → **verify work** → repeat, and ranks the ways to
verify from most to least robust. The same ladder decides which grader to write
first:

| Verification (article) | What it looks like | Runner grader |
|---|---|---|
| clearly defined rules, with the failed rule and the reason reported | a linter, a schema, an exact value, a file that must exist | the free graders: `file_exists`, `regex`, `structured_output`, `terminal`, `tool_used`, `tool_order`, `trajectory`, `no_tool`, `budget` |
| visual feedback | a screenshot or render checked for layout | no built-in grader: have the agent write the render, then grade that file |
| LLM as judge | another model grading fuzzy qualities such as tone | an `llm` grader with a rubric |

The article calls the judge "generally not a very robust method" with a latency
cost, so reach for it last and only where a rule cannot express the check. The
same order serves the agent itself: an agent that can run the linter or the
schema check on its own output catches mistakes before they compound. A rule
enforced by a `PreToolUse` guard hook is the top rung only if a crash cannot
skip it: register the guard with `HookMatcher(..., on_failure="block")`
(claude-agent-sdk 0.2.177+), or a callback that raises lets the call through.

**Let code, not the agent, decide what is proven.** Anthropic's PR-review
cookbook (an Agent SDK crew that finds, proves and fixes bugs) gives every
session a JSON shape for its answer (`output_format`) plus turn and dollar caps,
and never lets an agent grade itself: the agent writes a test, the app runs it on
the code before and after the change, and a rule in the app's code counts the
bug as proven only if the test fails after and passes before, the same on two
runs. A fix counts only if app code reruns the tests and finds the proving test
passing, nothing else broken, no protected file touched and a real change. Build
the same seam: schema-checked output per step, and a verdict computed by code
that a free grader can read.

Judgment calls have no rule to check against. Where the agent recommends one of
several reasonable options, have it give the best case for each and ask the
user's own view before offering its pick: Anthropic's study of experts working
with an agent found they mostly followed whichever option the agent leaned
toward, without noticing — so design that in now, and test it with the mirrored
persona pair in `/agent-sdk:eval-simulation`.

## The readiness checklist, as the script reports it

| Check | Finding when missing | Why it blocks evaluation |
|---|---|---|
| entry point, injectable | `AGT003` / `AGT002` | the runner cannot obtain or override options |
| not the retired SDK | `AGT030` | `claude_code_sdk` / `ClaudeCodeOptions` no longer import |
| `.env.example` | `AGT021` | nobody knows which variables matter |
| `.env` gitignored | `ENV020` | a credential reaches the repository |
| `evals/` with a config | gap | no model pin, no tiers, no thresholds |
| at least one case | gap | nothing to replay; claims rest on memory |
| runner copy | `DEP001`-`DEP004` | nothing can run, or runs an unknown version |
| `evals/results/` gitignored | `EVC070` | traces carry prompt and tool-result text |
| pytest gate | gap | the suite runs only when someone remembers |

Run `readiness.py <project>` rather than reading this list: it reports what is
actually there, and the findings carry their own fixes.

Sources: `lib/agent_sdk_skills/layout.py` and `discover.py` (the checks and
their ids); `.dev/CONTRACTS.md` §1.2 (the isolation defaults the runner forces,
and the 17x measurement behind them);
https://code.claude.com/docs/en/agent-sdk/python (`ClaudeAgentOptions`,
`setting_sources`, `strict_mcp_config`);
https://code.claude.com/docs/en/agent-sdk/custom-tools (in-process `@tool`
servers); https://code.claude.com/docs/en/agent-sdk/configuration (choosing a
model); <https://claude.com/resources/articles/building-agents-with-the-claude-agent-sdk>
("Building agents with the Claude Agent SDK", 2025-09-29, the agent loop and the
rules → visual feedback → LLM-as-judge verification ladder); the runner's grader
types in `.dev/CONTRACTS.md` and `eval-criteria/references/grader-catalog.md`;
<https://www.anthropic.com/research/agents-judgment-calls> ("How AI agents shape
experts' judgment calls", 2026-10-27, best case for each option and asking the
user's view before recommending);
<https://code.claude.com/docs/en/agent-sdk/hooks#block-the-action-when-a-callback-fails>
(`on_failure`); <https://code.claude.com/docs/en/agent-sdk/claude-code-features> (read 2026-11-28,
managed policy and `~/.claude.json` still read with no setting sources); `anthropics/claude-cookbooks` `claude_agent_sdk/pr_review_crew/pr_review_crew.ipynb` at `5484c26` (2026-12-09, "Unblocking Code Review with the Claude Agent SDK", read 2026-12-13: a JSON answer shape and caps per session, proof by a test that app code runs on both versions, a fix rule in code). Re-read 2026-11-04 against claude-agent-sdk 0.2.178 / Claude Code
2.1.318 docs.
Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
