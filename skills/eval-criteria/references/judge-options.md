# How the judge is called, and what that costs

An `llm` grader is one extra model call per sample per run. It is the only
grader that costs anything, so the way it is configured decides most of a
suite's price.

## The call

```python
query(prompt=criteria + evidence,
      options=ClaudeAgentOptions(
          model=judge_model,
          tools=[], allowed_tools=[],
          max_turns=1,
          permission_mode="dontAsk",
          setting_sources=[], strict_mcp_config=True,
          effort="low",
          output_format={"type": "json_schema", "schema": VERDICT}))
```

with

```python
VERDICT = {"type": "object",
           "properties": {"verdict": {"enum": ["PASS", "FAIL"]},
                          "reason": {"type": "string"},
                          "evidence": {"type": "array", "items": {"type": "string"}}},
           "required": ["verdict", "reason"]}
```

Five of those options are not decoration:

* **`tools=[]` as well as `allowed_tools=[]`.** `allowed_tools` only governs
  prompting; `tools=[]` is what actually disables the built-ins. A judge with
  `Bash` available is a judge that can go and check.
* **`strict_mcp_config=True`.** Without it, ambient MCP servers reach a judge
  that was meant to be tool-free.
* **`setting_sources=[]`.** Without it a judge call loaded 21 KB of the host's
  ambient configuration — and cost 17x more for the same verdict.
* **`effort="low"`.** A PASS/FAIL question about text in front of it does not
  need deliberation; higher effort buys a longer `reason`, not a better
  verdict.
* **`output_format`.** The verdict comes back as a parsed object on
  `ResultMessage.structured_output`, so nothing has to parse "PASS" out of
  prose. A judge that answers in a sentence is a judge whose verdict depends on
  a regex.

## The same credential

The judge runs through the same SDK and the same credential as the agent. On a
subscription that means judge calls draw on the same usage window: a nightly
tier with three samples over twenty cases is sixty judge calls competing with
the agent's own runs for the same quota. That is why `concurrency` stays at 1
and why the `pr` tier carries no judge graders.

## Samples and voting

`judge.samples` with `judge.vote: majority` is the default at 3. Keep it odd —
majority over an even number can tie, and `CFG012` says so.

A judge verdict is a distribution, not a measurement. One sample on a
borderline reply flips between runs for reasons unrelated to the agent, and a
suite full of single-sample judges reports flakiness that is entirely its own.

Cost scales linearly with samples; stability improves sub-linearly. Three is
the working default, five for a case that gates a release, and one only for a
criterion so sharp that it cannot be read two ways — at which point a `regex`
grader is usually cheaper and more stable.

## Judge model ≠ agent model

The default for both is `claude-sonnet-5-5`, and `CFG013` reports it as a note
rather than a warning for exactly that reason: the decided defaults collide.

The argument for separating them: a model grading its own output shares its
blind spots. A failure mode it cannot see, it also cannot mark — most visibly
with formatting and hedging conventions it considers normal.

The argument against: two models make verdicts harder to compare across a model
upgrade, and a cheaper judge is a weaker one.

**The cheap option, as of 2026-10-11, is `claude-haiku-5-5`** — $0.10 in and
$0.50 out per Mtok against Sonnet 5.5's $2 / $10, with a 1M context window by
default on every plan and no `[1m]` suffix needed. Two caveats before you reach
for it: its price is a *from* price, because a prompt over 100K tokens costs
more per token, so a judge that reads a whole transcript is not necessarily
twenty times cheaper; and it needs Claude Code **2.1.293+** (the `haiku` alias
resolves to it on the Anthropic API from that release; Bedrock, Vertex, Foundry
and Claude Platform on AWS still resolve `haiku` to Haiku 4.5, which is
retiring). It is the right judge for a yes/no check on short output, and the
wrong one for a rubric that needs the failure explained. **The default does not
change**: `DEFAULT_JUDGE_MODEL` stays `claude-sonnet-5-5` so scores stay
comparable with the ones already recorded. Name Haiku 5.5 per grader instead.

Note that `claude plugin eval` made the opposite choice: its `--judge-model`
default is now "the model Claude Code uses for background tasks", which is not a
fixed id. Pin it — `--judge-model claude-sonnet-5-5` — whenever a plugin-eval
score has to be comparable with an earlier one. And from Claude Code 2.1.299 a
plugin-eval run that ends on an API error scores 0 **without being judged** and
makes the suite exit 1; before, the judge graded whatever the run had produced.

Pick deliberately. `CFG010` and `CFG011` catch the third case, which is the one
that actually breaks: a judge model that is retiring, or already retired, so
every judge call fails and every judged case reports `NOT_EVALUATED`.

## What Anthropic's own judges taught

Published findings, as design guidance for the rubric and the judge set-up
(the runner's call above is this plugin's own contract):

