"""Message -> trace event mapping, checked against the measured runs.

The scripts here are the shapes P-1 actually observed, so a change in the SDK
that breaks the mapping breaks these tests rather than a user's suite.
"""

from __future__ import annotations

import json
from pathlib import Path

import claude_agent_sdk as sdk
import pytest
from agent_sdk_evals.capture import (
    Capture,
    flatten_usage,
    looks_like_usage_limit,
    rate_limit_payload,
)

INIT_DATA = {
    "type": "system",
    "subtype": "init",
    "cwd": "/tmp/run",
    "session_id": "s-1",
    "tools": ["Read", "StructuredOutput"],
    "mcp_servers": [{"name": "library", "status": "connected"}],
    "model": "claude-sonnet-5-5",
    "permissionMode": "dontAsk",
    "apiKeySource": "none",
    "claude_code_version": "2.1.319",
    "agents": ["Explore"],
    "skills": [],
    "plugins": [],
}

RATE_LIMIT_MEASURED = {
    "status": "allowed_warning",
    "resets_at": 1790784000,
    "rate_limit_type": "seven_day",
    "utilization": 0.83,
    "overage_status": None,
    "overage_resets_at": None,
    "overage_disabled_reason": None,
    "raw": {
        "status": "allowed_warning",
        "resetsAt": 1790784000,
        "rateLimitType": "seven_day",
        "utilization": 0.83,
        "isUsingOverage": False,
        "surpassedThreshold": 0.75,
        "unifiedWindows": {
            "five_hour": {"utilization": 0.55, "resetsAt": 1790773800},
            "seven_day": {"utilization": 0.83, "resetsAt": 1790784000},
        },
    },
}

MEASURED_USAGE = {
    "input_tokens": 2,
    "cache_creation_input_tokens": 21503,
    "cache_read_input_tokens": 0,
    "output_tokens": 4,
    "output_tokens_details": {"thinking_tokens": 0},
    "server_tool_use": {"web_search_requests": 0, "web_fetch_requests": 0},
    "service_tier": "standard",
    "cache_creation": {"ephemeral_1h_input_tokens": 21503, "ephemeral_5m_input_tokens": 0},
    "inference_geo": "not_available",
    "iterations": [],
    "speed": "standard",
    "fallback_credit": None,
}


def result_message(**overrides):
    payload = dict(
        subtype="success",
        duration_ms=1207,
        duration_api_ms=1780,
        is_error=False,
        num_turns=1,
        session_id="s-1",
        stop_reason="end_turn",
        total_cost_usd=0.086993,
        usage=MEASURED_USAGE,
        result="ready",
        structured_output=None,
        model_usage={
            "claude-sonnet-5-5": {"inputTokens": 2, "thinkingTokens": 0, "costBasis": "list"}
        },
        permission_denials=[],
        terminal_reason="completed",
    )
    payload.update(overrides)
    return sdk.ResultMessage(**payload)


def events_of(capture: Capture, type_: str):
    return [e for e in capture.events if e["type"] == type_]


def test_init_records_the_cli_version_and_the_api_key_source():
    cap = Capture(run_id="r", case="c")
    cap.add(sdk.SystemMessage(subtype="init", data=INIT_DATA))
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.319", "the measured field is the CLI version, not the SDK's"
    assert init["api_key_source"] == "none", "the in-band credential proof"
    assert init["permission_mode"] == "dontAsk"
    assert init["occurrence"] == 1
    assert init["tools"] == ["Read", "StructuredOutput"]


def test_init_can_arrive_more_than_once_and_is_numbered():
    cap = Capture(run_id="r", case="c")
    cap.add(sdk.SystemMessage(subtype="init", data=INIT_DATA))
    cap.add(sdk.SystemMessage(subtype="init", data=INIT_DATA))
    assert [e["occurrence"] for e in events_of(cap, "init")] == [1, 2]


def test_other_system_subtypes_are_kept_never_dropped():
    cap = Capture(run_id="r", case="c")
    cap.add(sdk.SystemMessage(subtype="commands_changed", data={"commands": []}))
    cap.add(sdk.TaskUpdatedMessage(subtype="task_updated", data={"status": "running"}))
    assert [e["subtype"] for e in events_of(cap, "system")] == ["commands_changed", "task_updated"]


def test_assistant_text_thinking_and_tool_use_map_to_their_own_events():
    cap = Capture(run_id="r", case="c")
    cap.add(
        sdk.AssistantMessage(
            content=[
                sdk.ThinkingBlock(thinking="a" * 40, signature="sig"),
                sdk.TextBlock(text="hello"),
                sdk.ToolUseBlock(id="t1", name="Read", input={"file_path": "/x"}),
            ],
            model="claude-sonnet-5-5",
            message_id="msg_1",
            uuid="u1",
            stop_reason="tool_use",
        )
    )
    thinking = events_of(cap, "thinking")[0]
    assert thinking["chars"] == 40 and "text" not in thinking, "thinking text is off by default"
    text = events_of(cap, "assistant_text")[0]
    assert (text["text"], text["model"], text["message_id"]) == (
        "hello",
        "claude-sonnet-5-5",
        "msg_1",
    )
    use = events_of(cap, "tool_use")[0]
    assert (use["tool"], use["id"], use["synthetic"]) == ("Read", "t1", False)
    assert cap.last_message == "hello"


def test_thinking_text_is_recorded_when_the_config_allows_it():
    cap = Capture(run_id="r", case="c", include_thinking=True)
    cap.add(sdk.AssistantMessage(content=[sdk.ThinkingBlock(thinking="secret plan")], model="m"))
    assert events_of(cap, "thinking")[0]["text"] == "secret plan"


