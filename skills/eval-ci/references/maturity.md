# The maturity ladder, and how to climb one rung

`assess_maturity.py` reports a level from L0 to L5. Every level is defined by a
file on disk, never by intent, so it is a measurement rather than an opinion.

| Level | Name | Evidence the script looks for |
|---|---|---|
| L0 | Vibe checks | no cases under `evals/` |
| L1 | Cases exist | one or more `evals/<case>/prompt.md` |
| L2 | Run at least once | a `evals/results/<timestamp>/` directory **and** a runner copy under `evals/runner/` |
| L3 | Gated automatically | a workflow whose step runs the runner, or `tests/test_evals.py` |
| L4 | Judged and repeated | `eval_config.json` has both `pr` and `nightly` tiers, the nightly tier lists `judge`, and either a scheduled workflow exists or a result directory holds 3+ runs per case |
| L5 | Reliability tracked | 3+ result directories and 5+ samples for at least one case, so pass@1 per case is a measurement |

## The ladder is not strictly cumulative

`evals/results/` is gitignored in any sane project, and CI uploads it as an
artifact rather than committing it. So a repository with a real gate normally
shows **no local results at all**: L3 with no evidence for L2 is the healthy
state, not a contradiction. The script reports the highest level whose own
evidence is present and lists anything missing below it as an observation,
saying which absences are expected.

This matters when reading the report: "no evidence for L2" next to a passing CI
badge means results are gitignored, not that the suite has never run.

## What each rung buys

**L0 to L1** — the first case turns "it looked right" into a claim someone else
can check. Two cases is the real floor: one happy path and one refusal, because
a suite that can only pass is not a suite.

**L1 to L2** — running it once is where most surprises live: the entry point is
not importable, the model was never set, the grader matches nothing. None of
that is visible until the runner has actually executed.

**L2 to L3** — a gate nobody has to remember. This is the largest single jump in
value on the ladder, and the cheapest: the pr tier costs one session per case
and no judge calls. A project that stops here has most of the benefit.

**L3 to L4** — judges and repetition. Until a case has run more than once, "it
passes" means "it passed once". The nightly tier is where quality judgements and
variance both become visible.

**L4 to L5** — time. Three result directories with five samples each is the
point at which a pass rate moving from 1.0 to 0.8 is a signal rather than noise,
and reliability regressions become findable before users find them.

## The next step, per level

| At | Do this next |
|---|---|
| L0 | `/agent-sdk:eval-create` — one happy path and one refusal |
| L1 | `/agent-sdk:eval-run --tier pr`, then `/agent-sdk:eval-analyze` |
| L2 | `gen_workflows.py <project> --tier pr`, or the pytest gate if the project already runs pytest in CI |
| L3 | `gen_workflows.py <project> --tier nightly`, plus a `nightly` tier listing `judge` (`/agent-sdk:eval-criteria`) |
| L4 | let the nightly tier accumulate, then read pass@k with `/agent-sdk:eval-analyze` |
| L5 | close the loop: every production failure becomes a case (`/agent-sdk:agent-debug` imports the session) |

Take one rung at a time. A project that jumps from L1 to a nightly judged suite
usually ends up with an expensive job nobody reads, because the cheap gate that
would have caught the mechanical regressions was never built.

## From a green gate to a live agent

A gate shows that the agent did not get worse. Going live also needs an agreed
answer to "good enough?". This is how Anthropic's forward deployed engineers
prepare it (2026-12-07, article #62); the SDK details are ours.

1. **Agree the bar before you build**, in writing, with the people who will
   approve the launch: accuracy per risk level, a short list of errors that must
   never happen, what a person must approve, what the agent may read and write.
   The first runs on real data may change the numbers. After that, lock them.
2. **Turn the bar into cases and graders.** Compare the accuracy target with the
   pass rate of a set in production proportions (`/agent-sdk:eval-create`,
   `case-taxonomy.md`); a tier's `threshold` applies to each case, not to the
   set. Each forbidden error becomes an adversarial case with a trace grader.
3. **Run in shadow mode.** The agent gets live cases through its real
   connections and nothing it writes takes effect, while people do the work as
   before. Grade both with the same rubric and turn each agent error into a
   case. Replace the writing tools with versions that only record the call.
   Denying them instead changes the run, because the agent reacts to the
   refusal.
4. **Write the rollback trigger down** so that the person on call can act
   without a meeting: which number, over which period, and the command that
   switches back.
5. **Name one owner**, start with the kinds of case that did best in shadow
   mode, and reduce human review step by step, on evidence. Changes to the
   prompt, the tools and the model keep going through the gate.

The bar decides whether you launch. It does not stop you from improving the
agent later.

## When a new model arrives

Public benchmarks near saturation say little about your own work. *How six teams
evaluate new models* (2026-12-17, article #77) draws four habits from customer
practice; cited here for the method only, in this plugin's terms:

1. **Cases from real work**, graded to the standard your own people are held to,
   with reference answers and rubrics from someone who does the work
   (`/agent-sdk:eval-create`, `/agent-sdk:eval-criteria`).
2. **Sweep `effort` again.** Run the suite at each level on the new model and
   keep the lowest one that meets the bar; a new model at a lower setting can
   match an older one at a higher setting (`agent-review` skill, `model-policy.md`).
3. **Score more than pass or fail**: cost, turns, time and the spread across
   repeated runs next to the pass rate (`/agent-sdk:eval-analyze`).
4. **Maintain the eval.** Read how the model handles the hardest cases, retire
   cases every model now passes and add harder ones (`managing-cases.md` in
   `eval-create`).

## Reducing review on evidence

*The path to an AI-native SDLC: where and how to start* (2026-12-17, article #78)
adds four rules for a team that wants fewer human approvals (method only):

- **Two targets, not one.** Pair a speed number (time from ticket to deploy)
  with a quality number (the revert rate), so speed is not bought with quality.
- **Risk tiers first.** Sort recent changes into exploratory, routine and
  critical, with reasons, before lightening review on any of them; the tier
  tells a reviewer how closely to look.
- **Shadow mode for every new gate.** An automated reviewer or approval rule is
  graded on the eval set, then run on live changes without acting, and its
  output compared with the team's decisions (step 3 above).
- **Re-run the eval set** whenever a rule, a skill or the model changes.

## What the level does not say

It says nothing about **coverage**. A project can reach L5 with two cases that
both test the happy path, and the number will look excellent. Coverage is
`/agent-sdk:eval-review`'s question (`coverage_matrix.py`), and it is worth
asking at every level, not just at the top.

---

Sources: `.dev/CONTRACTS.md` §3 (tiers) and §6–§7 (result and aggregate shapes
the script reads); this plugin's `lib/agent_sdk_skills/results.py`
(`load_all`, `samples_by_case`) and `lib/agent_sdk_skills/layout.py`
(`detect_layout`, which finds the cases, workflows and pytest gate);
<https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents>
("How Anthropic's engineers turn ideas into AI agents", 2026-12-07, acceptance criteria agreed before the build and then
locked, shadow mode, a rollback trigger, one owner, review reduced on evidence; no figures);
<https://claude.com/resources/articles/how-teams-evaluate-new-models> ("How six teams evaluate new models", 2026-12-17,
tasks from real work, an effort sweep with each new model, scoring cost and variance, retiring saturated tasks; customer
stories, method only, no figures); <https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start>
("The path to an AI-native SDLC: where and how to start", 2026-12-17, a speed target paired with a quality target, three
risk tiers before review is reduced, shadow mode for a new gate, re-running the eval set after a change; method only, no
figures).
