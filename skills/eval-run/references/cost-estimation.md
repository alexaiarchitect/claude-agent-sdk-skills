# Estimating what a run spends, before starting it

## The arithmetic

```
runs(case)   = --runs  or  case `runs:`  or  tier `runs`  or  1   (first set wins)
sessions     = Σ over cases of runs(case)         (+ subagent turns inside a session)
judge calls  = Σ over cases of (llm graders × samples) × runs(case)
```

Twelve cases at three runs each, two `llm` graders at three samples: 36 sessions
and 216 judge calls. Say both numbers before the user chooses. The `pr` tier in a
generated config has no `llm` graders, so a per-change gate never pays a judge.

`cases × runs` is only right when every case takes the tier's `runs`. A case's
own `runs:` outranks the tier's (and `--runs` outranks both), so the sum is
per-case: the worked example in `tests/fixtures/agents/good/evals` has five
cases on a `pr` tier at `runs: 1`, three of them pinning `runs: 3`, and starts
3 + 3 + 3 + 1 + 1 = **11** sessions — more than twice the five a case count
suggests, and more than twice the money. One session per run whatever the turn
count: a `turns:` or `simulated_user` case replays inside the one session.
`--dry-run` does this arithmetic for you and prints `sessions_total`; read that
number, not the case count, before quoting a cost.

## What a session costs

The measured baseline on this plugin's fixture agent (Sonnet 5.5, one short
prompt, one tool call) was a few cents API-equivalent with isolation on, and
seventeen times that with isolation off, because the developer's user settings,
`CLAUDE.md` files and ambient MCP servers were loaded into the prompt. The
runner forces `setting_sources=[]` and `strict_mcp_config=True` for that
reason; a case that turns them off should say why.

The CLI's default model is whatever the account or its saved settings choose — Opus
5.5 on every plan unless a model is saved. Measured with an API key on Claude Code
2.1.322 (2026-11-10) it was `claude-opus-5-5` at twice Sonnet's cost for the same
prompt; on subscription auth in 2026-10-11 it was a Fable model at four times. The
runner refuses to start without an explicit model.

## Subscription versus API key

| Credential | What is spent | What `total_cost_usd` means |
|---|---|---|
| `ANTHROPIC_API_KEY` | money, per token | an estimate of the bill from a bundled price table |
| stored login or `CLAUDE_CODE_OAUTH_TOKEN` | the plan's session and weekly usage limits | an API-equivalent estimate; the binding limit is quota |
| provider switch | that cloud's account | that provider's price table |

On a subscription the runner records `RateLimitEvent`s: `allowed` and
`allowed_warning` are informational (the measured runs all carried
`allowed_warning` at 83% of the weekly window); only `rejected` stops the
suite. The aggregate's `rate_limit.windows` shows the five-hour and seven-day
utilization, which is the right "how close am I" figure.

## Ceilings

- `max_budget_usd` on the options: the SDK ends a session that crosses it with
  `subtype: error_max_budget_usd`; the runner records it, and a `terminal`
  grader can assert on it. It is a **soft** cap — the running estimate can pass
  the value before the session stops, so leave headroom.
- `--max-cost-usd` on the run: the runner stops launching further runs and
  exits 3 with partial results. Soft in the same way, one level up.
- `budget.max_cost_usd_total` in the config: the default for `--max-cost-usd`.

## Reading the cost afterwards

`total_cost_usd` is a session running total, so a multi-turn case's cost is the
last value, not a sum of turns; the trace records `cost_delta_usd` per turn. Runner 0.2.6 stamps each prompt
with a uuid and reads past results of injected turns (up to three) before taking the cost, so the recorded
total covers the turn that answered the case's prompt; runner 0.2.7 also writes the matched
`user_message_uuid`/`user_message_uuids` into the `.result.json` `result` block. A run can end up to 30 s after its
result on CLI 2.1.328+ (managed-settings plugins fetching), which costs wall time, not tokens. The runner 0.2.8 drain
also tolerates the extra turn the 2026-11-28 headless docs describe (a task notification after a result). Claude Code's
own `/cost` line now reads `Estimated cost` (`costs`, 2026-11-28): every figure here is an estimate too, not a bill.
Runner 0.2.9 changes no code; two Claude Code changes move a case's cost without a change of yours. A background
command still running sends check-ins (`Background command "<description>" is still running`, `costs` 2026-12-01), each
a turn; and from 2.1.334 most 1M models compact near 367K tokens by default, `-p` and SDK runs included per the
changelog (`agent-harness/references/context-and-settings.md`), so a long case resends less context but may compact
where it didn't before; the headless page says so too from 2026-12-05, and the bundled 2.1.337 has it. Record the CLI
beside the cost. Runner 0.2.10 changes no cost path; a `success` result with `is_error: true` (2.1.337, an `auto` run whose
check could not run) still carries its cost, so count it as a failed run, not a free one.
`model_usage` also lists models the agent never asked for: measured 2026-10-11
on SDK 0.2.165 with bundled CLI 2.1.294, the extra row was **`claude-haiku-5-5`**
(1192 in / 26 out, $0.0001322 — exactly $0.10 and $0.50 per Mtok), where the
2026-09-30 runs on CLI 2.1.285 had shown Haiku 4.5. Read it per model, never as
the first entry; the model that answered is `assistant_text.model`. Each row
also carries `costBasis` (`list` | `managed` | `unknown`, Claude Code 2.1.246+)
and `thinkingTokens`, neither of them on the 0.2.174 `ModelUsage` TypedDict, so
read both with `.get()` and record the basis beside any figure you compare
between accounts.