def test_structured_output_arrives_as_a_synthetic_tool_use():
    """Measured run 3: `output_format` results come through a `StructuredOutput` call."""
    cap = Capture(run_id="r", case="c")
    cap.add(
        sdk.AssistantMessage(
            content=[sdk.ToolUseBlock(id="t1", name="StructuredOutput", input={"answer": "Paris"})],
            model="claude-sonnet-5-5",
            stop_reason="tool_use",
        )
    )
    use = events_of(cap, "tool_use")[0]
    assert use["synthetic"] is True
    assert cap.tool_uses() == [], "synthetic calls are hidden from the default view"
    assert len(cap.tool_uses(include_synthetic=True)) == 1


def test_tool_result_keeps_is_error_null_and_the_rich_payload():
    """Measured: `is_error` is `null` on success, not `False`."""
    cap = Capture(run_id="r", case="c")
    rich = {
        "type": "text",
        "file": {
            "filePath": "/x/notes.txt",
            "content": "Ledger opens at 09:00.",
            "numLines": 1,
            "startLine": 1,
            "totalLines": 3,
        },
    }
    cap.add(
        sdk.UserMessage(
            content=[
                sdk.ToolResultBlock(
                    tool_use_id="t1", content="1\tLedger opens at 09:00.", is_error=None
                )
            ],
            uuid="u",
            tool_use_result=rich,
        )
    )
    event = events_of(cap, "tool_result")[0]
    assert event["is_error"] is None
    assert event["content_chars"] == len("1\tLedger opens at 09:00.")
    assert event["tool_use_result"]["file"]["numLines"] == 1


def test_a_long_tool_result_is_truncated_but_its_length_is_kept():
    cap = Capture(run_id="r", case="c")
    cap.add(sdk.UserMessage(content=[sdk.ToolResultBlock(tool_use_id="t1", content="x" * 5000)]))
    event = events_of(cap, "tool_result")[0]
    assert event["content_chars"] == 5000
    assert len(event["content"]) < 5000 and "+2952 chars" in event["content"]


def test_server_tool_blocks_get_their_own_event_types():
    cap = Capture(run_id="r", case="c")
    cap.add(
        sdk.AssistantMessage(
            content=[
                sdk.ServerToolUseBlock(id="s1", name="web_search", input={"query": "x"}),
                sdk.ServerToolResultBlock(tool_use_id="s1", content={"results": []}),
            ],
            model="m",
        )
    )
    assert events_of(cap, "server_tool_use")[0]["tool"] == "web_search"
    assert events_of(cap, "server_tool_result")[0]["tool_use_id"] == "s1"
    assert cap.tool_uses() == [], "a server tool is not an agent tool call"


def test_the_result_event_flattens_usage_and_keeps_the_raw_dict():
    cap = Capture(run_id="r", case="c")
    cap.add(result_message())
    event = events_of(cap, "result")[0]
    assert event["usage"] == {
        "input_tokens": 2,
        "output_tokens": 4,
        "cache_creation_input_tokens": 21503,
        "cache_read_input_tokens": 0,
        "thinking_tokens": 0,
        "web_search_requests": 0,
        "web_fetch_requests": 0,
        "service_tier": "standard",
        "speed": "standard",
    }
    assert isinstance(event["usage_raw"]["cache_creation"], dict), (
        "cache_creation is a nested dict of TTL buckets, never a count"
    )
    assert event["result_text"] == "ready", "renamed so it cannot collide with the event type"
    assert event["terminal_reason"] == "completed"


def test_cost_delta_is_the_diff_because_the_total_is_cumulative():
    """Measured run 3: turn 1 reported 0.004991, turn 2 reported 0.0061734."""
    cap = Capture(run_id="r", case="c")
    cap.add(result_message(total_cost_usd=0.004991))
    cap.add(result_message(total_cost_usd=0.0061734))
    deltas = [e["cost_delta_usd"] for e in events_of(cap, "result")]
    assert deltas[0] == pytest.approx(0.004991)
    assert deltas[1] == pytest.approx(0.0011824)
    assert cap.total_cost_usd == pytest.approx(0.0061734), "the case cost is the last total"


def test_a_missing_total_cost_does_not_invent_a_delta():
    cap = Capture(run_id="r", case="c")
    cap.add(result_message(total_cost_usd=None))
    assert events_of(cap, "result")[0]["cost_delta_usd"] == 0.0


def test_the_rate_limit_event_reads_the_windows_out_of_raw():
    cap = Capture(run_id="r", case="c")
    cap.add(
        sdk.RateLimitEvent(
            rate_limit_info=sdk.RateLimitInfo(**RATE_LIMIT_MEASURED), uuid="u", session_id="s"
        )
    )
    event = events_of(cap, "rate_limit")[0]
    assert event["status"] == "allowed_warning"
    assert event["surpassed_threshold"] == 0.75, "not modelled on the dataclass; read from raw"
    assert event["windows"]["five_hour"] == {"utilization": 0.55, "resets_at": 1790773800}
    assert event["kind"] == "rate_limit"
    assert cap.rejected_rate_limit is None, "allowed_warning is not a rejection"


def test_only_a_rejected_status_marks_the_run_as_rejected():
    cap = Capture(run_id="r", case="c")
    info = dict(RATE_LIMIT_MEASURED, status="rejected")
    info["raw"] = dict(info["raw"], status="rejected")
    cap.add(sdk.RateLimitEvent(rate_limit_info=sdk.RateLimitInfo(**info)))
    assert cap.rejected_rate_limit is not None
    assert cap.rate_limit["status"] == "rejected"


def test_a_usage_limit_error_result_is_classified_without_an_sdk_message_type():
    cap = Capture(run_id="r", case="c")
    cap.add(
        result_message(
            subtype="error_during_execution",
            is_error=True,
            result="Claude usage limit reached; resets at 6pm",
            api_error_status=429,
            terminal_reason="api_error",
        )
    )
    limit = events_of(cap, "rate_limit")[0]
    assert limit["kind"] == "usage_limit"
    assert limit["status"] == "rejected"
    assert cap.rejected_rate_limit is not None


