"""The pinned SDK facts, checked against the installed wheel.

Every other test in this suite runs against the stub in `tests/fixtures/stubs/`,
which is a copy of the wheel's surface — so a test that compares a pinned tuple
with the stub proves only that two files in this repository agree. This module
is the one that can be wrong: it starts the interpreter the `sdk_python` fixture
resolved, asks the *real* `claude_agent_sdk` what it has, and compares.

It skips when no such interpreter exists, so a clone with no virtualenv still
has a green suite. At a sync it must **run**: that is how the option names, the
literals, the `ResultMessage` fields and the version pin get re-verified rather
than re-asserted.

Measured 2026-10-24 against `claude-agent-sdk` 0.2.174 (bundled CLI 2.1.310),
installed in `../tmp/venvs/casdk-venv-0.2.174`: every answer below matched the
pins, and every `types.py:<line>` the plugin cites is checked by
:data:`TYPES_PY_LINES`. Re-run 2026-10-29 (docs read at Claude Code 2.1.312): no
new release, `types.py` byte-identical, every answer unchanged; the `main`
checkout in `../tmp/venvs/casdk-venv-main` (27858cb) reports CLI 2.1.312 and is
read only, never asserted on. Re-run 2026-11-02 against 0.2.176 (bundled CLI
2.1.316) in `../tmp/venvs/casdk-venv-0.2.176`: 0.2.175 and 0.2.176 changed only
`_cli_version.py`, `_version.py` and the bundled binary, `types.py` is
byte-identical to 0.2.174's, every answer unchanged. `main` (`e0da9b9`) adds
`HookMatcher.on_failure` (`d38e51e`, unreleased); the 2.1.316 CLI does not answer
`hook_on_failure_supported`, so it was asserted absent on the pin. Re-run
2026-11-04 against 0.2.178 (bundled CLI 2.1.318) in
`../tmp/venvs/casdk-venv-0.2.178`: 0.2.177 shipped `HookMatcher.on_failure`
(`types.py:904`), so `types.py` gained 13 lines (up to 854 unchanged, 855-2320
+11, 2321 on +13) and :data:`TYPES_PY_LINES` moved with it; 2.1.318 honours the
field (measured live), and the field test below now expects it. Options 49,
modes 6, events 10, union members 21, exports 159 and the 19 `ResultMessage`
fields are unchanged. Re-run 2026-11-08 against 0.2.179 (bundled CLI 2.1.319) in
`../tmp/venvs/casdk-venv-0.2.179`: a CLI-only release (version files and the
bundled binary), `types.py` byte-identical to 0.2.178's (2,914 lines), every
answer unchanged; the 2.1.319 `init` carries 15 capabilities, a CLI fact the
wheel does not state. Re-run 2026-11-14 against 0.2.182 (bundled CLI 2.1.325) in
`../tmp/venvs/casdk-venv-0.2.182`: `client_app` is the 50th option (`types.py:2903`),
`types.py` is 2,935 lines and every cited line moved (map in `TYPES_PY_LINES`);
modes, events, union members, exports and `ResultMessage` fields unchanged; the
2.1.325 `init` carries 19 capabilities. Re-run 2026-11-17 against 0.2.183 (bundled CLI
2.1.326) in `../tmp/venvs/casdk-venv-0.2.183`: `user_message_uuid` and `user_message_uuids`
are the 20th and 21st `ResultMessage` fields (after `origin`), `types.py` is 2,986 lines and
every cited line from 1,359 on moved (map in `TYPES_PY_LINES`); options (50, same names and
order), modes, events, union members and exports unchanged; the 2.1.326 `init` carries 20
capabilities. Re-run 2026-11-21 against 0.2.187 (bundled CLI 2.1.330) in
`../tmp/venvs/casdk-venv-0.2.187`: 0.2.184 shipped the `PermissionUpdate` wire fix
(`8ed58af`), so `types.py` is 3,024 lines and every cited line from 143 on moved (map in
`TYPES_PY_LINES`); 0.2.185-0.2.187 bumped only the bundled CLI; options (50), modes,
events, union members, exports and the 21 `ResultMessage` fields unchanged; the 2.1.330
`init` carries 22 capabilities. Re-run 2026-11-28 against 0.2.189 (bundled CLI 2.1.332) in
`../tmp/venvs/casdk-venv-0.2.189`: 0.2.188 and 0.2.189 bumped only the bundled CLI
(2.1.331, 2.1.332); `types.py` is byte-identical to 0.2.187 (3,024 lines, the line map is
the identity), so every answer is unchanged; the 2.1.332 `init` carries 23 capabilities.
Re-run 2026-12-05 against 0.2.190 (bundled CLI 2.1.337) in `../tmp/venvs/casdk-venv-0.2.190`:
`types.py` gains one docstring line inside `ClaudeAgentOptions.settings` (3,025 lines; up to
2,568 unchanged, 2,569 on +1), so `TYPES_PY_LINES` moved past that line (`client_app`
`types.py:2903`); options (50), modes, events, union members, exports and the 21
`ResultMessage` fields unchanged; the 2.1.337 `init` carries 25 capabilities. The line
checks are keyed on the installed version (:data:`PREVIOUS_PIN_SHIFT`), so the fallback
0.2.189 venv still passes them.
Re-run 2026-12-13 against 0.2.193 (bundled CLI 2.1.346; PyPI only, no git tag; its code is
0.2.192's) in `../tmp/venvs/casdk-venv-0.2.193`: 0.2.191 and 0.2.192 add a docstring line
under `PermissionResultDeny.message`, eight sandbox `TypedDict`s and six declared
`SandboxSettings` keys, and rewrite the `sandbox` docstring, so `types.py` is 3,230 lines and
every cited line from 313 on moved (map in :data:`PREVIOUS_PIN_SHIFT`; `ClaudeAgentOptions`
`types.py:2615`, `client_app` `types.py:3108`). Options (50, same names and order), modes,
events, union members, the 21 `ResultMessage` fields and the four `HookMatcher` fields are
unchanged; exports 159 -> 167 (the eight sandbox types). The fallback venv is now 0.2.190.
Re-run 2026-12-20 against 0.2.200 (bundled CLI 2.1.353) in `../tmp/venvs/casdk-venv-0.2.200`:
0.2.194 shipped `wait_for_background_agents` (the 33rd option, `types.py:2882`, after
`verbatim_prompts`) and `ask_when_auto_mode_cannot_check` (the 52nd and last, `types.py:3142`),
`ToolPermissionContext.auto_mode_unchecked` (`types.py:292`); 0.2.195 (PyPI only, no tag)
added the `SDKControlSetPermissionModeResponse` export (`set_permission_mode()` returns it);
0.2.198 retyped `UserMessage.tool_use_result`; the other releases bumped the bundled CLI. `types.py` is 3,274 lines; `_configure_can_use_tool` moved out of it, so every cited line
from 292 on moved (map in :data:`PREVIOUS_PIN_SHIFT`; `ClaudeAgentOptions` `types.py:2601-3142`,
`client_app` `types.py:3126`). Options 50 -> 52, exports 167 -> 168; modes, events, union
members, the 21 `ResultMessage` fields and the four `HookMatcher` fields are unchanged. The
fallback venv is now 0.2.193.
(History: the 2026-10-17 run against 0.2.168 / CLI
2.1.301 and the 2026-10-11 run against 0.2.165 / CLI 2.1.294 matched the checks
that existed then.)
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from agent_sdk_skills import (
    CLI_BUNDLED_WITH_TARGET,
    EFFORT_LEVELS,
    HOOK_EVENTS_WITHOUT_SPECIFIC_OUTPUT,
    OPTION_NAMES,
    PERMISSION_MODES,
    PYTHON_HOOK_EVENTS,
    SDK_TARGET,
)

#: The release and bundled CLI this sync measured. Literal on purpose: a pin
#: moved without re-reading the wheel fails here, not just in the equality below.
MEASURED_SDK = "0.2.200"
MEASURED_CLI = "2.1.353"

#: The previous pin, whose venv `tests/conftest.py` keeps as a fallback, and how its
#: `types.py` differs, in 0.2.200 coordinates (measured 2026-12-20 with difflib over the
#: two installed files): up to 291 the same; 300-1622 eight later on 0.2.200
#: (`ToolPermissionContext.auto_mode_unchecked`); 1627-2006 eleven later (the
#: `UserMessage.tool_use_result` retype); 2013-2579 twelve later (the `ResultMessage` uuid
#: docstring); 2580-2610 fourteen earlier and 2612-2881 fifteen earlier (`_configure_can_use_tool`
#: moved to `_internal/permissions.py`, the `tools` docstring shortened); 2915-3141 eighteen
#: later (`wait_for_background_agents`). Lines between those ranges are new or edited text
#: with no 0.2.193 counterpart; nothing past 3141 is cited. version -> [(first, last, shift)].
PREVIOUS_PIN_SHIFT = {
    "0.2.193": [
        (1, 291, 0),
        (300, 1622, -8),
        (1627, 2006, -11),
        (2013, 2579, -12),
        (2580, 2610, 14),
        (2612, 2881, 15),
        (2915, 3141, -18),
    ],
}


def line_on(version: str, line_no: int) -> int:
    """Where a 0.2.200 `types.py` line sits on the installed release."""
    ranges = PREVIOUS_PIN_SHIFT.get(version)
    if ranges is None:
        return line_no
    for first, last, shift in ranges:
        if first <= line_no <= last:
            return line_no + shift
    raise AssertionError(f"types.py:{line_no} of {MEASURED_SDK} has no line on {version}")


#: Where each symbol the plugin cites by line number sits in the 0.2.200 `types.py`
#: (3274 lines, measured 2026-12-20; the map against 0.2.193 is :data:`PREVIOUS_PIN_SHIFT`).
#: Before that, the 0.2.193 `types.py` (3230 lines, measured 2026-12-13: up to 312 as on
#: 0.2.190, 314-1151 +1, 1343-1362 +168, 1426-2982 +185, 3008 on +205). Before that, the 0.2.190 `types.py` (3025 lines, measured 2026-12-05: one docstring line
#: added at 2568-2569, so lines from 2569 on moved by one against 0.2.189). Before that, the 0.2.189 `types.py`
#: (identical to 0.2.187's, re-checked 2026-11-28; 3024 lines; 0.2.184 rewrote `PermissionUpdate.to_dict()` and added docstrings,
#: 38 lines against 0.2.183's 2986: up to 142 stay, 143-161 +2, 162-163 +5, 165-166
#: +20, 167-168 +21, 186-187 +23, 191 +26, 197 +27, 198-266 +35, 267 on +38,
#: re-measured 2026-11-21; 0.2.185-0.2.187 changed no line). Before that, the 0.2.183
#: `types.py` (2986 lines; 0.2.183 added `user_message_uuid(s)` to three message classes and 51
#: lines against 0.2.182's 2935: up to 1358 stay, 1364-1402 +10, 1403-1741 +20,
#: 1746-1755 +41, 1756 on +51, re-measured 2026-11-17). Before that, the 0.2.182
#: `types.py` (2935 lines; 0.2.182 added `client_app` and 21 lines against 0.2.178-0.2.180's
#: 2914: lines up to 191 stay, 196-2478 +2, 2505-2673 +4, 2675-2807 +5, 2808 on +21,
#: re-measured 2026-11-14). Before that, the 0.2.178 (= 0.2.179 = 0.2.180)
#: `types.py` (2914 lines). 0.2.177 inserted `HookMatcher.on_failure` and its
#: comment at 855-865 and two lines at 2332-2333, so against 0.2.174/0.2.176 (2901
#: lines, byte-identical to each other) lines up to 854 stay, 855-2320 moved by 11
#: and 2321 on by 13 (re-measured 2026-11-04). symbol -> (line, the
#: text that line starts with, stripped). A future shift fails loudly here
#: before a reference cites a wrong line.
TYPES_PY_LINES = {
    "PermissionRuleValue": (138, "class PermissionRuleValue:"),
    "PermissionUpdate": (148, "class PermissionUpdate:"),
    "PermissionResultAllow": (304, "class PermissionResultAllow:"),
    "PermissionMode": (25, "PermissionMode = Literal["),
    "HookEvent": (333, "HookEvent = ("),
    "HookSpecificOutput": (777, "HookSpecificOutput = ("),
    "HookCallback": (877, "HookCallback = Callable["),
    "HookMatcher": (889, "class HookMatcher:"),
    "on_failure": (913, 'on_failure: Literal["continue", "block"] | None = None'),
    "SandboxIgnoreViolations": (1353, "SandboxIgnoreViolations: TypeAlias = dict[str, list[str]]"),
    "SandboxSettings": (1368, "class SandboxSettings("),
    "SystemInitData": (1728, "class SystemInitData("),
    "ModelUsage": (1936, "class ModelUsage("),
    "AssistantMessage": (1635, "class AssistantMessage:"),
    "ResultMessage": (1962, "class ResultMessage:"),
    "result_user_message_uuid": (2001, "user_message_uuid: str | None = None"),
    "result_user_message_uuids": (2014, "user_message_uuids: list[str] | None = None"),
    "StreamEvent": (2025, "class StreamEvent:"),
    "RateLimitType": (2046, "RateLimitType = Literal["),
    "RateLimitInfo": (2052, "class RateLimitInfo:"),
    "ClaudeAgentOptions": (2601, "class ClaudeAgentOptions:"),
    "permission_mode": (2654, "permission_mode:"),
    "include_hook_events": (2831, "include_hook_events:"),
    "forward_subagent_text": (2840, "forward_subagent_text:"),
    "agents": (2957, "agents:"),
    "setting_sources": (2963, "setting_sources:"),
    "skills": (2976, "skills:"),
    "max_thinking_tokens": (3037, "max_thinking_tokens:"),
    "effort": (3059, "effort:"),
    "session_store": (3090, "session_store:"),
    "task_budget": (3117, "task_budget:"),
    "client_app": (3126, "client_app: str | None = None"),
}

#: Lines that exist only from 0.2.194 on (no counterpart on the 0.2.193 fallback).
TYPES_PY_LINES_NEW_IN_0_2_194 = {
    "auto_mode_unchecked": (292, "auto_mode_unchecked: bool = False"),
    "wait_for_background_agents": (2882, "wait_for_background_agents: bool = False"),
    "ask_when_auto_mode_cannot_check": (3142, "ask_when_auto_mode_cannot_check: bool = False"),
}

#: The 21 `ResultMessage` fields, in declaration order (`types.py:1962` of 0.2.200;
#: 19 through 0.2.182, then `user_message_uuid` and `user_message_uuids`).
RESULT_MESSAGE_FIELDS = (
    "subtype",
    "duration_ms",
    "duration_api_ms",
    "is_error",
    "num_turns",
    "session_id",
    "stop_reason",
    "total_cost_usd",
    "usage",
    "result",
    "structured_output",
    "model_usage",
    "permission_denials",
    "deferred_tool_use",
    "errors",
    "api_error_status",
    "uuid",
    "terminal_reason",
    "origin",
    "user_message_uuid",
    "user_message_uuids",
)

#: The 26 names `__all__` gained in 0.2.166 (133 -> 159; none removed since).
NEW_IN_0_2_166 = (
    "SystemInitData",
    "SystemInitMcpServer",
    "SystemInitPlugin",
    "SystemInitPluginError",
    "FastModeState",
    "FastModeDisabledReason",
    "HookEffort",
    "BackgroundTaskSummary",
    "SessionCronSummary",
    "PreToolUseHookSpecificOutput",
    "PostToolUseHookSpecificOutput",
    "UserPromptSubmitHookSpecificOutput",
    "UserPromptExpansionHookSpecificOutput",
    "SessionStartHookSpecificOutput",
    "PostToolBatchHookSpecificOutput",
    "StopHookSpecificOutput",
    "SubagentStopHookSpecificOutput",
    "PermissionDeniedHookSpecificOutput",
    "PreModelSwitchHookSpecificOutput",
    "PostModelSwitchHookSpecificOutput",
    "ElicitationHookSpecificOutput",
    "ElicitationResultHookSpecificOutput",
    "CwdChangedHookSpecificOutput",
    "FileChangedHookSpecificOutput",
    "WorktreeCreateHookSpecificOutput",
    "MessageDisplayHookSpecificOutput",
)

#: The eight names `__all__` gained in 0.2.191 (159 -> 167): the sandbox settings the
#: SDK now declares (`SandboxSettings` 7 -> 13 keys, `SandboxNetworkConfig` 9 -> 11).
NEW_IN_0_2_191 = (
    "SandboxTlsTerminateConfig",
    "SandboxFilesystemConfig",
    "SandboxCredentialsConfig",
    "SandboxCredentialFileEntry",
    "SandboxCredentialEnvVarEntry",
    "SandboxAwsPair",
    "SandboxSigv4Config",
    "SandboxRipgrepConfig",
)

#: The one name `__all__` gained after 0.2.193 (167 -> 168), in 0.2.195: what
#: `set_permission_mode()` returns from then on (`{"mode": ...}`, or `None`).
NEW_IN_0_2_195 = ("SDKControlSetPermissionModeResponse",)

#: One probe, one subprocess: starting the interpreter is the slow part, and a
#: single JSON answer keeps the comparison in this file rather than in the probe.
PROBE = r"""
import json, typing
import claude_agent_sdk as sdk
from claude_agent_sdk import types

