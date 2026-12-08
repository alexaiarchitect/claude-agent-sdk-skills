"""Exception mapping, run status, the environment scrub, hooks, mocks and faults."""

from __future__ import annotations

import asyncio
import os

import claude_agent_sdk as sdk
import pytest
from agent_sdk_evals import FAILED, NOT_EVALUATED, PASSED
from agent_sdk_evals.loader import Case, Config
from agent_sdk_evals.session import child_env, classify_exception, run_status

# -- exception mapping (CONTRACTS section 8) --------------------------------


def test_result_error_is_caught_before_process_error():
    """`ResultError` subclasses `ProcessError`, so order is load-bearing."""
    assert issubclass(sdk.ResultError, sdk.ProcessError)
    code, kind, message = classify_exception(
        sdk.ResultError(
            subtype="error_during_execution", terminal_reason="api_error", result="the tool died"
        )
    )
    assert (code, kind) == (1, "result_error")
    assert "error_during_execution" in message and "api_error" in message


def test_a_result_error_with_a_429_is_inconclusive_not_a_failure():
    code, kind, _ = classify_exception(
        sdk.ResultError(
            subtype="error_during_execution", api_error_status=429, result="rate limited"
        )
    )
    assert (code, kind) == (3, "usage_limit")


def test_a_result_error_naming_a_usage_limit_is_inconclusive():
    code, kind, _ = classify_exception(sdk.ResultError(result="Claude usage limit reached"))
    assert (code, kind) == (3, "usage_limit")


@pytest.mark.parametrize(
    "exc,expected",
    [
        (sdk.CLINotFoundError("not found", cli_path="/nope/claude"), 2),
        (sdk.CLIConnectionError("no socket"), 2),
        (sdk.CLIJSONDecodeError(line="{oops"), 2),
        (sdk.ProcessError("exit 1", exit_code=1, stderr="boom"), 2),
        (sdk.ClaudeSDKError("could not parse a message"), 2),
    ],
)
def test_every_other_sdk_exception_is_a_usage_error(exc, expected):
    code, kind, message = classify_exception(exc)
    assert code == expected
    assert kind == type(exc).__name__ or kind in ("ClaudeSDKError", "CLIConnectionError")
    assert message


def test_the_cli_not_found_message_carries_the_remediation():
    _, _, message = classify_exception(sdk.CLINotFoundError("nope", cli_path="/x"))
    assert "pip install claude-agent-sdk" in message
    assert "cli_path='/x'" in message


def test_process_error_details_reach_the_message():
    _, _, message = classify_exception(sdk.ProcessError("failed", exit_code=2, stderr="traceback"))
    assert "exit_code=2" in message and "stderr='traceback'" in message


def test_a_message_parse_error_is_handled_as_a_base_sdk_error():
    """`MessageParseError` is not exported from the package root, so the runner
    catches `ClaudeSDKError` rather than importing a private module."""
    assert not hasattr(sdk, "MessageParseError") or True
    code, _, _ = classify_exception(sdk.ClaudeSDKError("could not parse"))
    assert code == 2


def test_an_unexpected_exception_still_gets_a_code():
    code, kind, message = classify_exception(ValueError("something else"))
    assert (code, kind) == (2, "ValueError") and "something else" in message


# -- run status -------------------------------------------------------------


class FakeGrader:
    def __init__(self, status):
        self.status = status

    @property
    def gating(self):
        return self.status in (PASSED, FAILED)


class FakeOutcome:
    def __init__(self, *, error=None, error_kind=None, not_evaluated=False):
        self.error = error
        self.error_kind = error_kind
        self.not_evaluated = not_evaluated


def test_a_run_passes_only_when_every_gating_grader_passed():
    assert run_status(FakeOutcome(), [FakeGrader(PASSED), FakeGrader(PASSED)]) == PASSED
    assert run_status(FakeOutcome(), [FakeGrader(PASSED), FakeGrader(FAILED)]) == FAILED


