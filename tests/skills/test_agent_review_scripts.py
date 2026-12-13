"""`agent-review`: the findings each fixture must produce, and the load check.

Findings are asserted by id, because an id is what a skill branches on and what
a user quotes back. Scripts run as subprocesses, the way a skill runs them, so
argument parsing and exit codes are covered too.
"""

from __future__ import annotations

import json

import pytest
from agent_sdk_skills.report import EXIT_FINDINGS, EXIT_OK, EXIT_USAGE

LINT = "skills/agent-review/scripts/lint_agent.py"
LOAD = "skills/agent-review/scripts/load_agent.py"


def ids_of(result) -> set[str]:
    return {finding["id"] for finding in json.loads(result.stdout)["findings"]}


@pytest.fixture
def lint(run_script, agent_dir):
    def _run(name: str, *args: str):
        return run_script(LINT, str(agent_dir(name)), "--json", *args)

    return _run


# -- per fixture ----------------------------------------------------------


@pytest.mark.parametrize(
    "fixture,expected",
    [
        ("good", set()),
        # `drift` pins claude-sonnet-4-5, retired 2026-11-30: AGT012 (error), no longer AGT011.
        (
            "drift",
            {
                "AGT003",
                "AGT010",
                "AGT012",
                "AGT020",
                "AGT030",
                "AGT031",
                "OPT001",
                "OPT002",
                "OPT010",
                "OPT011",
                "HOK001",
            },
        ),
        ("inline_main", {"AGT003", "OPT020"}),
        ("entry_env", {"OPT004"}),
        ("external_mcp", {"AGT004", "MCP001", "MCP002", "OPT001", "OPT010", "OPT011"}),
        ("subagents", {"SUB001", "SUB002", "SUB003", "SUB010"}),
        ("hooks_bad", {"HOK001", "HOK002", "HOK003", "HOK010", "HOK011", "HOK020", "HOK030"}),
        ("deploy_ready", set()),
    ],
)
def test_each_fixture_reports_the_findings_it_was_built_for(lint, fixture, expected):
    found = ids_of(lint(fixture))
    assert expected <= found, f"missing {sorted(expected - found)}"


def test_a_clean_agent_produces_no_errors_and_exits_zero(lint):
    result = lint("good")
    assert json.loads(result.stdout)["summary"]["errors"] == 0
    assert result.returncode == EXIT_OK


def test_the_drift_fixture_fails(lint):
    assert lint("drift").returncode == EXIT_FINDINGS


# -- individual rules, where a fixture would be the wrong place ----------


def test_a_retired_model_is_an_error(run_script, tmp_agent):
    project = tmp_agent("no_evals")
    source = (project / "agent.py").read_text()
    (project / "agent.py").write_text(
        source.replace(
            'os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")', '"claude-3-5-sonnet-20241022"'
        )
    )
    result = run_script(LINT, str(project), "--json")
    assert "AGT012" in ids_of(result)
    assert result.returncode == EXIT_FINDINGS


def test_no_model_anywhere_is_a_warning_about_the_inherited_default(run_script, tmp_agent):
    project = tmp_agent("no_evals")
    source = (project / "agent.py").read_text()
    (project / "agent.py").write_text(
        source.replace('        model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"),\n', "")
    )
    assert "OPT012" in ids_of(run_script(LINT, str(project), "--json"))


def test_a_malformed_output_format_is_an_error(run_script, tmp_agent):
    project = tmp_agent("no_evals")
    source = (project / "agent.py").read_text()
    (project / "agent.py").write_text(
        source.replace(
            "        max_turns=2,",
            '        output_format={"type": "json", "schema": {}},\n        max_turns=2,',
        )
    )
    result = run_script(LINT, str(project), "--json")
    assert "OPT050" in ids_of(result)
    assert result.returncode == EXIT_FINDINGS


@pytest.mark.parametrize(
    "snippet,expected",
    [
        ('        permission_mode="whenever",', "OPT060"),
        ('        effort="gentle",', "OPT061"),
    ],
)
def test_a_value_outside_the_literal_set_is_an_error(run_script, tmp_agent, snippet, expected):
    project = tmp_agent("no_evals")
    source = (project / "agent.py").read_text()
    (project / "agent.py").write_text(
        source.replace('        permission_mode="dontAsk",', snippet)
        if expected == "OPT060"
        else source.replace("        max_turns=2,", snippet + "\n        max_turns=2,")
    )
    assert expected in ids_of(run_script(LINT, str(project), "--json"))


