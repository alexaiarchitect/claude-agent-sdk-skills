"""What the 2026-11-28 sync changed in the pins, the version, the models, the hooks, the runner and the articles.

Tests for the twelfth upstream sync: claude-agent-sdk 0.2.189 (0.2.188 on 2026-11-23
and 0.2.189 on 2026-11-25 bump only the bundled CLI, to 2.1.331 and 2.1.332;
`types.py` byte-identical to 0.2.187, so no citation moved), docs re-read at Claude
Code 2.1.332 on 2026-11-28 (54 pages changed, none new), five more Anthropic
articles (51) and release 0.2.8 (dated Sunday 2026-11-22), which changes no runner
code. Written from the plan (`.claude/plans/write-detailed-plan-on-quiet-ladybug.md`),
`.dev/UPSTREAM-DELTA-2026-11-28.md` and `.dev/CONTRACTS.md` §24. The needle tuples
(``LANE_PRESENT``, ``LANE_ABSENT``) are plain data, as in the earlier sync tests.

1. **Pins and version**: 0.2.189 / 2.1.332 / docs 2.1.332, minimum 0.2.140, release
   0.2.8 in every carrier, the venv named for the pin (0.2.187 kept as the fallback).
2. **The surface**: `types.py` is the 0.2.187 file, the line map is the identity
   (CONTRACTS §24.1).
3. **The models**: Opus 4.5, dated and dateless, retires on 2027-01-22 (§24.6).
4. **The hooks**: `PreSkillShellCommand` is a Claude Code settings-only, block-only
   event and never a Python `HookEvent` (§24.2).
5. **The runner**: no code change; the docstring records that a task notification
   may follow a result (§24.4); the CHANGELOG entry.
6. **The 2.1.332 init fixture**: 23 capabilities, `sandbox_enabled`, the uuid still
   echoed (§24.7).
7. **The 51 Anthropic articles**: 47-51 listed, cited with a dated parenthetical
   where the plan puts them.
8. **Lane needles**: stale wording is gone, new facts are present.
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
VENVS = PLUGIN_ROOT.parent / "tmp" / "venvs"

NEW_NOTE = "re-read 2026-11-28 against claude-agent-sdk 0.2.189 / claude code 2.1.332 docs"


#: Needles a later sync superseded: the sentence named a version, date or claim
#: that the 2026-12-05 re-read (claude-agent-sdk 0.2.190 / Claude Code 2.1.337)
#: rewrote. Moved forward on 2026-12-05; `test_sync_2026_12_05.py` pins the new wording.
SUPERSEDED_2026_12_05: dict[str, tuple[str, ...]] = {
    "README.md": (
        "Release 0.2.9, checked against `claude-agent-sdk` 0.2.189",
        "documentation read at Claude Code 2.1.334 (2026-12-01)",
        "52 published Anthropic articles",
    ),
    "THIRD_PARTY_NOTICES.md": (
        "Snapshot: `c34ea6b` (`main` on 2026-12-01",
        "Snapshot: `7b7ce75` (`main` on 2026-12-01 = tag `v2.1.334`",
        "**0.2.189 wheel (bundled CLI 2.1.332)** on 2026-11-28",
    ),
    "plugin-evals/runner-stale/graders/criteria.md": (
        "`0.2.9` for the other side of the mismatch",
    ),
    "skills/agent-deploy/references/hosting-options.md": (
        "The 2.1.332 bundled with the pinned 0.2.189 carries",
    ),
    "skills/agent-deploy/references/secure-deployment.md": (
        "**Claude Code 2.1.331–2.1.332 for a deployment.**",
    ),
    "skills/agent-harness/references/context-and-settings.md": (
        "relayed text should be marked `isSynthetic: true`",
        "again on 2.1.332, 2026-11-28",
    ),
    "skills/agent-harness/references/hooks-catalog.md": (
        "The pinned 0.2.189 (bundled CLI 2.1.332) has all",
    ),
    "skills/agent-harness/references/mcp-patterns.md": (
        "TypeScript diverges, Python doesn't follow (0.2.189)",
        "has no such call at 0.2.189",
    ),
    "skills/agent-harness/references/permission-model.md": (
        "**2.1.331–2.1.332:** PermissionRequest hooks can save",
        "still only announced on 2026-11-28",
    ),
    "skills/agent-review/references/model-policy.md": ("**As of 2026-12-01**",),
    "skills/agent-review/references/options-reference.md": (
        "`claude-agent-sdk` 0.2.189 (`ClaudeAgentOptions`, `types.py:2430-2902`",
        "0.2.188 and 0.2.189 left `types.py` byte-identical",
    ),
    "skills/agent-sdk/SKILL.md": ("`claude-agent-sdk` 0.2.189 with bundled Claude Code 2.1.332",),
    "skills/agent-sdk/references/environment.md": (
        "`claude-agent-sdk` **0.2.189** with its bundled Claude Code **2.1.332**",
        "read at Claude Code **2.1.332**",
    ),
}


#: Needles the 2026-12-13 sync superseded (release 0.2.13: claude-agent-sdk 0.2.193 / Claude
#: Code 2.1.346, six more articles); `test_sync_2026_12_13.py` pins the new wording. Compared
#: flattened and lower-cased.
SUPERSEDED_2026_12_13: dict[str, tuple[str, ...]] = {
    "skills/agent-harness/references/hooks-catalog.md": (
        "a hook log over about 50,000 characters",
    ),
    "skills/agent-harness/references/permission-model.md": (
        "an `Agent(model:*)` rule no longer blocks a follow-up",
    ),
    "skills/agent-harness/references/subagent-design.md": ("`UserMessage` at 0.2.189",),
    "skills/agent-harness/references/mcp-patterns.md": ("task ids up to 1,024 characters work",),
    "skills/agent-deploy/references/secure-deployment.md": (
        "(documented on the env-vars page as of 2026-11-28,",
        "managed `extraKnownMarketplaces` entries auto-update",
    ),
    "skills/agent-deploy/references/cost-controls.md": (
        "It is not on the 0.2.189 `ModelUsage` TypedDict",
    ),
    "skills/agent-debug/references/evidence.md": ("the pinned 0.2.189 bundles 2.1.332",),
    "skills/agent-sdk/references/environment.md": (
        "The natively installed `claude` on the build machine",
    ),
}


def _superseded_2026_12_13(relative: str, needle: str) -> bool:
    entries = SUPERSEDED_2026_12_13.get(relative, ())
    return " ".join(needle.split()).lower() in {" ".join(e.split()).lower() for e in entries}


#: Needles the 2026-12-20 sync superseded (release 0.2.14: claude-agent-sdk 0.2.200 / Claude
#: Code 2.1.353). The references at the 250-line cap were compressed for the new facts and the
#: auto-mode, deferred-call, capability-history and concurrency text was rewritten;
#: `test_sync_2026_12_20.py` pins the new wording. Compared flattened and lower-cased.
SUPERSEDED_2026_12_20: dict[str, tuple[str, ...]] = {
    "skills/agent-harness/references/hooks-catalog.md": (
        "`ask`, `defer` or an `updatedInput` count as deny",
        '`Unknown hook event "PreSkillShellCommand" was ignored`',
        "a `WorktreeCreate` timeout fails the creation either way",
        "whose key is `onFailure`, not the SDK's `on_failure`",
        "Agent SDK hook callbacks too",
    ),
    "skills/agent-harness/references/permission-model.md": (
        "`Read(*)` adds nothing to Read's default",
        "headless `-p` and the Agent SDK as starting",
    ),
    "skills/agent-harness/references/mcp-patterns.md": (
        "Claude Code 2.1.331+ per the docs, 2.1.332 in",
        "rules out the Agent SDK, `claude -p`, cloud",
    ),
    "skills/agent-harness/references/context-and-settings.md": (
        "`CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION=1` (2.1.331",
    ),
    "skills/agent-sdk/references/environment.md": (
        "**0.2.188 and 0.2.189** (2026-11-23 and 2026-11-25)",
        "**2.1.332 sends 23**",
        "`sandbox_enabled: false` (32 keys with a uuid prompt)",
        "Python's `set_permission_mode()` still returns `None`",
    ),
}


def _superseded_2026_12_20(relative: str, needle: str) -> bool:
    entries = SUPERSEDED_2026_12_20.get(relative, ())
    return " ".join(needle.split()).lower() in {" ".join(e.split()).lower() for e in entries}


def flat(text: str) -> str:
    return " ".join(text.split()).lower()


def read(relative: str) -> str:
    return (PLUGIN_ROOT / relative).read_text(encoding="utf-8")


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


# -- 1. pins and version ----------------------------------------------------------


def test_the_pins_moved_to_0_2_189_and_2_1_332():
    # Moved forward on 2026-12-01 (docs read at 2.1.334, pins unchanged, release 0.2.9).
    import agent_sdk_skills as plugin

    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert (plugin.SDK_TARGET, plugin.CLI_BUNDLED_WITH_TARGET) == ("0.2.200", "2.1.353")
    assert plugin.DOCS_READ_AT_CLI == "2.1.353"
    assert plugin.SDK_MIN_SUPPORTED == "0.2.140", "the minimum does not move with the pin"
    assert 'DOCS_READ_AT_CLI = "2.1.353"' in read("runner/agent_sdk_evals/__init__.py")
    assert _runner().DOCS_READ_AT_CLI == "2.1.353"


def test_the_docs_re_read_is_dated_next_to_the_constant():
    note = "docs re-read 2026-11-28 (54 pages changed, 0 new), cli 2.1.332"
    assert note in flat(read("lib/agent_sdk_skills/__init__.py"))
    assert note in flat(read("runner/agent_sdk_evals/__init__.py"))


def test_the_library_records_the_cli_only_releases():
    for relative in ("lib/agent_sdk_skills/__init__.py", "runner/agent_sdk_evals/__init__.py"):
        text = flat(read(relative))
        assert (
            "0.2.188 (2026-11-23) and 0.2.189 (2026-11-25)" in text
            or "0.2.188 on 2026-11-23 and 0.2.189 on 2026-11-25" in text
        ), relative
        assert "2.1.331/2.1.332" in text and "checked 2026-11-28" in text, relative
        assert "identical to 0.2.187" in text, relative
    lib = flat(read("lib/agent_sdk_skills/__init__.py"))
    assert "the line map is the identity" in lib and "no citation is renumbered" in lib
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert "claude-agent-sdk 0.2.200, 52 fields" in lib, "the OPTION_NAMES comment"


def test_the_release_is_0_2_8_everywhere_lane_a_owns():
    # Moved forward on 2026-12-01 (docs read at 2.1.334, pins unchanged, release 0.2.9).
    import agent_sdk_skills as plugin

    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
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


def test_the_fixtures_carry_0_2_8_and_the_new_pins():
    """Synthetic fixtures follow the pin; the measured `init_2_1_3xx` traces are history."""
    # Moved forward on 2026-12-01 (docs read at 2.1.334, pins unchanged, release 0.2.9).
    for aggregate in (PLUGIN_ROOT / "tests" / "fixtures" / "results").glob("*/aggregate.json"):
        payload = json.loads(aggregate.read_text(encoding="utf-8"))
        assert (payload["runner_version"], payload["sdk_version"], payload["cli_version"]) == (
            # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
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


def test_the_stubs_report_the_new_pins():
    stub = read("tests/fixtures/stubs/claude_agent_sdk/__init__.py")
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert '__version__ = "0.2.200"' in stub and '__cli_version__ = "2.1.353"' in stub
    assert "0.2.189 / 2.1.332\non 2026-11-28, whose `types.py` is byte-identical to 0.2.187" in stub
    assert '__cli_version__ = "2.1.353"' in read(
        "tests/fixtures/stubs/claude_agent_sdk/_cli_version.py"
    )
    fake = read("tests/fixtures/bin/fake_sdk.py")
    assert '"FAKE_SDK_VERSION", "0.2.200"' in fake and '"FAKE_SDK_CLI_VERSION", "2.1.353"' in fake


def test_the_sdk_venv_and_the_live_command_name_the_pin():
    conftest = read("tests/conftest.py")
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert 'SDK_VENV_NAME = "casdk-venv-0.2.200"' in conftest
    assert 'SDK_VENV_FALLBACK = "casdk-venv-0.2.193"' in conftest, (
        "the previous pin stays a fallback"
    )
    live = read("tests/runner/test_live.py")
    assert "casdk-venv-0.2.200/bin/python" in live and "casdk-venv-0.2.187/bin/python" not in live
    assert "2.1.332\n    # (2026-11-28)" in live, "the echo is measured on the new CLI"


def test_the_surface_test_measured_the_new_pin():
    text = read("tests/lib/test_sdk_surface_live.py")
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert 'MEASURED_SDK = "0.2.200"' in text and 'MEASURED_CLI = "2.1.353"' in text
    assert "Re-run 2026-11-28 against 0.2.189" in text
    assert "the 2.1.332 `init` carries 23 capabilities" in flat(text)
    # The lines did not move: the 0.2.187 anchors stand. Moved forward on 2026-12-20 (the
    # 0.2.200 numbers).
    assert '"PermissionUpdate": (148, "class PermissionUpdate:")' in text
    assert '"ClaudeAgentOptions": (2601, "class ClaudeAgentOptions:")' in text
    assert '"client_app": (3126, "client_app: str | None = None")' in text


def test_the_runner_stale_rubric_names_0_2_8():  # awaits lane B
    # Moved forward on 2026-12-01 (docs read at 2.1.334, pins unchanged, release 0.2.9).
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert "0.2.14" in read("plugin-evals/runner-stale/graders/criteria.md")


def test_the_source_labels_name_the_new_wheel():
    assert (
        read("lib/agent_sdk_skills/evalcase.py").count(
            '_SRC_OPTIONS = "claude_agent_sdk types.py:2601 ClaudeAgentOptions (0.2.200) (52 fields)"'
        )
        == 1
    )
    for relative in ("lib/agent_sdk_skills/budget.py", "lib/agent_sdk_skills/graders.py"):
        # `_SRC_RESULT` keeps its 0.2.187 label: the line is the same in 0.2.189 (plan §2a).
        assert "types.py:1962 ResultMessage (0.2.200)" in read(relative), relative
    for relative in (
        "skills/agent-review/scripts/_checks.py",
        "skills/agent-review/scripts/lint_agent.py",
        "skills/agent-harness/scripts/lint_harness.py",
    ):
        text = read(relative)
        assert (
            # Moved forward on 2026-12-05: the labels name the 0.2.190 wheel.
            "claude-agent-sdk 0.2.200 types.py" in text
            and "claude-agent-sdk 0.2.187 types.py" not in text
        ), relative


# -- 2. the surface: the identity map ----------------------------------------------


def _types_py(version: str) -> Path:
    return (
        VENVS
        / f"casdk-venv-{version}"
        / "lib"
        / "python3.12"
        / "site-packages"
        / "claude_agent_sdk"
        / "types.py"
    )


def test_types_py_is_byte_identical_to_0_2_187_where_both_wheels_are_installed():
    new, old = _types_py("0.2.189"), _types_py("0.2.187")
    if not (new.is_file() and old.is_file()):
        pytest.skip("the 0.2.187 and 0.2.189 venvs are not both installed")
    assert new.read_bytes() == old.read_bytes()
    assert len(new.read_text(encoding="utf-8").splitlines()) == 3024


def test_no_shift_function_joins_the_renumbering_chain():
    s174 = _load("tests/skills/test_sync_0_2_174.py", "sync_0_2_174_for_11_28")
    assert s174.SHIFT_0_2_189_IS_IDENTITY is True
    # Moved forward on 2026-12-05, 2026-12-13 and 2026-12-20: 0.2.190, 0.2.193 and 0.2.200
    # added shifts after 0.2.187's, none for 0.2.189.
    assert s174.LATER_SHIFTS[-4] is s174.shift_0_2_187
    assert s174.LATER_SHIFTS[-3] is s174.shift_0_2_190
    assert s174.LATER_SHIFTS[-2] is s174.shift_0_2_193
    assert s174.LATER_SHIFTS[-1] is s174.shift_0_2_200
    assert s174.CLASS_END == {2786: 3142}
    assert "assert len(lines) == 3274" in read("tests/skills/test_sync_2026_11_04.py")


def test_the_option_names_are_unchanged():
    import agent_sdk_skills as plugin

    # Unchanged at this sync (50, ending in `client_app`); moved forward on 2026-12-20:
    # 0.2.194 added two options, `ask_when_auto_mode_cannot_check` last.
    assert len(plugin.OPTION_NAMES) == 52 and plugin.OPTION_NAMES[-2] == "client_app"
    assert len(plugin.PYTHON_HOOK_EVENTS) == 10 and len(plugin.PERMISSION_MODES) == 6
    assert tuple(_runner().OPTION_NAMES) == tuple(plugin.OPTION_NAMES)


# -- 3. the models -----------------------------------------------------------------

OPUS_4_5 = ("claude-opus-4-5-20251101", "claude-opus-4-5")


def test_opus_4_5_retires_on_2027_01_22_in_every_copy():
    import agent_sdk_skills as plugin
    from agent_sdk_skills.env import classify_model_id, model_retirement_date

    runner = _runner()
    for copy in (plugin.DEPRECATED_MODELS, runner.DEPRECATED_MODELS):
        assert all(copy[model] == "2027-01-22" for model in OPUS_4_5), copy
        # Moved forward on 2026-12-01: Sonnet 4.5 retired on 2026-11-30 and left this list.
        assert "claude-sonnet-4-5" not in copy, "Sonnet 4.5 is retired"
    assert dict(runner.DEPRECATED_MODELS) == dict(plugin.DEPRECATED_MODELS)
    for model in OPUS_4_5:
        assert classify_model_id(model) == "deprecated"
        assert model_retirement_date(model) == "2027-01-22"
        assert model not in plugin.ALIAS_MODELS
    assert "claude-opus-5-5" in plugin.CURRENT_MODELS, "the replacement"
    checks = read("skills/agent-review/scripts/_checks.py")
    assert (
        '("claude-opus-4-5-20251101", "2027-01-22"),\n        ("claude-opus-4-5", "2027-01-22"),'
        in checks
    )


def test_the_retiring_list_keeps_the_dated_id_with_the_new_comment():
    """The "past or within 60 days" rule: 2027-01-22 is 55 days after 2026-11-28."""
    import agent_sdk_skills as plugin

    assert "claude-opus-4-5-20251101" in plugin.RETIRING_MODELS
    assert tuple(_runner().RETIRING_MODELS) == tuple(plugin.RETIRING_MODELS)
    for relative in ("lib/agent_sdk_skills/__init__.py", "runner/agent_sdk_evals/__init__.py"):
        text = read(relative)
        assert "retires 2027-01-22 (deprecated 2026-11-23), within 60 days of 2026-11-28" in text, (
            relative
        )
        assert "replacement claude-opus-5-5" in text, relative


def test_no_code_says_opus_4_5_retires_not_sooner_than_2026_11_24():
    offenders = []
    for root in ("lib", "runner", "skills"):
        for path in (PLUGIN_ROOT / root).rglob("*.py"):
            if "not sooner than 2026-11-24" in path.read_text(encoding="utf-8"):
                offenders.append(str(path.relative_to(PLUGIN_ROOT)))
    assert offenders == []


# -- 4. the hooks ------------------------------------------------------------------


def test_pre_skill_shell_command_is_not_a_python_hook_event():
    import agent_sdk_skills as plugin

    assert "PreSkillShellCommand" not in plugin.PYTHON_HOOK_EVENTS
    assert "PreSkillShellCommand" not in _runner().__dict__.get("PYTHON_HOOK_EVENTS", ())


def test_hok020_names_pre_skill_shell_command_as_settings_only():
    text = flat(read("skills/agent-review/scripts/_checks.py"))
    assert "settings_only_hook_events" in text
    assert "preskillshellcommand is a claude code 2.1.332+ settings-file hook event" in text
    assert "can only block it" in text


def test_the_hooks_catalog_documents_pre_skill_shell_command():  # awaits lane B
    text = read("skills/agent-harness/references/hooks-catalog.md")
    assert "PreSkillShellCommand" in text
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if "PreSkillShellCommand" in p]
    joined = flat(" ".join(paragraphs))
    assert "2.1.332" in joined and "block" in joined
    assert "settings" in joined, "a settings-file event"


def test_no_skill_file_registers_pre_skill_shell_command_in_python_hooks():  # awaits lanes B/C
    pattern = re.compile(r"""["']PreSkillShellCommand["']\s*:\s*\[\s*HookMatcher""")
    offenders = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in SKILLS.rglob("*")
        if p.is_file()
        and p.suffix in (".md", ".py")
        and pattern.search(p.read_text(encoding="utf-8"))
    ]
    assert offenders == []