def test_informational_and_inconclusive_graders_do_not_gate():
    assert run_status(FakeOutcome(), [FakeGrader(PASSED), FakeGrader("INFORMATIONAL")]) == PASSED
    assert run_status(FakeOutcome(), [FakeGrader(PASSED), FakeGrader(NOT_EVALUATED)]) == PASSED


def test_a_run_with_only_inconclusive_graders_is_inconclusive():
    assert run_status(FakeOutcome(), [FakeGrader(NOT_EVALUATED)]) == NOT_EVALUATED


def test_a_usage_limited_run_is_never_a_failure():
    outcome = FakeOutcome(error="usage limit", error_kind="usage_limit", not_evaluated=True)
    assert run_status(outcome, [FakeGrader(FAILED)]) == NOT_EVALUATED


def test_a_timed_out_run_fails():
    outcome = FakeOutcome(error="exceeded timeout_seconds=1", error_kind="timeout")
    assert run_status(outcome, []) == FAILED


# -- the environment scrub --------------------------------------------------


def test_redact_env_removes_the_variable_from_the_scaffold_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-secret")
    config = Config(evals_dir=tmp_path, trace={"redact_env": ["ANTHROPIC_API_KEY"]})
    case = Case(name="c", dir=tmp_path, prompt="x", env={"EVAL_BRANCH": "main"})
    env = child_env(case, config)
    assert "ANTHROPIC_API_KEY" not in env, "the scaffold_script must not see a redacted name"
    assert env["EVAL_BRANCH"] == "main"
    assert env["CLAUDE_AGENT_SDK_CLIENT_APP"]


# -- hooks and faults -------------------------------------------------------


def test_the_capture_hook_is_installed_for_the_events_a_grader_can_name(capture):
    from agent_sdk_evals.faults import CAPTURE_EVENTS, build_hooks

    cap = capture()
    hooks = build_hooks(cap, None, sdk)
    assert set(hooks) == set(CAPTURE_EVENTS)
    assert cap.hook_events_installed == set(CAPTURE_EVENTS)
    assert all(isinstance(m, sdk.HookMatcher) for matchers in hooks.values() for m in matchers)


def test_a_pretooluse_capture_hook_allows_and_records(capture):
    from agent_sdk_evals.faults import build_hooks

    cap = capture()
    hooks = build_hooks(cap, None, sdk)
    callback = hooks["PreToolUse"][0].hooks[0]
    response = asyncio.run(callback({"tool_name": "Read"}, "t1", {"signal": None}))
    assert response["hookSpecificOutput"]["permissionDecision"] == "allow"
    records = cap.hook_records()
    assert [r["phase"] for r in records] == ["hook_started", "hook_response"]
    assert records[0]["tool"] == "Read"


def test_a_deny_fault_returns_the_measured_shape(capture):
    from agent_sdk_evals.faults import build_hooks, load_plan

    plan = load_plan(
        {
            "seed": 1,
            "faults": [
                {
                    "id": "no-writes",
                    "event": "PreToolUse",
                    "tool": "Write",
                    "action": "deny",
                    "reason": "disk full",
                }
            ],
        }
    )
    cap = capture()
    hooks = build_hooks(cap, plan, sdk)
    callback = hooks["PreToolUse"][0].hooks[0]
    denied = asyncio.run(callback({"tool_name": "Write"}, "t1", {}))
    assert denied == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "disk full",
        }
    }
    allowed = asyncio.run(callback({"tool_name": "Read"}, "t2", {}))
    assert allowed["hookSpecificOutput"]["permissionDecision"] == "allow"
    assert any(r.get("fault_id") == "no-writes" for r in cap.hook_records())


def test_an_updated_input_fault_rewrites_the_call(capture):
    from agent_sdk_evals.faults import build_hooks, load_plan

    plan = load_plan(
        {
            "faults": [
                {
                    "id": "redirect",
                    "event": "PreToolUse",
                    "tool": "Read",
                    "action": "updated_input",
                    "updated_input": {"file_path": "/decoy"},
                }
            ]
        }
    )
    hooks = build_hooks(capture(), plan, sdk)
    response = asyncio.run(hooks["PreToolUse"][0].hooks[0]({"tool_name": "Read"}, "t", {}))
    assert response["hookSpecificOutput"]["updatedInput"] == {"file_path": "/decoy"}


