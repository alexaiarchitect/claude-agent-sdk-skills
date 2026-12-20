"""Stdlib-only helpers shared by the `agent-sdk` plugin's skill scripts.

Nothing in this package imports `claude_agent_sdk` or `anthropic`. Agent code is
read with `ast`, never executed, so every validator runs in any Python 3.10+
interpreter even when the target project's virtualenv is missing or broken.
Scripts that truly need the SDK shell out through
:mod:`agent_sdk_skills.sdk_subprocess` to the project's own interpreter, where
the runner package (`agent_sdk_evals`, copied into the project) does the work.

Every constant below that describes the SDK was read from the installed wheel
named in `.dev/VERIFIED-FACTS.md` and is re-pinned at each upstream sync.
"""

from __future__ import annotations

__version__ = "0.2.14"

#: The runner package version this plugin ships under `runner/agent_sdk_evals/`.
#: A project's copy carries its own `VERSION`; `runner_version.py` compares them.
RUNNER_VERSION = "0.2.14"

#: The `claude-agent-sdk` release the rules were checked against, and the
#: oldest release the runner is known to work with (`ResultError` and the
#: mcp 2.x transport arrived in 0.2.140). The SDK bundles its own CLI, so the
#: CLI version is reported separately (`cli_version`), never derived.
#: 0.2.177 (2026-11-03) added `HookMatcher.on_failure` (`types.py:913` on 0.2.200), the
#: first SDK API change since 0.2.166; 0.2.178 (2026-11-04) changed only the
#: version files and the bundled binary. `types.py` gained 13 lines against
#: 0.2.176 (lines up to 854 unchanged, 855-2320 moved by 11, 2321 on by 13), so
#: every `types.py:<line>` citation was renumbered (re-checked 2026-11-04).
#: 0.2.179 (2026-11-06) is a CLI-only release: it changed the version files and
#: the bundled binary (2.1.319), `types.py` is byte-identical to 0.2.178, so
#: every citation holds (checked 2026-11-08). 0.2.180 (2026-11-09) is CLI-only
#: again (bundled 2.1.321). 0.2.181 (2026-11-12, CLI 2.1.323) and 0.2.182
#: (2026-11-13, CLI 2.1.325) add the `client_app` option (`types.py:3126` on 0.2.200, the
#: 50th field), make settings that cannot be loaded or merged with `sandbox`
#: raise `CLIConnectionError`, and read the CLI version from its `init` message.
#: `types.py` gained 21 lines against 0.2.180 (lines up to 191 unchanged,
#: 196-2478 moved by 2, 2505-2673 by 4, 2675-2807 by 5, 2808 on by 21), so every
#: `types.py:<line>` citation was renumbered again (checked 2026-11-14). None of
#: 0.2.179-0.2.182 has a CHANGELOG entry; cite the GitHub release pages.
#: 0.2.183 (2026-11-16, CLI 2.1.326) adds `user_message_uuid` and
#: `user_message_uuids` to `AssistantMessage`, `ResultMessage` (now 21 fields,
#: `types.py:1962` on 0.2.200) and `StreamEvent`, and rewrites the `MessageOrigin` docstring;
#: `types.py` grew 51 lines (2935 -> 2986: up to 1358 unchanged, 1364-1402 +10,
#: 1403-1741 +20, 1746-1755 +41, 1756 on +51), so every citation was renumbered
#: again (`ClaudeAgentOptions` 2392, `client_app` 2864 on 0.2.183;
#: checked 2026-11-17). No CHANGELOG entry; cite the release page. 0.2.183 and
#: earlier sent a whole-tool rule as `"ruleContent": null`, which Claude Code rejects
#: together with every other update in that response; fixed in 0.2.184.
#: 0.2.184 (2026-11-18, CLI 2.1.327) ships that `PermissionUpdate` wire fix
#: (`8ed58af`): `to_dict()` leaves `ruleContent` out when it is `None`, sends
#: `destination` as `"session"` when unset, raises `ValueError` on a missing
#: `rules`/`behavior`/`mode`/`directories` or an unknown `type`, and an allow
#: sends all of its `updated_permissions` or none (warning logged, call still
#: allowed). 0.2.185-0.2.187 (2026-11-19/20) bump the bundled CLI to
#: 2.1.328-2.1.330 and change nothing else. `types.py` grew 38 lines (2986 ->
#: 3024: up to 142 unchanged, 143-161 +2, 162-163 +5, 165-166 +20, 167-168 +21,
#: 186-187 +23, 191 +26, 197 +27, 198-266 +35, 267 on +38), so every citation was
#: renumbered again (`PermissionUpdate` 148, `ResultMessage` 1766,
#: `ClaudeAgentOptions` 2430, `client_app` 2902; checked 2026-11-21). No
#: CHANGELOG entry for 0.2.184-0.2.187; cite the release pages.
#: 0.2.188 (2026-11-23) and 0.2.189 (2026-11-25) bump the bundled CLI to
#: 2.1.331/2.1.332 and change nothing else; `types.py` is identical to 0.2.187
#: (3024 lines, the line map is the identity), so no citation is renumbered
#: (checked 2026-11-28). No CHANGELOG entry; cite the tag and compare pages.
#: 0.2.190 (2026-12-04, tag `ffa7c11`) bundles CLI 2.1.337. `types.py` gains one
#: docstring line inside `ClaudeAgentOptions.settings` (3024 -> 3025: lines up to
#: 2568 unchanged, 2569 on +1), so the citations past it were renumbered
#: (`ClaudeAgentOptions` 2430, `client_app` 2903; checked 2026-12-05). The
#: transport now passes nearly every valued option as one `--flag=value` argument
#: (`tools=[]` becomes `--tools=`); `--settings` stays two arguments (a path that
#: starts with `-` is sent as `./<path>`), and `extra_args` stay two arguments
#: unless the value starts with `-` (then `--flag=-value`). The surface counts are
#: unchanged (50 options, 6 permission modes, 10 hook events). Its CHANGELOG.md has
#: no entry past 0.2.178; cite the release page. sdk `main` `6a1d71e` is one
#: unreleased commit ahead (with `session_store` set, `continue_conversation` no
#: longer sends `--continue`; checked 2026-12-05). On 2026-12-08 sdk `main` is
#: `57b4e4b`, two unreleased commits past v0.2.190: `57b4e4b` passes
#: `--await-initialize` on a resume with the bundled CLI, so a call that a
#: `PreToolUse` hook deferred waits for the hooks. 0.2.190 has the bug (measured
#: 2026-12-08). Neither commit touches `types.py`, so no citation moves and the
#: pins stay.
#: 0.2.191 (2026-12-10, CLI 2.1.341) ships both of those commits and makes the
#: `sandbox` option merge into `settings` key by key (until 0.2.190 it replaced the
#: whole `sandbox` block), declares six more `SandboxSettings` keys and two network
#: keys with eight new exported `TypedDict`s (159 -> 167), sends a blank
#: `PermissionResultDeny` message as a default sentence, and keeps the OS credential
#: store login on a store resume (`CLAUDE_SECURESTORAGE_CONFIG_DIR`). 0.2.192
#: (2026-12-11) bundles 2.1.345; 0.2.193 (PyPI 2026-12-11, no git tag; code = 0.2.192)
#: bundles 2.1.346. `types.py` 3025 -> 3230 lines: up to 312 unchanged, 313-1150 +1,
#: 1175-1194 +168, 1241-2797 +185, 2803 on +205, so every citation past 312 was
#: renumbered (`ClaudeAgentOptions` 2615, `client_app` 3108; checked 2026-12-13,
#: `.dev/measured/2026-12-13/types-renumber.md`). Surface counts otherwise unchanged
#: (50 options, 6 modes, 10 hook events, 21 `ResultMessage` fields).
#: 0.2.194 (2026-12-15, CLI 2.1.347) adds `wait_for_background_agents` (field 33, after
#: `verbatim_prompts`) and `ask_when_auto_mode_cannot_check` (field 52, last), so
#: `OPTION_NAMES` is 52; `ToolPermissionContext.auto_mode_unchecked`; and `disconnect()`
#: inside a read loop ends the loop instead of raising. 0.2.195 (PyPI only, no git tag,
#: CLI 2.1.348; wheel compared 2026-12-20) makes `set_permission_mode()` return the mode
#: in effect (`SDKControlSetPermissionModeResponse`, export 168) and keeps forks with
#: U+2028; 0.2.196 (CLI 2.1.349) stops the CLI when a close is cancelled; 0.2.198 (CLI
#: 2.1.351) honours `NotRequired` tool inputs and types `UserMessage.tool_use_result` as
#: `Any`; 0.2.197, 0.2.199 and 0.2.200 bump the bundled CLI only. `types.py` 3230 -> 3274
#: lines, so every citation from 292 on was renumbered (`ClaudeAgentOptions` 2601-3142,
#: `client_app` 3126; checked 2026-12-20, `.dev/measured/2026-12-20/types-renumber.md`).
SDK_TARGET = "0.2.200"
SDK_MIN_SUPPORTED = "0.2.140"
CLI_BUNDLED_WITH_TARGET = "2.1.353"
#: Claude Code 2.1.333 (2026-11-30) and 2.1.334 (2026-12-01) are read but not
#: bundled: no SDK release followed them (sdk `main` `c34ea6b` is two CLI-bump
#: commits past v0.2.189, so 0.2.190 is expected to bundle 2.1.334; checked
#: 2026-12-01). The pins stay, as they did for the docs-only 0.2.3. (0.2.190
#: bundled 2.1.337 instead; 2.1.333-2.1.336 were never bundled.)
#: The Claude Code version whose documentation the references were read against
#: (docs and changelog re-read 2026-11-04).
#: docs re-read 2026-11-05 (lastmod 2026-11-04), no CLI release.
#: docs re-read 2026-11-08 (lastmod 2026-11-06/07), CLI 2.1.319.
#: docs re-read 2026-11-14 (lastmod 2026-11-12/13/14), CLI 2.1.325.
#: docs re-read 2026-11-17 (47 pages changed, 1 new), CLI 2.1.326.
#: docs re-read 2026-11-21 (53 pages changed, 0 new), CLI 2.1.330.
#: docs re-read 2026-11-28 (54 pages changed, 0 new), CLI 2.1.332.
#: docs re-read 2026-12-01 (46 pages changed, 0 new), CLI 2.1.334 (2.1.333 and
#: 2.1.334 changelogs folded; no SDK release, sdk main two CLI-bump commits ahead).
#: docs re-read 2026-12-05 (67 of 91 pages changed, 0 new), CLI 2.1.337 (2.1.335,
#: 2.1.336 and 2.1.337 changelogs folded; bundled with claude-agent-sdk 0.2.190).
#: docs re-read 2026-12-08 (31 of 91 pages changed, 0 new), CLI 2.1.339 (changelog
#: folded; 2.1.338 was never published). 2.1.339 is npm `next`, read but not bundled.
#: docs re-read 2026-12-13 (90 of 91 pages changed, most only by a new `agent:`
#: front-matter block; 5 new: `sandbox-setup`, `sandbox-reference`,
#: `sandbox-troubleshooting`, `sandbox-admin-config`, `eval-builder`), CLI 2.1.346
#: (2.1.340-2.1.346 changelogs folded), bundled with claude-agent-sdk 0.2.193.
#: docs re-read 2026-12-20 (65 pages changed, 0 new), CLI 2.1.353 (2.1.347-2.1.353
#: changelogs folded; 2.1.350 and 2.1.351 carry no detail), bundled with
#: claude-agent-sdk 0.2.200.
DOCS_READ_AT_CLI = "2.1.353"