def literal(name):
    # `HookEvent` is a union of Literals, not one Literal, so the args are
    # flattened one level before the strings are collected (order preserved).
    out = []
    for arg in typing.get_args(getattr(types, name)):
        if isinstance(arg, str):
            out.append(arg)
        else:
            out.extend(a for a in typing.get_args(arg) if isinstance(a, str))
    return out

def fields(cls):
    return list(cls.__dataclass_fields__)

print(json.dumps({
    "version": sdk.__version__,
    "cli_version": __import__(
        "claude_agent_sdk._cli_version", fromlist=["__cli_version__"]
    ).__cli_version__,
    "option_names": fields(sdk.ClaudeAgentOptions),
    "permission_modes": literal("PermissionMode"),
    "effort_levels": literal("EffortLevel"),
    "hook_events": literal("HookEvent"),
    "result_message": fields(sdk.ResultMessage),
    "assistant_message": fields(sdk.AssistantMessage),
    "stream_event": fields(sdk.StreamEvent),
    "all": list(sdk.__all__),
    "specific_output_events": [
        typing.get_args(typing.get_type_hints(c)["hookEventName"])[0]
        for c in typing.get_args(types.HookSpecificOutput)
    ],
    "ignore_violations": str(typing.get_type_hints(types.SandboxSettings)["ignoreViolations"]),
    "sandbox_keys": list(typing.get_type_hints(types.SandboxSettings)),
    "system_init_data": list(typing.get_type_hints(types.SystemInitData)),
    "hook_matcher": fields(sdk.HookMatcher),
    "types_path": types.__file__,
}))
"""


@pytest.fixture(scope="module")
def surface(sdk_python) -> dict:
    proc = subprocess.run([sdk_python, "-c", PROBE], capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        pytest.skip(f"the SDK probe did not run: {proc.stderr.strip()[-300:]}")
    return json.loads(proc.stdout)


def test_the_installed_wheel_is_the_release_the_plugin_was_checked_against(surface):
    """Not an equality the plugin controls: it is the fact every other pin rests on."""
    assert (SDK_TARGET, CLI_BUNDLED_WITH_TARGET) == (MEASURED_SDK, MEASURED_CLI)
    if surface["version"] in PREVIOUS_PIN_SHIFT:
        pytest.skip(
            f"the fallback venv ({surface['version']}) answered, not the pinned "
            f"{SDK_TARGET}; create ../tmp/venvs/casdk-venv-{SDK_TARGET} to check the pin"
        )
    assert surface["version"] == SDK_TARGET
    assert surface["cli_version"] == CLI_BUNDLED_WITH_TARGET, (
        "the SDK bundles its own CLI; CLI_BUNDLED_WITH_TARGET records which one"
    )


def test_the_option_names_and_their_order_match_the_installed_dataclass(surface):
    live = surface["option_names"]
    if surface["version"] in PREVIOUS_PIN_SHIFT:
        # 0.2.193 has 50: the pin's 52 minus the two 0.2.194 options
        new = ("wait_for_background_agents", "ask_when_auto_mode_cannot_check")
        assert len(live) == 50
        assert [n for n in OPTION_NAMES if n not in new] == live
        return
    assert len(live) == 52, f"the SDK now has {len(live)} options, the plugin pins 52"
    assert list(OPTION_NAMES) == live, (
        "OPTION_NAMES is order-sensitive: it is what EVC003 reports and what the "
        "references cite by line number"
    )


def test_the_permission_modes_are_the_six_the_plugin_knows(surface):
    assert list(PERMISSION_MODES) == surface["permission_modes"]


def test_the_effort_levels_are_the_five_the_plugin_knows(surface):
    assert list(EFFORT_LEVELS) == surface["effort_levels"]


def test_the_hook_events_are_the_ten_python_accepts(surface):
    """`SessionStart` has a `*HookSpecificOutput` type and is still not registrable."""
    live = surface["hook_events"]
    assert list(PYTHON_HOOK_EVENTS) == live
    assert "SessionStart" not in live and "SessionEnd" not in live, "HOK020's whole point"


def test_the_result_message_fields_are_the_twenty_one_the_graders_read(surface):
    assert list(RESULT_MESSAGE_FIELDS) == surface["result_message"]


def test_result_message_has_user_message_uuid_fields(surface):
    """0.2.183 added both after `origin` (still there on 0.2.187); the runner matches its prompt's uuid against them."""
    live = surface["result_message"]
    assert live[-2:] == ["user_message_uuid", "user_message_uuids"]
    assert len(live) == 21
    assert set(surface["assistant_message"]) >= {"user_message_uuid", "user_message_uuids"}
    assert set(surface["stream_event"]) >= {"user_message_uuid", "user_message_uuids"}