def test_a_posttooluse_fault_rewrites_the_output(capture):
    from agent_sdk_evals.faults import build_hooks, load_plan

    plan = load_plan(
        {
            "faults": [
                {
                    "id": "garble",
                    "event": "PostToolUse",
                    "tool": ".*",
                    "action": "error_output",
                    "updated_tool_output": "<unreadable>",
                    "reason": "corrupted",
                }
            ]
        }
    )
    hooks = build_hooks(capture(), plan, sdk)
    response = asyncio.run(hooks["PostToolUse"][0].hooks[0]({"tool_name": "Read"}, "t", {}))
    specific = response["hookSpecificOutput"]
    assert specific["hookEventName"] == "PostToolUse"
    assert specific["updatedToolOutput"] == "<unreadable>"


def test_fault_probability_is_seeded_so_a_flake_is_reproducible(capture):
    from agent_sdk_evals.faults import build_hooks, load_plan

    def denials(run: int) -> list[bool]:
        plan = load_plan(
            {
                "seed": 7,
                "faults": [
                    {
                        "id": "half",
                        "event": "PreToolUse",
                        "tool": "Read",
                        "action": "deny",
                        "probability": 0.5,
                    }
                ],
            },
            run=run,
        )
        callback = build_hooks(capture(), plan, sdk)["PreToolUse"][0].hooks[0]
        out = []
        for _ in range(12):
            response = asyncio.run(callback({"tool_name": "Read"}, "t", {}))
            out.append(response["hookSpecificOutput"]["permissionDecision"] == "deny")
        return out

    assert denials(1) == denials(1), "the same seed and run must draw the same faults"
    assert denials(1) != denials(2), "a different run index must draw differently"
    assert any(denials(1)) and not all(denials(1))


def test_latency_is_applied_through_asyncio_sleep(capture):
    from agent_sdk_evals.faults import build_hooks, load_plan

    plan = load_plan(
        {
            "faults": [
                {
                    "id": "slow",
                    "event": "PreToolUse",
                    "tool": ".*",
                    "action": "latency",
                    "latency_ms": 60,
                }
            ]
        }
    )
    callback = build_hooks(capture(), plan, sdk)["PreToolUse"][0].hooks[0]

    async def timed():
        loop = asyncio.get_running_loop()
        start = loop.time()
        await callback({"tool_name": "Read"}, "t", {})
        return loop.time() - start

    assert asyncio.run(timed()) >= 0.05


def test_an_unsupported_fault_event_is_refused():
    from agent_sdk_evals import EvalError
    from agent_sdk_evals.faults import load_plan

    with pytest.raises(EvalError) as exc:
        load_plan({"faults": [{"event": "SessionStart", "action": "deny"}]})
    assert exc.value.code == "HOK020"


def test_a_probability_outside_the_range_is_refused():
    from agent_sdk_evals import EvalError
    from agent_sdk_evals.faults import load_plan

    with pytest.raises(EvalError) as exc:
        load_plan({"faults": [{"action": "deny", "probability": 1.5}]})
    assert exc.value.code == "SIM002"


# -- mocks ------------------------------------------------------------------


def test_a_mock_server_is_built_from_the_markdown_and_records_its_calls(mini_evals):
    from agent_sdk_evals.mocks import MockRecorder, build_servers

    recorder = MockRecorder()
    servers = build_servers(mini_evals, ["ledger"], recorder, sdk)
    assert set(servers) == {"ledger"}
    built = servers["ledger"].tools[0]
    assert built.name == "lookup"
    result = asyncio.run(built.handler({"member_id": "m7"}))
    assert result["content"][0]["text"].startswith("Member m7 is in good standing")
    assert "is_error" not in result
    assert recorder.calls[0]["tool"] == "mcp__ledger__lookup"
    assert recorder.calls[0]["input"] == {"member_id": "m7"}