def test_several_agent_modules_with_no_named_builder_is_a_warning(run_script, tmp_agent):
    project = tmp_agent("inline_main")
    (project / "other.py").write_text(
        "import asyncio\n"
        "from claude_agent_sdk import ClaudeAgentOptions, query\n\n"
        "async def go():\n"
        "    async for m in query(prompt='hi', options=ClaudeAgentOptions(max_turns=1)):\n"
        "        print(m)\n"
    )
    assert "AGT002" in ids_of(run_script(LINT, str(project), "--json"))


def test_a_module_with_no_subagents_is_never_told_about_a_neighbours(run_script, tmp_agent):
    """Reviewing one file must not read its whole directory: that is how a sweep
    reported the same AgentDefinition against 25 unrelated modules."""
    project = tmp_agent("subagents")
    (project / "plain.py").write_text(
        "from claude_agent_sdk import ClaudeAgentOptions\n\n"
        "def build_options():\n"
        "    return ClaudeAgentOptions(max_turns=2, tools=[], max_budget_usd=0.1)\n"
    )
    found = ids_of(run_script(LINT, str(project / "plain.py"), "--json"))
    assert not any(i.startswith("SUB") for i in found), found
    assert "OPT040" not in found


def test_subagents_defined_but_not_callable_is_a_warning(run_script, tmp_agent):
    project = tmp_agent("subagents")
    source = (project / "agent.py").read_text()
    (project / "agent.py").write_text(
        source.replace(
            '"mcp__loans__loan_record", "Task", "Read", "Grep"',
            '"mcp__loans__loan_record", "Read", "Grep"',
        )
    )
    assert "OPT040" in ids_of(run_script(LINT, str(project), "--json"))


def test_setting_sources_empty_on_an_old_pinned_sdk_is_a_warning(run_script, tmp_agent):
    project = tmp_agent("entry_env")
    (project / "requirements.txt").write_text("claude-agent-sdk<=0.1.59\n")
    assert "OPT021" in ids_of(run_script(LINT, str(project), "--json"))


# -- HOK011: a guard that fails open ------------------------------------

GUARD_MATCHER = 'HookMatcher(matcher="mcp__loans__.*", hooks=[refuse_second_copy])'


def hok011(result) -> list[dict]:
    return [f for f in json.loads(result.stdout)["findings"] if f["id"] == "HOK011"]


def test_a_guard_without_on_failure_block_is_a_warning(lint):
    found = hok011(lint("hooks_bad"))
    assert len(found) == 1, "only refuse_second_copy denies; the audit and gate hooks do not"
    finding = found[0]
    assert finding["severity"] == "warn"
    assert finding["message"] == (
        "guard `refuse_second_copy()` fails open: a crash, a `None` return or a "
        "rejected value lets the call through"
    )
    for needle in (
        'on_failure="block"',
        "0.2.177+",
        "2.1.317+",
        "`{}`",
        "TeammateIdle",
        "can_use_tool",
        "CLIConnectionError",
        "did not register your hooks",
    ):
        assert needle in finding["fix"], needle
    assert "hooks#block-the-action-when-a-callback-fails" in finding["source"]
    assert "0.2.193 types.py:905" in finding["source"]


@pytest.mark.parametrize(
    "keyword,fires",
    [
        (', on_failure="block"', False),
        (', on_failure="continue"', True),
        (", on_failure=None", True),
        (", on_failure=MODE", False),  # dynamic: not ours to judge
    ],
)
def test_on_failure_block_silences_the_warning(run_script, tmp_agent, keyword, fires):
    project = tmp_agent("hooks_bad")
    source = (project / "agent.py").read_text()
    assert GUARD_MATCHER in source
    patched = source.replace(GUARD_MATCHER, GUARD_MATCHER[:-1] + keyword + ")")
    (project / "agent.py").write_text(patched.replace("TRAIL: list", 'MODE = "block"\nTRAIL: list'))
    assert bool(hok011(run_script(LINT, str(project), "--json"))) is fires


