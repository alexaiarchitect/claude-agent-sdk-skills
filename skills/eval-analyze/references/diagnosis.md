# Diagnosis: the quadrant and the divergence point

## The quadrant

Two kinds of grader look at two different things. Trajectory graders
(`trajectory`, `tool_used`, `tool_order`, `no_tool`, `hook_event`) judge the
path: which tools ran, in what order, with what arguments, and which did not
run. Answer graders (`llm`, `regex`, `final_text`, `structured_output`) judge
the last message. Cross them:

| Quadrant | Path | Answer | What it usually means | Where the fix belongs |
|---|---|---|---|---|
| Q1 | good | good | the case is a guard; keep it | nowhere |
| Q2 | good | weak | the work was done and the answer under-reports it; often the grader is too strict on wording | the grader, or the prompt's answer format |
| Q3 | weak | good | the answer reads well and the agent skipped, reordered or invented the work behind it | the system prompt's ordering and refusal rules; check whether the answer was grounded in tool output at all |
| Q4 | weak | weak | a plain logic failure | the agent |

Q3 is the reason trajectory graders exist: every answer-only grader passes it.
A refusal case that scored with `IN_ORDER` or `ANY_ORDER` cannot land in Q3
because those match types allow extra calls; the reviewer warns about that
combination (`EVC041`).

A case with graders of only one kind cannot be placed. The summary prints
"n/a" and the fix is to add the other kind, usually a `trajectory` grader
generated from a reviewed trace by `/agent-sdk:eval-create`.

## The divergence point

The first tool call where the actual trajectory parts from the expected one.
Everything after it is downstream noise, so that is where a fix belongs. Four
kinds:

| Kind | The actual run | Typical cause |
|---|---|---|
| `missing` | never made an expected call | the prompt does not require it, or an earlier result satisfied the agent |
| `extra` | made a call that was not expected | the prompt does not forbid it; a lenient match type hides it |
| `wrong_tool` | a different tool at that position | tool descriptions overlap |
| `arg_mismatch` | the right tool with different arguments | normalization, a value taken from the wrong place |

An early `arg_mismatch` followed by correct-looking calls is a **cascading
error**: step one normalized something wrong and nothing revalidated it. The
symptom is at the end; the cause is at the start.

`/agent-sdk:agent-debug`'s `analyze_trace.py` computes the divergence from the
trace and the case's `trajectory` grader; this skill tells you which trace to
hand it (the worst run's `trace` field in the result file).

Fix one divergence at a time, at one surface, and re-run: two fixes in one round
leave no way to say which moved the score (keep it only if train and held-out both
improve, `reliability.md`). After two or three rounds that do not move it, stop
editing and sort every remaining failure by cause: an ambiguous case, a harness
error, variance, or a legitimate failure of the agent (Martin, 2026-09-28, the
`claude-api` skill's hillclimbing method). When cases come from public history
(published bugs, well-known repos), add a fifth cause, memorization: ask the model
about each item with no tools, include invented items as a control, and read the
items no model recalls separately (article #54, 2026-12-02).

## Signatures worth recognising in a trace

- **loop**: the same tool with the same arguments three or more times running;
- **oscillation**: A, B, A, B;
- **stall**: a result with no tool call and no final text;
- **unknown tool**: a call to a name the agent does not have (often a mock
  named differently from the real server);
- **error cascade**: two or more consecutive tool results with `is_error`;
- **capped**: `terminal_reason` of `max_turns` or a `max_budget_usd` subtype;
- **asked and stopped**: the last message is a question, and a single-turn case
  has nobody to answer it. Decide what the question shows. If the task is really
  unclear, the case is at fault, or asking is the right answer and the grader
  should accept it. If the agent could have looked the answer up, it is a failure.
  In production, count these stops: an agent that stops to ask is one kind of
  oversight, and the same question again and again points to a gap in the task
  (2026-02-18, article #69).

---

Sources: this plugin's `lib/agent_sdk_skills/trajectory.py` and
`skills/eval-analyze/scripts/summarize_results.py`; the trajectory-versus-outcome
framing follows Anthropic's engineering post
<https://www.anthropic.com/research/demystifying-evals-for-ai-agents>
("Demystifying evals for AI agents", 2026-01-09, judging outcomes versus
trajectories);
<https://claude.dev/blog/automating-eval-design-and-hillclimbing/> ("Automating eval
design and hillclimbing with Claude", 2026-09-28, one change per round, sorting failures by cause after two or three stalled rounds; written for the `claude-api`
skill's `hillclimb` command, cited for its method).
<https://www.anthropic.com/research/finding-logic-bugs> ("Finding logic bugs without general-purpose
bug oracles", 2026-12-02, a memorization check with invented items as a control and results on the
never-remembered subset; security research, no Agent SDK mention);
<https://www.anthropic.com/research/measuring-agent-autonomy> ("Measuring AI agent autonomy in practice", 2026-02-18,
stops that the agent starts itself as a form of oversight; a usage study, no Agent SDK mention).
Re-read 2026-11-05 against claude-agent-sdk 0.2.178 / Claude Code 2.1.318 docs.