def test_a_plain_error_result_is_not_a_usage_limit():
    cap = Capture(run_id="r", case="c")
    cap.add(
        result_message(
            subtype="error_during_execution",
            is_error=True,
            result="the tool crashed",
            terminal_reason="api_error",
        )
    )
    assert events_of(cap, "rate_limit") == []
    assert cap.rejected_rate_limit is None


@pytest.mark.parametrize(
    "text,status,expected",
    [
        ("Claude usage limit reached", None, True),
        ("too many requests", None, True),
        (None, 429, True),
        ("the tool crashed", None, False),
        ("", None, False),
    ],
)
def test_usage_limit_detection(text, status, expected):
    assert looks_like_usage_limit(text, status) is expected


def test_conversation_reset_gets_its_own_event():
    cap = Capture(run_id="r", case="c")
    cap.add(sdk.ConversationResetMessage(new_conversation_id="c-2", uuid="u", session_id="s"))
    assert events_of(cap, "conversation_reset")[0]["new_conversation_id"] == "c-2"


def test_a_hook_event_message_becomes_a_hook_event():
    cap = Capture(run_id="r", case="c")
    cap.add(
        sdk.HookEventMessage(
            subtype="hook_response",
            hook_event_name="PreToolUse",
            data={"tool_name": "Read", "decision": "deny"},
        )
    )
    event = events_of(cap, "hook")[0]
    assert (event["event"], event["phase"], event["decision"]) == (
        "PreToolUse",
        "hook_response",
        "deny",
    )


def test_an_unknown_message_type_is_kept_as_a_system_event():
    class SomethingNew:
        def __init__(self) -> None:
            self.whatever = "value"

    cap = Capture(run_id="r", case="c")
    cap.add(SomethingNew())
    event = events_of(cap, "system")[0]
    assert event["subtype"] == "SomethingNew"
    assert event["data"]["whatever"] == "value"


def test_the_session_id_is_picked_up_from_the_first_message_that_has_one():
    cap = Capture(run_id="r", case="c")
    cap.add(result_message(session_id="s-42"))
    assert cap.session_id == "s-42"


def test_the_trace_round_trips_as_jsonl():
    cap = Capture(run_id="r", case="c")
    cap.add(sdk.SystemMessage(subtype="init", data=INIT_DATA))
    cap.add(result_message())
    lines = cap.to_jsonl().splitlines()
    assert len(lines) == 2
    assert [json.loads(line)["type"] for line in lines] == ["init", "result"]


def test_flatten_usage_tolerates_nothing_at_all():
    assert flatten_usage(None)["input_tokens"] == 0


def test_rate_limit_payload_accepts_a_plain_dict():
    payload = rate_limit_payload(RATE_LIMIT_MEASURED)
    assert payload["utilization"] == 0.83


def test_the_measured_runs_replay_through_the_capture(measured):
    """The real thing: every line of every measured run maps to an event."""
    for name in ("run1.jsonl", "run2.jsonl", "run3.jsonl"):
        script = measured(name)
        cap = Capture(run_id="r", case=name)
        for entry in script:
            cap.add(sdk.build_message(entry))
        assert len(cap.events) >= len(script) - 1, f"{name}: events were dropped"
        assert events_of(cap, "init"), f"{name}: no init event"
    # run2 read a file: one real tool call, one result with the rich payload.
    cap = Capture(run_id="r", case="run2")
    for entry in measured("run2.jsonl"):
        cap.add(sdk.build_message(entry))
    assert [e["tool"] for e in cap.tool_uses()] == ["Read"]
    assert cap.tool_results()[0]["tool_use_result"]["file"]["filePath"].endswith("notes.txt")
    # run3 used output_format: the only call is the synthetic one.
    cap = Capture(run_id="r", case="run3")
    for entry in measured("run3.jsonl"):
        cap.add(sdk.build_message(entry))
    assert cap.tool_uses() == []
    assert all(e["synthetic"] for e in cap.tool_uses(include_synthetic=True))
    assert cap.result["structured_output"] == {"answer": "Tokyo"}
    assert cap.total_cost_usd == pytest.approx(0.0061734)


def test_the_measured_session_carries_a_tool_use_result(measured):
    """Closes the shape CONTRACTS could not pin: `toolUseResult` on a session
    line, measured from a session this runner produced.

    It is **tool-dependent**, not one shape: an in-process MCP tool's result is
    the raw content list, while a built-in's is a dict of that tool's own fields.
    Anything reading it must branch on the type, never index it blindly.
    """
    lines = measured("session_with_tool.jsonl")
    with_result = [line for line in lines if "toolUseResult" in line]
    assert with_result, "the measured session made no tool call"
    shapes = {type(line["toolUseResult"]).__name__ for line in with_result}
    assert shapes <= {"list", "dict", "str"}
    mcp = [line["toolUseResult"] for line in with_result if isinstance(line["toolUseResult"], list)]
    assert mcp and mcp[0][0]["type"] == "text", (
        "an in-process MCP tool's result is the content list verbatim"
    )


def test_the_measured_session_carries_cost_after_all(measured):
    """A correction to the earlier measurement: a session produced through the
    SDK (`entrypoint: sdk-py`) has a `cost-state` line with `totalCostUSD`, so a
    `budget` grader on an imported session is not always inconclusive."""
    lines = measured("session_with_tool.jsonl")
    cost = [line for line in lines if line.get("type") == "cost-state"]
    assert cost, "no cost-state line"
    assert cost[0]["totalCostUSD"] > 0
    assert {line.get("entrypoint") for line in lines if line.get("entrypoint")} == {"sdk-py"}


def test_the_measured_session_keeps_line_types_the_loader_must_not_drop(measured):
    lines = measured("session_with_tool.jsonl")
    types = {line.get("type") for line in lines}
    assert {"user", "assistant", "attachment"} <= types
    # Two types the first measured session did not have at all.
    assert {"system", "cost-state"} <= types


# -- who chose the permission mode, and what the cost was billed to --------