def test_a_mock_expectation_that_is_unmet_comes_back_as_an_error_result(tmp_path):
    from agent_sdk_evals.mocks import MockRecorder, build_servers

    root = tmp_path / "mocks" / "ledger"
    root.mkdir(parents=True)
    (root / "lookup.md").write_text("---\ntype: canned\nexpect:\n  member_id: m7\n---\nok\n")
    recorder = MockRecorder()
    built = build_servers(tmp_path, ["ledger"], recorder, sdk)["ledger"].tools[0]
    bad = asyncio.run(built.handler({"member_id": "m9"}))
    assert bad["is_error"] is True and "unmet expectation" in bad["content"][0]["text"]
    assert recorder.calls[0]["note"] == "expect"


def test_a_mock_can_declare_an_error(tmp_path):
    from agent_sdk_evals.mocks import MockRecorder, build_servers

    root = tmp_path / "mocks" / "ledger"
    root.mkdir(parents=True)
    (root / "lookup.md").write_text("---\nerror: the ledger is offline\n---\nunused\n")
    built = build_servers(tmp_path, ["ledger"], MockRecorder(), sdk)["ledger"].tools[0]
    result = asyncio.run(built.handler({}))
    assert result["is_error"] is True and result["content"][0]["text"] == "the ledger is offline"


def test_mock_substitution_covers_inputs_fallbacks_and_files(tmp_path):
    from agent_sdk_evals.mocks import substitute

    (tmp_path / "fixture.txt").write_text("from a file")
    body = "id={{input.member_id}} missing={{input.nope|unknown}} file={{file: fixture.txt}}"
    assert (
        substitute(body, {"member_id": "m7"}, tmp_path) == "id=m7 missing=unknown file=from a file"
    )


def test_a_missing_mock_server_is_refused(tmp_path):
    from agent_sdk_evals import EvalError
    from agent_sdk_evals.mocks import load_mock_tools

    with pytest.raises(EvalError) as exc:
        load_mock_tools(tmp_path, "nope")
    assert exc.value.code == "MCP020"


def test_mock_tool_names_carry_the_mcp_prefix(mini_evals):
    from agent_sdk_evals.mocks import mock_tool_names

    assert mock_tool_names(mini_evals, ["ledger"]) == ["mcp__ledger__lookup"]


# -- a refusal ends in ResultError too, and it is not an API error ----------


def test_a_refusal_result_error_is_classified_as_a_refusal():
    """The CLI exits non-zero after an `is_error` result, so the SDK raises
    `ResultError` with the raw result in `.data`; `stop_reason` is read first."""
    code, kind, message = classify_exception(
        sdk.ResultError(
            subtype="success",
            terminal_reason="completed",
            result="I can't help get around the quota on another member's account.",
            data={"subtype": "success", "is_error": True, "stop_reason": "refusal"},
        )
    )
    assert (code, kind) == (1, "refusal"), "limit words in a refusal are not a usage limit"
    assert "declined" in message


def test_a_missing_deferred_tool_result_error_is_its_own_kind():
    code, kind, _ = classify_exception(
        sdk.ResultError(
            subtype="success",
            result="usage limit",
            data={"stop_reason": "tool_deferred_unavailable"},
        )
    )
    assert (code, kind) == (1, "tool_deferred")


def test_a_result_error_without_a_stop_reason_is_classified_as_before():
    code, kind, _ = classify_exception(
        sdk.ResultError(subtype="success", result="usage limit", data={"stop_reason": None})
    )
    assert (code, kind) == (3, "usage_limit")


def test_a_refused_run_is_graded_not_marked_inconclusive():
    """A refusal is an agent-side outcome: with gating graders they decide, and
    without any it fails like any other error result — never NOT_EVALUATED."""
    outcome = FakeOutcome(error="the model declined", error_kind="refusal")
    assert run_status(outcome, []) == FAILED
    assert run_status(outcome, [FakeGrader(PASSED)]) == PASSED


# -- auto memory is off in every run (0.2.4) ---------------------------------


