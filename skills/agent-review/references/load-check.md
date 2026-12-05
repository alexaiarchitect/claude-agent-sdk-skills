# The load check: what it proves, and what a failure means

## What it does

`load_agent.py` runs one probe string in an interpreter that has the SDK:

1. imports `claude_agent_sdk` (so a broken environment fails here, loudly);
2. imports the entry module (`agent`, or whatever `--entry module:function`,
   `AGENT_ENTRY` or the detected layout names);
3. calls the builder;
4. reads the returned dataclass and prints one JSON line.

**It never starts a session.** No `query()`, no `ClaudeSDKClient`, no
credential needed, nothing spent. What it costs is one import of the project's
own code — which is the thing under test.

## Why it is a separate script

The static review works on projects that cannot run, which is most of its value.
But three classes of problem only show up on import:

- **the environment** — a dependency missing from the interpreter that has the
  SDK, a version of the SDK older than the fields the agent uses;
- **construction** — `ClaudeAgentOptions` is a plain dataclass, so a misspelled
  keyword raises `TypeError` immediately; `skills` names are validated and raise
  `ValueError`;
- **computed values** — the static reviewer marks anything it cannot read as
  `dynamic`. The probe prints what those actually came out as, which is the only
  way to see that a model id assembled from an environment variable resolved to
  an empty string.

## Which interpreter runs it

`agent_sdk_skills.env.resolve_runner`, in order:

| Step | What |
|---|---|
| 1 | `$AGENT_SDK_PYTHON` |
| 2 | `.venv/bin/python`, `venv/bin/python` at or above the project (Windows: `Scripts\python.exe`) |
| 3 | `python3`, `python3.12`, `python3.11`, `python3.10` on PATH that can import the SDK |
| 4 | `uv run --with "claude-agent-sdk>=0.2.140" python`, if `uv` is on PATH |
| 5 | none — exit 2, with the venv command to run |

Each candidate is probed by importing the SDK, so a virtualenv that exists but
has no SDK is skipped rather than chosen and then failed on.

## Decoding a failure

| `error_type` | What it usually is |
|---|---|
| `ModuleNotFoundError` | the project is not on `sys.path` (run from the project root), or a dependency is missing from the interpreter that has the SDK. Install the project's requirements into the same environment |
| `ImportError` | a name moved. Several did when `claude_code_sdk` became `claude_agent_sdk`. Note `MessageParseError` is **not** exported from the package root: it lives in `claude_agent_sdk._errors`, so code importing it from the root raises `AttributeError`/`ImportError` |
| `AttributeError` | the module imports but exposes no builder. Define `build_options()`, or pass `--entry module:function` |
| `TypeError` | `ClaudeAgentOptions` rejected a keyword: a typo, or a field from a newer SDK than the one installed. Compare against the 49 in [options-reference.md](options-reference.md) |
| `ValueError` | a value was rejected at construction. Since 0.2.129 the `skills` option rejects parentheses, commas, wildcards, a leading `/` and surrounding whitespace |
| `FileNotFoundError` | the builder read a file relative to the working directory that is not there — a prompt loaded from disk, a catalog fixture |
| `CLINotFoundError` | no `claude` binary. Most installs bundle one at `claude_agent_sdk/_bundled/claude`; a source checkout may not. Install Claude Code or pass `cli_path` |
| `ProbeFailed` | the probe printed no JSON. The tail of stdout and stderr is in the report; usually the interpreter itself failed to start |

## Two facts the output makes concrete