def test_init_records_who_decided_the_permission_mode():
    """The mode the CLI reports does not say whether anyone chose it (CONTRACTS 13.1)."""
    cap = Capture(run_id="r", case="c", permission_mode_source="runner-default")
    cap.add(sdk.SystemMessage(subtype="init", data=INIT_DATA))
    init = events_of(cap, "init")[0]
    assert init["permission_mode"] == "dontAsk", "what the CLI reported"
    assert init["permission_mode_source"] == "runner-default", "who decided it"


def test_an_unsourced_capture_still_emits_the_key_as_null():
    cap = Capture(run_id="r", case="c")
    cap.add(sdk.SystemMessage(subtype="init", data=INIT_DATA))
    assert events_of(cap, "init")[0]["permission_mode_source"] is None


def test_the_result_names_every_model_billed_and_whether_it_was_list_priced():
    """Measured 2026-10-11: CLI 2.1.294 bills background work to Haiku 5.5 unasked."""
    cap = Capture(run_id="r", case="c")
    cap.add(
        result_message(
            model_usage={
                "claude-sonnet-5-5": {
                    "inputTokens": 8,
                    "costUSD": 0.0452374,
                    "thinkingTokens": 0,
                    "costBasis": "list",
                },
                "claude-haiku-5-5": {
                    "inputTokens": 1192,
                    "costUSD": 0.0001322,
                    "thinkingTokens": 0,
                    "costBasis": "list",
                },
            }
        )
    )
    result = events_of(cap, "result")[0]
    assert result["models_billed"] == ["claude-haiku-5-5", "claude-sonnet-5-5"]
    assert result["cost_basis_list"] is True


def test_a_managed_rate_on_any_model_clears_the_list_price_flag():
    cap = Capture(run_id="r", case="c")
    cap.add(
        result_message(
            model_usage={
                "claude-sonnet-5-5": {"costBasis": "list"},
                "claude-haiku-5-5": {"costBasis": "managed"},
            }
        )
    )
    assert events_of(cap, "result")[0]["cost_basis_list"] is False


def test_an_absent_cost_basis_counts_as_list_and_never_raises():
    """`costBasis` is not on the 0.2.165 `ModelUsage` TypedDict, so it is read with `.get()`."""
    cap = Capture(run_id="r", case="c")
    cap.add(result_message(model_usage={"claude-sonnet-5-5": {"inputTokens": 2}}))
    result = events_of(cap, "result")[0]
    assert result["cost_basis_list"] is True
    assert result["models_billed"] == ["claude-sonnet-5-5"]


def test_no_model_usage_at_all_is_vacuously_list_priced():
    cap = Capture(run_id="r", case="c")
    cap.add(result_message(model_usage={}))
    result = events_of(cap, "result")[0]
    assert result["models_billed"] == [] and result["cost_basis_list"] is True


# -- CLI 2.1.301 init (measured 2026-10-17) ----------------------------------


def _script_2_1_301():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_301.script.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_init_records_capabilities_and_fast_mode_when_present():
    cap = Capture(run_id="r", case="c")
    for entry in _script_2_1_301():
        cap.add(sdk.build_message(entry))
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.301"
    assert len(init["capabilities"]) == 11 and "msg_lifecycle_v1" in init["capabilities"]
    assert init["fast_mode_state"] == "off"
    assert init["fast_mode_disabled_reason"] == "sdk_opt_in_required"
    assert init["permission_mode"] == "default", "unset mode, flags fetched: the CLI's default"
    for undeclared in ("original_cwd", "memory_paths", "view_mode", "messaging_socket_path"):
        assert undeclared not in init, "undeclared init keys are tolerated, not copied"
    assert all("source" in p and "version" not in p for p in init["plugins"]), (
        "2.1.301 plugin entries carry `source`, not `version`"
    )


def test_commands_changed_becomes_a_system_event():
    cap = Capture(run_id="r", case="c")
    for entry in _script_2_1_301():
        cap.add(sdk.build_message(entry))
    assert [e["type"] for e in cap.events] == ["init", "system", "assistant_text", "result"]
    assert cap.events[1]["subtype"] == "commands_changed"
    assert events_of(cap, "result")[0]["total_cost_usd"] == pytest.approx(0.035674)


def test_an_init_without_the_new_fields_records_none_of_them():
    """Absent before CLI 2.1.205 (capabilities) and on older SDKs: never required."""
    cap = Capture(run_id="r", case="c")
    cap.add(sdk.SystemMessage(subtype="init", data=INIT_DATA))
    init = events_of(cap, "init")[0]
    for key in ("capabilities", "fast_mode_state", "fast_mode_disabled_reason"):
        assert key not in init


# -- CLI 2.1.310 init (measured 2026-10-24) ----------------------------------


def _script_2_1_310():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_310.script.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_a_2_1_310_init_records_thirteen_capabilities():
    cap = Capture(run_id="r", case="c")
    for entry in _script_2_1_310():
        cap.add(sdk.build_message(entry))
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.310"
    assert init["permission_mode"] == "default", "unset mode starts in default on 2.1.302+"
    assert len(init["capabilities"]) == 13
    assert {"interrupt_requeue_taken_v1", "lifecycle_wakeup_source_v1"} <= set(init["capabilities"])
    assert init["fast_mode_disabled_reason"] == "sdk_opt_in_required"
    assert [e["type"] for e in cap.events] == ["init", "assistant_text", "result"], (
        "no commands_changed on 2.1.310, and none is required"
    )


def test_the_2_1_310_trace_fixture_is_what_capture_writes_from_its_script():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_310.trace.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    cap = Capture(run_id="1", case="echo-ready")
    for entry in _script_2_1_310():
        cap.add(sdk.build_message(entry))
    strip = lambda e: {k: v for k, v in e.items() if k != "t"}  # noqa: E731
    assert [strip(e) for e in cap.events] == [strip(e) for e in stored]
    assert "sk-ant" not in path.read_text() and "/Users/" not in path.read_text()