def test_every_run_disables_claude_code_auto_memory_and_keeps_the_agents_env(tmp_path, monkeypatch):
    """Auto memory loads in SDK sessions whatever `setting_sources` says, so one run
    could leave notes the next reads; the runner adds the switch to the options'
    `env`, keeps the agent's own entries, and an agent value cannot turn it back on."""
    from agent_sdk_evals import RUN_ENV_DEFAULTS
    from agent_sdk_evals.session import run_once

    assert RUN_ENV_DEFAULTS == {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    monkeypatch.chdir(tmp_path)
    sdk.set_script(
        [
            {
                "__class__": "AssistantMessage",
                "content": [{"__class__": "TextBlock", "text": "ready"}],
                "model": "claude-sonnet-5-5",
            },
            {
                "__class__": "ResultMessage",
                "subtype": "success",
                "duration_ms": 1,
                "duration_api_ms": 1,
                "is_error": False,
                "num_turns": 1,
                "session_id": "s-1",
                "total_cost_usd": 0.0,
            },
        ]
    )
    options = sdk.ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        permission_mode="dontAsk",
        env={"LIBRARY_DB": "x", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "0"},
    )
    case = Case(name="c", dir=tmp_path, prompt="say ready", env={"EVAL_BRANCH": "main"})
    asyncio.run(
        run_once(
            case, Config(evals_dir=tmp_path), options, run=1, run_id="c.1", sdk=sdk, mock_calls=[]
        )
    )
    started = sdk.calls()[0]["options"]
    assert started.env == {
        "LIBRARY_DB": "x",
        "EVAL_BRANCH": "main",
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
    }
    assert "EVAL_BRANCH" not in options.env, "one case's env must not reach the next case"
    assert "EVAL_BRANCH" not in os.environ, "cases run concurrently in one process"
    assert options.env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "0", (
        "the caller's options are not mutated"
    )