@pytest.mark.parametrize(
    "pin,fires",
    [
        ("claude-agent-sdk==0.2.176", False),
        ("claude-agent-sdk<=0.2.176", False),
        ("claude-agent-sdk<0.2.177", False),
        ("claude-agent-sdk~=0.1.60", False),
        ("claude-agent-sdk==0.2.177", True),
        ("claude-agent-sdk<0.2.178", True),
        ("claude-agent-sdk~=0.2.170", True),
        ("claude-agent-sdk>=0.2.100", True),
    ],
)
def test_a_pin_below_0_2_177_suppresses_the_warning(run_script, tmp_agent, pin, fires):
    """Below 0.2.177 `HookMatcher` has no `on_failure` field: the fix would raise."""
    project = tmp_agent("hooks_bad")
    (project / "requirements.txt").write_text(pin + "\n")
    assert bool(hok011(run_script(LINT, str(project), "--json"))) is fires


@pytest.mark.parametrize("model", ("claude-sonnet-4-5-20250929", "claude-sonnet-4-5"))
def test_sonnet_4_5_is_retired_except_on_bedrock(run_script, tmp_path, model):
    """The deprecations page (read 2026-12-01): Sonnet 4.5, dated and dateless,
    retired on 2026-11-30 on Anthropic-operated platforms and is still served as a
    deprecated model on Amazon Bedrock, so AGT012 is an error that names both."""
    (tmp_path / "agent.py").write_text(
        "from claude_agent_sdk import ClaudeAgentOptions\n\n\n"
        "def build_options():\n"
        f'    return ClaudeAgentOptions(model="{model}")\n'
    )
    findings = json.loads(run_script(LINT, str(tmp_path), "--json").stdout)["findings"]
    assert not [f for f in findings if f["id"] == "AGT011"], findings
    agt012 = [f for f in findings if f["id"] == "AGT012"]
    assert agt012 and agt012[0]["severity"] == "error", findings
    message = agt012[0]["message"]
    assert "retired on the Claude API since 2026-11-30" in message
    assert "still served as deprecated on Amazon Bedrock `bedrock-runtime`" in message


@pytest.mark.parametrize("model", ("claude-opus-4-5-20251101", "claude-opus-4-5"))
def test_opus_4_5_carries_its_retirement_date(run_script, tmp_path, model):
    """The deprecations page (read 2026-11-28): Opus 4.5, dated and dateless, was
    deprecated on 2026-11-23 and retires on 2027-01-22, so AGT011 names the date."""
    (tmp_path / "agent.py").write_text(
        "from claude_agent_sdk import ClaudeAgentOptions\n\n\n"
        "def build_options():\n"
        f'    return ClaudeAgentOptions(model="{model}")\n'
    )
    findings = json.loads(run_script(LINT, str(tmp_path), "--json").stdout)["findings"]
    agt011 = [f for f in findings if f["id"] == "AGT011"]
    assert agt011 and "retires 2027-01-22" in agt011[0]["message"], findings


def test_mythos_preview_is_deprecated_with_no_retirement_date(run_script, tmp_path):
    """The deprecations page (read 2026-12-05): `claude-mythos-preview` was deprecated
    on 2026-06-09 and its retirement date is not yet announced, so AGT011 (a warning)
    says so; until 0.2.10 the plugin wrongly graded it retired (AGT012)."""
    (tmp_path / "agent.py").write_text(
        "from claude_agent_sdk import ClaudeAgentOptions\n\n\n"
        "def build_options():\n"
        '    return ClaudeAgentOptions(model="claude-mythos-preview")\n'
    )
    findings = json.loads(run_script(LINT, str(tmp_path), "--json").stdout)["findings"]
    assert not [f for f in findings if f["id"] == "AGT012"], findings
    agt011 = [f for f in findings if f["id"] == "AGT011"]
    assert agt011 and agt011[0]["severity"] == "warn", findings
    assert agt011[0]["message"] == (
        "claude-mythos-preview is deprecated since 2026-06-09, retirement date not yet "
        "announced (deprecations page, 2026-12-05)"
    )