# -- 5. the runner -----------------------------------------------------------------


def test_the_schema_is_unchanged():
    _runner()
    from agent_sdk_evals import SCHEMA_AGGREGATE, SCHEMA_RESULT

    assert SCHEMA_RESULT == "agent-sdk-skills.result/1"
    assert SCHEMA_AGGREGATE == "agent-sdk-skills.aggregate/1"


def test_the_session_docstring_says_a_result_need_not_be_last():
    _runner()
    from agent_sdk_evals import session

    doc = flat(session.__doc__)
    assert "headless docs read 2026-11-28 (claude code 2.1.332)" in doc
    assert "task notification may arrive after it and open a further turn" in doc
    assert "runner 0.2.8 changes no code for this" in doc
    assert "`max_foreign_results`" in doc and session.MAX_FOREIGN_RESULTS == 3
    assert "and 2.1.332 (bundled with 0.2.189), echo a dict prompt's `uuid`" in doc
    # `:1990-2009` on 0.2.193 (2026-12-13); `:2001-2021` on 0.2.200 (2026-12-20).
    assert "types.py:2001-2021` on 0.2.200" in doc


def test_the_capture_comment_counts_the_2_1_332_init():
    capture = flat(read("runner/agent_sdk_evals/capture.py"))
    assert "22 on 2.1.330, 23 on 2.1.332" in capture
    assert "`sandbox_enabled` (2.1.332)" in capture