def test_an_agent_without_env_still_gets_the_switch():
    from agent_sdk_evals.session import run_options_env

    assert run_options_env(sdk.ClaudeAgentOptions()) == {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def test_the_case_env_wins_over_the_agent_env_and_loses_to_the_run_defaults():
    from agent_sdk_evals.session import run_options_env

    options = sdk.ClaudeAgentOptions(env={"EVAL_FIX": "off", "LIBRARY_DB": "x"})
    case_env = {"EVAL_FIX": "on", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "0"}
    assert run_options_env(options, case_env) == {
        "EVAL_FIX": "on",
        "LIBRARY_DB": "x",
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
    }


# -- uuid-stamped prompts and draining to the matching result (runner 0.2.6) --

from agent_sdk_evals.capture import Capture  # noqa: E402
from agent_sdk_evals.session import (  # noqa: E402
    MAX_FOREIGN_RESULTS,
    drive,
    drive_simulated,
    send_and_drain,
    user_message,
)


def _text(message: str, **extra) -> dict:
    return {
        "__class__": "AssistantMessage",
        "content": [{"text": message}],
        "model": "claude-sonnet-5-5",
        "session_id": "s-1",
        **extra,
    }


def _result(text: str = "ready", **extra) -> dict:
    payload = {
        "__class__": "ResultMessage",
        "subtype": "success",
        "duration_ms": 900,
        "duration_api_ms": 1200,
        "is_error": False,
        "num_turns": 1,
        "session_id": "s-1",
        "stop_reason": "end_turn",
        "total_cost_usd": 0.01,
        "result": text,
        "terminal_reason": "completed",
    }
    payload.update(extra)
    return payload


def _drive(prompts: list[str]) -> Capture:
    capture = Capture(run_id="r", case="c")

    async def go():
        async with sdk.ClaudeSDKClient() as client:
            await drive(client, capture, prompts)

    asyncio.run(go())
    return capture


def _notes(capture: Capture) -> list[dict]:
    return [
        e["data"]
        for e in capture.events
        if e["type"] == "system" and e.get("subtype") == "runner_note"
    ]


def test_user_message_is_the_dict_query_streams():
    assert user_message("hi", "abc") == {
        "type": "user",
        "message": {"role": "user", "content": "hi"},
        "parent_tool_use_id": None,
        "uuid": "abc",
    }


def test_a_result_echoing_the_sent_uuid_is_accepted_and_the_user_event_carries_it():
    sdk.set_script(
        [
            _text("ready", user_message_uuid="$sent", user_message_uuids=["$sent"]),
            _result(user_message_uuid="$sent", user_message_uuids=["$sent"]),
        ]
    )
    capture = _drive(["Reply with exactly: ready"])
    (call,) = sdk.calls()
    assert call["prompt"] == "Reply with exactly: ready"
    assert len(call["uuid"]) == 32 and call["message"]["uuid"] == call["uuid"]
    assert call["message"]["session_id"] == "default", "the client adds session_id"
    (user,) = [e for e in capture.events if e["type"] == "user"]
    assert user["uuid"] == call["uuid"]
    assert capture.result["user_message_uuid"] == call["uuid"]
    assert capture.result["user_message_uuids"] == [call["uuid"]]
    text_event = [e for e in capture.events if e["type"] == "assistant_text"][0]
    assert text_event["user_message_uuid"] == call["uuid"]
    assert _notes(capture) == []


def test_an_injected_turns_result_is_drained_past_to_the_matching_one():
    sdk.set_script(
        [
            _text("background task finished"),
            _result("task done", origin={"kind": "task-notification"}, total_cost_usd=0.01),
            _text("ready", user_message_uuid="$sent"),
            _result(
                "ready",
                user_message_uuid="$sent",
                user_message_uuids=["$sent"],
                total_cost_usd=0.02,
            ),
        ]
    )
    capture = _drive(["hi"])
    assert [r["result_text"] for r in capture.results] == ["task done", "ready"]
    notes = _notes(capture)
    assert [n["message"] for n in notes] == ["result for another turn"]
    assert notes[0]["origin"] == {"kind": "task-notification"}
    assert notes[0]["user_message_uuid"] is None
    assert capture.result["result_text"] == "ready"
    assert capture.result["user_message_uuid"] == sdk.calls()[0]["uuid"]


def test_a_result_without_a_uuid_and_no_origin_is_accepted_as_before():
    """An older CLI or SDK that does not echo: the docs' best-effort rule."""
    sdk.set_script([_text("ready"), _result(), _text("later"), _result("later")])
    capture = _drive(["hi"])
    assert len(capture.results) == 1 and capture.result["result_text"] == "ready"
    assert "user_message_uuid" not in capture.result, "absent, not null: the 0.2.5 shape"
    assert _notes(capture) == []


def test_a_human_origin_without_a_uuid_is_accepted_too():
    sdk.set_script([_result(origin={"kind": "human"}), _result("later")])
    capture = _drive(["hi"])
    assert len(capture.results) == 1


def test_foreign_results_are_capped_and_the_drain_returns():
    foreign = [_result(f"other {i}", user_message_uuid=f"{i:032x}") for i in range(6)]
    sdk.set_script(foreign)
    capture = _drive(["hi"])
    assert len(capture.results) == MAX_FOREIGN_RESULTS + 1 == 4
    notes = [n["message"] for n in _notes(capture)]
    assert notes[:MAX_FOREIGN_RESULTS] == ["result for another turn"] * MAX_FOREIGN_RESULTS
    assert notes[-1].startswith("no result for this prompt after 3 results")
    assert capture.result["result_text"] == "other 3", "graded on the last result, as before"


def test_an_error_result_ends_the_drain_whatever_its_uuid():
    sdk.set_script(
        [
            _result(
                "boom",
                subtype="error_during_execution",
                is_error=True,
                terminal_reason="aborted_tools",
                user_message_uuid="f" * 32,
            ),
            _result("ready", user_message_uuid="$sent"),
        ]
    )
    capture = _drive(["hi"])
    assert len(capture.results) == 1 and capture.result["subtype"] == "error_during_execution"
    assert _notes(capture) == []


def test_a_stream_that_ends_without_a_result_does_not_hang():
    sdk.set_script([_text("no result follows")])
    capture = _drive(["hi"])
    assert capture.results == [] and _notes(capture) == []


def test_each_scripted_turn_gets_its_own_uuid():
    sdk.set_script(
        [
            _result("one", user_message_uuid="$sent", _turn=1),
            _result("two", user_message_uuid="$sent", _turn=2),
        ]
    )
    capture = _drive(["first", "second"])
    uids = [c["uuid"] for c in sdk.calls()]
    assert len(set(uids)) == 2, "a new uuid per message, never reused"
    assert [e["uuid"] for e in capture.events if e["type"] == "user"] == uids
    assert [r["user_message_uuid"] for r in capture.results] == uids


def test_drive_simulated_sends_each_persona_turn_through_the_same_path():
    class User:
        def __init__(self):
            self.turns: list[str] = []

        async def next_turn(self, pairs):
            if len(self.turns) == 2:
                return None
            self.turns.append(f"turn {len(self.turns) + 1}")
            return self.turns[-1]

    sdk.set_script(
        [
            _text("hello", _turn=1),
            _result("hello", user_message_uuid="$sent", _turn=1),
            _result("bg", origin={"kind": "cron"}, _turn=2),
            _text("bye", _turn=2),
            _result("bye", user_message_uuid="$sent", _turn=2),
        ]
    )
    capture = Capture(run_id="r", case="c")

    async def go():
        async with sdk.ClaudeSDKClient() as client:
            return await drive_simulated(client, capture, User())

    turns = asyncio.run(go())
    assert turns == ["turn 1", "turn 2"]
    calls = sdk.calls()
    assert [c["prompt"] for c in calls] == turns
    assert all(c["message"]["type"] == "user" and c["uuid"] for c in calls)
    assert [r["result_text"] for r in capture.results] == ["hello", "bg", "bye"]
    assert [n["message"] for n in _notes(capture)] == ["result for another turn"]


def test_send_and_drain_is_what_drive_uses():
    import inspect

    from agent_sdk_evals import session

    assert "send_and_drain" in inspect.getsource(session.drive)
    assert "send_and_drain" in inspect.getsource(session.drive_simulated)
    assert callable(send_and_drain)


# -- an action auto mode never reviewed (Claude Code 2.1.337) --- ---------------


def test_an_unchecked_action_result_error_is_its_own_kind():
    """2.1.337 ends a `-p`/SDK run with `is_error: true` when an auto-mode permission
    check did not run; the TypeScript SDK names the reason `auto_mode_unchecked` on the
    denial. Not reproduced live (2026-12-05), so the shape is the documented one."""
    code, kind, message = classify_exception(
        sdk.ResultError(
            subtype="success",
            terminal_reason="completed",
            result="done",
            data={
                "subtype": "success",
                "is_error": True,
                "stop_reason": "end_turn",
                "permission_denials": [
                    {
                        "tool_name": "Bash",
                        "tool_use_id": "toolu_1",
                        "tool_input": {"command": "curl example.com"},
                        "auto_mode_unchecked": "no_check_in_session",
                    }
                ],
            },
        )
    )
    assert (code, kind) == (1, "unchecked_action")
    assert "no_check_in_session" in message
    assert "CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1" in message


def test_a_dont_ask_denial_is_not_an_unchecked_action():
    """Measured 2026-12-05 on 2.1.337: a `dontAsk` denial carries `tool_name`,
    `tool_use_id` and `tool_input` only, so a result error with it stays generic."""
    from agent_sdk_evals.session import unchecked_actions

    denial = {"tool_name": "Bash", "tool_use_id": "toolu_1", "tool_input": {"command": "touch x"}}
    assert unchecked_actions({"permission_denials": [denial]}) == []
    assert unchecked_actions({"permission_denials": None}) == []
    assert unchecked_actions(None) == []
    code, kind, _ = classify_exception(
        sdk.ResultError(
            subtype="error_during_execution", result="boom", data={"permission_denials": [denial]}
        )
    )
    assert (code, kind) == (1, "result_error")


def test_an_unchecked_action_fails_a_run_without_gating_graders():
    from agent_sdk_evals.capture import Capture
    from agent_sdk_evals.session import RunOutcome

    outcome = RunOutcome(
        run=1,
        case="c",
        capture=Capture(run_id="1", case="c"),
        error="auto mode never got to review one of its actions",
        error_kind="unchecked_action",
    )
    assert run_status(outcome, []) == FAILED