# -- CLI 2.1.316 init (measured 2026-11-02) ----------------------------------


def _script_2_1_316():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_316.script.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_a_2_1_316_init_records_fourteen_capabilities_and_drops_ultrathink_available():
    """2.1.316 adds the capability `ask_user_question_unanswered_v1` and the init key
    `ultrathink_available`. Capabilities are recorded, never required; the new key is
    undeclared on `SystemInitData` (0.2.176), so it is tolerated, not copied."""
    cap = Capture(run_id="r", case="c")
    for entry in _script_2_1_316():
        cap.add(sdk.build_message(entry))
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.316"
    assert init["permission_mode"] == "default", "unset mode still starts in default"
    assert len(init["capabilities"]) == 14
    assert "ask_user_question_unanswered_v1" in init["capabilities"]
    assert "ultrathink_available" not in init
    assert [e["type"] for e in cap.events] == ["init", "assistant_text", "result"]
    assert events_of(cap, "result")[0]["total_cost_usd"] == pytest.approx(0.001935325)


def test_the_2_1_316_trace_fixture_is_what_capture_writes_from_its_script():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_316.trace.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    cap = Capture(run_id="1", case="echo-ready")
    for entry in _script_2_1_316():
        cap.add(sdk.build_message(entry))
    strip = lambda e: {k: v for k, v in e.items() if k != "t"}  # noqa: E731
    assert [strip(e) for e in cap.events] == [strip(e) for e in stored]
    assert "sk-ant" not in path.read_text() and "/Users/" not in path.read_text()


def _script_2_1_319():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_319.script.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_a_2_1_319_init_records_fifteen_capabilities():
    """2.1.319 adds the capability `mcp_call_check_permissions_v1` (measured
    2026-11-08; key set and tools as on 2.1.318). Recorded, never required; the
    undeclared `ultrathink_*` keys are tolerated, not copied."""
    cap = Capture(run_id="r", case="c")
    for entry in _script_2_1_319():
        cap.add(sdk.build_message(entry))
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.319"
    assert init["permission_mode"] == "default", "unset mode still starts in default"
    assert len(init["capabilities"]) == 15
    assert "mcp_call_check_permissions_v1" in init["capabilities"]
    assert "ultrathink_available" not in init and "ultrathink_typed_raises" not in init
    assert [e["type"] for e in cap.events] == ["init", "assistant_text", "result"]
    assert events_of(cap, "result")[0]["total_cost_usd"] == pytest.approx(0.000720815)


def test_the_2_1_319_trace_fixture_is_what_capture_writes_from_its_script():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_319.trace.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    cap = Capture(run_id="1", case="echo-ready")
    for entry in _script_2_1_319():
        cap.add(sdk.build_message(entry))
    strip = lambda e: {k: v for k, v in e.items() if k != "t"}  # noqa: E731
    assert [strip(e) for e in cap.events] == [strip(e) for e in stored]
    assert "sk-ant" not in path.read_text() and "/Users/" not in path.read_text()


# -- hook_callback_failed (CLI 2.1.318, measured 2026-11-04) -----------------

#: The informational message 2.1.318 sends when an SDK hook callback fails, in
#: both `on_failure` modes (`.dev/measured/2026-11-04/live/`; uuid and session id
#: replaced). Only the last sentence differs.
HOOK_CALLBACK_FAILED_PREFIX = (
    "PreToolUse: Hook callback hook_0 failed: the SDK host replied "
    "with an error or an invalid answer. "
)
HOOK_CALLBACK_FAILED = {
    "type": "system",
    "subtype": "informational",
    "level": "warning",
    "tag": "hook_callback_failed",
    "uuid": "00000000-0000-4000-8000-000000000318",
    "session_id": "s-1",
}


@pytest.mark.parametrize(
    "ending",
    [
        'onFailure is "block", so this failure counts as a block.',
        "Its answer was treated as empty.",
    ],
)
def test_a_failed_hook_callback_is_kept_as_a_system_event_with_its_tag(ending):
    """No capture change for `on_failure`: the message falls through to a plain
    `system` event whose `data` keeps `tag` and `content`, so a report or a debug
    session can tell a crashed hook from a denial."""
    data = dict(HOOK_CALLBACK_FAILED, content=HOOK_CALLBACK_FAILED_PREFIX + ending)
    cap = Capture(run_id="r", case="c")
    cap.add(sdk.SystemMessage(subtype="informational", data=data))
    (event,) = cap.events
    assert event["type"] == "system" and event["subtype"] == "informational"
    assert event["data"]["tag"] == "hook_callback_failed"
    assert event["data"]["content"].endswith(ending)


# -- the result event's four fields, and is_error on success ----------------


def test_the_result_event_carries_subtype_is_error_terminal_and_stop_reason_together():
    cap = Capture(run_id="r", case="c")
    cap.add(result_message())
    result = events_of(cap, "result")[0]
    assert {k: result[k] for k in ("subtype", "is_error", "terminal_reason", "stop_reason")} == {
        "subtype": "success",
        "is_error": False,
        "terminal_reason": "completed",
        "stop_reason": "end_turn",
    }


def test_a_refusal_result_is_recorded_whole_and_is_not_a_usage_limit():
    """`is_error=True` on `subtype="success"` with `stop_reason="refusal"`: the
    Python SDK docs (2.1.310) say check `stop_reason` first. The text names a
    quota, which an error result would have turned into a usage-limit hit."""
    cap = Capture(run_id="r", case="c")
    cap.add(
        result_message(
            is_error=True,
            stop_reason="refusal",
            result="I can't help get around the quota on someone else's account.",
        )
    )
    result = events_of(cap, "result")[0]
    assert (result["subtype"], result["is_error"], result["stop_reason"]) == (
        "success",
        True,
        "refusal",
    )
    assert cap.rejected_rate_limit is None
    assert events_of(cap, "rate_limit") == []