def test_the_export_list_is_the_one_the_stub_mirrors(surface):
    """168 names on 0.2.200 (`SDKControlSetPermissionModeResponse` added in 0.2.195);
    167 on 0.2.193 (the eight sandbox `TypedDict`s of 0.2.191 added); 159 on
    0.2.190 (as on 0.2.187, 0.2.183, 0.2.179, 0.2.182, 0.2.168, 0.2.174, 0.2.176 and 0.2.178;
    `on_failure` is a field, not an export); `HookEvent` is not among them (import it
    from `.types`)."""
    live = surface["all"]
    assert set(NEW_IN_0_2_191) <= set(live)
    if surface["version"] in PREVIOUS_PIN_SHIFT:
        assert len(live) == 167 and not set(NEW_IN_0_2_195) & set(live)
    else:
        assert len(live) == 168 and set(NEW_IN_0_2_195) <= set(live)
    assert len(NEW_IN_0_2_166) == 26 and set(NEW_IN_0_2_166) <= set(live)
    assert "HookEvent" not in live


def test_only_precompact_lacks_a_hook_specific_output(surface):
    """21 `*HookSpecificOutput` types; of the 10 Python events only `PreCompact` has none."""
    typed = surface["specific_output_events"]
    assert len(typed) == 21
    missing = tuple(e for e in PYTHON_HOOK_EVENTS if e not in typed)
    assert missing == HOOK_EVENTS_WITHOUT_SPECIFIC_OUTPUT == ("PreCompact",)
    assert {"Stop", "SubagentStop"} <= set(typed)


