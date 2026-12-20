"""The eval runner that lives inside a user's project.

This package is the only code in the plugin allowed to import
`claude_agent_sdk`. It is copied verbatim into `<project>/evals/runner/` by the
plugin, so it depends on the standard library and the SDK and nothing else — no
`anthropic`, no `pydantic`, no YAML reader, and never the plugin's own library.

It is invoked as ``python -m agent_sdk_evals <subcommand> ...`` with
`<project>/evals/runner` and `<project>` on `PYTHONPATH` and the project as the
working directory. Every subcommand prints exactly one JSON object as its
**last** stdout line; human-readable lines may precede it. Exit codes are
0 (all cases at or above threshold), 1 (a case below threshold), 2 (usage,
import, backend or runner-version error), 3 (inconclusive: only NOT_EVALUATED
results, a cost ceiling hit with partial results, or a rejected rate limit).

The constants below are the runner's own copy of what the plugin knows about
the SDK; a test asserts the two copies are equal tuple for tuple.
"""

from __future__ import annotations

from pathlib import Path

#: Read from the sibling `VERSION` file so the copy in a project and the file
#: the plugin's staleness check reads can never disagree.
try:
    RUNNER_VERSION = (
        (Path(__file__).resolve().parent / "VERSION").read_text(encoding="utf-8").strip()
    )
except OSError:  # pragma: no cover - the file ships with the package
    RUNNER_VERSION = "0.0.0"

__version__ = RUNNER_VERSION

SCHEMA_TRACE = "agent-sdk-skills.trace/1"
SCHEMA_RESULT = "agent-sdk-skills.result/1"
SCHEMA_AGGREGATE = "agent-sdk-skills.aggregate/1"
SCHEMA_EVAL_CONFIG = "agent-sdk-skills.eval-config/1"

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2
EXIT_INCONCLUSIVE = 3

DEFAULT_MODEL = "claude-sonnet-5-5"
DEFAULT_JUDGE_MODEL = "claude-sonnet-5-5"
MODEL_ENV_VAR = "CLAUDE_MODEL"

#: The Claude Code version whose documentation the references were read against
#: (a test keeps it equal to the plugin library's copy; re-read 2026-11-04).
#: docs re-read 2026-11-05 (lastmod 2026-11-04), no CLI release.
#: docs re-read 2026-11-08 (lastmod 2026-11-06/07), CLI 2.1.319.
#: docs re-read 2026-11-14 (lastmod 2026-11-12/13/14), CLI 2.1.325.
#: docs re-read 2026-11-17 (47 pages changed, 1 new), CLI 2.1.326.
#: docs re-read 2026-11-21 (53 pages changed, 0 new), CLI 2.1.330; claude-agent-sdk
#: 0.2.187 (0.2.184 shipped the `PermissionUpdate` wire fix `8ed58af`).
#: docs re-read 2026-11-28 (54 pages changed, 0 new), CLI 2.1.332; claude-agent-sdk
#: 0.2.189 (0.2.188 on 2026-11-23 and 0.2.189 on 2026-11-25 bump the bundled CLI to
#: 2.1.331/2.1.332 and change nothing else; `types.py` identical to 0.2.187, no
#: renumbering; checked 2026-11-28).
#: docs re-read 2026-12-01 (46 pages changed, 0 new), CLI 2.1.334 (2.1.333 and
#: 2.1.334 changelogs folded; no SDK release, sdk main two CLI-bump commits ahead).
#: The pins stay at claude-agent-sdk 0.2.189 with its bundled 2.1.332; 2.1.333 and
#: 2.1.334 are read, not bundled.
#: docs re-read 2026-12-05 (67 of 91 pages changed, 0 new), CLI 2.1.337 (2.1.335,
#: 2.1.336 and 2.1.337 changelogs folded); claude-agent-sdk 0.2.190 (2026-12-04)
#: bundles 2.1.337, so read and bundled agree again. Its `types.py` gains one
#: docstring line (citations past line 2568 move by one); its CHANGELOG.md has no
#: entry past 0.2.178; sdk main `6a1d71e` is one unreleased commit ahead.
#: docs re-read 2026-12-08 (31 of 91 pages changed, 0 new), CLI 2.1.339 (changelog
#: folded; 2.1.338 was never published). The pins stay at claude-agent-sdk 0.2.190
#: with its bundled 2.1.337, so 2.1.339 is read, not bundled; sdk main `57b4e4b` is
#: two unreleased commits ahead.
#: docs re-read 2026-12-13 (90 of 91 pages changed, most only by a new `agent:`
#: front-matter block; 5 new), CLI 2.1.346 (2.1.340-2.1.346 changelogs folded);
#: claude-agent-sdk 0.2.193 bundles 2.1.346, so read and bundled agree again.
#: docs re-read 2026-12-20 (65 pages changed, 0 new), CLI 2.1.353 (2.1.347-2.1.353
#: changelogs folded); claude-agent-sdk 0.2.200 bundles 2.1.353. 0.2.194 added two
#: options (52 now); `wait_for_background_agents` is runner-owned.
DOCS_READ_AT_CLI = "2.1.353"