def test_a_missing_deferred_tool_is_not_a_usage_limit_either():
    cap = Capture(run_id="r", case="c")
    cap.add(
        result_message(
            is_error=True,
            stop_reason="tool_deferred_unavailable",
            result="rate limit tool unavailable",
        )
    )
    assert cap.rejected_rate_limit is None


def test_an_error_in_place_of_a_response_still_reads_limit_wording():
    cap = Capture(run_id="r", case="c")
    cap.add(
        result_message(
            is_error=True,
            stop_reason=None,
            terminal_reason="api_error",
            result="API Error: usage limit reached",
        )
    )
    assert cap.rejected_rate_limit is not None


@pytest.mark.parametrize(
    "subtype, is_error, stop_reason, outcome",
    [
        ("success", False, "end_turn", "success"),
        ("success", True, "refusal", "refusal"),
        ("success", True, "tool_deferred_unavailable", "tool_deferred"),
        ("success", True, "end_turn", "error"),
        ("error_max_turns", True, None, "error"),
        ("error_during_execution", False, None, "error"),
    ],
)
def test_result_outcome_reads_stop_reason_before_is_error(subtype, is_error, stop_reason, outcome):
    from agent_sdk_evals.capture import result_outcome

    assert result_outcome(subtype, is_error, stop_reason) == outcome


def test_the_result_projection_carries_stop_reason_and_is_error():
    from agent_sdk_evals.results import result_projection

    cap = Capture(run_id="r", case="c")
    cap.add(result_message(is_error=True, stop_reason="refusal"))
    projected = result_projection(cap.results[-1])
    assert projected["stop_reason"] == "refusal" and projected["is_error"] is True
    assert projected["subtype"] == "success"


# -- init on 2.1.325 (measured 2026-11-14) -------------------------------------


def _script_2_1_325():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_325.script.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_a_2_1_325_init_records_nineteen_capabilities_and_a_revoked_key_result():
    """2.1.325 adds four capabilities over 2.1.319/2.1.321 (measured 2026-11-14 with
    an API key that had been revoked, so the run ended in an authentication
    failure). Recorded, never required; the undeclared `ultrathink_*` keys are
    tolerated, not copied; `original_cwd` and `additional_directories` are no
    longer sent and nothing misses them."""
    cap = Capture(run_id="r", case="c")
    for entry in _script_2_1_325():
        cap.add(sdk.build_message(entry))
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.325"
    assert init["permission_mode"] == "default", "unset mode still starts in default"
    assert len(init["capabilities"]) == 19
    assert {
        "reload_plugins_refuse_if_busy_v1",
        "ui_pane_widget_v1",
        "voice_call_talk_line_v1",
        "withdrawn_files_note_v2",
    } <= set(init["capabilities"])
    assert "ultrathink_available" not in init and "ultrathink_typed_raises" not in init
    assert [e["type"] for e in cap.events] == ["init", "assistant_text", "result"]
    result = events_of(cap, "result")[0]
    assert result["is_error"] is True and result["terminal_reason"] == "api_error"
    assert result["subtype"] == "success" and result["total_cost_usd"] == 0
    assert result["api_error_status"] == 401
    assert events_of(cap, "assistant_text")[0]["model"] == "<synthetic>"


def test_the_2_1_325_trace_fixture_is_what_capture_writes_from_its_script():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_325.trace.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    cap = Capture(run_id="1", case="echo-ready")
    for entry in _script_2_1_325():
        cap.add(sdk.build_message(entry))
    strip = lambda e: {k: v for k, v in e.items() if k != "t"}  # noqa: E731
    assert [strip(e) for e in cap.events] == [strip(e) for e in stored]
    assert "sk-ant" not in path.read_text() and "/Users/" not in path.read_text()


# -- init on 2.1.326 (measured 2026-11-17) -------------------------------------

#: The uuid the measured run sent with its prompt, scrubbed.
SENT_2_1_326 = "0000000000004000a000000000000326"


def _script_2_1_326():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_326.script.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _capture_2_1_326() -> Capture:
    cap = Capture(run_id="1", case="echo-ready")
    cap.user_turn("Reply with exactly: ready", uuid=SENT_2_1_326)
    for entry in _script_2_1_326():
        cap.add(sdk.build_message(entry))
    return cap


def test_a_2_1_326_init_records_twenty_capabilities():
    """2.1.326 (and 2.1.327) add `silent_resend_files_v1` to 2.1.325's 19 (measured
    2026-11-17 on an API key). Recorded, never required; the undeclared
    `original_cwd`, `additional_directories` and `user_message_uuids` init keys are
    tolerated, not copied."""
    cap = _capture_2_1_326()
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.326"
    assert init["permission_mode"] == "default", "unset mode still starts in default"
    assert len(init["capabilities"]) == 20
    assert "silent_resend_files_v1" in init["capabilities"]
    older = [
        json.loads(line)
        for line in (
            Path(__file__).resolve().parents[1]
            / "fixtures"
            / "traces"
            / "init_2_1_325.script.jsonl"
        )
        .read_text()
        .splitlines()
        if line.strip()
    ][0]["data"]["capabilities"]
    assert set(init["capabilities"]) - set(older) == {"silent_resend_files_v1"}
    assert "user_message_uuids" not in init and "original_cwd" not in init
    assert [e["type"] for e in cap.events] == ["user", "init", "assistant_text", "result"]
    result = events_of(cap, "result")[0]
    assert (result["subtype"], result["is_error"], result["result_text"]) == (
        "success",
        False,
        "ready",
    )


def test_the_2_1_326_result_names_the_uuid_the_user_event_carries():
    """Claude Code 2.1.326 echoes a dict prompt's `uuid` verbatim (measured
    2026-11-17): the trace's `user` event and its result agree, which is what the
    runner's drain matches on."""
    cap = _capture_2_1_326()
    user = events_of(cap, "user")[0]
    result = events_of(cap, "result")[0]
    assert user["uuid"] == SENT_2_1_326
    assert result["user_message_uuid"] == user["uuid"]
    assert result["user_message_uuids"] == [user["uuid"]]
    assert events_of(cap, "assistant_text")[0]["user_message_uuid"] == user["uuid"]