def test_an_interrupt_hook_is_named_as_settings_only(run_script, tmp_path):
    """`Interrupt` is a Claude Code 2.1.335 hook event (hooks page, read 2026-12-13;
    TypeScript SDK callback), not a Python `HookEvent` as of 0.2.193: HOK020 says where it goes."""
    (tmp_path / "agent.py").write_text(
        "from claude_agent_sdk import ClaudeAgentOptions, HookMatcher\n\n\n"
        "async def note(input_data, tool_use_id, context):\n"
        "    return {}\n\n\n"
        "def build_options():\n"
        '    return ClaudeAgentOptions(hooks={"Interrupt": [HookMatcher(hooks=[note])]})\n'
    )
    findings = json.loads(run_script(LINT, str(tmp_path), "--json").stdout)["findings"]
    hok020 = [f for f in findings if f["id"] == "HOK020"]
    assert hok020, findings
    fix = hok020[0]["fix"]
    assert "Claude Code 2.1.335+ hook event" in fix and "TypeScript SDK takes it" in fix
    assert "names the source of the stop (user, other session, or system)" in fix
    assert "the Python HookEvent literal as of 0.2.193" in fix


def test_a_pre_skill_shell_command_hook_is_named_as_settings_only(run_script, tmp_path):
    """`PreSkillShellCommand` is a Claude Code 2.1.332 settings-file event, not a
    Python `HookEvent` (hooks docs read 2026-11-28): HOK020 says where it goes."""
    (tmp_path / "agent.py").write_text(
        "from claude_agent_sdk import ClaudeAgentOptions, HookMatcher\n\n\n"
        "async def guard(input_data, tool_use_id, context):\n"
        "    return {}\n\n\n"
        "def build_options():\n"
        '    return ClaudeAgentOptions(hooks={"PreSkillShellCommand": '
        '[HookMatcher(matcher="Bash", hooks=[guard])]})\n'
    )
    findings = json.loads(run_script(LINT, str(tmp_path), "--json").stdout)["findings"]
    hok020 = [f for f in findings if f["id"] == "HOK020"]
    assert hok020, findings
    assert "2.1.332+ settings-file hook event" in hok020[0]["fix"]
    assert "can only block it" in hok020[0]["fix"]


def test_a_permission_request_guard_is_a_guard_too(run_script, tmp_path):
    (tmp_path / "agent.py").write_text(
        "from claude_agent_sdk import ClaudeAgentOptions, HookMatcher\n\n\n"
        "async def refuse(input_data, tool_use_id, context):\n"
        '    return {"hookSpecificOutput": {"hookEventName": "PermissionRequest",\n'
        '            "decision": {"behavior": "deny", "message": "no"}}}\n\n\n'
        "async def watch(input_data, tool_use_id, context):\n"
        "    return {}\n\n\n"
        "def build_options():\n"
        '    return ClaudeAgentOptions(model="claude-sonnet-5-5", hooks={\n'
        '        "PermissionRequest": [HookMatcher(hooks=[refuse])],\n'
        '        "PostToolUse": [HookMatcher(hooks=[watch])],\n'
        "    })\n"
    )
    found = hok011(run_script(LINT, str(tmp_path), "--json"))
    assert [f["locator"].split(" ")[0] for f in found] == ["hooks[PermissionRequest]"]


def test_hook_sources_cite_the_0_2_178_line_numbers(run_script, lint, tmp_agent):
    sources = " ".join(
        f["source"]
        for name in ("hooks_bad", "drift", "good")
        for f in json.loads(lint(name).stdout)["findings"]
    )
    assert "0.2.174 types.py" not in sources
    # The label follows the pin; 0.2.184 moved every line from 267 on by 38 (2026-11-21).
    assert "0.2.193 types.py:869 (HookCallback)" in sources
    assert "0.2.193 types.py:3019" in sources  # max_thinking_tokens (AGT031)


def test_a_missing_stdio_command_can_be_skipped_for_another_machine(lint):
    assert "MCP002" in ids_of(lint("external_mcp"))
    assert "MCP002" not in ids_of(lint("external_mcp", "--no-path-check"))


# -- exit codes and arguments --------------------------------------------