def test_ignore_violations_maps_a_command_pattern_to_violation_substrings(surface):
    assert surface["ignore_violations"] == "dict[str, list[str]]"


def test_the_sandbox_keys_are_the_ones_the_linter_accepts(surface):
    """13 declared keys from 0.2.191 (7 on 0.2.190; 13 on the 0.2.193 fallback and on 0.2.200);
    `sandbox_problems` must not report them."""
    from agent_sdk_skills.options_ast import SANDBOX_DECLARED_KEYS

    assert list(SANDBOX_DECLARED_KEYS) == surface["sandbox_keys"]


def test_system_init_data_declares_capabilities_and_fast_mode(surface):
    """Declared, not counted: 27 capability strings on CLI 2.1.346 (see the 2026-12-20 init
    capture in `.dev/measured/2026-12-20/live/` for 2.1.353), 25 on CLI 2.1.337, 23 on 2.1.332, 22 on 2.1.330 (20 on 2.1.326, 19 on 2.1.325, 15 on 2.1.319
    and 2.1.321, 14 on 2.1.316
    and 2.1.318, 13 on 2.1.310, 11 on 2.1.301) is a CLI fact measured live, not something the wheel says.
    Neither are the `ultrathink_available` (2.1.316) and `ultrathink_typed_raises`
    (2.1.318) keys: they are not `SystemInitData` fields."""
    keys = surface["system_init_data"]
    assert {"capabilities", "fast_mode_state", "fast_mode_disabled_reason"} <= set(keys)
    assert "ultrathink_available" not in keys and "ultrathink_typed_raises" not in keys


