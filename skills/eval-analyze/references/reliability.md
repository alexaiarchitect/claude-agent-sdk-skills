# Reliability: pass@1, pass@k, pass^k and fragility

An LLM agent is not deterministic, so one green run is one sample. The suite
answers "how often does it work, and where is it fragile", and it can only
answer with repeated runs kept separate. The runner never averages: `--runs N`
writes N runs per case, and several result directories add up.

## The numbers

- **pass@1** — the pass rate: production behaviour, one attempt per request.
- **pass@k** — the probability that at least one of k attempts passes,
  estimated without bias from n runs of which c passed:
  `1 − C(n−c, k) / C(n, k)`.
- **pass^k** — the probability that all k attempts pass: `rate^k`. The number
  for anything that must not fail even once.
- **fragility** — pass@k(max) minus pass@1: how much the agent depends on
  retries.
- **suite pass@1** — the share of whole-suite runs in which every case passed.

| pass@1 | Verdict |
|---|---|
| ≥ 0.95 | RELIABLE |
| ≥ 0.70 | MARGINAL |
| below | UNRELIABLE |

A case that passes 2 runs in 5 is UNRELIABLE, whatever pass@5 says. Report
pass@1 first and treat a high pass@k as a statement about retries, not quality.

## How many runs

| Goal | Runs | What it can tell apart |
|---|---|---|
| iterating | 5 | "usually works" from "often fails" |
| pre-release | 10–20 | 95% from 90% |
| qualification | 50–100 | something that spends money or touches a person |