#: The plugin's model policy, copied here so a run can grade a model id without
#: the plugin's library (a test asserts the four copies are equal). `CURRENT` are
#: generally available; `DEPRECATED` map id -> a committed retirement date;
#: `RETIRING` are past or within 60 days of a "not sooner than" date; `RETIRED`
#: are gone. Read 2026-10-11 from platform.claude.com/docs/en/models/overview;
#: re-read 2026-11-14 (Fable 5.2 added; Fable 5.1 legacy but still available).
#: A `None` date in `DEPRECATED` means no retirement date is announced yet.
CURRENT_MODELS = (
    "claude-sonnet-5-5",
    "claude-opus-5-5",
    "claude-fable-5-2",
    "claude-fable-5-1",
    "claude-haiku-5-5",
)
DEPRECATED_MODELS: dict[str, str | None] = {
    "claude-opus-4-5-20251101": "2027-01-22",  # deprecated 2026-11-23; replacement claude-opus-5-5 (read 2026-11-28)
    "claude-opus-4-5": "2027-01-22",  # the dateless alias retires with it
    "claude-mythos-preview": None,  # deprecated 2026-06-09, retirement date not yet announced (read 2026-12-05)
}
RETIRING_MODELS = (
    "claude-haiku-4-5-20251001",  # retirement not sooner than 2026-10-15
    "claude-opus-4-5-20251101",  # retires 2027-01-22 (deprecated 2026-11-23), within 60 days of 2026-11-28
)
RETIRED_MODELS = (
    "claude-opus-4-1-20250805",
    "claude-opus-4-20250514",
    "claude-sonnet-4-20250514",
    "claude-3-7-sonnet-20250219",
    "claude-3-5-haiku-20241022",
    "claude-3-haiku-20240307",
    "claude-3-5-sonnet-20241022",
    "claude-3-5-sonnet-20240620",
    "claude-3-opus-20240229",
    "claude-3-sonnet-20240229",
    # Retired 2026-11-30 on Anthropic-operated platforms (the Claude API answers
    # with an error); still a deprecated model on Amazon Bedrock (`bedrock-runtime`).
    # Deprecations page, read 2026-12-01; replacement claude-sonnet-5-5.
    "claude-sonnet-4-5-20250929",
    "claude-sonnet-4-5",
)