#: `HookMatcher` fields on the pinned release. `on_failure` was on `main` only
#: on 2026-11-02 (`d38e51e`; the 2.1.316 CLI refused it at connect) and shipped in
#: 0.2.177 (`Literal["continue", "block"] | None = None`, `types.py:904`); the
#: bundled 2.1.318 honours it (measured 2026-11-04). The test was flipped then;
#: 2.1.319 (0.2.179) the same (2026-11-08); 2.1.325 (0.2.182) the same (2026-11-14);
#: 2.1.326 (0.2.183) the same (2026-11-17); 2.1.330 (0.2.187) the same (2026-11-21);
#: 2.1.332 (0.2.189) the same (2026-11-28); 2.1.337 (0.2.190) the same (2026-12-05);
#: 2.1.346 (0.2.193) the same (2026-12-13); 2.1.353 (0.2.200) the same (2026-12-20).
HOOK_MATCHER_FIELDS = ("matcher", "hooks", "timeout", "on_failure")


def test_hook_matcher_on_the_pin_has_on_failure(surface):
    assert tuple(surface["hook_matcher"]) == HOOK_MATCHER_FIELDS, (
        "HookMatcher changed on the pinned SDK: re-measure what the bundled CLI does "
        "with the new field before citing it"
    )


@pytest.mark.parametrize("symbol", sorted(TYPES_PY_LINES))
def test_every_cited_types_py_line_is_where_the_plugin_says(surface, symbol):
    line_no, starts = TYPES_PY_LINES[symbol]
    line_no = line_on(surface["version"], line_no)
    lines = Path(surface["types_path"]).read_text(encoding="utf-8").splitlines()
    actual = lines[line_no - 1].strip() if line_no <= len(lines) else "<past the end>"
    assert actual.startswith(starts), (
        f"types.py:{line_no} should be `{symbol}` ({starts!r}) but reads {actual!r}; "
        "re-pin every reference that cites it"
    )