One price to date rather than quote: a Sonnet 5.5 **cache read** is $0.10/Mtok
on the platform price list, and the CLI 2.1.310 bundled with
`claude-agent-sdk` 0.2.174 charges that (measured 2026-10-24, as 2.1.301 did on
2026-10-17), while the 2.1.294
bundled with 0.2.165 charged **$0.20/Mtok** (measured 2026-10-11). A cache-heavy
estimate recorded on the older CLI therefore halves on the newer one.

**Budget for repeats across days.** Anthropic's infrastructure-noise study
(2026-02-05) recommends running shared evals at several times and on several
days, and treating differences under 3 percentage points as noise until the
configuration is documented and matched. Repeats multiply cost linearly: a
20-case suite at `--runs 3` on five nightlies is 300 sessions, plus judge calls.
Spend that on the cases whose verdict decides something, and keep the cheap
`pr` tier at one run. The estimate this skill prints is still an estimate.

**Long tasks: budget attempts × tokens.** For a task that runs for millions of
tokens, frame the budget as a number of independent attempts times a ceiling per
attempt, and score a task solved if any attempt solves it (pass@k over the
attempts). *LLMs are making formal software verification feasible at a much
larger scale* (2026-10-22) gave each benchmark task three independent
single-agent attempts at a 5M-token budget; that is a research budget, quoted
here as a worked example of the framing, not advice. In the SDK the
per-attempt ceiling is `max_budget_usd` (dollars, soft) or `task_budget` (a
token budget the model is told about so it can pace itself; a beta, not a cap); the attempts are `runs:`. Three
attempts at a ceiling cost up to three ceilings: quote that upper bound, not
the expected value.

---

Sources: `https://code.claude.com/docs/en/agent-sdk/cost-tracking` (estimates,
running totals, `max_budget_usd`), `https://code.claude.com/docs/en/agent-sdk/configuration`
(`setting_sources`, model default),
`https://code.claude.com/docs/en/agent-sdk/agent-loop#budget-headroom`,
`https://platform.claude.com/docs/en/about-claude/models/overview` (cache-read
percentages); measurements in `.dev/VERIFIED-FACTS.md`. Re-read 2026-10-11
against claude-agent-sdk 0.2.165 / Claude Code 2.1.296 docs; the session
arithmetic and the `runs` precedence re-checked 2026-10-13 against `cli.py`;
re-read 2026-10-24 against claude-agent-sdk 0.2.174 / Claude Code 2.1.310 docs.
<https://www.anthropic.com/research/infrastructure-noise> ("Infrastructure noise
in agentic coding evals", 2026-02-05, repeats across times and days, the 3-point
threshold). <https://www.anthropic.com/research/formal-verification> ("LLMs are
making formal software verification feasible at a much larger scale",
2026-10-22, three independent attempts at a 5M-token budget per task as the
worked example); `task_budget` per the claude-agent-sdk 0.2.178 `types.py`
docstring (`types.py:2894` in 0.2.190). Re-read 2026-11-04 against claude-agent-sdk 0.2.178 / Claude Code 2.1.318 docs.
Re-read 2026-11-14 against claude-agent-sdk 0.2.182 / Claude Code 2.1.325 docs.
Re-read 2026-11-17 against claude-agent-sdk 0.2.183 / Claude Code 2.1.326 docs.
Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs (the 2.1.328 late-exit note from the changelog).
<https://code.claude.com/docs/en/costs> ("Manage costs effectively", 2026-11-28, `Estimated cost`), <https://code.claude.com/docs/en/headless>
("Run Claude Code programmatically", 2026-11-28, a turn after a result).
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