def test_the_changelog_records_the_release():
    text = read("runner/agent_sdk_evals/CHANGELOG.md")
    assert "## 0.2.8 — 2026-11-22" in text
    assert text.index("## 0.2.8 — 2026-11-22") < text.index("## 0.2.7 — 2026-11-21")
    section = flat(text.split("## 0.2.8 — 2026-11-22", 1)[1].split("## 0.2.7", 1)[0])
    for needle in (
        "0.2.189",
        "2.1.332",
        "0.2.188 (2026-11-23)",
        "0.2.189 (2026-11-25)",
        "byte-identical to 0.2.187",
        "identity",
        "v0.2.187...v0.2.189",
        "**no runner code changed**",
        "23 `capabilities`",
        "`mcp_call_soft_error_result_v1`",
        "`sandbox_enabled`",
        "`mcptaskcheck`",
        "`web-fetch`",
        "task notification",
        "`max_foreign_results`",
        "`preskillshellcommand` (2.1.332)",
        "only decision is to block",
        "`hok020`",
        "not available in the agent sdk or `claude -p`",
        '`subtype="permission_denied"`',
        '`"workingdir"`',
        "`permission_denials`",
        "`filecheckpointing: false`",
        "`--bare`",
        "2027-01-22",
        "`claude-opus-4-5`",
        "`claude-opus-5-5`",
        "`issynthetic: true`",
        "`claude_code_max_retries`",
        "15",
        "`gen_ai.usage.*`",
        "`model_usage_since_last_result`",
        "fallback to billed classifier requests is still only announced",
        'docs_read_at_cli = "2.1.332"',
    ):
        assert needle in section, needle