- **The cheapest grader that fits, and a judge that is not the model under test.**
  *Automating eval design and hillclimbing with Claude* (Martin, 2026-09-28;
  written for the `claude-api` skill's `build-eval` and `hillclimb` commands, not
  the SDK) uses a programmatic check whenever the output space is constrained
  (exact match, a label from a fixed set, schema-valid JSON, passing tests: here
  `regex`, `tool_used`, `structured_output`) and a judge only for open-ended
  output, with a rubric of checkable claims rather than a 1–5 scale. "You pick
  the judge model, and it should not be the model you are testing." Before
  trusting a judge, grade a handful by hand and ask whether a person would have
  scored them differently, run it twice on the same output to see that its
  verdict holds, and read a sample of scored transcripts against its verdicts.

- **One call, one rubric, a score and a grade.** Building its research system
  (2025-06-13), Anthropic tried several specialised judges and found that "a
  single LLM call with a single prompt outputting scores from 0.0-1.0 and a
  pass-fail grade was the most consistent and aligned with human judgements".
  The runner's PASS/FAIL verdict with a `reason` is that shape minus the score;
  a rubric that names its criteria gets the rest. People still caught what the
  judge missed there (a bias toward low-quality sources), so read a sample of
  judged transcripts by hand (`/agent-sdk:eval-analyze`).
- **Keep the evaluator separate from the generator, and expect leniency.** The
  long-running-apps harness (2026-03-24) found agents praise their own mediocre
  work; a standalone judge is lenient at first too, but "tuning a standalone
  evaluator to be skeptical turns out to be far more tractable than making a
  generator critical of its own work". That is the case for a separate judge
  model, or at least a separate, skeptical rubric.
- **Calibrate with examples.** The same article calibrated its evaluator with
  few-shot examples carrying detailed score breakdowns, which aligned it with
  the author's taste and reduced score drift across iterations. Put two or three
  worked PASS/FAIL examples, with the reason for each, in a rubric that keeps
  flipping.
- **Some answers cannot be checked against a reference.** For a judgment call
  between reasonable options there is no right answer to grade, and a judge
  comparing to one measures agreement with the rubric's author. *How AI agents
  shape experts' judgment calls* (2026-10-27) could measure how far people
  deferred to an agent only because it assigned the agent's lean at random
  (with leans deliberately strengthened). The plugin's adaptation: run a
  **mirrored pair** of simulated users with opposite stated leans on the same
  case and the same graders, then compare the two recommendations — the same
  in both means the agent judged; one that flips with the lean means it
  deferred. Let the `llm` grader ask whether the agent gave the strongest case
  for each option and asked for the user's reasons before recommending. Build
  the pair with `gen_persona.py --lean` (see
  `skills/eval-simulation/references/personas.md`, "A mirrored pair that
  measures deferral"); it costs two simulated runs.

## Where judge graders belong

| Tier | Judges? | Why |
|---|---|---|
| `pr` | no (`CFG030` warns) | every pull request would pay; free graders catch the failures that matter most |
| `nightly` | yes | reliability needs repeated runs, and repeated runs are where a judge earns its cost |

A judged case is `judge`-tier automatically — the tier of a case is the
cheapest tier that can run it, derived from its graders, never declared.

## When the judge is unreachable

A judge call that fails (retired model, usage limit, backend error) makes the
grader `NOT_EVALUATED`, not `FAILED`. Nothing was measured, so nothing
regressed; the suite exits 3 and the result files say which graders were never
scored.

Sources: `.dev/CONTRACTS.md` §9 (the judge call, confirmed callable as written,
and the measured 17x ambient-config cost) and §3 (the `judge` config block);
`lib/agent_sdk_skills/eval_config.py` (`CFG010`-`CFG013`, `CFG030`,
`VOTE_MODES`); `lib/agent_sdk_skills/graders.py` (`TIER_JUDGE`, the `llm`
spec); https://code.claude.com/docs/en/agent-sdk/structured-outputs
(`output_format`); https://code.claude.com/docs/en/agent-sdk/python
(`query`, `ClaudeAgentOptions`);
https://platform.claude.com/docs/en/about-claude/models/overview and
https://code.claude.com/docs/en/model-config#haiku-5-5-context-window-and-pricing
(Haiku 5.5's price, context window and the 2.1.293 alias);
https://code.claude.com/docs/en/plugin-evals (the `--judge-model` default);
<https://www.anthropic.com/research/multi-agent-research-system> ("How we built
our multi-agent research system", 2025-06-13, the single 0.0–1.0 rubric call with
a pass/fail grade, human review still needed);
<https://www.anthropic.com/research/harness-design-long-running-apps> ("Harness
design for long-running apps", 2026-03-24, evaluator separate from generator,
leniency, few-shot score breakdowns against drift);
<https://www.anthropic.com/research/agents-judgment-calls> ("How AI agents shape
experts' judgment calls", 2026-10-27, deferral measured by randomising the lean
rather than against a reference answer; the mirrored pair is this plugin's
adaptation);
<https://claude.dev/blog/automating-eval-design-and-hillclimbing/> ("Automating eval
design and hillclimbing with Claude", 2026-09-28, the cheapest grader that fits, a
judge model other than the model under test, judge verdicts checked against
transcripts; its prices and API claims are not cited).
Re-read 2026-11-05 against claude-agent-sdk 0.2.178 / Claude Code 2.1.318 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
