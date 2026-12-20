"""What the 2026-12-05 sync changed in the pins, the citations, the models, the hooks, the runner and the articles.

Tests for the fourteenth upstream sync: the pins move to claude-agent-sdk 0.2.190 with
its bundled Claude Code 2.1.337 (the docs were re-read at that version on 2026-12-05,
67 of 91 pages changed, none new; the 2.1.335-2.1.337 changelogs folded), `types.py`
gained one docstring line so every citation from line 2569 on moved by one,
`claude-mythos-preview` is deprecated rather than retired, the `Interrupt` hook event
is settings-only, the runner names an unchecked auto-mode action, eight more Anthropic
articles (53-60) and release 0.2.10. Written from the plan
(`.claude/plans/write-detailed-plan-on-quiet-ladybug.md`, §2a and the Phase 1
corrections), `.dev/UPSTREAM-DELTA-2026-12-05.md`, `.dev/CONTRACTS.md` §26 and
`.dev/measured/2026-12-05/types-renumber.md`. The needle tuples (``LANE_PRESENT``,
``LANE_ABSENT``) are plain data from `.dev/lanes/2026-12-05/lane-{B,C}-needles.md`.

1. **Version and pins**: release 0.2.10; 0.2.190 / 2.1.337 / docs at 2.1.337.
2. **Citations**: the 0.2.190 numbers are present and the 0.2.189 ones gone from
   every current-wording file (the frozen `test_sync_*` tables keep theirs).
3. **Models and hooks**: `claude-mythos-preview` deprecated with no date; `Interrupt`
   in `SETTINGS_ONLY_HOOK_EVENTS`.
4. **The runner**: `unchecked_action`, the unchanged env defaults, the 2.1.337 init
   fixture, the docstrings and the CHANGELOG entry.
5. **The 60 Anthropic articles**: 53-60 cited and dated where they land, no customer
   figures.
6. **Stale wording** and **lane needles**.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SKILLS = PLUGIN_ROOT / "skills"
TRACES = PLUGIN_ROOT / "tests" / "fixtures" / "traces"

NEW_NOTE = "re-read 2026-12-05 against claude-agent-sdk 0.2.190 / claude code 2.1.337 docs"


#: Footers a later sync may write instead of this one's (none has replaced it yet).
LATER_REREAD_NOTES = (
    "re-read 2026-12-08 against claude-agent-sdk 0.2.190 / claude code 2.1.339 docs",
    "re-read 2026-12-13 against claude-agent-sdk 0.2.193 / claude code 2.1.346 docs",
    "re-read 2026-12-20 against claude-agent-sdk 0.2.200 / claude code 2.1.353 docs",
)

#: Needles the 2026-12-08 sync superseded (release 0.2.11, docs at Claude Code 2.1.339, nine
#: more articles); `test_sync_2026_12_08.py` pins the new wording.
SUPERSEDED_2026_12_08: dict[str, tuple[str, ...]] = {
    "README.md": (
        "Release 0.2.10, checked against claude-agent-sdk 0.2.190",
        "documentation read at Claude Code 2.1.337 (2026-12-05)",
        "in 60 published Anthropic articles",
    ),
    "THIRD_PARTY_NOTICES.md": (
        "Snapshot: `6a1d71e` (`main` on 2026-12-05,",
        "Snapshot: `1546571` (`main` on 2026-12-05;",
    ),
    "plugin-evals/runner-stale/graders/criteria.md": ("and `0.2.10` for the other side",),
}


#: Needles the 2026-12-13 sync superseded (release 0.2.13: claude-agent-sdk 0.2.193 / Claude
#: Code 2.1.346, six more articles); `test_sync_2026_12_13.py` pins the new wording. Compared
#: flattened and lower-cased.
SUPERSEDED_2026_12_13: dict[str, tuple[str, ...]] = {
    "skills/agent-harness/references/hooks-catalog.md": (
        "a `<hook name> hook failed` notice",
        "**`Interrupt` (2.1.335, changelog only):**",
        "`:2638-2649` (concurrent dispatch), `:2661-2667` (`include_hook_events`)",
    ),
    "skills/agent-harness/references/subagent-design.md": (
        "`types.py:2754` (`agents`), `:2670-2680`",
    ),
    "skills/agent-harness/references/context-and-settings.md": (
        '"`claude -p` and Agent SDK sessions use `auto`"',
        "`types.py:2760` (`setting_sources`)",
    ),
    "skills/agent-review/references/model-policy.md": ("`:2836` (`effort`)",),
    "skills/agent-review/references/review-checklist.md": (
        "`:2611` (`debug_stderr`), `:2814` (`max_thinking_tokens`),",
        "`:2430-2903` (the 50 fields)",
    ),
    "skills/agent-review/references/options-reference.md": (
        "`types.py:2430-2903`; 49 fields from",
        "(`types.py:2903`) |",
    ),
    "skills/agent-review/references/load-check.md": ("`types.py:2773` (`skills`)",),
    "skills/agent-deploy/references/secure-deployment.md": ("`types.py:2760` (`setting_sources`)",),
    "skills/agent-deploy/references/hosting-options.md": ("`:2867` (`session_store`)",),
    "skills/agent-sdk/references/environment.md": (
        "`claude-agent-sdk` **0.2.190** with its bundled Claude Code **2.1.337**",
        "`types.py:2903` in 0.2.190",
    ),
    "skills/eval-run/references/cost-estimation.md": ("(`types.py:2894` in 0.2.190)",),
}


def _superseded_2026_12_13(relative: str, needle: str) -> bool:
    entries = SUPERSEDED_2026_12_13.get(relative, ())
    return " ".join(needle.split()).lower() in {" ".join(e.split()).lower() for e in entries}


#: Needles the 2026-12-20 sync superseded (release 0.2.14: claude-agent-sdk 0.2.200 / Claude
#: Code 2.1.353; 0.2.194 added two options); `test_sync_2026_12_20.py` pins the new wording.
#: Compared flattened and lower-cased.
SUPERSEDED_2026_12_20: dict[str, tuple[str, ...]] = {
    "skills/eval-create/references/case-schema.md": ("all 50 `ClaudeAgentOptions` fields",),
    "skills/agent-harness/references/permission-model.md": (
        "`CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` in the launch environment",
        '"Claude Code can fall back to its own',
        "the runner's `dontAsk` default was unaffected",
    ),
    "skills/agent-deploy/references/secure-deployment.md": (
        "**2.1.337 runs that end unchecked:**",
    ),
    "skills/agent-sdk/references/environment.md": ("**2.1.337 sends 25**",),
}


def _superseded_2026_12_20(relative: str, needle: str) -> bool:
    entries = SUPERSEDED_2026_12_20.get(relative, ())
    return " ".join(needle.split()).lower() in {" ".join(e.split()).lower() for e in entries}


def flat(text: str) -> str:
    return " ".join(text.split()).lower()


def read(relative: str) -> str:
    return (PLUGIN_ROOT / relative).read_text(encoding="utf-8")


def code_flat(relative: str) -> str:
    """A source file flattened with its comment markers (`#`, `#:`) removed."""
    return flat(re.sub(r"(?m)^\s*#:?", " ", read(relative)))


def skill_docs():
    """The files that cite articles: every reference and every SKILL.md."""
    return sorted(SKILLS.rglob("references/*.md")) + sorted(SKILLS.glob("*/SKILL.md"))


def _load(relative: str, name: str):
    spec = importlib.util.spec_from_file_location(name, PLUGIN_ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _runner():
    if str(PLUGIN_ROOT / "runner") not in sys.path:
        sys.path.insert(0, str(PLUGIN_ROOT / "runner"))
    import agent_sdk_evals

    return agent_sdk_evals


def _checks():
    for path in (PLUGIN_ROOT / "lib", SKILLS / "agent-review" / "scripts"):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    import _checks

    return _checks


def _lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


# -- 1. version and pins ------------------------------------------------------------


def test_the_pins_moved_to_0_2_190_and_2_1_337():
    import agent_sdk_skills as plugin

    assert (plugin.SDK_TARGET, plugin.CLI_BUNDLED_WITH_TARGET) == ("0.2.200", "2.1.353")
    assert plugin.SDK_MIN_SUPPORTED == "0.2.140", "the minimum does not move with the pin"
    assert plugin.DOCS_READ_AT_CLI == _runner().DOCS_READ_AT_CLI == "2.1.353"
    assert 'DOCS_READ_AT_CLI = "2.1.353"' in read("runner/agent_sdk_evals/__init__.py")


def test_the_docs_re_read_is_dated_next_to_the_constant():
    for relative in ("lib/agent_sdk_skills/__init__.py", "runner/agent_sdk_evals/__init__.py"):
        text = code_flat(relative)
        assert "docs re-read 2026-12-05 (67 of 91 pages changed, 0 new), cli 2.1.337" in text
        assert "2.1.336 and 2.1.337 changelogs folded" in text, relative


def test_the_library_records_the_0_2_190_release():
    text = code_flat("lib/agent_sdk_skills/__init__.py")
    for needle in (
        "0.2.190 (2026-12-04, tag `ffa7c11`) bundles cli 2.1.337",
        "3024 -> 3025: lines up to 2568 unchanged, 2569 on +1",
        "`claudeagentoptions` 2430, `client_app` 2903; checked 2026-12-05",
        "one `--flag=value` argument",
        "`tools=[]` becomes `--tools=`",
        "`--settings` stays two arguments",
        "no entry past 0.2.178",
        "`6a1d71e`",
        "claude-agent-sdk 0.2.200, 52 fields",
    ):
        assert needle in text, needle


def test_the_release_is_0_2_10_everywhere_lane_a_owns():
    import agent_sdk_skills as plugin

    assert plugin.__version__ == plugin.RUNNER_VERSION == "0.2.14"
    assert _runner().RUNNER_VERSION == "0.2.14"
    assert read("runner/agent_sdk_evals/VERSION").strip() == "0.2.14"
    assert json.loads(read(".claude-plugin/plugin.json"))["version"] == "0.2.14"
    assert 'version = "0.2.14"' in read("pyproject.toml")
    assert (
        read("tests/fixtures/agents/ci_ready/evals/runner/agent_sdk_evals/VERSION").strip()
        == "0.2.14"
    )
    assert 'return "0.2.14"' in read("tests/fixtures/bin/fake_sdk.py")


def test_the_fixtures_carry_0_2_10_and_the_new_pins():
    for aggregate in (PLUGIN_ROOT / "tests" / "fixtures" / "results").glob("*/aggregate.json"):
        payload = json.loads(aggregate.read_text(encoding="utf-8"))
        assert (payload["runner_version"], payload["sdk_version"], payload["cli_version"]) == (
            "0.2.14",
            "0.2.200",
            "2.1.353",
        ), aggregate
    configs = list((PLUGIN_ROOT / "tests").rglob("eval_config.json"))
    configs += list((PLUGIN_ROOT / "tests" / "fixtures" / "eval_configs").glob("*.json"))
    for config in configs:
        if "stale_runner" in config.parts:
            continue  # stale on purpose (0.0.1)
        try:
            payload = json.loads(config.read_text(encoding="utf-8"))
        except ValueError:
            continue  # a deliberately malformed config
        if not isinstance(payload, dict) or payload.get("runner_version") in (None, "0.0.1"):
            continue
        assert payload["runner_version"] == "0.2.14", config
    assert "claude-agent-sdk==0.2.200" in read("tests/fixtures/agents/ci_ready/requirements.txt")


def test_the_stubs_the_venv_and_ci_follow_the_pin():
    stub = read("tests/fixtures/stubs/claude_agent_sdk/__init__.py")
    assert '__version__ = "0.2.200"' in stub and '__cli_version__ = "2.1.353"' in stub
    assert '__cli_version__ = "2.1.353"' in read(
        "tests/fixtures/stubs/claude_agent_sdk/_cli_version.py"
    )
    fake = read("tests/fixtures/bin/fake_sdk.py")
    assert '"FAKE_SDK_VERSION", "0.2.200"' in fake and '"FAKE_SDK_CLI_VERSION", "2.1.353"' in fake
    conftest = read("tests/conftest.py")
    assert 'SDK_VENV_NAME = "casdk-venv-0.2.200"' in conftest
    assert 'SDK_VENV_FALLBACK = "casdk-venv-0.2.193"' in conftest
    assert "casdk-venv-0.2.200/bin/python" in read("tests/runner/test_live.py")
    assert 'claude-code-version: "2.1.353"' in read(".github/workflows/ci.yml")


def test_the_surface_test_measured_the_new_pin_and_keeps_the_fallback():
    text = read("tests/lib/test_sdk_surface_live.py")
    assert 'MEASURED_SDK = "0.2.200"' in text and 'MEASURED_CLI = "2.1.353"' in text
    assert "Re-run 2026-12-05 against 0.2.190" in text
    assert '"client_app": (3126, "client_app: str | None = None")' in text
    surface = _load("tests/lib/test_sdk_surface_live.py", "surface_live_12_05")
    # Moved forward on 2026-12-13 (pin 0.2.193, fallback 0.2.190) and on 2026-12-20: the pin
    # is 0.2.200 and the fallback 0.2.193, so `line_on` maps 0.2.200 numbers back to 0.2.193.
    assert surface.line_on("0.2.200", 3126) == 3126
    assert surface.line_on("0.2.193", 3126) == 3108 and surface.line_on("0.2.193", 2734) == 2749


def test_the_surface_is_unchanged():
    import agent_sdk_skills as plugin

    # Moved forward on 2026-12-20: 0.2.194 added two options (52), the last one
    # `ask_when_auto_mode_cannot_check`; `client_app` is still there, now 51st.
    assert len(plugin.OPTION_NAMES) == 52 and plugin.OPTION_NAMES[-2] == "client_app"
    assert len(plugin.PYTHON_HOOK_EVENTS) == 10 and len(plugin.PERMISSION_MODES) == 6
    assert "Interrupt" not in plugin.PYTHON_HOOK_EVENTS
    assert tuple(_runner().OPTION_NAMES) == tuple(plugin.OPTION_NAMES)


def test_the_runner_stale_rubric_names_0_2_10():  # awaits lane B
    assert "0.2.14" in read("plugin-evals/runner-stale/graders/criteria.md")


# -- 2. the renumbered citations ------------------------------------------------------

#: (current-wording file, the 0.2.190 citation, the 0.2.189 one it replaced), from
#: `.dev/measured/2026-12-05/types-renumber.md` tables A and B.
RENUMBERED = (
    ("lib/agent_sdk_skills/__init__.py", "types.py:2903", "types.py:2902"),
    ("skills/agent-harness/scripts/lint_harness.py", "types.py:2661", "types.py:2660"),
    ("skills/agent-review/scripts/lint_agent.py", "types.py:2814", "types.py:2813"),
    ("skills/agent-review/scripts/lint_agent.py", "types.py:2611", "types.py:2610"),
    ("tests/lib/test_sdk_surface_live.py", "types.py:2903", "types.py:2902"),
    ("tests/lib/test_sdk_surface_live.py", "types.py:2430-2903", "types.py:2430-2902"),
    ("tests/skills/test_agent_harness_scripts.py", "types.py:2661", "types.py:2660"),
    ("tests/skills/test_agent_review_scripts.py", "types.py:2814", "types.py:2813"),
    ("skills/agent-deploy/references/secure-deployment.md", "types.py:2760", "types.py:2759"),
    ("skills/agent-harness/references/context-and-settings.md", "types.py:2760", "types.py:2759"),
    ("skills/agent-harness/references/subagent-design.md", "types.py:2754", "types.py:2753"),
    ("skills/agent-harness/references/subagent-design.md", "`:2670-2680`", "`:2669-2679`"),
    ("skills/agent-harness/references/hooks-catalog.md", "`:2638-2649`", "`:2637-2648`"),
    ("skills/agent-harness/references/hooks-catalog.md", "`:2661-2667`", "`:2660-2666`"),
    ("skills/agent-review/references/load-check.md", "types.py:2773", "types.py:2772"),
    (
        "skills/agent-review/references/options-reference.md",
        "types.py:2430-2903",
        "types.py:2430-2902",
    ),
    ("skills/agent-review/references/options-reference.md", "types.py:2903", "types.py:2902"),
    ("skills/agent-review/references/review-checklist.md", "`:2611`", "`:2610`"),
    ("skills/agent-review/references/review-checklist.md", "`:2814`", "`:2813`"),
    ("skills/agent-review/references/review-checklist.md", "`:2430-2903`", "`:2430-2902`"),
    ("skills/agent-review/references/model-policy.md", "`:2836`", "`:2835`"),
    ("skills/agent-deploy/references/hosting-options.md", "`:2867`", "`:2866`"),
    ("skills/agent-sdk/references/environment.md", "types.py:2903", "types.py:2902"),
    ("skills/eval-run/references/cost-estimation.md", "types.py:2894", "types.py:2893"),
)


@pytest.mark.parametrize(
    "relative,new,old", RENUMBERED, ids=[f"{Path(r).name}{n}" for r, n, _ in RENUMBERED]
)
def test_the_citation_moved_to_its_0_2_190_line(relative, new, old):  # .md rows await lane B
    # Moved forward on 2026-12-13: 0.2.191 moved every line past 312, so the file now carries
    # the 0.2.193 number of the same line (the 0.2.174 sync's shift chain); and on 2026-12-20
    # the 0.2.200 number (a range that ended at `client_app` now ends at the class's last
    # field, `ask_when_auto_mode_cannot_check`, 3142).
    s174 = _load("tests/skills/test_sync_0_2_174.py", "sync_0_2_174_for_12_05")

    def _now(m: re.Match) -> str:
        if m.group(1) == "-" and m.group(2) == "2903":
            return "-3142"
        return m.group(1) + str(s174.shift_0_2_200(s174.shift_0_2_193(int(m.group(2)))))

    now = re.sub(r"(-?)(\d+)", _now, new)
    text = read(relative)
    assert now in text, f"{relative}: {now} (0.2.190: {new}) missing"
    assert old not in text, f"{relative}: still cites {old}"


def test_the_options_reference_cites_options_twice_at_the_new_range():  # awaits lane B
    assert (
        read("skills/agent-review/references/options-reference.md").count("types.py:2601-3142") >= 2
    )


def test_the_frozen_history_keeps_its_numbers():
    """The CHANGELOG and the older sync tables are history: never renumbered."""
    changelog = read("runner/agent_sdk_evals/CHANGELOG.md")
    assert changelog.count("types.py:2813") >= 2
    assert "types.py:2430-2902" in read("tests/skills/test_sync_2026_11_28.py")


# -- 3. the models and the hooks ------------------------------------------------------

MYTHOS = "claude-mythos-preview"
MYTHOS_NOTE = (
    "claude-mythos-preview is deprecated since 2026-06-09, retirement date not yet "
    "announced (deprecations page, 2026-12-05)"
)


def test_mythos_preview_is_deprecated_not_retired_in_every_copy():
    import agent_sdk_skills as plugin
    from agent_sdk_skills.env import classify_model_id, model_retirement_date

    runner = _runner()
    for copy in (plugin.RETIRED_MODELS, runner.RETIRED_MODELS):
        assert MYTHOS not in copy
    for copy in (plugin.DEPRECATED_MODELS, runner.DEPRECATED_MODELS):
        assert MYTHOS in copy and copy[MYTHOS] is None
    assert dict(runner.DEPRECATED_MODELS) == dict(plugin.DEPRECATED_MODELS)
    assert tuple(runner.RETIRED_MODELS) == tuple(plugin.RETIRED_MODELS)
    assert classify_model_id(MYTHOS) == "deprecated"
    assert model_retirement_date(MYTHOS) is None
    assert plugin.DEPRECATED_MODELS["claude-opus-4-5"] == "2027-01-22", "Opus 4.5 keeps its date"


def test_the_checks_fallback_lists_mythos_preview_without_a_date():
    text = read("skills/agent-review/scripts/_checks.py")
    fallback = text.split("except ImportError:", 1)[1].split("\n\n", 1)[0]
    assert '("claude-mythos-preview", None),' in fallback
    checks = _checks()
    assert checks.DEPRECATED_UNDATED == {MYTHOS: "2026-06-09"}
    assert checks.retirement_date_of(MYTHOS) is None, "None, never the string 'None'"


def test_the_review_message_for_mythos_preview():
    assert _checks().model_policy_note(MYTHOS) == ("warn", MYTHOS_NOTE)
    assert _checks().model_policy_note("claude-opus-4-5") == (
        "warn",
        "claude-opus-4-5 is deprecated, retires 2027-01-22",
    )


def test_the_config_check_says_deprecated_without_a_date_rather_than_retiring(tmp_path):
    from agent_sdk_skills.eval_config import load_config, validate_config

    payload = json.loads(read("tests/fixtures/eval_configs/nightly.json"))
    payload["model"] = MYTHOS
    payload["judge"]["model"] = MYTHOS
    path = tmp_path / "eval_config.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    messages = [
        f.message for f in validate_config(load_config(path)) if f.id in ("CFG060", "CFG010")
    ]
    assert len(messages) == 2, messages
    for message in messages:
        assert "deprecated, retirement date not yet announced" in message
        assert "retiring" not in message and "retired" not in message


def test_interrupt_is_a_settings_only_hook_event():
    checks = _checks()
    assert set(checks.SETTINGS_ONLY_HOOK_EVENTS) == {"PreSkillShellCommand", "Interrupt"}
    sentence = flat(checks.SETTINGS_ONLY_HOOK_EVENTS["Interrupt"])
    # Moved forward on 2026-12-13: the hooks page documents it and marks it a TypeScript
    # SDK callback, so the sentence no longer calls it settings-file only.
    assert "claude code 2.1.335+ hook event that runs after an interrupt ends the main turn" in (
        sentence
    )
    assert "names the source of the stop (user, other session, or system)" in sentence
    assert "not in the python hookevent literal as of 0.2.193" in sentence
    assert "python `hooks=` dict never receives it" in sentence


# -- 4. the runner --------------------------------------------------------------------


def test_the_env_defaults_are_unchanged_because_dont_ask_is_not_affected():
    runner = _runner()
    assert runner.RUN_ENV_DEFAULTS == {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    text = code_flat("runner/agent_sdk_evals/__init__.py")
    for needle in (
        "`claude_code_disable_unchecked_actions_error=1`",
        "`auto_mode_unchecked`",
        "a `dontask` denial, the runner's default mode, still ends with `is_error: false`",
        "`bash_default_background_timeout_ms`",
        "may not load until a later start",
        "`claude plugin eval` loads a plugin that managed settings require",
        "`claude_code_webfetch_silence_ms`",
        "`claude_code_disable_stream_damage_check`",
        "`claude_code_retry_watchdog_max_subagent_model_limit_wait_ms`",
        "`--settings <path>`, `--autocompact 1m`",
    ):
        assert needle in text, needle


def test_an_unchecked_action_is_its_own_failure_kind():
    _runner()
    import claude_agent_sdk  # noqa: F401  (the stub or the wheel; only ResultError's shape matters)
    from agent_sdk_evals.session import classify_exception, unchecked_actions

    class ResultError(Exception):
        subtype = "success"
        terminal_reason = "completed"
        api_error_status = None
        result = "done"
        data = {"permission_denials": [{"tool_name": "Bash", "auto_mode_unchecked": "no_verdict"}]}

    assert unchecked_actions(ResultError.data) == ["no_verdict"]
    code, kind, message = classify_exception(ResultError())
    assert (code, kind) == (1, "unchecked_action") and "no_verdict" in message


def test_the_session_and_trace_docstrings_record_the_new_shapes():
    _runner()
    import agent_sdk_skills.trace as trace
    from agent_sdk_evals import session

    doc = flat(session.__doc__)
    for needle in (
        "`unchecked_action`",
        "a `dontask` denial is a `permission_denied` system message (reason type `mode`)",
        "unfinished_at_resume",
        "without `reason`/`task_type` fields",
        "`api-request-route`",
    ):
        assert needle in doc, needle
    assert "`api-request-route`" in flat(trace.__doc__)
    assert "unfinished_at_resume" in flat(trace.__doc__)


def test_the_capture_comment_counts_25_capabilities():
    capture = code_flat("runner/agent_sdk_evals/capture.py")
    assert (
        "25 on 2.1.337 with `comment_images_v1` and `file_attachments_keep_existing_v1`" in capture
    )
    assert "`silent_resend_files_v1` gone" in capture


def test_the_2_1_337_init_fixture_is_measured_and_registered():
    script = _lines(TRACES / "init_2_1_337.script.jsonl")
    init = script[0]["data"]
    assert init["claude_code_version"] == "2.1.337"
    assert len(init["capabilities"]) == 25 and len(init) == 33 and "written_at" in init
    assert "keep_alive" not in json.dumps(script)
    trace = _lines(TRACES / "init_2_1_337.trace.jsonl")
    assert [e["type"] for e in trace] == ["user", "init", "assistant_text", "result"]
    assert trace[-1]["user_message_uuid"] == trace[0]["uuid"] == "0000000000004000a000000000000337"
    assert trace[0]["t"].startswith("2026-12-05T12:00:00")
    for name in ("init_2_1_332.script.jsonl", "init_2_1_332.trace.jsonl"):
        assert (TRACES / name).is_file(), "the previously bundled CLI's fixture stays"
    readme = flat(read("tests/fixtures/README.md"))
    assert "`traces/init_2_1_337.*`" in readme and "22, 23 and 25 `capabilities`" in readme
    assert "**`traces/init_2_1_337.script.jsonl`**" in readme
    assert "init_2_1_337" in read("tests/runner/test_runner_capture.py")
    assert "init_2_1_337" in read("tests/lib/test_trace.py")


def test_the_budget_docstring_says_the_400k_window_applies_now():
    import agent_sdk_skills.budget as budget

    doc = flat(budget.__doc__)
    assert "the pinned 0.2.190 bundles 2.1.337, so the 400k window now applies" in doc
    assert "about 400k tokens for `-p` and sdk runs too" in doc


def test_the_secure_settings_template_names_the_opt_out_commented_out():
    text = read("skills/agent-deploy/scripts/gen_secure_settings.py")
    assert "# CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1" in text
    assert "\nCLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1" not in text, "never on by default"


def test_the_changelog_records_the_release():
    text = read("runner/agent_sdk_evals/CHANGELOG.md")
    assert "## 0.2.10 — 2026-12-05" in text
    assert text.index("## 0.2.10 — 2026-12-05") < text.index("## 0.2.9 — 2026-11-29")
    section = flat(text.split("## 0.2.10 — 2026-12-05", 1)[1].split("## 0.2.9", 1)[0])
    for needle in (
        "0.2.190",
        "2.1.337",
        "67 of 91 pages changed",
        "`ffa7c11`",
        "`6a1d71e`",
        "3024 -> 3025 lines",
        "`clauDEagentoptions` 2430-2903".lower(),
        "`unchecked_action`",
        "`claude_code_disable_unchecked_actions_error=1`",
        "`auto_mode_unchecked`",
        "`run_env_defaults` therefore stays",
        "`claude-mythos-preview` is deprecated, not retired",
        "deprecated since 2026-06-09, retirement date not yet announced",
        "**`interrupt` hook event** (2.1.335)",
        "25 capabilities",
        "`comment_images_v1`",
        "`file_attachments_keep_existing_v1`",
        "`silent_resend_files_v1`",
        "`--flag=value`",
        "`./<path>`",
        "unfinished_at_resume",
        "`api-request-route`",
        "`bash_default_background_timeout_ms`",
        "`casdk-venv-0.2.190`",
    ):
        assert needle in section, needle


# -- 5. the 60 articles ---------------------------------------------------------------

#: number -> (URL, og:title, date), from `.dev/articles/53-*.md` ... `60-*.md`.
ARTICLES_53_60 = {
    53: (
        "https://www.anthropic.com/research/honeytokens",
        "Containing AI agents with honeytokens",
        "2026-12-03",
    ),
    54: (
        "https://www.anthropic.com/research/finding-logic-bugs",
        "Finding logic bugs without general-purpose bug oracles",
        "2026-12-02",
    ),
    55: (
        "https://www.anthropic.com/research/multiagent-systems",
        "Patterns and problems in multiagent systems",
        "2026-08-13",
    ),
    56: (
        "https://www.anthropic.com/research/statistical-approach-to-model-evals",
        "A statistical approach to model evaluations",
        "2024-11-19",
    ),
    57: (
        "https://claude.com/resources/articles/harnessing-claudes-intelligence",
        "Agent harness design: 3 patterns for harnessing Claude's intelligence",
        "2026-04-02",
    ),
    58: (
        "https://claude.com/resources/articles/multi-agent-coordination-patterns",
        "Multi-agent coordination patterns: Five approaches and when to use them",
        "2026-04-10",
    ),
    59: (
        "https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them",
        "When to use multi-agent systems (and when not to)",
        "2026-01-23",
    ),
    60: (
        "https://claude.com/resources/articles/common-workflow-patterns-for-ai-agents-and-when-to-use-them",
        "Common workflow patterns for AI agents",
        "2026-03-05",
    ),
}

#: Where each article must land (the plan's §2b/§2c, as the lanes wrote it).
LANDS_IN = {
    53: (
        "skills/eval-create/references/adversarial-cases.md",
        "skills/eval-simulation/references/fault-injection.md",
    ),
    54: (
        "skills/eval-analyze/references/diagnosis.md",
        "skills/eval-criteria/references/grader-catalog.md",
    ),
    55: ("skills/agent-design/references/subagent-decisions.md",),
    56: ("skills/eval-analyze/references/reliability.md",),
    57: ("skills/agent-design/references/agent-loop.md",),
    58: ("skills/agent-design/references/subagent-decisions.md",),
    59: ("skills/agent-design/references/subagent-decisions.md",),
    60: ("skills/agent-design/references/agent-loop.md",),
}
LANDINGS = sorted({(n, r) for n, files in LANDS_IN.items() for r in files})


def _articles_1_52():
    s1201 = _load("tests/skills/test_sync_2026_12_01.py", "sync_2026_12_01_for_12_05")
    return s1201._articles_1_51() + (s1201.ARTICLE_52,)


def test_there_are_sixty_distinct_articles():
    earlier = _articles_1_52()
    new = tuple(url for url, _, _ in ARTICLES_53_60.values())
    assert len(set(earlier)) == 52 and not set(new) & set(earlier)
    assert len(set(earlier + new)) == 60


def test_third_party_notices_lists_all_sixty():  # awaits lane B
    notices = read("THIRD_PARTY_NOTICES.md")
    every = _articles_1_52() + tuple(url for url, _, _ in ARTICLES_53_60.values())
    assert [u for u in every if u not in notices] == []
    hygiene = _load("tests/test_plugin_hygiene.py", "plugin_hygiene_2026_12_05")
    distinct = {m.group(0).rstrip(".,;:/>") for m in hygiene.ARTICLE_URL.finditer(notices)}
    assert len({u.rstrip("/") for u in every} & distinct) == 60
    for _, title, date in ARTICLES_53_60.values():
        assert date in notices and title.split(":")[0] in notices, title


@pytest.mark.parametrize(
    "number,relative", LANDINGS, ids=[f"{n}-{Path(r).stem}" for n, r in LANDINGS]
)
def test_the_article_lands_with_a_dated_parenthetical(number, relative):
    url, title, date = ARTICLES_53_60[number]
    text = flat(read(relative))
    following = re.compile(
        re.escape(url.lower()) + r">?\)?\s*\(\s*\"" + re.escape(flat(title)) + r"\",\s*" + date
    )
    assert following.search(text), f"{relative}: #{number} not followed by its title and {date}"


@pytest.mark.parametrize("number", sorted(ARTICLES_53_60))
def test_the_article_is_dated_wherever_it_is_cited(number):  # awaits lanes B/C
    url, _, date = ARTICLES_53_60[number]
    citing = [p for p in skill_docs() if url in p.read_text(encoding="utf-8")]
    assert {str(p.relative_to(PLUGIN_ROOT)) for p in citing} >= set(LANDS_IN[number])
    undated = [
        str(p.relative_to(PLUGIN_ROOT)) for p in citing if date not in p.read_text(encoding="utf-8")
    ]
    assert undated == []


def test_no_customer_or_benchmark_figure_from_the_new_articles():  # awaits lanes B/C
    """#59's 41 % and #57's BrowseComp numbers are not cited; #53's ≈93 % appears at most
    once, in one file, as the one dated figure the plan allows."""
    offenders = []
    with_93 = []
    for path in skill_docs() + [PLUGIN_ROOT / "README.md"]:
        text = path.read_text(encoding="utf-8")
        if re.search(r"\b41 ?%", text):
            offenders.append(str(path.relative_to(PLUGIN_ROOT)))
        if re.search(r"93 ?%", text) and "honeytokens" in text:
            with_93.append(str(path.relative_to(PLUGIN_ROOT)))
    assert offenders == []
    assert len(with_93) <= 1, with_93


def test_honeytokens_are_framed_as_an_adapted_pattern():  # awaits lanes B/C
    for path in skill_docs():
        text = flat(path.read_text(encoding="utf-8"))
        assert "sdk supports honeytokens" not in text, path


def test_the_readme_states_the_read_and_the_article_count():  # awaits lane B
    text = flat(read("README.md"))
    assert "0.2.200" in text and "2.1.353" in text and "2026-12-20" in text
    assert "82 published anthropic articles" in text


# -- 6. stale wording -----------------------------------------------------------------


def _sentences_matching(pattern: str):
    rx = re.compile(pattern)
    found = []
    for path in sorted(SKILLS.rglob("*.md")) + [PLUGIN_ROOT / "README.md"]:
        for sentence in re.split(r"(?<=[.!?])\s+", flat(path.read_text(encoding="utf-8"))):
            if rx.search(sentence):
                found.append((str(path.relative_to(PLUGIN_ROOT)), sentence[:200]))
    return found


def test_no_file_calls_mythos_preview_retired():  # awaits lane B
    """Line by line: a line naming `claude-mythos-preview` may say "retired" only to
    record the old mistake."""
    offenders = []
    for path in sorted(SKILLS.rglob("*.md")) + [PLUGIN_ROOT / "README.md"]:
        for line in path.read_text(encoding="utf-8").splitlines():
            low = line.lower()
            if "mythos-preview" in low and re.search(r"\bretired\b", low):
                if not any(
                    w in low for w in ("mistake", "wrongly", "not retired", "before 0.2.10")
                ):
                    offenders.append((str(path.relative_to(PLUGIN_ROOT)), line[:160]))
    assert offenders == []


def test_the_old_hook_failure_notice_is_not_the_current_one():  # awaits lane B
    """The hooks page renamed the notice to `<hook name> hook failed`; the old
    `hook error: Failed with non-blocking status code:` survives only as the plugins
    troubleshooting page's alternative form, so no file may present it alone."""
    for f, s in _sentences_matching(r"failed with non-blocking status code"):
        assert "hook failed" in s or "troubleshooting" in s or "older" in s, (f, s)