Fewer than 3 runs cannot measure reliability at all. Anthropic's safety-evaluation
guidance (2026-11-13, article #44; about safety evals, no Agent SDK mention) sets floors
of **100 items for a complex multi-turn eval and 1,000 for a single-turn one**, asks for
several runs per item with the spread reported, and detects small differences with
**paired comparisons** (both models on the same items, a confidence interval on the
per-item differences). **Preregister**: write down the metrics, comparisons, slices and
the threshold that counts as a change before you see results, and say when you deviate.
Report uncertainty with every estimate, and never compare scores from different graders.

**Error bars in this plugin's units.** *A statistical approach to model evaluations*
(2024-11-19, article #56; written for 2024 model benchmarks, cited for method only)
supplies the arithmetic; the mapping is ours. A case is the item and its runs are
resamples of it: average each case's runs into a per-case pass rate first (`pass_rate`
in `pass_at_k.py --json`), then report the suite mean with its standard error across
cases and a 95 % interval of mean ± 1.96 × SEM. Cases × runs are not independent
samples, and cases sharing a fixture, persona or scenario are one cluster — "we
recommend clustering standard errors on the unit of randomization" — or the error comes
out too small. Compare two arms on the same cases through per-case paired differences;
a difference whose interval spans zero is no change. Before a comparison, a power
calculation for the smallest change worth acting on says how many cases and runs it
needs. No script here prints these numbers; compute them from the per-case rates.
On a subscription each
run draws on plan usage limits; the arithmetic in `/agent-sdk:eval-run`'s
cost-estimation reference applies, and a `rejected` rate limit mid-series
leaves never-evaluated runs, which count as runs and not as passes.

## Reading the table

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/pass_at_k.py <project> --last 5 --k 1,3,5
```

- **Flaky** (some passes, some failures): the first thing to investigate, with
  `/agent-sdk:agent-debug` on a failing trace and a passing trace side by side.
- **Never-evaluated runs**: listed separately; fix the cause before reading
  the rate.
- **Missing from some runs**: a case was added between runs, or a run stopped
  early; the warning names them.

## Before you believe a small difference

Run-to-run variance is not only the model. Anthropic's infrastructure-noise
study (2026-02-05) moved a benchmark 6 points by changing resource limits
alone, and saw pass rates drift with the time of day. So, before calling a
change an improvement or a regression:

- the two result sets must share a **documented resource configuration**
  (machine or container limits, concurrency, model id, SDK and CLI versions);
- the samples should come from **several times and days**, not one burst
  (`--last N` over a week of nightlies);
- a difference **below 3 percentage points** is noise until both of the above
  hold — the study's words: "leaderboard differences below 3 percentage points
  deserve skepticism until the eval configuration is documented and matched".
  With 10 runs a single flip is 10 points, so small suites need more runs, not
  finer reading.

**Hold `effort` fixed.** `effort` (`low` to `max`) is a variable, not a
setting to leave to chance. *Using Claude Code: Spending your effort*
(2026-09-25, article #38, about Claude Code's `/effort`) found that higher
effort mostly buys more verification and edge-case testing — it helped
edge-case-heavy tasks and did not fix a wrong approach — and that on a loosely
specified task it changed the scope of the work. Two result sets run at
different effort levels are two experiments. Set `effort` explicitly in the
agent's options (and in `overrides` when a case needs its own), and record it
with the resource configuration above; the result file's `config` does not
carry it. Defaults differ by surface and model: Claude Code runs Fable 5.2, Opus 5.5,
Sonnet 5.5 and Haiku 5.5 at `medium` when nothing sets effort, while the API default for
Fable 5.2 and Sonnet 5.5 is `high` (docs read 2026-11-14) — one more reason to set it.

## A passing suite is not parity

Anthropic's Rust port of its Messages API (2026-11-25, article #47; engineering practice,
no Agent SDK mention) is a warning for any suite that changes along with the code it
judges. Tests that had run the old implementation in-process had to be ported, and an
audit of the ported tests found what the team calls "more than 100 weakened assertions"
— a pass could mean the check had been loosened. And in April about 98 % of its tests
passed while only about a quarter of production inputs gave matching output, because
real traffic hit cases the tests never covered and weighs a common bug by how often it
fires. For a suite here:

- when a change touches graders or cases as well as the agent, **diff the graders** and
  read every loosened pattern, removed grader or widened budget before reading the
  pass rate (`/agent-sdk:eval-criteria`, `grader-catalog.md`);
- **treat the pass rate as coverage-bound**: compare it with something drawn from real
  use (imported sessions, a production sample) before calling two versions equivalent.

## Keeping a change: train and held-out both improve

Hillclimbing on an eval (edit, re-run, keep or revert) overfits unless the method
guards against it. Lance Martin's write-up (2026-09-28; the `claude-api` skill's
`hillclimb` command, not the SDK) sets the rules this plugin follows:

- first check that run-to-run noise is smaller than the smallest improvement worth
  acting on; if not, add repeats or cases before changing anything;
- change **one attributable surface per round** (a prompt section, a tool
  description, the model or effort), so the score moves because of that surface;
- split the cases into a train set the person or agent editing may read and a
  **held-out (test) set** it never sees (`/agent-sdk:eval-create`, `case-taxonomy.md`);
- **keep a change only when train and held-out both improve**; revert on a
  regression, and treat train up with held-out flat as overfitting;
- a gain within noise is not a gain: do not merge it.

**A removal has a different bar.** When you take something out of the agent (a rule, a
review step, a subagent), the score need not improve: keep the cut if neither set gets
worse by more than the noise and the cost does not rise. "No worse" is hard to show with
few runs, so use more of them than for an improvement (`/agent-sdk:agent-design`,
`harness-pruning.md`).

## With and without: is this part still needed?

Run the same cases twice, once with the part and once without it. For skills,
Anthropic's skill-creator team uses this to see when one has become unnecessary
(2026-03-03, article #67): if the model passes the skill's cases without the skill, it
may no longer need it. That applies to skills that teach an ability. A skill that
records how your team works stays, and its cases check that the work still follows it.

- **Without** means `skills=[]`, which hides all skills from the main agent; `None` does
  not switch them off. Keep the skill files out of the run directory too, because the
  agent can still read them with `Read` or `Bash`.
- **With** needs a step in this runner: it sets `setting_sources=[]` and a new working
  directory, so project skills don't load. Load the skill as a local plugin (`plugins`)
  in the builder, and check in the trace that the agent used it.
- **Test the trigger separately**: prompts that should start the skill, and similar ones
  that should not.
- **When both versions pass, compare them blind.** Show a judge both answers without
  saying which is which, and again in the opposite order, because judges favour a
  position. An `llm` grader sees one run only, so this is a script you write.

## Scoring a checker: reviewers, bug finders and judges

When the thing under test is itself a checker — a review agent, a bug finder, an
`llm` grader — the Claude Code team's verification post (2026-11-16, article #45;
Claude Code practice, no Agent SDK mention) extends the rules above, building on the
team's code-review eval (2026-10-15, article #27):

- **score against what actually mattered**: changes later reverted and changes
  maintainers rejected before merge, plus a **size-matched control set** of changes
  that stayed clean, so a checker that flags everything loses on the controls;
- **measure recall per stage** (raw findings, after verification, the final review)
  rather than one end-to-end score, which hides the stage that loses the bugs;
- **tag severity** (must-fix, should-fix, nit; the team's labels are Important, Nit
  and Pre-existing) and report recall per severity;
- keep the **tuning set apart from the fixed test set**, and tune recall until the
  next change would only fit the tuning set;
- **prune** checks, verification steps and written rules on a routine, not only
  when they break.
- **replay it on history before it decides anything**: Anthropic's team for code review
  (2026-12-08, article #63) tuned a classifier that decides which changes need a person
  on a year of past changes, with part of them held out. A decision tree over files,
  size and risk flagged too many safe changes; a plain description of the system, with
  its risks and what is expensive to repair, did better. So try the description first,
  measure precision as well as recall, and keep adding what really happened to the set;
- **earn a rule, and keep the verifier trustworthy**: the team's PR-follow-up guide
  (2026-11-24, article #50) writes a review rule only after a pattern repeats on at
  least two PRs, has a person approve the change that adds it, and deletes rules that
  stop paying; it also has Claude run a verify step a few times and fixes the flakes
  first, because "People ignore verification they don't trust."
- **three runs, blind and informed**: Anthropic's logic-bug study (2026-12-02, article
  #54; security research, no Agent SDK mention) ran each technique three times per
  item and counted an item found if any run found it — a pass@3-style figure, not
  reliability. Each item also had a blind variant (source only) and an informed one
  (the violated invariant stated); reported side by side, they separate forming a
  hypothesis from testing it. No run learned mid-run whether a submission hit.

## Where the samples come from

`results.samples_by_case` merges the runs inside each result file with the runs
across directories, so `--runs 3` once and `--runs 1` three times are the same
three samples. `--last N` limits the directories read.

---

Sources: this plugin's `lib/agent_sdk_skills/passk.py`; the pass@k estimator is
the standard unbiased form; the pass@k versus pass^k distinction follows
<https://www.anthropic.com/research/demystifying-evals-for-ai-agents>
("Demystifying evals for AI agents", 2026-01-09, pass@k versus pass^k);
<https://www.anthropic.com/research/infrastructure-noise> ("Infrastructure noise
in agentic coding evals", 2026-02-05, resource configuration, repeats across
times and days, the 3-point threshold);
<https://claude.dev/blog/automating-eval-design-and-hillclimbing/> ("Automating eval
design and hillclimbing with Claude", 2026-09-28, one attributable surface per change, keep a change only when train and held-out both improve, noise below the smallest worthwhile gain; written for the `claude-api`
skill's `hillclimb` command, cited for its method).
<https://www.anthropic.com/research/building-strong-safety-evaluations> ("Building strong
safety evaluations", 2026-11-13, preregistration, sample-size floors, paired comparisons,
report uncertainty, don't compare graders; no Agent SDK mention);
<https://claude.dev/blog/spending-your-effort/> ("Using Claude Code: Spending
your effort", 2026-09-25, effort as how much verification and edge-case testing
Claude does, scope changes on loose specs; Claude Code's `/effort`, mapped to the
SDK's `effort`).
<https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/> ("How the Claude
Code team thinks about verification", 2026-11-16, reverts, rejections and size-matched clean
controls, recall per stage, severity tags, tuning set apart from the test set, pruning rules;
the Claude Code team's practice, no Agent SDK mention); <https://claude.dev/blog/solving-code-review-at-anthropic/>
("How the Claude Code team does code review", 2026-10-15, the answer-key eval it builds on);
<https://www.anthropic.com/research/migrating-api-to-rust> ("Migrating our Messages API to Rust", 2026-11-25,
an audit of ported tests for weakened assertions, a high test pass rate beside low production parity; Anthropic's
engineering practice, no Agent SDK mention);
<https://www.anthropic.com/research/statistical-approach-to-model-evals> ("A statistical approach to model evaluations",
2024-11-19, standard error of the mean and 95 % intervals, clustered standard errors, per-item resampling, paired
differences, power analysis; written for 2024 model benchmarks, applied here to cases and runs, no Agent SDK mention);
<https://www.anthropic.com/research/finding-logic-bugs> ("Finding logic bugs without general-purpose bug oracles",
2026-12-02, three runs per item, blind and informed variants, no feedback during a run; security research, no Agent SDK mention);
<https://claude.dev/blog/the-work-after-you-open-a-pr/> ("A practical guide to shipping with Claude Code", 2026-11-24, a rule only after a pattern repeats on two PRs, a person approves it,
rules deleted, flaky verification fixed first; the Claude Code team's practice, no Agent SDK mention);
<https://claude.com/resources/articles/improving-skill-creator-test-measure-and-refine-agent-skills> ("Improving skill-creator: Test, measure, and
refine Agent Skills", 2026-03-03, runs with and without a skill, ability against preference skills, blind comparison, trigger tests; no Agent SDK mention);
<https://claude.dev/blog/our-prs-doubled-every-45-days/> ("Our PRs doubled every 45 days. Here's how code review kept up.", 2026-12-08, a classifier replayed on
held-out history, a description instead of a decision tree, outcomes fed back; Anthropic's own practice, no Agent SDK mention).
Re-read 2026-11-14 against claude-agent-sdk 0.2.182 / Claude Code 2.1.325 docs.
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