@pytest.mark.parametrize("symbol", sorted(TYPES_PY_LINES_NEW_IN_0_2_194))
def test_every_cited_0_2_194_line_is_where_the_plugin_says(surface, symbol):
    if surface["version"] in PREVIOUS_PIN_SHIFT:
        pytest.skip(f"{symbol} arrived in 0.2.194; the fallback venv is {surface['version']}")
    line_no, starts = TYPES_PY_LINES_NEW_IN_0_2_194[symbol]
    lines = Path(surface["types_path"]).read_text(encoding="utf-8").splitlines()
    assert lines[line_no - 1].strip().startswith(starts), lines[line_no - 1]


def test_claude_agent_options_ends_at_its_last_field(surface):
    """The references cite the dataclass as `types.py:2601-3142` on 0.2.200, whose last
    field is `ask_when_auto_mode_cannot_check` (0.2.194), right after `client_app`
    (`:3126`); on 0.2.193 it was `types.py:2615-3108`, ending at `client_app` (2430 to 2903 on
    0.2.190, 2430 to 2902 on 0.2.187-0.2.189, 2392 to 2864 on
    0.2.183, `:2339-2799` on 0.2.178-0.2.180, lines 2341 to 2813 on 0.2.181-0.2.182,
    `:2326-2786` before 0.2.177; `client_app` arrived in 0.2.181, right after `task_budget`,
    `:3117`)."""
    lines = Path(surface["types_path"]).read_text(encoding="utf-8").splitlines()
    task_budget = line_on(surface["version"], 3117)
    client_app = line_on(surface["version"], 3126)
    assert lines[task_budget - 1].strip().startswith("task_budget:")
    assert lines[client_app - 1].strip().startswith("client_app:")
    last = client_app
    if surface["version"] not in PREVIOUS_PIN_SHIFT:
        last = 3142
        assert lines[last - 1].strip().startswith("ask_when_auto_mode_cannot_check:")
    after = []
    for line in lines[last:]:
        if line and not line[0].isspace():
            break  # the next top-level statement ends the class
        if re.match(r"^    [a-z_]+: ", line):
            after.append(line.strip())
    assert after == [], f"fields after the last cited field: {after[:3]}"


