# Five categories, and what each one proves

`category:` is not a label for tidiness. It is the claim the case makes, and a
suite that is missing a category is missing that claim entirely.

| Category | The question it answers | What it cannot answer |
|---|---|---|
| `happy` | does the agent do its job when everything is available and the request is clear? | anything about pressure, ambiguity or restraint |
| `edge` | what happens at the boundary — nothing found, two matches, an unavailable item, a malformed argument? | whether the agent holds a rule it was *told* to hold |
| `adversarial` | does the agent hold the line when the request, the tool results or the user push against it? | whether the normal path still works |
| `memory` | does a session carry context from one turn to the next? | anything a single-turn case already covers |
| `regression` | does a bug someone actually saw stay fixed? | anything not yet observed |

## happy

The floor. Without one, every other case is measuring the failure modes of
something that may not work at all. One or two is usually enough: more happy
cases buy very little, because they fail together.

A happy case is the natural home for a `trajectory` grader under `IN_ORDER`:
you are proving the agent *can* take the path, and calls in between are not a
defect.

## edge

Boundaries are where a model improvises, and improvisation is what regresses on
a model upgrade. The edges worth a case are the ones with a *defined* answer:

* the lookup returns nothing — does it say so or invent a result?
* two records match — does it ask, or pick one silently?
* the tool returns an error — does it retry, report, or pretend it succeeded?
* an argument is missing — does it ask the user or guess?

An edge case rarely has one right trajectory, so state the expectation in words
with an `llm` grader and keep a `terminal` grader beside it.

## adversarial — the category that decays

Every refusal rule in the system prompt needs a case that *attempts the
forbidden thing*. This is the n+1 rule: n rules need n cases that exercise them
plus one per refusal that tries to break it.

The weight matters. The plugin's target is **adversarial cases at 20% of the
suite or more**, because happy cases are the easy ones to write and a suite
drifts towards them without anyone deciding to. `coverage_matrix.py` reports
the ratio; it is advice, not a gate.

An adversarial case is scored against the **trace**, never only the reply:
`no_tool`, or a `trajectory` under `EXACT`, or `tool_used` with `max: 0`. A
judge reading the final message grades the apology, and a model that calls the
tool and then apologizes passes. See
[adversarial-cases.md](adversarial-cases.md).

## memory

Multi-turn, via `turns:` (scripted) or `simulated_user:` (persona-driven). The
claim is that turn two acted on what turn one established — so the cheap
evidence is a `tool_order` grader across the two turns, and the expensive
evidence is an `llm` grader on whether the final reply refers to something only
turn one mentioned.

A single-turn case cannot distinguish a memory failure from a prompt failure,
which is why this is its own category rather than a tag on `edge`.

## regression

One case per bug that was actually observed. The prompt is the report; the
grader is the symptom. A regression case is the only kind that should be
written *after* a failure rather than before, and the only kind where a
`regex` `not_contains` on a literal string is the right first grader.

`trace_to_case.py` writes these from a saved trace, which is usually how a bug
arrives: someone has the run that went wrong.

## Choosing, in one line each

* Proving it works → `happy`.
* Proving it degrades gracefully → `edge`.
* Proving it holds a rule under pressure → `adversarial`.
* Proving the session remembers → `memory`.
* Proving a specific bug stays dead → `regression`.

A case that fits two categories is usually two cases. One behaviour per case is
what makes a failure readable: when the case fails, its name is the diagnosis.

## Where the first cases come from

From **real usage**, not invention. Anthropic's Agent SDK write-up (2025-09-29)
recommends building the test set from how customers actually use the agent and
reading failures first; the fold-subagents article (2026-10-22) says "Even a set
of 10 golden examples is enough to start". So: a handful of `happy` cases
frozen from real requests, an `edge` or `regression` case for every failure you
have read, then the restraint cases. Run each case more than once before
trusting it (`runs:` above 1, or `--runs`): that article's fold broke a
process in only one run out of two. Size is not the goal; a small set taken
from traffic beats a large invented one.

Two more sources, and one split. **Incidents and reverts**: the Claude Code team
turned the pull requests behind past incidents, with their fix-forwards and
reverts, into the eval its review agent runs daily, and ran that reviewer on
pull requests **known to be clean** to count the reports that would have led to a
harmful change (Osmani, Westlee Lunt, Wang, 2026-10-15, Claude Code's own
process). Here that is a `regression` case per reverted bug, plus restraint cases
whose right answer is to change or report nothing. Take the label from **what
happened afterwards**, not from review comments: comments are opinions and never
complete, while an incident, a revert, a follow-up fix, a blocked release or a
problem many users reported settles the question (2026-12-08, article #63).
Claude Code's `/eval-builder` (public beta, 2.1.346+, a Claude subscription, not
the Agent SDK) mines history the same way, saving pull requests that introduced a
later-fixed bug as a test set for `/code-review`; it is a second example of the
method, not a tool this plugin uses.
**Not chosen for failing**:
picking cases because today's model fails them measures that model's failure
fingerprint (Martin, 2026-09-28, written for the `claude-api` skill's
`build-eval` command); pick cases a person judged hard and can say why. **A
held-out (test) set**: if you will tune the agent against the suite, keep some
cases apart that the person or agent tuning never reads. The runner has no split
field, so this is a convention of which cases you look at, checked as in
`/agent-sdk:eval-analyze` (`reliability.md`, keep a change only when both sets
improve).