#: `ClaudeAgentOptions` field names in declaration order (52 fields). Used to
#: answer "is this even an option?" before a single token is spent (EVC003).
OPTION_NAMES = (
    "tools",
    "allowed_tools",
    "system_prompt",
    "mcp_servers",
    "strict_mcp_config",
    "permission_mode",
    "continue_conversation",
    "resume",
    "session_id",
    "max_turns",
    "max_budget_usd",
    "disallowed_tools",
    "model",
    "fallback_model",
    "betas",
    "permission_prompt_tool_name",
    "cwd",
    "cli_path",
    "settings",
    "add_dirs",
    "env",
    "extra_args",
    "max_buffer_size",
    "debug_stderr",
    "stderr",
    "can_use_tool",
    "hooks",
    "user",
    "include_partial_messages",
    "include_hook_events",
    "forward_subagent_text",
    "verbatim_prompts",
    "wait_for_background_agents",
    "fork_session",
    "resume_session_at",
    "resume_drops_turn",
    "agents",
    "setting_sources",
    "skills",
    "sandbox",
    "plugins",
    "max_thinking_tokens",
    "thinking",
    "effort",
    "output_format",
    "enable_file_checkpointing",
    "session_store",
    "session_store_flush",
    "load_timeout_ms",
    "task_budget",
    "client_app",
    "ask_when_auto_mode_cannot_check",
)

#: Options the runner owns: callables, objects, or things the runner sets itself.
#: A case that names one of these gets EVC004, not EVC003.
RUNNER_OWNED_OPTIONS = (
    "cwd",
    "cli_path",
    "hooks",
    "can_use_tool",
    "stderr",
    "debug_stderr",
    "mcp_servers",
    "session_store",
    "resume",
    "resume_session_at",
    "resume_drops_turn",
    "fork_session",
    "continue_conversation",
    "session_id",
    "permission_prompt_tool_name",
    "enable_file_checkpointing",
    # 0.2.14: it makes `receive_response()` yield several results for one prompt;
    # the session loop matches one result to each prompt's uuid.
    "wait_for_background_agents",
)
OVERRIDABLE_OPTIONS = tuple(name for name in OPTION_NAMES if name not in RUNNER_OWNED_OPTIONS)

#: Deprecated upstream; naming one in `overrides` is a warning, not a refusal.
DEPRECATED_OPTIONS = ("max_thinking_tokens", "debug_stderr")

#: Forced on every run unless a case overrides them. Measured 17x cost
#: difference with and without (CONTRACTS section 1.2).
#: One more default is resolved per run but is deliberately *not* a key here,
#: because it only applies when the agent leaves the field `None`:
#: `permission_mode="dontAsk"` (`loader.PERMISSION_MODE_DEFAULT`). With the mode
#: unset the CLI picks it, and which one depends on its version and environment.
#: Documented (`permission-modes#which-mode-a-non-interactive-run-starts-in`,
#: read at 2.1.319, unchanged at 2.1.325): "In Claude Code v2.1.302 or later, `claude -p` and Agent
#: SDK runs with no permission mode set start in Manual mode" (`default`;
#: measured on 2.1.310), and "Before v2.1.302, these runs could start in auto
#: mode if they didn't fetch feature flags". Measured on CLI 2.1.285-2.1.301: a
#: headless session that fetches feature flags starts in `default` (CLI 2.1.292
#: and 2.1.301, direct API key, telemetry on); one that does not (third-party
#: provider, telemetry off, first run after an install or upgrade) starts in
#: `auto`, where a classifier reviews each tool call and a bare allow rule no
#: longer settles it. The runner forces `dontAsk` for unattended runs either way.
#: The trace `init` event records which way it went as `permission_mode_source`,
#: either `"agent"` or `"runner-default"`.
ISOLATION_DEFAULTS = {"setting_sources": [], "strict_mcp_config": True}