def test_the_2_1_326_trace_fixture_is_what_capture_writes_from_its_script():
    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_326.trace.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    strip = lambda e: {k: v for k, v in e.items() if k != "t"}  # noqa: E731
    assert [strip(e) for e in _capture_2_1_326().events] == [strip(e) for e in stored]
    assert "sk-ant" not in path.read_text() and "/Users/" not in path.read_text()


# -- init on 2.1.330 (measured 2026-11-21) -------------------------------------

#: The uuid the measured run sent with its prompt, scrubbed.
SENT_2_1_330 = "0000000000004000a000000000000330"


def _script_2_1_330():
    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_330.script.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _capture_2_1_330() -> Capture:
    cap = Capture(run_id="1", case="echo-ready")
    cap.user_turn("Reply with exactly: ready", uuid=SENT_2_1_330)
    for entry in _script_2_1_330():
        cap.add(sdk.build_message(entry))
    return cap


def test_a_2_1_330_init_records_twenty_two_capabilities():
    """2.1.330 adds `get_usage_detached_v1` and `withdrawn_tools_v1` to 2.1.326's 20
    (measured 2026-11-21 on an API key). Recorded, never required; the new undeclared
    `served_by_anthropic` key is tolerated, not copied."""
    cap = _capture_2_1_330()
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.330"
    assert init["permission_mode"] == "default", "unset mode still starts in default"
    assert len(init["capabilities"]) == 22
    older = _script_2_1_326()[0]["data"]["capabilities"]
    assert set(init["capabilities"]) - set(older) == {"get_usage_detached_v1", "withdrawn_tools_v1"}
    assert set(older) <= set(init["capabilities"]), "none removed"
    assert "served_by_anthropic" not in init and "user_message_uuids" not in init
    assert [e["type"] for e in cap.events] == ["user", "init", "assistant_text", "result"]
    result = events_of(cap, "result")[0]
    assert (result["subtype"], result["is_error"], result["result_text"]) == (
        "success",
        False,
        "ready",
    )


def test_the_2_1_330_result_still_names_the_uuid_the_user_event_carries():
    """The echo holds on 2.1.330 (measured 2026-11-21), so the drain's matching rule
    stands; the result file's `result` block carries the same uuid (runner 0.2.7)."""
    from agent_sdk_evals.results import result_projection

    cap = _capture_2_1_330()
    user = events_of(cap, "user")[0]
    result = events_of(cap, "result")[0]
    assert user["uuid"] == SENT_2_1_330
    assert result["user_message_uuid"] == user["uuid"]
    assert result["user_message_uuids"] == [user["uuid"]]
    assert events_of(cap, "assistant_text")[0]["user_message_uuid"] == user["uuid"]
    projected = result_projection(cap.results[-1])
    assert projected["user_message_uuid"] == SENT_2_1_330
    assert projected["user_message_uuids"] == [SENT_2_1_330]


def test_the_2_1_330_trace_fixture_is_what_capture_writes_from_its_script():
    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_330.trace.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    strip = lambda e: {k: v for k, v in e.items() if k != "t"}  # noqa: E731
    assert [strip(e) for e in _capture_2_1_330().events] == [strip(e) for e in stored]
    assert "sk-ant" not in path.read_text() and "/Users/" not in path.read_text()


# -- init on 2.1.332 (measured 2026-11-28) -------------------------------------

#: The uuid the measured run sent with its prompt, scrubbed.
SENT_2_1_332 = "0000000000004000a000000000000332"


def _script_2_1_332():
    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_332.script.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _capture_2_1_332() -> Capture:
    cap = Capture(run_id="1", case="echo-ready")
    cap.user_turn("Reply with exactly: ready", uuid=SENT_2_1_332)
    for entry in _script_2_1_332():
        cap.add(sdk.build_message(entry))
    return cap


def test_a_2_1_332_init_records_twenty_three_capabilities():
    """2.1.332 adds `mcp_call_soft_error_result_v1` to 2.1.330's 22 (measured
    2026-11-28 on an API key). Recorded, never required; the new undeclared
    `sandbox_enabled` key is tolerated, not copied; `WebFetch` left the tool list."""
    cap = _capture_2_1_332()
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.332"
    assert init["permission_mode"] == "default", "unset mode still starts in default"
    assert len(init["capabilities"]) == 23
    older = _script_2_1_330()[0]["data"]["capabilities"]
    assert set(init["capabilities"]) - set(older) == {"mcp_call_soft_error_result_v1"}
    assert set(older) <= set(init["capabilities"]), "none removed"
    assert "sandbox_enabled" not in init and "user_message_uuids" not in init
    assert "WebFetch" not in init["tools"] and "McpTaskCheck" in init["tools"]
    assert [e["type"] for e in cap.events] == ["user", "init", "assistant_text", "result"]
    result = events_of(cap, "result")[0]
    assert (result["subtype"], result["is_error"], result["result_text"]) == (
        "success",
        False,
        "ready",
    )


def test_the_2_1_332_result_still_names_the_uuid_the_user_event_carries():
    """The echo holds on 2.1.332 (measured 2026-11-28), so the drain's matching rule
    and the result file's uuid fields stand unchanged in runner 0.2.8."""
    from agent_sdk_evals.results import result_projection

    cap = _capture_2_1_332()
    user = events_of(cap, "user")[0]
    result = events_of(cap, "result")[0]
    assert user["uuid"] == SENT_2_1_332
    assert result["user_message_uuid"] == user["uuid"]
    assert result["user_message_uuids"] == [user["uuid"]]
    assert events_of(cap, "assistant_text")[0]["user_message_uuid"] == user["uuid"]
    projected = result_projection(cap.results[-1])
    assert projected["user_message_uuid"] == SENT_2_1_332
    assert projected["user_message_uuids"] == [SENT_2_1_332]