**The bundled CLI beats PATH.** `_find_cli()` returns
`claude_agent_sdk/_bundled/claude` before `shutil.which("claude")`. On the build
machine that meant SDK runs used CLI 2.1.285 while `claude -p` used 2.1.274 —
two versions on one host. Re-measured 2026-10-11 the gap had widened: the
`claude-agent-sdk` 0.2.165 wheel bundled 2.1.294 while the host's PATH `claude`
was still 2.1.285; on 2026-10-17 the **0.2.168** wheel bundles **2.1.301** while
PATH `claude` (the stable Homebrew cask) is **2.1.292**. On 2026-10-24 the two
happened to agree — the **0.2.174** wheel bundles **2.1.310** and the build
machine's PATH `claude` (now the `claude-code@latest` cask) is 2.1.310 too — but
that is a coincidence of timing, not a guarantee: on 2026-10-29 they differ
again, the same **0.2.174** wheel still bundling **2.1.310** while PATH `claude`
is **2.1.312** (and `claude-agent-sdk` `main` already pins 2.1.312, with no
release yet). On 2026-11-02 they agree once more (0.2.176 bundles 2.1.316, PATH
`claude` 2.1.316), and on 2026-11-04 again: the **0.2.178** wheel bundles **2.1.318**
and PATH `claude` (Homebrew) is 2.1.318, the same binary byte for byte; on 2026-11-08 the **0.2.179**
wheel bundles **2.1.319** and PATH `claude` (now the native install) is 2.1.319, the same binary; on
2026-11-14 the **0.2.182** wheel bundles **2.1.325** and PATH `claude` is 2.1.325; on 2026-11-17 they differ: the **0.2.183**
wheel bundles **2.1.326** and PATH `claude` is **2.1.327** (npm `next`, no changelog or tag yet); on 2026-11-21 they agree
again: the **0.2.187** wheel bundles **2.1.330** and PATH `claude` is 2.1.330 (npm `latest`); on 2026-11-28 the **0.2.189**
wheel bundles **2.1.332** and PATH `claude` is 2.1.332 (npm `latest`, published 2026-11-24); on 2026-12-01 they differ again:
the **0.2.189** wheel still bundles **2.1.332** while PATH `claude` auto-updated to **2.1.334** (npm `latest`; no SDK
release yet bundles it, sdk `main` does); on 2026-12-05 they agree once more: the **0.2.190** wheel bundles **2.1.337**
and PATH `claude` is 2.1.337 (npm `latest` = `next`; `stable` is 2.1.332). `cli_path` is the only way to
force the PATH binary, and the report prints the bundled version so a
difference is visible. The gap is not cosmetic: on 2026-10-17 a doc fact gated on
2.1.299 — `claude plugin eval --disallow-tools`, API-error runs scored 0, the MCP
rule scoping — was absent from a run on PATH 2.1.292, and the 2.1.302 unset-mode
default from a run on either.

**`option_fields` is the installed field list.** The probe prints every field the
installed dataclass declares. Comparing it with what the agent sets is how you
see, for one example, that a project upgraded its SDK and never adopted
`max_budget_usd`.

## When to offer it

- The static review is clean but the agent is reported not to work.
- The review reported values it could not read (`dynamic`), and the answer
  matters.
- Mid-migration from `claude_code_sdk`, where the question is which import
  still resolves.
- Before the first eval run, to separate "the agent does not load" from "the
  agent behaves badly" — the two failures look identical in a run that never
  produced a result.

Do not offer it as a substitute for the static review: it needs a working
environment, and the projects that most need reviewing are the ones that do not
have one.

---

Sources:
<https://code.claude.com/docs/en/agent-sdk/python#claudeagentoptions>,
<https://code.claude.com/docs/en/agent-sdk/migration-guide>,
<https://code.claude.com/docs/en/agent-sdk/troubleshooting>,
<https://code.claude.com/docs/en/agent-sdk/skills>;
`claude-agent-sdk` 0.2.190 `_internal/transport/subprocess_cli.py` (CLI discovery order; the
`claude --version` probe was removed in 0.2.182 — the CLI version now comes from the `init` message), `_errors.py:129` (`MessageParseError`),
`types.py:2773` (`skills`); this plugin's `lib/agent_sdk_skills/env.py`
(`resolve_runner`) and `lib/agent_sdk_skills/sdk_subprocess.py` (`run_probe`).
The two-CLI-versions-on-one-host observation was measured by this plugin on
2026-09-30, on 2026-10-11 (0.2.165 bundles 2.1.294; PATH `claude` 2.1.285) and
on 2026-10-17 (0.2.168 bundles 2.1.301; PATH `claude` 2.1.292); on 2026-10-24
both were 2.1.310; on 2026-10-29 0.2.174 bundles 2.1.310 and PATH `claude` is
2.1.312; on 2026-11-02 both were 2.1.316 (0.2.176); on 2026-11-04 both were 2.1.318
(0.2.178); on 2026-11-08 both were 2.1.319 (0.2.179); on 2026-11-14 both were 2.1.325 (0.2.182); on 2026-11-17
0.2.183 bundles 2.1.326 and PATH `claude` is 2.1.327; on 2026-11-21 both were 2.1.330 (0.2.187); on 2026-11-28 both were 2.1.332 (0.2.189); on 2026-12-01 0.2.189 bundles 2.1.332 and PATH `claude` is 2.1.334; on 2026-12-05 both were 2.1.337 (0.2.190). Re-read 2026-10-11 against claude-agent-sdk 0.2.165 / Claude
Code 2.1.296 docs; re-read 2026-10-24 against claude-agent-sdk 0.2.174 / Claude
Code 2.1.310 docs.
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