def test_bare_no_longer_skips_plugins():  # awaits lane B
    assert _sentences_matching(r"`--bare` skips installed plugins") == []
    assert _sentences_matching(r"bare` skips (the )?installed plugins") == []


def test_auto_memory_zero_does_not_override_bare():  # awaits lane B
    assert _sentences_matching(r"claude_code_disable_auto_memory=0`? overrides `--bare`") == []


def test_the_classifier_fallback_is_not_called_removed():  # awaits lane B
    offenders = [
        (f, s)
        for f, s in _sentences_matching(r"classifier")
        if re.search(r"fall ?back", s) and re.search(r"\b(has been removed|was removed)\b", s)
    ]
    assert offenders == []


# -- 7. lane needles ------------------------------------------------------------------

LANE_PRESENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    # from .dev/lanes/2026-12-05/lane-C-needles.md (LANE_C_PRESENT)
    (
        "skills/agent-design/references/subagent-decisions.md",
        (
            "## When the multi-agent posts agree",
            "Identical agents are not independent votes",
            "**adds** servers to the ones the subagent inherits",
            "Explore and Plan are not read-only",
            "The cap is checked per turn",
            'https://www.anthropic.com/research/multiagent-systems ("Patterns and problems in multiagent systems", 2026-08-13',
            '("Multi-agent coordination patterns: Five approaches and when to use them", 2026-04-10',
            '("When to use multi-agent systems (and when not to)", 2026-01-23',
        ),
    ),
    (
        "skills/agent-design/references/agent-loop.md",
        (
            "re-cuts three",
            "per-model `auto` window",
            '("Common workflow patterns for AI agents", 2026-03-05',
            '("Agent harness design: 3 patterns for harnessing Claude\'s intelligence", 2026-04-02',
        ),
    ),
    (
        "skills/agent-design/references/long-running-harness.md",
        (
            "ask what the harness can",
            "`BASH_DEFAULT_BACKGROUND_TIMEOUT_MS`",
            "claude-agent-sdk 0.2.190 bundles 2.1.337",
            "the turn that reaches one ends with `error_max_turns` or `error_max_budget_usd`",
        ),
    ),
    (
        "skills/agent-design/references/context-engineering.md",
        ("claude-agent-sdk 0.2.190 bundles 2.1.337",),
    ),
    (
        "skills/agent-design/references/memory-design.md",
        ("also work outside the memory directory",),
    ),
    (
        "skills/eval-analyze/references/reliability.md",
        (
            "Error bars in this plugin's units",
            "mean ± 1.96 × SEM",
            "three runs, blind and informed",
            '("A statistical approach to model evaluations",\n2024-11-19',
        ),
    ),
    (
        "skills/eval-analyze/references/diagnosis.md",
        ("a fifth cause, memorization", "https://www.anthropic.com/research/finding-logic-bugs"),
    ),
    (
        "skills/eval-criteria/references/grader-catalog.md",
        (
            "Buggy against fixed, scored after the run",
            "https://www.anthropic.com/research/finding-logic-bugs",
        ),
    ),
    (
        "skills/eval-create/references/adversarial-cases.md",
        (
            "**Planted canaries**",
            "which describes Claude Enterprise inference hooks, not SDK hooks",
            'https://www.anthropic.com/research/honeytokens ("Containing AI agents with honeytokens", 2026-12-03',
        ),
    ),
    (
        "skills/eval-create/references/case-schema.md",
        ("**Blind and informed variants**", "all 50 `ClaudeAgentOptions` fields"),
    ),
    ("skills/eval-create/references/golden-traces.md", ("blind and informed variants, and check",)),
    (
        "skills/eval-simulation/references/fault-injection.md",
        (
            "Test a canary tripwire through the tool",
            "Claude Enterprise inference hooks\n  there, not SDK hooks",
        ),
    ),
    ("skills/eval-simulation/references/user-simulation.md", ("`max_turns` count starts over",)),
    (
        "skills/eval-ci/references/workflows.md",
        (
            "## When the repository is itself a plugin",
            "`--strict` turns that warning into a failure",
            "`--allowedTools=Read,Glob`",
        ),
    ),
    # from .dev/lanes/2026-12-05/lane-B-needles.md (LANE_B_PRESENT)
    (
        "skills/agent-harness/references/permission-model.md",
        (
            "**Unchecked actions fail the run (2.1.337).**",
            "`CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` in the launch environment",
            '"Claude Code can fall back to its own',
            "**Canary tripwire, adapted from Anthropic's honeytokens post.**",
            "the runner's `dontAsk` default was unaffected",
        ),
    ),
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "a `<hook name> hook failed` notice",
            "**`Interrupt` (2.1.335, changelog only):**",
            "as a `Stop hook says:` line",
            "`:2638-2649` (concurrent dispatch), `:2661-2667` (`include_hook_events`)",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            "**additive** since the 2026-12-05 docs",
            "`types.py:2754` (`agents`), `:2670-2680`",
            "tend to make the same choice",
            '("Patterns and problems in multiagent systems", 2026-08-13,',
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        (
            "**How long the first turn waits**",
            "`CLAUDE_CODE_MCP_STARTUP_WAIT_MS` (2.1.274+) caps the wait",
            "2.1.332+ on Team or Enterprise",
            "at most 1,024 printable ASCII characters",
        ),
    ),
    (
        "skills/agent-harness/references/context-and-settings.md",
        (
            '"`claude -p` and Agent SDK sessions use `auto`"',
            "ignored for Opus 5.5, Sonnet 5.5, Haiku",
            "its list no longer names installed plugins",
            "`types.py:2760` (`setting_sources`)",
        ),
    ),
    (
        "skills/agent-review/references/model-policy.md",
        (
            "**As of 2026-12-05**",
            "**deprecated since 2026-06-09, retirement date not yet announced**",
            '"retired, except on Claude Models on Google Cloud',
            "`:2836` (`effort`)",
        ),
    ),
    (
        "skills/agent-review/references/review-checklist.md",
        (
            'retirement date not yet announced". See',
            "`Interrupt` (Claude Code 2.1.335+,",
            "`:2611` (`debug_stderr`), `:2814` (`max_thinking_tokens`),",
            "`:2430-2903` (the 50 fields)",
        ),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "`types.py:2430-2903`; 49 fields from",
            "(`types.py:2903`) |",
            "CLI 2.1.337 sends 25",
            "are **added** to the servers it inherits",
        ),
    ),
    (
        "skills/agent-review/references/load-check.md",
        (
            "the **0.2.190** wheel bundles **2.1.337**",
            "`types.py:2773` (`skills`)",
        ),
    ),
    (
        "skills/agent-deploy/references/secure-deployment.md",
        (
            "**Plant canaries as a tripwire**",
            "about 93 % of recorded sandbox escapes (2026-12-03)",
            "`types.py:2760` (`setting_sources`)",
            "**2.1.337 runs that end unchecked:**",
        ),
    ),
    (
        "skills/agent-deploy/references/hosting-options.md",
        (
            "a Terraform provider is in beta (2026-12-03)",
            "gained file checks in beta (2026-12-04)",
            "`BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` raises the background default",
            "`:2867` (`session_store`)",
        ),
    ),
    (
        "skills/agent-deploy/references/cost-controls.md",
        (
            "ends the turn that reached the cap",
            "status line's `used_percentage` counts against the auto-compact window",
            "(`Could not compact`: the run keeps paying",
        ),
    ),
    (
        "skills/agent-deploy/references/observability-otel.md",
        (
            "**Docs 2026-12-05 and 2.1.335–2.1.336:**",
            "`otelHeadersHelper` takes an absolute path",
            "fixes metric temporality",
        ),
    ),
    (
        "skills/agent-debug/references/failure-shapes.md",
        (
            "`Nothing reads the output any more` (stderr)",
            "| `Could not compact` |",
            "no effect on dangerous rm commands in this",
            "`<hook name> hook failed`, with the hook's stderr",
        ),
    ),
    (
        "skills/agent-debug/references/evidence.md",
        (
            "On 2.1.337 (measured 2026-12-05) `init` has 33",
            "`api-request-route` entries",
        ),
    ),
    (
        "skills/agent-debug/references/triage.md",
        (
            "harness / permissions (CLI 2.1.337)",
            "`Not logged in · Run /status for details`",
        ),
    ),
    (
        "skills/agent-debug/references/session-files.md",
        ("`api-request-route` entries (the API provider",),
    ),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "`claude-agent-sdk` **0.2.190** with its bundled Claude Code **2.1.337**",
            "**New on 2026-12-05**",
            "**2.1.337 sends 25**",
            "`types.py:2903` in 0.2.190",
        ),
    ),
    (
        "skills/agent-sdk/references/glossary.md",
        (
            "**Unchecked action**",
            "**`Interrupt` (hook event)**",
            "**Canary string (honeytoken)**",
            "with no retirement date yet (`AGT011`)",
        ),
    ),
    ("skills/agent-sdk/references/capability-map.md", ("Plugin 0.2.10 follows SDK 0.2.190",)),
    ("skills/agent-sdk/SKILL.md", ("`claude-agent-sdk` 0.2.190 with bundled Claude Code 2.1.337",)),
    (
        "skills/eval-run/references/running-in-ci.md",
        (
            "loads a plugin that managed settings require",
            "`--strict` fails on them**",
            "drops `NotebookRead` and `AskUserQuestion`",
        ),
    ),
    (
        "skills/eval-run/references/cost-estimation.md",
        (
            "(`types.py:2894` in 0.2.190)",
            "Runner 0.2.10 changes no cost path",
        ),
    ),
    ("skills/eval-run/references/cli-reference.md", ("runner 0.2.10 is unchanged here",)),
    (
        "skills/eval-ci/references/subscription-and-secrets.md",
        (
            "on a Team or Enterprise plan too",
            "still can't fetch claude.ai connectors",
        ),
    ),
    (
        "skills/eval-simulation/references/mock-servers.md",
        ("the first turn waits until such a server",),
    ),
    (
        "README.md",
        (
            "Release 0.2.10, checked against claude-agent-sdk 0.2.190",
            "documentation read at Claude Code 2.1.337 (2026-12-05)",
            "in 60 published Anthropic articles",
        ),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "Snapshot: `6a1d71e` (`main` on 2026-12-05,",
            "Snapshot: `1546571` (`main` on 2026-12-05;",
            "Snapshot: `c82f95b` (2026-12-05:",
            "and articles 53–60 on 2026-12-05",
        ),
    ),
    ("plugin-evals/README.md", ("On 2026-12-05 the local `claude` is **2.1.337**",)),
    ("plugin-evals/runner-stale/graders/criteria.md", ("and `0.2.10` for the other side",)),
)