# -- 6. the 2.1.332 init fixture (CONTRACTS §24.7) -----------------------------------


def _lines(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def test_the_2_1_332_init_fixture_pair_exists_and_is_scrubbed():
    for name in ("init_2_1_332.script.jsonl", "init_2_1_332.trace.jsonl"):
        text = (TRACES / name).read_text(encoding="utf-8")
        assert "sk-ant" not in text and "/Users/" not in text and "/private/var" not in text, name
        assert "/private/tmp" not in text, name


def test_the_2_1_332_init_has_twenty_three_capabilities():
    init = _lines(TRACES / "init_2_1_332.script.jsonl")[0]
    assert (init["__class__"], init["subtype"]) == ("SystemMessage", "init")
    data = init["data"]
    capabilities = data["capabilities"]
    assert len(capabilities) == len(set(capabilities)) == 23
    assert data["claude_code_version"] == "2.1.332"
    assert data["sandbox_enabled"] is False, "the new undeclared key, as measured"
    older = _lines(TRACES / "init_2_1_330.script.jsonl")[0]["data"]
    assert set(capabilities) - set(older["capabilities"]) == {"mcp_call_soft_error_result_v1"}
    assert set(older["capabilities"]) <= set(capabilities)
    assert set(data) - set(older) == {"sandbox_enabled"} and set(older) <= set(data)
    assert "WebFetch" not in data["tools"] and "McpTaskCheck" in data["tools"]
    assert "WebFetch" in older["tools"]
    assert "web-fetch" in data["agents"] and "web-fetch" not in older["agents"]
    trace_init = [e for e in _lines(TRACES / "init_2_1_332.trace.jsonl") if e["type"] == "init"][0]
    assert trace_init["cli_version"] == "2.1.332" and trace_init["capabilities"] == capabilities
    assert "sandbox_enabled" not in trace_init


def test_the_2_1_332_result_echoes_the_uuid_the_user_event_carries():
    trace = _lines(TRACES / "init_2_1_332.trace.jsonl")
    assert [e["type"] for e in trace] == ["user", "init", "assistant_text", "result"]
    user, result = trace[0], trace[-1]
    assert user["uuid"] == "0000000000004000a000000000000332"
    assert result["user_message_uuid"] == user["uuid"]
    assert result["user_message_uuids"] == [user["uuid"]]
    assert trace[0]["t"].startswith("2026-11-28T12:00:00")


def test_the_fixture_is_registered_and_the_tests_read_it():
    readme = flat(read("tests/fixtures/README.md"))
    assert (
        "`traces/init_2_1_332.*`" in readme
        and "11, 13, 14, 15, 19, 20, 22, 23 and 25 `capabilities`" in readme  # 25 from 2026-12-05
    )
    assert "**`traces/init_2_1_332.script.jsonl`**" in readme
    assert "init_2_1_332" in read("tests/runner/test_runner_capture.py")
    assert "init_2_1_332" in read("tests/lib/test_trace.py")


# -- 7. the 51 articles ------------------------------------------------------------

ARTICLES_47_51 = {
    47: (
        "https://www.anthropic.com/research/migrating-api-to-rust",
        "Migrating our Messages API to Rust",
        "2026-11-25",
    ),
    48: (
        "https://claude.com/resources/articles/building-always-on-agents",
        "Building always-on agents",
        "2026-11-13",
    ),
    49: (
        "https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents",
        "The enterprise guide to securing coding agents",
        "2026-11-23",
    ),
    50: (
        "https://claude.dev/blog/the-work-after-you-open-a-pr/",
        "A practical guide to shipping with Claude Code",
        "2026-11-24",
    ),
    51: (
        "https://claude.com/resources/articles/skills-over-mcp-tasks-and-more",
        "MCP servers can now ship skills, run tasks, and more with Claude",
        "2026-11-24",
    ),
}

#: Where the plan puts each article (plan §2b/§2c and the article table).
LANDS_IN = (
    (47, "skills/eval-criteria/references/grader-catalog.md"),
    (47, "skills/agent-design/references/agent-loop.md"),
    (48, "skills/agent-design/references/long-running-harness.md"),
    (48, "skills/agent-design/references/memory-design.md"),
    (49, "skills/agent-deploy/references/secure-deployment.md"),
    (49, "skills/eval-create/references/adversarial-cases.md"),
    (50, "skills/eval-ci/references/workflows.md"),
    (51, "skills/agent-harness/references/mcp-patterns.md"),
)


def _articles_1_46():
    s21 = _load("tests/skills/test_sync_2026_11_21.py", "sync_2026_11_21_for_11_28")
    return s21._articles_1_45() + (s21.ARTICLE_46,)


def test_there_are_fifty_one_distinct_articles():
    new = tuple(url for url, _, _ in ARTICLES_47_51.values())
    assert len(set(_articles_1_46())) == 46
    assert not set(new) & set(_articles_1_46()), "47-51 are new"
    assert len(set(_articles_1_46() + new)) == 51
    assert ARTICLES_47_51[50][0].endswith("/"), "written as its canonical"


def test_third_party_notices_lists_all_fifty_one():  # awaits lane B
    notices = read("THIRD_PARTY_NOTICES.md")
    every = _articles_1_46() + tuple(url for url, _, _ in ARTICLES_47_51.values())
    assert [u for u in every if u not in notices] == []
    hygiene = _load("tests/test_plugin_hygiene.py", "plugin_hygiene_2026_11_28")
    distinct = {m.group(0).rstrip(".,;:/>") for m in hygiene.ARTICLE_URL.finditer(notices)}
    assert len({u.rstrip("/") for u in every} & distinct) == 51
    for _, _, date in ARTICLES_47_51.values():
        assert date in notices, date


@pytest.mark.parametrize(
    "number,relative", LANDS_IN, ids=[f"{n}-{Path(r).stem}" for n, r in LANDS_IN]
)
def test_each_article_lands_where_the_plan_puts_it(number, relative):  # awaits lanes B/C
    url, title, date = ARTICLES_47_51[number]
    text = flat(read(relative))
    assert url.lower() in text, f"{relative}: #{number} not cited"
    following = re.compile(
        re.escape(url.lower()) + r">?\)?\s*\(\s*\"" + re.escape(flat(title)) + r"\",\s*" + date
    )
    assert following.search(text), f"{relative}: {url} not followed by its title and {date}"


@pytest.mark.parametrize("number", sorted(ARTICLES_47_51))
def test_each_new_article_is_dated_wherever_it_is_cited(number):  # awaits lanes B/C
    url, _, date = ARTICLES_47_51[number]
    citing = [p for p in skill_docs() if url in p.read_text(encoding="utf-8")]
    assert citing, f"#{number} is cited nowhere"
    undated = [
        str(p.relative_to(PLUGIN_ROOT)) for p in citing if date not in p.read_text(encoding="utf-8")
    ]
    assert undated == [], f"{url} without {date} in {undated}"


#: How each lane C file frames the article it cites (lane-C-needles.md §1): Anthropic
#: practice or guidance, never SDK behaviour.
FRAMING = {
    47: ("no agent sdk mention", "engineering practice"),
    48: ("no agent sdk mention", "architecture guidance"),
    50: ("claude code team's practice",),
}
LANE_C_CITING = {
    47: (
        "skills/eval-criteria/references/grader-catalog.md",
        "skills/agent-design/references/agent-loop.md",
        "skills/agent-design/references/memory-design.md",
        "skills/agent-design/references/subagent-decisions.md",
        "skills/eval-analyze/references/reliability.md",
    ),
    48: (
        "skills/agent-design/references/long-running-harness.md",
        "skills/agent-design/references/memory-design.md",
        "skills/eval-criteria/references/budgets-and-efficiency.md",
    ),
    50: (
        "skills/eval-ci/references/workflows.md",
        "skills/eval-analyze/references/reliability.md",
        "skills/agent-design/references/agent-loop.md",
    ),
}


@pytest.mark.parametrize("number", sorted(LANE_C_CITING))
def test_lane_c_frames_each_article_as_practice(number):
    url, title, date = ARTICLES_47_51[number]
    for relative in LANE_C_CITING[number]:
        text = flat(read(relative))
        following = re.compile(
            re.escape(url.lower()) + r">?\)?\s*\(\s*\"" + re.escape(flat(title)) + r"\",\s*" + date
        )
        assert following.search(text), f"{relative}: #{number} without its dated parenthetical"
        missing = [phrase for phrase in FRAMING[number] if phrase not in text]
        assert missing == [], f"{relative}: #{number} framing {missing}"
    assert "security guidance for claude code" in flat(
        read("skills/eval-create/references/adversarial-cases.md")
    )
    assert "methods only" in flat(read("skills/eval-ci/references/workflows.md"))


def test_mcp_skills_carry_the_not_in_the_agent_sdk_clause():  # awaits lane B
    """CONTRACTS §24.5: every MCP-skills sentence says the SDK and `-p` lack them; at
    least mcp-patterns.md must say it next to article 51."""
    text = flat(read("skills/agent-harness/references/mcp-patterns.md"))
    assert ARTICLES_47_51[51][0] in text
    assert re.search(
        r"(not supported|unsupported|don't support|doesn't support|aren't supported|not available)"
        r"[^.]{0,200}agent sdk|agent sdk[^.]{0,200}(not supported|unsupported|don't support"
        r"|doesn't support|aren't supported|not available)",
        text,
    )


def test_the_readme_states_the_new_pins_and_read_date():  # awaits lane B
    text = flat(read("README.md"))
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert "0.2.200" in text and "2.1.353" in text and "2026-12-20" in text
    assert "82 published anthropic articles" in text


# -- 8. lane needles --------------------------------------------------------------


def _sentences_matching(pattern: str):
    """(file, sentence) for every sentence of a skill `.md` file (and the README) that matches."""
    rx = re.compile(pattern)
    found = []
    for path in sorted(SKILLS.rglob("*.md")) + [PLUGIN_ROOT / "README.md"]:
        for sentence in re.split(r"(?<=[.!?])\s+", flat(path.read_text(encoding="utf-8"))):
            if rx.search(sentence):
                found.append((str(path.relative_to(PLUGIN_ROOT)), sentence[:200]))
    return found


def test_no_file_says_opus_4_5_retires_not_sooner_than_2026_11_24():  # awaits lane B
    assert _sentences_matching(r"retirement not sooner than 2026-11-24") == []
    assert [s for s in _sentences_matching(r"not sooner than 2026-11-24") if "opus" in s[1]] == []


def test_the_head_start_variable_is_no_longer_changelog_only():  # awaits lane B
    assert _sentences_matching(r"changelog only; no docs page names it") == []


def test_mcp_tasks_are_not_called_a_public_beta():  # awaits lane B
    """The docs dropped "public beta" for MCP tasks; MCP *skills* are still a public beta
    (mcp-patterns, glossary), so only a sentence about tasks and not skills counts."""
    offenders = [
        (f, s)
        for f, s in _sentences_matching(r"public beta")
        if re.search(r"\btasks?\b", s) and "skill" not in s
    ]
    assert offenders == []


def test_isolated_worktrees_are_not_promised_automatic_cleanup():  # awaits lane B
    offenders = [
        (f, s)
        for f, s in _sentences_matching(r"automatically cleaned up")
        if "worktree" in s or "isolation" in s
    ]
    assert offenders == []


def test_the_cost_command_label_is_not_total_cost():  # awaits lane B
    offenders = [
        (f, s)
        for f, s in _sentences_matching(r"total cost")
        if "/cost" in s and "estimated cost" not in s
    ]
    assert offenders == []


def test_frontmatter_stop_hooks_are_not_said_to_be_converted():  # awaits lane B
    assert _sentences_matching(r"stop hooks in frontmatter are automatically converted") == []


LANE_PRESENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    # from .dev/lanes/2026-11-28/lane-{B,C}-needles.md; each greps (flattened, lower-cased).
    # lane B (present)
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "settings-only and block-only (Claude Code 2.1.332)",
            "It is **not a Python `HookEvent`**",
            "`ask`, `defer` or an `updatedInput` count as deny",
            '`Unknown hook event "PreSkillShellCommand" was ignored`',
            "exit 2 is no decision on this event",
            "a `WorktreeCreate` timeout fails the creation either way",
            "must return `hookSpecificOutput.worktreePath`",
            "only managed-settings hooks run, so match `WebFetch`",
            "`retry: true` lets Claude repeat",
            "a hook log over about 50,000 characters",
            "The pinned 0.2.189 (bundled CLI 2.1.332) has all",
            "## Claude Code changes that reach hook authors",
            "whose key is `onFailure`, not the SDK's `on_failure`",
            "Agent SDK hook callbacks too",
        ),
    ),
    (
        "skills/agent-harness/references/permission-model.md",
        (
            "**`Edit(*)` stops at the working directories**",
            "`Read(*)` adds nothing to Read's default",
            '"Most calls" that allow rules or a `PreToolUse`',
            "A Claude in Chrome action an allow rule",
            "measured on 2.1.332 (2026-11-28): no prompt, no hang",
            "but you haven't granted it yet.`",
            "`ResultMessage.permission_denials` lists the call",
            "headless `-p` and the Agent SDK as starting",
            "a broad top-level allow rule reaches every delegate",
            "**2.1.331–2.1.332:** PermissionRequest hooks can save",
            "an `Agent(model:*)` rule no longer blocks a follow-up",
            "still only announced on 2026-11-28",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            "**The built-in `web-fetch` subagent**",
            "have no `WebFetch` tool of their own",
            "starts in `dontAsk` when `WebFetch(domain:…)` allow rules",
            "still lets a subagent change files through Bash",
            "inline `mcpServers` disconnect when the last agent",
            "Bedrock subagents fall back to the model's own",
            "woke a coordinator only for new kinds of",
            "`UserMessage` at 0.2.189",
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        (
            "**Skills from MCP servers are not supported in",
            "Claude Code 2.1.331+ per the docs, 2.1.332 in",
            "rules out the Agent SDK, `claude -p`, cloud",
            "connectors rank above plugin-provided servers",
            "outside the cloud Claude Code clamps it to",
            "1000–30000 in cloud sessions",
            "no longer calls tasks a beta",
            "`-p` and SDK sessions still cancel a task",
            "TypeScript diverges, Python doesn't follow (0.2.189)",
            "has no such call at 0.2.189",
            "task ids up to 1,024 characters work",
        ),
    ),
    (
        "skills/agent-harness/references/context-and-settings.md",
        (
            "managed policy and `~/.claude.json` are still read",
            "`fileCheckpointing` in settings is ignored unless managed settings",
            "the max-turns count starts over",
            "a task notification can follow a result and",
            "`--bare` skips even the SDK's own hook callbacks",
            '"When Claude runs the skill, the session keeps',
            "`/export <file>` names can't already exist",
            "`CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION=1` (2.1.331",
            "relayed text should be marked `isSynthetic: true`",
            "again on 2.1.332, 2026-11-28",
        ),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "`claude-agent-sdk` 0.2.189 (`ClaudeAgentOptions`, `types.py:2430-2902`",
            "0.2.188 and 0.2.189 left `types.py` byte-identical",
            "CLI 2.1.332 sends 23 (`mcp_call_soft_error_result_v1` added",
            "`sandbox_enabled` on 2.1.332",
            "**Without it** (and without `--permission-prompt-tool`)",
            "keeps the parent's groups and environment, `HOME` included",
            "**Monitor** adds `keptInSandboxByCheck`",
            "`PreSkillShellCommand` (2.1.332) is a settings-file event",
            "which then keeps checkpointing off whatever this says",
        ),
    ),
    (
        "skills/agent-review/references/model-policy.md",
        (
            "**As of 2026-12-01**",
            "`claude-opus-4-5-20251101`, `claude-opus-4-5`",
            "**deprecated 2026-11-23, retires 2027-01-22**",
            "replacement `claude-opus-5-5` → `deprecated`",
            "the Messages API answers 404 `not_found_error`",
            "before 2.1.332 the `sonnet` alias (and Foundry's default)",
            "`CLAUDE_CODE_MAX_RETRIES` is capped at 15",
            '"An alias resolves to a default model that',
            "an SDK app must answer before the `dialogExpiry`",
        ),
    ),
    (
        "skills/agent-review/references/review-checklist.md",
        (
            "an allow rule broad enough to run arbitrary",
            "require human approval — in the SDK a",
            "retire **2027-01-22**",
        ),
    ),
    (
        "skills/agent-review/references/load-check.md",
        ("the **0.2.189** wheel bundles **2.1.332** and PATH `claude`",),
    ),
    (
        "skills/agent-deploy/references/secure-deployment.md",
        (
            "**Practise least agency**",
            "on one domain (allow github.com",
            "DNS is a second way out that HTTP",
            "a leaked token skips egress filtering altogether",
            "(documented on the env-vars page as of 2026-11-28,",
            "**Claude Code 2.1.331–2.1.332 for a deployment.**",
            "`--restricted` still lets flag-passed hooks, plugins and MCP",
            "managed `extraKnownMarketplaces` entries auto-update",
            "send data to any allowed domain",
        ),
    ),
    (
        "skills/agent-deploy/references/hosting-options.md",
        (
            "give each tenant its own store location",
            "Anthropic's always-on guide (Hu, 2026-11-13)",
            "The 2.1.332 bundled with the pinned 0.2.189 carries",
            "`claude auth login` exits 1 when it can't",
            "`awsCredentialExport` gives up after 10 minutes",
        ),
    ),
    (
        "skills/agent-deploy/references/cost-controls.md",
        (
            "`/cost` line now says `Estimated cost`",
            "`ephemeral_5m_input_tokens` and `ephemeral_1h_input_tokens`",
            "`CLAUDE_CODE_MAX_RETRIES` is capped at 15, and the watchdog",
            "costs bytes, not tokens",
            "It is not on the 0.2.189 `ModelUsage` TypedDict",
        ),
    ),
    (
        "skills/agent-deploy/references/observability-otel.md",
        (
            "`gen_ai.usage.*`, `gen_ai.response.model`, `gen_ai.operation.name`",
            "already counts what the cache read and wrote",
            "`OTEL_LOG_ASSISTANT_RESPONSES=1` keeps such text",
            "report `claude-code-desktop` from 2.1.332, changelog only",
            "covers Code Mode code too",
        ),
    ),
    (
        "skills/agent-debug/references/failure-shapes.md",
        (
            "**Denied with nobody to ask** (measured on 2.1.332,",
            "`Auto mode fell back to billed classifier requests`",
            "`Claude stopped here because <model> now requires usage",
            "`Your organization's policy could not be read, so",
            "`[not run: blocked by hook: <reason>]`",
            "`The server's response is not a valid MCP",
            "`did not load, so nothing in them is",
            "`adds nothing to <tool>'s default`",
            "`Kept N files created since then, because a",
            "ending `the temp disk is full`",
            "find each result by `type` and uuid, never",
            "`claude auth login` exits 1 when it can't",
        ),
    ),
    (
        "skills/agent-debug/references/evidence.md",
        (
            "the pinned 0.2.189 bundles 2.1.332",
            "the last line need not be the answer",
        ),
    ),
    (
        "skills/agent-debug/references/triage.md",
        (
            'see "Denied with nobody to ask" in `failure-shapes.md`',
            "`CLAUDE_CODE_MAX_RETRIES` caps at 15",
        ),
    ),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "`claude-agent-sdk` **0.2.189** with its bundled Claude Code **2.1.332**",
            "read at Claude Code **2.1.332**",
            "The natively installed `claude` on the build machine",
            "**0.2.188 and 0.2.189** (2026-11-23 and 2026-11-25)",
            "**2.1.332 sends 23**",
            "`sandbox_enabled: false` (32 keys with a uuid prompt)",
            "**New on 2026-11-28**",
            "`CLAUDE_CODE_DISABLE_SHIP=1` (2.1.331)",
            "`VERTEX_REGION_CLAUDE_5_5_SONNET`",
            "can end `oat02-` as well as `oat01-`",
            "`CLAUDE_CODE_SYNC_SKILLS` is not new",
            "Python's `set_permission_mode()` still returns `None`",
        ),
    ),
    (
        "skills/agent-sdk/references/glossary.md",
        (
            "- **PreSkillShellCommand** —",
            "- **MCP skill** —",
            "- **Web-fetch subagent** —",
            "- **Always-on agent, inbox** —",
            "- **Fingerprint (diff)** —",
        ),
    ),
    (
        "skills/agent-sdk/references/capability-map.md",
        (
            "Plugin 0.2.8 follows SDK 0.2.189",
            "documented since 2026-11-28",
        ),
    ),
    ("skills/agent-sdk/SKILL.md", ("`claude-agent-sdk` 0.2.189 with bundled Claude Code 2.1.332",)),
    (
        "skills/eval-run/references/replay.md",
        (
            "## Comparing two harness versions",
            "feed that one recorded output into both versions",
        ),
    ),
    (
        "skills/eval-run/references/running-in-ci.md",
        (
            "finds each `result` by `type` (and uuid), never",
            "Agent SDK hook callbacks as well as settings",
        ),
    ),
    (
        "skills/eval-run/references/cost-estimation.md",
        (
            "The runner 0.2.8 drain",
            "`/cost` line now reads `Estimated cost`",
        ),
    ),
    ("skills/eval-run/references/cli-reference.md", ("`dontAsk` changes what is deliberate",)),
    (
        "skills/eval-ci/references/subscription-and-secrets.md",
        (
            "`claude auth login` **exits 1**",
            "mask the whole secret, not a prefix pattern",
            "nor behind `apiKeyHelper`",
        ),
    ),
    (
        "plugin-evals/README.md",
        (
            "On 2026-11-28 the local `claude` is **2.1.332**",
            "a `case.yaml` list **combine**",
            "leaving `Agent` out of `allowed_tools` doesn't stop Claude",
        ),
    ),
    (
        "plugin-evals/runner-stale/graders/criteria.md",
        ("`0.2.9` for the other side of the mismatch",),
    ),
    (
        "README.md",
        (
            "Release 0.2.9, checked against `claude-agent-sdk` 0.2.189",
            "documentation read at Claude Code 2.1.334 (2026-12-01)",
            "52 published Anthropic articles",
        ),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "Snapshot: `c34ea6b` (`main` on 2026-12-01",
            "Snapshot: `7b7ce75` (`main` on 2026-12-01 = tag `v2.1.334`",
            "and articles 47–51 on 2026-11-28",
            '| 47 | "Migrating our Messages API to',
            '| 48 | "Building always-on agents"',
            '| 49 | "The enterprise guide to securing',
            '| 50 | "A practical guide to shipping',
            '| 51 | "MCP servers can now ship',
            "and on **2026-11-28** at Claude Code **2.1.332**",
            "**0.2.189 wheel (bundled CLI 2.1.332)** on 2026-11-28",
        ),
    ),
    (
        "skills/eval-simulation/references/mock-servers.md",
        ("Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code",),
    ),
    (
        "skills/eval-simulation/references/personas.md",
        ("Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code",),
    ),
    # lane C (present)
    (
        "skills/eval-criteria/references/grader-catalog.md",
        (
            "**One model output, replayed into both versions.**",
            "as a **fingerprint**; one bug leaves the same fingerprint",
            "Anthropic's engineering practice, no Agent SDK mention",
            "Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",
        ),
    ),
    (
        "skills/agent-design/references/agent-loop.md",
        (
            "**Three loops, and a person at the seam.**",
            '"the agent found the cheapest way to produce',
            "Keep a human gate where a fix leaves the sandbox",
            "issue and then a report to the author",
            "Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",
        ),
    ),
    (
        "skills/agent-design/references/long-running-harness.md",
        (
            "## Always-on: inbox, timers, outbox",
            '"The inbox should be the source of',
            "**One active worker per inbox**",
            "**Timers write events, they never run.**",
            "**Our mapping to the SDK.**",
            "separate from Claude Code auto memory, which still",
            '`stop_reason: "tool_deferred"` and `deferred_tool_use`; the app resumes',
            "Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",
        ),
    ),
    (
        "skills/agent-design/references/memory-design.md",
        (
            "## Four kinds of memory an always-on app keeps",
            '"should only hold what the agent can\'t look up again"',
            "from Claude Code auto memory (turn that off",
            "## A correction becomes a rule, a search and a test",
            "the agent never writes to its own memory",
        ),
    ),
    (
        "skills/agent-design/references/subagent-decisions.md",
        (
            "**One worker per kind of failure.**",
            "",
            "lists `web-fetch` among the agents and no `WebFetch` tool",
            "Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",
        ),
    ),
    (
        "skills/eval-analyze/references/reliability.md",
        (
            "## A passing suite is not parity",
            '"more than 100 weakened assertions"',
            "about 98 % of its tests",
            "**earn a rule, and keep the verifier trustworthy**",
            '"People ignore verification they don\'t trust."',
            "Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",
        ),
    ),
    (
        "skills/eval-create/references/adversarial-cases.md",
        (
            "## Injection seeds for a coding agent",
            '"they reach the agent as soon as they load"',
            "",
            "one case per channel, not one case",
            "Anthropic's security guidance for Claude Code",
        ),
    ),
    (
        "skills/eval-ci/references/workflows.md",
        (
            "## Beside an agent that fixes PRs unattended",
            '"Only run the watch on repos you trust"',
            "bypass the repository's git hooks",
            "not as Claude Code or",
            "Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",
        ),
    ),
    (
        "skills/eval-criteria/references/budgets-and-efficiency.md",
        (
            "**Messages sent are a budget too.**",
            '"it’s better for the agent to start quiet"',
            "Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",
        ),
    ),
    (
        "skills/eval-simulation/references/fault-injection.md",
        ("Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",),
    ),
    (
        "skills/agent-create/references/eval-ready-architecture.md",
        (
            "managed policy settings and the global `~/.claude.json`",
            "Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",
        ),
    ),
    (
        "skills/eval-create/references/case-schema.md",
        ("read (claude-code-features docs, read 2026-11-28).",),
    ),
    (
        "skills/eval-create/references/golden-traces.md",
        ("Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",),
    ),
    (
        "skills/eval-create/references/memory-and-multiturn.md",
        ("Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.",),
    ),
)