def test_strict_turns_warnings_into_a_failure(lint):
    assert lint("subagents").returncode == EXIT_OK
    assert lint("subagents", "--strict").returncode == EXIT_FINDINGS


def test_strict_promotes_bypass_permissions_to_an_error(lint):
    plain = json.loads(lint("drift").stdout)["findings"]
    strict = json.loads(lint("drift", "--strict").stdout)["findings"]
    severity = {f["id"]: f["severity"] for f in plain}
    severity_strict = {f["id"]: f["severity"] for f in strict}
    assert severity["OPT002"] == "warn"
    assert severity_strict["OPT002"] == "error"


def test_a_directory_with_no_agent_exits_two(run_script, tmp_path):
    (tmp_path / "notes.md").write_text("nothing here\n")
    assert run_script(LINT, str(tmp_path)).returncode == EXIT_USAGE


def test_a_missing_path_exits_two(run_script, tmp_path):
    assert run_script(LINT, str(tmp_path / "nope")).returncode == EXIT_USAGE


def test_the_markdown_report_names_the_ids_and_the_sources(lint, agent_dir, run_script):
    result = run_script(LINT, str(agent_dir("drift")))
    assert "`AGT030`" in result.stdout
    assert "Source:" in result.stdout
    assert "code.claude.com" in result.stdout


def test_the_report_says_what_it_found_before_what_is_wrong(lint):
    discovered = json.loads(lint("good").stdout)["discovered"]
    assert discovered["entry"]["builder"] == "build_options"
    assert discovered["tools"]["in_process"] == [
        "mcp__library__cancel_reservation",
        "mcp__library__lookup_book",
        "mcp__library__reserve_book",
    ]


def test_the_review_never_writes_anything(lint, agent_dir):
    project = agent_dir("drift")
    before = {p: p.stat().st_mtime for p in project.rglob("*") if p.is_file()}
    lint("drift")
    after = {p: p.stat().st_mtime for p in project.rglob("*") if p.is_file()}
    assert before == after


# -- load_agent -----------------------------------------------------------


def test_the_load_probe_runs_through_the_resolved_interpreter(run_script, agent_dir, fake_sdk):
    result = run_script(
        LOAD, str(agent_dir("good")), "--json", env={"AGENT_SDK_PYTHON": str(fake_sdk)}
    )
    assert result.returncode == EXIT_OK
    payload = json.loads(result.stdout)
    assert payload["loaded"]
    assert payload["entry"] == "agent:build_options"
    assert payload["options"]["model"] == "claude-sonnet-5-5"


def test_the_probe_source_is_recognisable_to_the_fake_interpreter():
    from pathlib import Path

    probe = Path("skills/agent-review/scripts/load_agent.py").read_text()
    assert "build_options" in probe, "fake_sdk.py keys the load probe on this literal"


def test_an_import_failure_is_reported_with_a_plain_english_hint(run_script, agent_dir, fake_sdk):
    result = run_script(
        LOAD,
        str(agent_dir("good")),
        "--json",
        env={"AGENT_SDK_PYTHON": str(fake_sdk), "FAKE_SDK_IMPORT_ERROR": "1"},
    )
    assert result.returncode == EXIT_FINDINGS
    payload = json.loads(result.stdout)
    assert not payload["loaded"]
    assert "claude_agent_sdk" in payload["hint"]


def test_no_interpreter_with_the_sdk_exits_two(run_script, agent_dir, fake_sdk):
    result = run_script(
        LOAD, str(agent_dir("good")), env={"AGENT_SDK_PYTHON": "/nonexistent/python", "PATH": ""}
    )
    assert result.returncode == EXIT_USAGE
    assert "claude-agent-sdk" in result.stderr


def test_a_project_with_nothing_to_load_exits_two(run_script, tmp_path, fake_sdk):
    (tmp_path / "notes.md").write_text("nothing\n")
    result = run_script(LOAD, str(tmp_path), env={"AGENT_SDK_PYTHON": str(fake_sdk)})
    assert result.returncode == EXIT_USAGE


def test_the_text_output_says_no_session_was_started(run_script, agent_dir, fake_sdk):
    result = run_script(LOAD, str(agent_dir("good")), env={"AGENT_SDK_PYTHON": str(fake_sdk)})
    assert "No session was started" in result.stdout