LANE_ABSENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    # from .dev/lanes/2026-12-05/lane-C-needles.md (LANE_C_ABSENT, literal entries)
    ("skills/agent-design/references/tool-design.md", ("finding-logic-bugs",)),
    ("skills/eval-analyze/references/calibration.md", ("statistical-approach-to-model-evals",)),
    ("skills/eval-create/references/adversarial-cases.md", ("SDK supports honeytokens",)),
    ("skills/eval-simulation/references/fault-injection.md", ("SDK supports honeytokens",)),
    ("skills/agent-design/references/subagent-decisions.md", ("18 of 30", "claude-sonnet-4-5")),
    ("skills/agent-design/references/agent-loop.md", ("BrowseComp", "61.6", "Opus 4.5")),
    (
        "skills/agent-design/references/long-running-harness.md",
        (
            "The bundled 2.1.332 keeps the old default",
            "the changelog says `-p` and SDK runs are included",
        ),
    ),
    (
        "skills/agent-design/references/context-engineering.md",
        ("the bundled 2.1.332 keeps the old default",),
    ),
    ("skills/eval-analyze/references/reliability.md", ("11 of 21",)),
    ("skills/eval-create/references/case-schema.md", ("all 49 `ClaudeAgentOptions`",)),
    # from .dev/lanes/2026-12-05/lane-B-needles.md (LANE_B_ABSENT)
    (
        "skills/agent-harness/references/permission-model.md",
        (
            "still only announced on",
            "classifier requests is due to go",
        ),
    ),
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "hook error: failed with non-blocking status code",
            "(2.1.299–2.1.334)",
            "`:2637-2648`",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            "`types.py:2753`",
            "`:2669-2679`",
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        (
            "python doesn't follow (0.2.189)",
            "`--web isn't available",
        ),
    ),
    (
        "skills/agent-harness/references/context-and-settings.md",
        (
            "`types.py:2759`",
            "the bundled 2.1.332 is unaffected",
            "(documented, not measured)",
        ),
    ),
    (
        "skills/agent-review/references/model-policy.md",
        (
            "**as of 2026-12-01**",
            "`:2835` (`effort`)",
        ),
    ),
    (
        "skills/agent-review/references/review-checklist.md",
        (
            "`:2610` (`debug_stderr`)",
            "`:2430-2902`",
        ),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "2430-2902",
            "`types.py:2902`",
        ),
    ),
    ("skills/agent-review/references/load-check.md", ("`types.py:2772`",)),
    ("skills/agent-deploy/references/secure-deployment.md", ("`types.py:2759`",)),
    (
        "skills/agent-deploy/references/hosting-options.md",
        (
            "`:2866` (`session_store`)",
            "the pinned 0.2.189 carries all of it",
        ),
    ),
    (
        "skills/agent-deploy/references/cost-controls.md",
        ("`-p` and sdk runs included per the changelog",),
    ),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "`types.py:2902` in 0.2.187 and 0.2.189;",
            "so 0.2.190 is expected to bundle 2.1.334",
        ),
    ),
    ("skills/agent-sdk/SKILL.md", ("0.2.189 with bundled claude code 2.1.332",)),
    (
        "skills/eval-run/references/cost-estimation.md",
        (
            "(`types.py:2893` in 0.2.187 and 0.2.189)",
            "the bundled 2.1.332 doesn't have the 400k default yet",
        ),
    ),
    ("skills/eval-run/references/cli-reference.md", ("runner 0.2.9 is unchanged here",)),
    (
        "skills/eval-ci/references/subscription-and-secrets.md",
        ("team and enterprise get `--web isn't available",),
    ),
    (
        "README.md",
        (
            "release 0.2.9, checked against",
            "in 52 published anthropic articles",
        ),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "snapshot: `c34ea6b`",
            "snapshot: `7b7ce75`",
        ),
    ),
    ("plugin-evals/runner-stale/graders/criteria.md", ("`0.2.9` for the other side",)),
)