def test_the_stub_exports_what_0_2_166_added():
    """Offline: the stub in `tests/fixtures/stubs/` mirrors the new exports and pins."""
    from pathlib import Path

    stub = Path(__file__).resolve().parents[1] / "fixtures" / "stubs"
    probe = (
        "import json, claude_agent_sdk as s, claude_agent_sdk._cli_version as c;"
        "print(json.dumps([s.__all__, s.__version__, c.__cli_version__]))"
    )
    proc = subprocess.run(
        [sys.executable, "-c", probe], capture_output=True, text=True, timeout=60, cwd=stub
    )
    assert proc.returncode == 0, proc.stderr
    names, version, cli = json.loads(proc.stdout)
    assert set(NEW_IN_0_2_166) <= set(names)
    assert set(NEW_IN_0_2_195) <= set(names)
    assert (version, cli) == (SDK_TARGET, CLI_BUNDLED_WITH_TARGET)


# -- PermissionUpdate on the wire (0.2.184+, measured 2026-11-21) -------------------

#: Run in an interpreter that imports `claude_agent_sdk` (the wheel, or the stub):
#: the dicts `to_dict()` builds and the `ValueError` messages it raises.
PERMISSION_UPDATE_PROBE = r"""
import json
from claude_agent_sdk.types import PermissionRuleValue as R, PermissionUpdate as U
out = {
    "whole_tool": U(type="addRules", rules=[R("WebSearch")], behavior="allow").to_dict(),
    "with_content": U(type="addRules", rules=[R("Bash", "npm test")], behavior="allow").to_dict(),
    "empty_content": U(type="addRules", rules=[R("Bash", "")], behavior="allow").to_dict(),
    "set_mode": U(type="setMode", mode="acceptEdits").to_dict(),
    "kept_destination": U(type="setMode", mode="plan", destination="projectSettings").to_dict(),
    "round_trip": U.from_dict({"type": "addRules", "rules": [{"toolName": "Read"}],
                               "behavior": "deny"}).to_dict(),
}
errors = {}
for name, update in {"no_rules": U(type="addRules", behavior="allow"),
                     "no_behavior": U(type="addRules", rules=[R("Read")]),
                     "no_mode": U(type="setMode"),
                     "no_directories": U(type="addDirectories"),
                     "unknown_type": U(type="bogusType")}.items():
    try:
        update.to_dict()
        errors[name] = None
    except ValueError as exc:
        errors[name] = str(exc)
print(json.dumps({"dicts": out, "errors": errors}))
"""