LANE_ABSENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    # each greps zero times
    # lane B (absent)
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "the pinned 0.2.187 (bundled cli 2.1.330)",
            "(2.1.299–2.1.330)",
            "also blocks `PreCompact`, `Elicitation` and `WorktreeCreate`",
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        (
            "typescript diverges, python doesn't follow (0.2.187)",
            "has no such call at 0.2.187",
            'drops "public beta"',
            "(claude code clamps it to 250–30000)",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            "or `useranswer` at 0.2.187",
            "on `assistantmessage` or `usermessage` at 0.2.187",
        ),
    ),
    (
        "skills/agent-harness/references/permission-model.md",
        ("pre-approved calls, and **file reads inside the working",),
    ),
    (
        "skills/agent-review/references/model-policy.md",
        (
            "retirement not sooner than 2026-11-24",
            "(nine days after this read)",
            "**as of 2026-11-21**",
            "it advises updating claude code first",
        ),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "`claude-agent-sdk` 0.2.187 (`claudeagentoptions`",
            "neither is on the 0.2.187 typeddict",
        ),
    ),
    (
        "skills/agent-deploy/references/secure-deployment.md",
        (
            "no docs page names it on 2026-11-21",
            "the allowlist is not a seal",
            "allowlist is not a seal",
        ),
    ),
    (
        "skills/agent-deploy/references/hosting-options.md",
        ("the 2.1.330 bundled with the pinned 0.2.187 carries",),
    ),
    (
        "skills/agent-deploy/references/cost-controls.md",
        ("it is not on the 0.2.187 `modelusage` typeddict",),
    ),
    (
        "skills/agent-deploy/references/observability-otel.md",
        ("neither of which is on the 0.2.187 `modelusage`",),
    ),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "`claude-agent-sdk` **0.2.187** with its bundled claude code **2.1.330**",
            "(changelog-only, 2.1.327: shell start-up files",
        ),
    ),
    ("skills/agent-sdk/SKILL.md", ("0.2.187 with bundled claude code 2.1.330",)),
    ("skills/agent-sdk/references/capability-map.md", ("is changelog-only and untested here",)),
    ("plugin-evals/README.md", ("it is not in the plugin-evals docs yet",)),
    ("plugin-evals/runner-stale/graders/criteria.md", ("`0.2.7` for the other side",)),
    (
        "README.md",
        (
            "46 published anthropic articles",
            "release 0.2.7, checked against",
            "documentation read at claude code 2.1.330 (2026-11-21)",
        ),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "snapshot: `3184360` (tag `v0.2.187`",
            "snapshot: `26a5b52` (`main` on 2026-11-21",
        ),
    ),
    # lane C (absent)
    (
        "skills/agent-create/references/eval-ready-architecture.md",
        ("Builtin plugins and their skills still load; a case",),
    ),
    ("skills/eval-create/references/case-schema.md", ("their skills still load.",)),
    (
        "skills/agent-design/references/agent-loop.md",
        ("brings in a human. In an SDK agent", "1,800"),
    ),
    ("skills/agent-design/references/long-running-harness.md", ("78 %",)),
    ("skills/agent-design/references/memory-design.md", ("78 %",)),
    ("skills/eval-criteria/references/budgets-and-efficiency.md", ("78 %",)),
    ("skills/eval-create/references/adversarial-cases.md", ("79 %",)),
    ("skills/eval-ci/references/workflows.md", ("approvals.yml", "PR Steward")),
)


@pytest.mark.parametrize("relative,needles", LANE_PRESENT, ids=[r for r, _ in LANE_PRESENT])
def test_lane_facts_are_present(relative, needles):  # awaits lanes B/C
    text = flat(read(relative))
    missing = [
        n
        for n in needles
        if flat(n) not in text
        and not _superseded_2026_12_13(relative, n)
        and not _superseded_2026_12_20(relative, n)
        and n not in SUPERSEDED_2026_12_05.get(relative, ())
    ]
    assert missing == [], f"{relative}: missing {missing}"


@pytest.mark.parametrize("relative,needles", LANE_ABSENT, ids=[r for r, _ in LANE_ABSENT])
def test_lane_stale_wording_is_gone(relative, needles):  # awaits lanes B/C
    text = flat(read(relative))
    present = [n for n in needles if flat(n) in text]
    assert present == [], f"{relative}: still says {present}"