#: Regular-expression absences (lane C's `re:` entries).
LANE_ABSENT_RE: tuple[tuple[str, str], ...] = (
    ("skills/eval-create/references/adversarial-cases.md", r"93 ?%"),
    ("skills/eval-simulation/references/fault-injection.md", r"93 ?%"),
    ("skills/agent-design/references/subagent-decisions.md", r"41 ?%"),
    ("skills/agent-design/references/subagent-decisions.md", r"3[–-]10"),
    ("skills/eval-analyze/references/reliability.md", r"three times as large"),
)

#: Files the lanes re-read today; each carries the new footer.
LANE_REREAD = (
    "skills/agent-design/references/subagent-decisions.md",
    "skills/agent-design/references/agent-loop.md",
    "skills/agent-design/references/long-running-harness.md",
    "skills/agent-design/references/context-engineering.md",
    "skills/agent-design/references/memory-design.md",
    "skills/eval-analyze/references/reliability.md",
    "skills/eval-criteria/references/grader-catalog.md",
    "skills/eval-create/references/case-schema.md",
    "skills/eval-create/references/golden-traces.md",
    "skills/agent-create/references/eval-ready-architecture.md",
    "skills/eval-ci/references/workflows.md",
    "skills/eval-simulation/references/fault-injection.md",
    "skills/eval-simulation/references/user-simulation.md",
    # lane B (lane-B-needles.md §1b)
    "skills/agent-debug/references/evidence.md",
    "skills/agent-debug/references/failure-shapes.md",
    "skills/agent-debug/references/session-files.md",
    "skills/agent-debug/references/triage.md",
    "skills/agent-deploy/references/cost-controls.md",
    "skills/agent-deploy/references/hosting-options.md",
    "skills/agent-deploy/references/observability-otel.md",
    "skills/agent-deploy/references/secure-deployment.md",
    "skills/agent-harness/references/context-and-settings.md",
    "skills/agent-harness/references/hooks-catalog.md",
    "skills/agent-harness/references/mcp-patterns.md",
    "skills/agent-harness/references/permission-model.md",
    "skills/agent-harness/references/subagent-design.md",
    "skills/agent-review/references/load-check.md",
    "skills/agent-review/references/model-policy.md",
    "skills/agent-review/references/options-reference.md",
    "skills/agent-review/references/review-checklist.md",
    "skills/agent-sdk/references/capability-map.md",
    "skills/agent-sdk/references/environment.md",
    "skills/agent-sdk/references/glossary.md",
    "skills/agent-sdk/references/layouts.md",
    "skills/agent-sdk/references/sdk-rename-migration.md",
    "skills/eval-ci/references/subscription-and-secrets.md",
    "skills/eval-run/references/cli-reference.md",
    "skills/eval-run/references/cost-estimation.md",
    "skills/eval-run/references/running-in-ci.md",
    "skills/eval-simulation/references/mock-servers.md",
    "skills/eval-simulation/references/personas.md",
)