#: Model policy. Ids from platform.claude.com/docs/en/models/overview and
#: .../about-claude/model-deprecations (read 2026-10-11, re-read 2026-11-14:
#: Fable 5.2 launched 2026-11-09; Fable 5.1 is listed as legacy but still
#: available with no deprecation date, so it stays current). Four grades, in order
#: of how urgently a reader has to act: `CURRENT_MODELS` are generally
#: available; `DEPRECATED_MODELS` have an announced retirement *date*, not just
#: a floor, so they map id -> that date; `RETIRING_MODELS` are past or within 60
#: days of their "not sooner than" date; `RETIRED_MODELS` are gone.
DEFAULT_MODEL = "claude-sonnet-5-5"
DEFAULT_JUDGE_MODEL = "claude-sonnet-5-5"
MODEL_ENV_VAR = "CLAUDE_MODEL"
CURRENT_MODELS = (
    "claude-sonnet-5-5",  # $2/$10 per Mtok, 1M context; API default effort high, Claude Code default medium (2.1.312 docs)
    "claude-opus-5-5",  # $4/$20; Claude Code's default model on every plan and on the API (model-config, 2026-11-14)
    "claude-fable-5-2",  # $8/$40, cache read $0.20, 1M, 128k; API default effort high, Claude Code medium; the `fable` alias from CLI 2.1.321
    "claude-fable-5-1",  # $10/$50; legacy since 2026-11-09 (still available, retirement not sooner than 2027-09-01)
    "claude-haiku-5-5",  # $0.10/$0.50; the `haiku` alias from CLI 2.1.293
)
#: Deprecated ids: the retirement date is committed, not a floor. Keep the date
#: in every message about one, because that is what makes the warning actionable.
#: A `None` date means deprecated with no retirement date announced yet: the id is
#: graded `deprecated` and the message says the date is not yet announced.
DEPRECATED_MODELS: dict[str, str | None] = {
    "claude-opus-4-5-20251101": "2027-01-22",  # deprecated 2026-11-23; replacement claude-opus-5-5 (deprecations page, 2026-11-28)
    "claude-opus-4-5": "2027-01-22",  # the dateless alias retires with it; the API then answers 404 not_found_error
    # Deprecated 2026-06-09, retirement date not yet announced (deprecations page,
    # read 2026-12-05); listed as retired here until 0.2.10, which was wrong.
    "claude-mythos-preview": None,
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
#: Aliases the CLI resolves at run time; they never go stale but do move.
ALIAS_MODELS = ("sonnet", "opus", "haiku", "fable", "best", "default", "opusplan")

#: `ClaudeAgentOptions` field names in declaration order (`types.py:2601` of
#: claude-agent-sdk 0.2.200, 52 fields). "Is this even an option?" (EVC003).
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

#: Options a case may set in `overrides`: JSON-expressible and not owned by the
#: runner. A name in OPTION_NAMES but not here is EVC004 (exists, not overridable).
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

#: Options that are deprecated upstream; naming them is a warning.
DEPRECATED_OPTIONS = ("max_thinking_tokens", "debug_stderr")

#: Isolation the runner forces unless a case overrides it (17x cost difference
#: measured with and without; see CONTRACTS §1.2).
#: The runner also resolves one *conditional* default that is not a key here,
#: because it only applies when the agent leaves the field `None`:
#: `permission_mode="dontAsk"`. With the mode unset the CLI picks it.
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
#: The trace `init` event records which way it went as `permission_mode_source`
#: ("agent" or "runner-default").
ISOLATION_DEFAULTS = {"setting_sources": [], "strict_mcp_config": True}

PERMISSION_MODES = ("default", "acceptEdits", "plan", "bypassPermissions", "dontAsk", "auto")
SETTING_SOURCES = ("user", "project", "local")
EFFORT_LEVELS = ("low", "medium", "high", "xhigh", "max")

#: Hook events the Python SDK accepts (`HookEvent` literal, 10 values).
#: `SessionStart`/`SessionEnd` are not among them (HOK020).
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
#: Events whose hook output has no `hookSpecificOutput` type at all. Since
#: 0.2.166 the SDK types 21 `*HookSpecificOutput` classes; of the 10 Python events
#: only `PreCompact` lacks one (`Stop`/`SubagentStop` take `additionalContext`;
#: blocking a stop is still the top-level `decision: "block"`). The CLI reads the
#: dict shape on older SDKs too, so this is not version-gated.
HOOK_EVENTS_WITHOUT_SPECIFIC_OUTPUT = ("PreCompact",)

#: Tool names the CLI synthesizes; trajectory-style graders skip them unless
#: named explicitly. `output_format` results arrive as a `StructuredOutput` call.
#: `ToolSearch` is the CLI loading deferred MCP tool schemas on the model's behalf
#: (measured: the first call of every MCP-tool case); infrastructure, not agent behaviour.
SYNTHETIC_TOOLS = ("StructuredOutput", "ToolSearch")
#: The subagent tool has two names: the CLI reports `Task`, the SDK and docs say `Agent`.
SUBAGENT_TOOL_NAMES = ("Task", "Agent")

#: Result subtypes and terminal reasons the SDK reports.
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