#: Variables the runner adds to `ClaudeAgentOptions.env` for every run, on top of
#: whatever the agent's own options carry; a case cannot override them. Claude
#: Code's auto memory loads in Agent SDK sessions regardless of `setting_sources`
#: (`agent-sdk/claude-code-features`; `agent-sdk/hosting` tells multi-tenant apps
#: to set this variable; measured: `memory_paths.auto` in the 2.1.319 `init` with
#: `setting_sources=[]`, 2026-11-08), and the agent can write notes there under
#: `~/.claude/projects/<cwd>/memory/`. The per-run temporary `cwd` already keeps
#: the folders apart; turning memory off guarantees no run reads or leaves notes
#: (0.2.4).
RUN_ENV_DEFAULTS = {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
#: Read 2026-12-01 against the Claude Code 2.1.333/2.1.334 changelogs (neither is
#: bundled with the pinned 0.2.189, which runs 2.1.332), and left out of the
#: defaults on purpose (runner 0.2.9 changes no code):
#: - `--allowedTools` / `--tools` must arrive as one comma-joined value from 2.1.333;
#:   a list split across several argv values can stop the launch. The SDK already
#:   joins `allowed_tools` with commas, and the runner passes no such flag itself.
#: - From 2.1.333, when the host process exits while no subagent is running, an
#:   SDK session stops what it left running in the background (commands,
#:   monitors, wakeups); setting `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` keeps
#:   them. The runner reads every
#:   result before it closes the client, so nothing it grades is cut short.
#: - From 2.1.334 the `auto` auto-compact window is about 400K tokens on most 1M
#:   models, `-p` and SDK runs included (rolling out; compaction near 367K). A case
#:   that needs the full 1M can set `CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000` in its
#:   options' `env` (the variable wins over the command, the flag and the setting),
#:   `settings` with `modelSettings.<model>.autoCompactWindow`, or
#:   `extra_args={"autocompact": "1M"}`. Not set by default: on 2.1.332 nothing changes.
#: Read 2026-12-05 against the Claude Code 2.1.335-2.1.337 changelogs (2.1.337 is
#: bundled with the pinned 0.2.190), again left out of the defaults:
#: - From 2.1.337 a `-p` or SDK run ends with `is_error: true` (exit code 1 for
#:   `-p`) when auto mode never got to review one of its actions; the TypeScript SDK names the
#:   reason `auto_mode_unchecked` on the `permission_denials` entry (Python types
#:   that list as `list[Any]`, so the entry passes through untouched). The
#:   launch-only opt-out is `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1`. Not
#:   defaulted: it concerns `auto` only. Measured 2026-12-05 on 2.1.337 (API key,
#:   Haiku 5.5): a `dontAsk` denial, the runner's default mode, still ends with
#:   `is_error: false` (a `permission_denied` system message with reason type
#:   `mode`, no `auto_mode_unchecked`), and two `auto` runs never hit the path.
#:   The runner reports such a result as `unchecked_action` (`session.py`).
#: - 2.1.336 adds `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS`, how long background shell commands may run by
#:   default in SDK sessions (changelog only); 2.1.333 already
#:   stops them once the host exits.
#: - From 2.1.335 a plugin fetched during a headless first start (`-p`, SDK) may not
#:   load until a later start; runs here load no plugins unless a case adds one.
#: - From 2.1.336 `claude plugin eval` loads a plugin that managed settings require,
#:   or fails the case with an error.
#: - Other new variables, documented and not set here:
#:   `CLAUDE_CODE_WEBFETCH_SILENCE_MS` (how long WebFetch waits without data, 30 s
#:   by default), `CLAUDE_CODE_DISABLE_STREAM_DAMAGE_CHECK` (2.1.337) and, in the
#:   errors page only, `CLAUDE_CODE_RETRY_WATCHDOG_MAX_SUBAGENT_MODEL_LIMIT_WAIT_MS`.
#: - The 0.2.190 transport sends valued options as one `--flag=value` argument;
#:   `--settings` and `extra_args` with a plain value stay two (measured argv:
#:   `--settings <path>`, `--autocompact 1M`). The runner builds no argv itself.
#: Read 2026-12-08 against the Claude Code 2.1.339 changelog (not bundled: the
#: pinned 0.2.190 carries 2.1.337), again left out of the defaults:
#: - A numeric variable with a unit is read as written (`64k` is 64000) and a
#:   duration such as `60s` is ignored; write plain digits in the options' `env`.
#: - `CLAUDE_CODE_AUTO_MODE_SERVER=0` only stops asking the server for auto mode's
#:   check; the docs no longer offer it as a way to keep the built-in one. It
#:   concerns `auto`, and the runner's default is `dontAsk`.
#: - 0.2.190 can run a call that a `PreToolUse` hook deferred before the SDK has
#:   registered the hooks, when the session is resumed (measured 2026-12-08). The
#:   runner owns `resume` and never resumes a session, so a case can't hit it.
#: Read 2026-12-20 against the Claude Code 2.1.347-2.1.353 changelogs (all bundled with
#: the pinned 0.2.200) and the auto-mode billing page, again left out of the defaults:
#: - From 2027-02-16 18:00 UTC, Claude Code 2.1.345+ stops sending auto mode's check
#:   itself; `CLAUDE_CODE_AUTO_MODE_SERVER=0` is ignored outside cloud sessions. Where
#:   the server check is missing, a `-p` or SDK run is denied rather than asked. It
#:   concerns `auto`; the runner's default is `dontAsk`.
#: - From 2.1.347 read-only Bash commands with shell syntax (`$`, brackets) need the
#:   app's permission or a `Bash` allow rule in SDK apps (changelog only). Under the
#:   runner's `dontAsk` such a call is denied unless the case allows it.
#: - With `CLAUDE_CONFIG_DIR` set, `~/.claude/CLAUDE.md` no longer loads (2.1.347).
#:   The runner sets neither, and its default `setting_sources=[]` loads no user tier.

PERMISSION_MODES = ("default", "acceptEdits", "plan", "bypassPermissions", "dontAsk", "auto")
SETTING_SOURCES = ("user", "project", "local")
EFFORT_LEVELS = ("low", "medium", "high", "xhigh", "max")

#: The 10 hook events the Python SDK accepts. `SessionStart`/`SessionEnd` are
#: not among them even though a `SessionStartHookSpecificOutput` type exists.
PYTHON_HOOK_EVENTS = (
    "PreToolUse",
    "PostToolUse",
    "PostToolUseFailure",
    "UserPromptSubmit",
    "Stop",
    "SubagentStop",
    "PreCompact",
    "Notification",
    "SubagentStart",
    "PermissionRequest",
)
#: Of those 10, only `PreCompact` has no `*HookSpecificOutput` type (21 typed
#: from SDK 0.2.166; `Stop`/`SubagentStop` take `additionalContext`, and blocking
#: a stop is still the top-level `decision: "block"`).
HOOK_EVENTS_WITHOUT_SPECIFIC_OUTPUT = ("PreCompact",)

#: Tool names the CLI synthesizes. `output_format` results arrive as a
#: `StructuredOutput` tool call, so trajectory-style graders skip them unless a
#: grader names one explicitly.
#: `ToolSearch` is the CLI loading deferred MCP tool schemas on the model's behalf
#: (measured: the first call of every MCP-tool case); infrastructure, not agent behaviour.
SYNTHETIC_TOOLS = ("StructuredOutput", "ToolSearch")
#: The subagent tool has two names: the CLI reports `Task`, the SDK says `Agent`.
SUBAGENT_TOOL_NAMES = ("Task", "Agent")

RESULT_SUBTYPES = ("success", "error_max_turns", "error_during_execution", "error_max_budget_usd")
TERMINAL_REASONS = ("completed", "max_turns", "aborted_streaming", "aborted_tools", "api_error")

#: `stop_reason` values that set `is_error=True` on a `subtype="success"` result
#: without any API error, mapped to the outcome label the reports use. The Python
#: SDK docs (read at Claude Code 2.1.319, unchanged at 2.1.330): `is_error` "is `True` in three cases.
#: Check `stop_reason` to tell them apart" — `"refusal"` (the model declined),
#: `"tool_deferred_unavailable"` (a deferred tool was not available on resume;
#: docs re-read 2026-11-17: a resume with a prompt leaves the call pending and the
#: prompt does not reach Claude, unless the call is dropped as the hooks page shows;
#: docs re-read 2026-11-21: `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` in the launch
#: environment, from Claude Code 2.1.328 and ignored in a settings `env`, skips the
#: deferred call on resume),
#: and any other value, which is an error reported in place of a model response.
#: Read `stop_reason` first, then `terminal_reason`, then `subtype`: a refusal's
#: `terminal_reason` can still read `"api_error"`. The SDK passes the fields
#: through from the CLI unchanged (0.2.187 `_internal/message_parser.py`; these fields unchanged since 0.2.178).
RESULT_STOP_REASON_OUTCOMES = {"refusal": "refusal", "tool_deferred_unavailable": "tool_deferred"}
RATE_LIMIT_STATUSES = ("allowed", "allowed_warning", "rejected")

#: Grader verdicts. Counted separately for ever; never merged.
PASSED = "PASSED"
FAILED = "FAILED"
NOT_EVALUATED = "NOT_EVALUATED"
INFORMATIONAL = "INFORMATIONAL"
STATUSES = (PASSED, FAILED, NOT_EVALUATED, INFORMATIONAL)

#: Identifies eval traffic to the backend.
CLIENT_APP = "agent-sdk-evals/" + RUNNER_VERSION


class EvalError(Exception):
    """A usage, import or configuration error: exit 2, nothing is spent."""

    def __init__(self, message: str, *, code: str = "", fix: str = "") -> None:
        self.code = code
        self.fix = fix
        super().__init__(message)

    def to_dict(self) -> dict:
        payload = {"error": str(self)}
        if self.code:
            payload["code"] = self.code
        if self.fix:
            payload["fix"] = self.fix
        return payload


class InconclusiveError(Exception):
    """Nothing could be decided: exit 3. Carries the reason and a reset time."""

    def __init__(self, message: str, *, reason: str = "", resets_at: int | None = None) -> None:
        self.reason = reason
        self.resets_at = resets_at
        super().__init__(message)


__all__ = [
    "RUNNER_VERSION",
    "__version__",
    "SCHEMA_TRACE",
    "SCHEMA_RESULT",
    "SCHEMA_AGGREGATE",
    "SCHEMA_EVAL_CONFIG",
    "EXIT_OK",
    "EXIT_FINDINGS",
    "EXIT_USAGE",
    "EXIT_INCONCLUSIVE",
    "DEFAULT_MODEL",
    "DEFAULT_JUDGE_MODEL",
    "MODEL_ENV_VAR",
    "DOCS_READ_AT_CLI",
    "CURRENT_MODELS",
    "DEPRECATED_MODELS",
    "RETIRING_MODELS",
    "RETIRED_MODELS",
    "OPTION_NAMES",
    "RUNNER_OWNED_OPTIONS",
    "OVERRIDABLE_OPTIONS",
    "DEPRECATED_OPTIONS",
    "ISOLATION_DEFAULTS",
    "RUN_ENV_DEFAULTS",
    "PERMISSION_MODES",
    "SETTING_SOURCES",
    "EFFORT_LEVELS",
    "PYTHON_HOOK_EVENTS",
    "HOOK_EVENTS_WITHOUT_SPECIFIC_OUTPUT",
    "SYNTHETIC_TOOLS",
    "SUBAGENT_TOOL_NAMES",
    "RESULT_SUBTYPES",
    "TERMINAL_REASONS",
    "RESULT_STOP_REASON_OUTCOMES",
    "RATE_LIMIT_STATUSES",
    "PASSED",
    "FAILED",
    "NOT_EVALUATED",
    "INFORMATIONAL",
    "STATUSES",
    "CLIENT_APP",
    "EvalError",
    "InconclusiveError",
]