@pytest.mark.parametrize("relative", LANE_REREAD, ids=[Path(r).stem for r in LANE_REREAD])
def test_lane_files_carry_the_new_re_read_note(relative):
    text = flat(read(relative))
    assert any(note in text for note in (NEW_NOTE, *LATER_REREAD_NOTES)), relative


@pytest.mark.parametrize("relative,needles", LANE_PRESENT, ids=[r for r, _ in LANE_PRESENT])
def test_lane_facts_are_present(relative, needles):
    text = flat(read(relative))
    missing = [
        n
        for n in needles
        if flat(n) not in text
        and not _superseded_2026_12_13(relative, n)
        and not _superseded_2026_12_20(relative, n)
        and n not in SUPERSEDED_2026_12_08.get(relative, ())
    ]
    assert missing == [], f"{relative}: missing {missing}"


@pytest.mark.parametrize("relative,needles", LANE_ABSENT, ids=[r for r, _ in LANE_ABSENT])
def test_lane_stale_wording_is_gone(relative, needles):
    text = flat(read(relative))
    present = [n for n in needles if flat(n) in text]
    assert present == [], f"{relative}: still says {present}"


@pytest.mark.parametrize(
    "relative,pattern", LANE_ABSENT_RE, ids=[f"{Path(r).stem}:{p}" for r, p in LANE_ABSENT_RE]
)
def test_lane_figures_are_absent(relative, pattern):
    assert not re.search(pattern, read(relative)), f"{relative}: matches {pattern}"