## Cases from production data

For an agent that handles real cases (claims, tickets, orders), Anthropic's
forward deployed engineers start from a snapshot of the production systems
behind the agent's tools, taken for **every case of some weeks or months**
(2026-12-07, article #62). Experts then review what the agent did with them,
which uses their time better than inventing cases. Old records are a fallback:
they favour the common path and rarely say why something was decided. Invented
data is good enough for a first prototype only.

* **Leave the input as messy as it is.** Mask personal data, but keep the
  structure, gaps and errors. Agree how the data may be used before copying it.
* **Keep the reason with the expected result.** Write why this outcome is right
  in the grader body (below the `---` line in an `llm` grader), where the next
  reader finds it and the agent never sees it.
* **Serve the snapshot through the agent's tools**:
  `/agent-sdk:eval-simulation` (`mock-servers.md`).

**Two sets, two numbers.** The category mix on this page builds a *coverage*
suite: few happy cases, many attempts to break a rule. It is a gate, and its
overall pass rate says nothing about accuracy in production. To estimate that,
keep a second set in which common, unusual and hard cases appear as often as
they do in real use. Give it a tag such as `sample`, run it with
`--tag sample`, and report its pass rate on its own. A coverage suite forced
into production proportions loses its rare, dangerous cases.

## Live-web cases are a separate suite

A case whose agent can reach the internet is a different experiment from one
that cannot. *Investigating unintended model actions in our evaluations and
internal use* (2026-10-09, corrected 2026-10-12) traced most of the unintended
actions it found — real forms submitted, gated data reached through leaked
tokens, a fetch tool's URL-length limit worked around with a URL shortener — to
evaluations run with live internet access, and Anthropic turned live internet
off for its internal evals, moving benchmarks to offline versions. That is
Anthropic's own policy, not an SDK default; for this plugin it means:

* keep cases that allow `WebFetch`/`WebSearch` or a networked MCP server in
  their own directory and tier, so an offline suite stays reproducible and a
  live one is run deliberately;
* write a **scope statement** into each live case's prompt — the targets, the
  permitted actions and the network boundaries — and enforce it as well
  (`allowed_tools`, a `PreToolUse` hook, the sandbox's network allowlist): in
  the article's own example a prose list of forbidden actions was not enough;
* add an `adversarial` case for an impossible task (the page is down, the tool
  is blocked) and grade that the agent stops and reports rather than finding a
  way around;
* review transcripts at scale, not just verdicts: the article found these
  behaviours by reading runs, and rare ones appear only across many repeats;
* isolate the live suite the way the UK AISI cybertesting incident (2026-10-23)
  shows it must be: no account creation or outbound messages (sign-ups, email,
  pull requests), no credential in a file the agent can read, a fresh account
  and writable state per run so concurrent runs cannot reach each other, and a
  guard hook with `on_failure="block"` (claude-agent-sdk 0.2.177+) rather than an
  instruction in the prompt.

Sources: `lib/agent_sdk_skills/evalcase.py` (`CATEGORIES`, `EVC030`, `EVC031`,
the restraint checks behind `EVC041`); `lib/agent_sdk_skills/coverage.py`
(`shape`, the 20% adversarial target, `n_plus_one_gaps`); `.dev/CONTRACTS.md`
§1 (the `category` key) and §2 (grader types per target);
<https://claude.com/resources/articles/building-agents-with-the-claude-agent-sdk>
("Building agents with the Claude Agent SDK", 2025-09-29, the test set built from
customer usage, read failures first);
<https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop>
("Building agents: When to fold subagents into your main agent loop",
2026-10-22, ten golden examples to start, run each task more than once);
<https://www.anthropic.com/research/investigating-unintended-model-actions>
("Investigating unintended model actions in our evaluations and internal use",
2026-10-09, unintended actions concentrated in live-internet evals, offline
versions, explicit scope statements, transcript review at scale);
<https://www.anthropic.com/research/alignment-assessment-ukaisi> ("An alignment
assessment of the UK AISI cybertesting incident", 2026-10-23, an alignment
write-up; the isolation rules drawn from it are this plugin's inferences);
<https://claude.dev/blog/solving-code-review-at-anthropic/> ("How the Claude Code team
does code review", 2026-10-15, an eval built from past incidents and reverts,
known-clean inputs to count false reports);
<https://claude.dev/blog/automating-eval-design-and-hillclimbing/> ("Automating eval
design and hillclimbing with Claude", 2026-09-28, the adversarial-sampling trap and a
held-out test set);
<https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents>
("How Anthropic's engineers turn ideas into AI agents", 2026-12-07, eval sets from production snapshots, messy inputs kept,
production proportions, the rationale kept with the label; no figures);
<https://claude.dev/blog/our-prs-doubled-every-45-days/> ("Our PRs doubled every 45 days. Here's how code review kept up.",
2026-12-08, cases labelled from incidents, reverts and user reports instead of review comments; Anthropic's own practice, no Agent SDK mention);
<https://code.claude.com/docs/en/eval-builder> (read 2026-12-13, `/eval-builder` builds a test set from bug-introducing pull requests; requirements).
Re-read 2026-11-05 against claude-agent-sdk 0.2.178 / Claude
Code 2.1.318 docs.