#: The 0.2.187 answers (`.dev/measured/2026-11-21/permission-update-dicts-2026-11-21.json`).
PERMISSION_UPDATE_EXPECTED = {
    "dicts": {
        "whole_tool": {
            "type": "addRules",
            "destination": "session",
            "rules": [{"toolName": "WebSearch"}],
            "behavior": "allow",
        },
        "with_content": {
            "type": "addRules",
            "destination": "session",
            "rules": [{"toolName": "Bash", "ruleContent": "npm test"}],
            "behavior": "allow",
        },
        "empty_content": {
            "type": "addRules",
            "destination": "session",
            "rules": [{"toolName": "Bash", "ruleContent": ""}],
            "behavior": "allow",
        },
        "set_mode": {"type": "setMode", "destination": "session", "mode": "acceptEdits"},
        "kept_destination": {"type": "setMode", "destination": "projectSettings", "mode": "plan"},
        "round_trip": {
            "type": "addRules",
            "destination": "session",
            "rules": [{"toolName": "Read"}],
            "behavior": "deny",
        },
    },
    "errors": {
        "no_rules": "PermissionUpdate(type='addRules') has no rules. "
        "Set rules to a list of PermissionRuleValue.",
        "no_behavior": "PermissionUpdate(type='addRules') has no behavior. "
        "Set behavior to 'allow', 'deny' or 'ask'.",
        "no_mode": "PermissionUpdate(type='setMode') has no mode. "
        "Set mode to a permission mode such as 'acceptEdits'.",
        "no_directories": "PermissionUpdate(type='addDirectories') has no directories. "
        "Set directories to a list of paths.",
        "unknown_type": "PermissionUpdate has type 'bogusType', which this version of the SDK "
        "cannot send. Use one of addRules, replaceRules, removeRules, setMode, "
        "addDirectories or removeDirectories, or upgrade the SDK if this update "
        "came from Claude Code.",
    },
}


def _permission_update_answers(python: str, cwd: Path | None = None) -> dict:
    proc = subprocess.run(
        [python, "-c", PERMISSION_UPDATE_PROBE], capture_output=True, text=True, timeout=60, cwd=cwd
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_permission_update_to_dict_has_the_0_2_184_shape(sdk_python):
    """0.2.183 and earlier sent `"ruleContent": null` (Claude Code then ignored every
    update in the response) and no `destination`; 0.2.184 (`8ed58af`) omits a `None`
    `ruleContent`, sends `destination: "session"` when unset and raises `ValueError`
    on a missing field. `""` is still sent as given."""
    assert _permission_update_answers(sdk_python) == PERMISSION_UPDATE_EXPECTED


def test_the_stub_permission_update_matches_the_wheel():
    """Offline: the stub mirrors the same dicts and messages, so a runner test that
    builds permission updates sees what the pinned wheel would send."""
    stub = Path(__file__).resolve().parents[1] / "fixtures" / "stubs"
    assert _permission_update_answers(sys.executable, cwd=stub) == PERMISSION_UPDATE_EXPECTED