def test_the_2_1_332_trace_fixture_is_what_capture_writes_from_its_script():
    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_332.trace.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    strip = lambda e: {k: v for k, v in e.items() if k != "t"}  # noqa: E731
    assert [strip(e) for e in _capture_2_1_332().events] == [strip(e) for e in stored]
    assert "sk-ant" not in path.read_text() and "/Users/" not in path.read_text()


# -- init on 2.1.337 (measured 2026-12-05) -------------------------------------

#: The uuid the measured run sent with its prompt, scrubbed.
SENT_2_1_337 = "0000000000004000a000000000000337"


def _script_2_1_337():
    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_337.script.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _capture_2_1_337() -> Capture:
    cap = Capture(run_id="1", case="echo-ready")
    cap.user_turn("Reply with exactly: ready", uuid=SENT_2_1_337)
    for entry in _script_2_1_337():
        cap.add(sdk.build_message(entry))
    return cap


def test_a_2_1_337_init_records_twenty_five_capabilities():
    """2.1.337, bundled with claude-agent-sdk 0.2.190 (measured 2026-12-05 on an API
    key), sends 25: 2.1.334's 24 plus `comment_images_v1` and
    `file_attachments_keep_existing_v1`, minus `silent_resend_files_v1`. Against the
    2.1.332 fixture that is three added (`lifecycle_idle_v1` came with 2.1.334) and
    one removed. Recorded, never required; `written_at` (2.1.333+) is not copied."""
    cap = _capture_2_1_337()
    init = events_of(cap, "init")[0]
    assert init["cli_version"] == "2.1.337"
    assert init["permission_mode"] == "default", "unset mode still starts in default"
    assert len(init["capabilities"]) == 25
    older = _script_2_1_332()[0]["data"]["capabilities"]
    assert set(init["capabilities"]) - set(older) == {
        "comment_images_v1",
        "file_attachments_keep_existing_v1",
        "lifecycle_idle_v1",
    }
    assert set(older) - set(init["capabilities"]) == {"silent_resend_files_v1"}
    for key in ("written_at", "sandbox_enabled", "user_message_uuids", "served_by_anthropic"):
        assert key not in init, key
    assert [e["type"] for e in cap.events] == ["user", "init", "assistant_text", "result"]
    result = events_of(cap, "result")[0]
    assert (result["subtype"], result["is_error"], result["result_text"]) == (
        "success",
        False,
        "ready",
    )
    assert "written_at" not in result and result["permission_denials"] == []


def test_the_2_1_337_init_carries_thirty_three_keys_and_written_at():
    """The SDK run with a uuid-stamped prompt: 33 init keys (32 from `claude -p`, which
    has no `user_message_uuids`), `written_at` present, no `keep_alive` line."""
    script = _script_2_1_337()
    data = script[0]["data"]
    assert len(data) == 33 and "written_at" in data
    assert data["user_message_uuids"] == [SENT_2_1_337]
    assert [entry["__class__"] for entry in script] == [
        "SystemMessage",
        "AssistantMessage",
        "ResultMessage",
    ]


def test_the_2_1_337_result_still_names_the_uuid_the_user_event_carries():
    """The echo holds on 2.1.337 (measured 2026-12-05), so runner 0.2.10 keeps the
    drain's matching rule and the result file's uuid fields unchanged."""
    from agent_sdk_evals.results import result_projection

    cap = _capture_2_1_337()
    user = events_of(cap, "user")[0]
    result = events_of(cap, "result")[0]
    assert user["uuid"] == SENT_2_1_337
    assert result["user_message_uuid"] == user["uuid"]
    assert result["user_message_uuids"] == [user["uuid"]]
    assert events_of(cap, "assistant_text")[0]["user_message_uuid"] == user["uuid"]
    projected = result_projection(cap.results[-1])
    assert projected["user_message_uuid"] == SENT_2_1_337
    assert projected["user_message_uuids"] == [SENT_2_1_337]


def test_the_2_1_337_trace_fixture_is_what_capture_writes_from_its_script():
    path = Path(__file__).resolve().parents[1] / "fixtures" / "traces" / "init_2_1_337.trace.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    strip = lambda e: {k: v for k, v in e.items() if k != "t"}  # noqa: E731
    assert [strip(e) for e in _capture_2_1_337().events] == [strip(e) for e in stored]
    assert "sk-ant" not in path.read_text() and "/Users/" not in path.read_text()


# -- the result block's uuid fields (runner 0.2.7) -------------------------------


def test_the_result_projection_carries_the_uuid_fields_when_present():
    from agent_sdk_evals.results import result_projection

    projected = result_projection(
        {"subtype": "success", "user_message_uuid": "abc", "user_message_uuids": ["abc"]}
    )
    assert projected["user_message_uuid"] == "abc" and projected["user_message_uuids"] == ["abc"]
    assert list(projected)[-2:] == ["user_message_uuid", "user_message_uuids"]


def test_the_result_projection_leaves_the_uuid_fields_out_when_absent():
    """An SDK before 0.2.183, a CLI that does not echo, or a plain-string prompt: the
    block keeps its 0.2.6 keys exactly, so older result files compare equal."""
    from agent_sdk_evals.results import result_projection

    cap = Capture(run_id="r", case="c")
    cap.add(result_message())
    for result in ({}, None, {"subtype": "success", "user_message_uuid": None}, cap.results[-1]):
        projected = result_projection(result)
        assert "user_message_uuid" not in projected and "user_message_uuids" not in projected
        assert list(projected) == [
            "subtype",
            "terminal_reason",
            "stop_reason",
            "is_error",
            "num_turns",
            "duration_ms",
            "total_cost_usd",
            "cost_delta_usd",
            "usage",
        ]
