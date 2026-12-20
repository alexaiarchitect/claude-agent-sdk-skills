"""What the 2026-11-21 sync changed in the pins, the version, the runner, the stub, the init fixture and the articles.

Tests for the eleventh upstream sync: claude-agent-sdk 0.2.187 (0.2.184 shipped the
`PermissionUpdate` wire fix `8ed58af`; 0.2.185-0.2.187 bump the bundled CLI;
`types.py` +38 lines), bundled Claude Code 2.1.330, docs re-read at 2.1.330 on
2026-11-21 (53 pages changed, none new), one more Anthropic article (46) and release
0.2.7, whose result files carry the prompt uuid the CLI echoed. Written from the plan
(`.claude/plans/write-detailed-plan-on-quiet-ladybug.md`), `.dev/UPSTREAM-DELTA-2026-11-21.md`
and `.dev/CONTRACTS.md` §23. The needle tuples (``LANE_PRESENT``, ``LANE_ABSENT``) are plain
data, as in the earlier sync tests.

1. **Pins and version**: 0.2.187 / 2.1.330 / docs 2.1.330, minimum 0.2.140, release
   0.2.7 in every carrier, the venv named for the pin (0.2.183 kept as the fallback),
   the runner-stale rubric names 0.2.7.
2. **The surface**: the stub's `PermissionUpdate` sends the 0.2.184 shape, and no
   pre-shift `types.py` line survives outside the historical tables (CONTRACTS §23.2-3).
3. **The runner**: the result block's uuid fields, the schema unchanged, the
   CHANGELOG entry, the `{}`-is-no-decision and deferred-resume wording (§23.4).
4. **The 2.1.330 init fixture**: 22 capabilities, the uuid still echoed (§23.5-6).
5. **The model policy**: the dateless `claude-sonnet-4-5` alias retires with its
   snapshot on 2026-11-30.
6. **The 46 Anthropic articles**: article 46 is listed, cited with a dated
   parenthetical and framed as the Claude Docs team's Claude Code practice.
7. **Lane needles**: stale wording is gone, new facts are present.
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

NEW_NOTE = "re-read 2026-11-21 against claude-agent-sdk 0.2.187 / claude code 2.1.330 docs"
#: Footer notes of later syncs that replace NEW_NOTE (a re-read moves the footer forward).
LATER_REREAD_NOTES = (
    "re-read 2026-11-28 against claude-agent-sdk 0.2.189 / claude code 2.1.332 docs",
    "re-read 2026-12-01 against claude-agent-sdk 0.2.189 / claude code 2.1.334 docs",
    "re-read 2026-12-13 against claude-agent-sdk 0.2.193 / claude code 2.1.346 docs",
    "re-read 2026-12-20 against claude-agent-sdk 0.2.200 / claude code 2.1.353 docs",
)


#: Superseded by the 2026-12-08 re-read: Claude Code 2.1.339 removed auto mode's first-read
#: prompt, so the sentence about where it appears is gone.
SUPERSEDED_2026_12_08: dict[str, tuple[str, ...]] = {
    "skills/agent-harness/references/permission-model.md": (
        "The first-read prompt for a read outside the working directories doesn't appear in Agent SDK sessions",
    ),
}

#: Needles a later sync superseded: the sentence named a version, date or claim
#: that the 2026-12-05 re-read (claude-agent-sdk 0.2.190 / Claude Code 2.1.337)
#: rewrote. Moved forward on 2026-12-05; `test_sync_2026_12_05.py` pins the new wording.
SUPERSEDED_2026_12_05: dict[str, tuple[str, ...]] = {
    "README.md": (
        "52 published Anthropic articles",
        "documentation read at Claude Code 2.1.334 (2026-12-01)",
        "Release 0.2.9, checked against `claude-agent-sdk` 0.2.189",
    ),
    "THIRD_PARTY_NOTICES.md": (
        "Snapshot: `c34ea6b` (`main` on 2026-12-01",
        "Snapshot: `7b7ce75` (`main` on 2026-12-01 = tag `v2.1.334`",
        "Snapshot: `e4bb5d9` (2026-11-17, unmoved on 2026-11-21",
    ),
    "plugin-evals/runner-stale/graders/criteria.md": (
        "`0.2.9` for the other side of the mismatch",
    ),
    "skills/agent-deploy/references/hosting-options.md": (
        "The 2.1.332 bundled with the pinned 0.2.189 carries all of it",
    ),
    "skills/agent-deploy/references/secure-deployment.md": (
        "**Claude Code 2.1.327–2.1.330 for a deployment**",
    ),
    "skills/agent-harness/references/hooks-catalog.md": (
        "The pinned 0.2.189 (bundled CLI 2.1.332) has all of this",
        "## Claude Code changes that reach hook authors (2.1.299–2.1.334)",
    ),
    "skills/agent-harness/references/mcp-patterns.md": (
        "TypeScript diverges, Python doesn't follow (0.2.189)",
    ),
    "skills/agent-harness/references/permission-model.md": (
        "**2.1.327–2.1.330 (changelog, paraphrased).**",
    ),
    "skills/agent-review/references/model-policy.md": ("**As of 2026-12-01**",),
    "skills/agent-review/references/options-reference.md": (
        "`claude-agent-sdk` 0.2.189 (`ClaudeAgentOptions`, `types.py:2430-2902`",
    ),
    "skills/agent-sdk/SKILL.md": ("`claude-agent-sdk` 0.2.189 with bundled Claude Code 2.1.332",),
    "skills/agent-sdk/references/environment.md": (
        "`claude-agent-sdk` **0.2.189** with its bundled Claude Code **2.1.332**",
        "read at Claude Code **2.1.332**",
        "The natively installed `claude` on the build machine is **2.1.334**",
    ),
}


#: Needles the 2026-12-13 sync superseded (release 0.2.13: claude-agent-sdk 0.2.193 / Claude
#: Code 2.1.346, six more articles); `test_sync_2026_12_13.py` pins the new wording. Compared
#: flattened and lower-cased.
SUPERSEDED_2026_12_13: dict[str, tuple[str, ...]] = {
    "skills/agent-harness/references/permission-model.md": (
        "moved the boundary of a working directory",
        "no longer lets a plugin's permission hook override its own deny rules",
        "`enforceAnthropicSignIn` (2.1.329, managed only)",
    ),
    "skills/agent-harness/references/hooks-catalog.md": (
        "an erroring `PreToolUse` hook stops refusing the script's call",
    ),
    "skills/agent-harness/references/mcp-patterns.md": (
        "`Can't add to .mcp.json: it lists servers at the top level`",
    ),
    "skills/agent-harness/references/context-and-settings.md": (
        "`CLAUDE_CODE_DISABLE_PROXY_SCHEME_REPAIR=1` restores the refusal",
    ),
    "skills/agent-deploy/references/secure-deployment.md": (
        "pass permission allow rules and sandbox allowlists too (docs 2026-11-21) unless the `allowManaged*Only` locks are set",
        "`allowManagedModsOnly` (2.1.328",
        "a `PermissionRequest` rewrite to a sandbox-excluded command runs outside it",
        "Claude in Chrome refuses to upload some credential files",
    ),
    "THIRD_PARTY_NOTICES.md": ("Snapshot: `8ad5de647d4f0f50c95d74aabc8aa20a3f70cdd3`",),
}


def _superseded_2026_12_13(relative: str, needle: str) -> bool:
    entries = SUPERSEDED_2026_12_13.get(relative, ())
    return " ".join(needle.split()).lower() in {" ".join(e.split()).lower() for e in entries}


#: Needles the 2026-12-20 sync superseded (release 0.2.14: claude-agent-sdk 0.2.200 / Claude
#: Code 2.1.353). The references at the 250-line cap were compressed for the new facts and the
#: auto-mode, deferred-call, capability-history and concurrency text was rewritten;
#: `test_sync_2026_12_20.py` pins the new wording. Compared flattened and lower-cased.
SUPERSEDED_2026_12_20: dict[str, tuple[str, ...]] = {
    "skills/agent-harness/references/permission-model.md": (
        'serialises as `{"toolName": "WebSearch", "ruleContent": null}`',
        'omits `ruleContent` when `rule_content` is None, defaults `destination` to `"session"`',
        '`rule_content=""` is still sent as `"ruleContent": ""`',
    ),
    "skills/agent-harness/references/hooks-catalog.md": (
        "**Skill-frontmatter hooks** don't run before the skill is invoked and are removed on exit or at `/clear`/`/resume`",
        "`CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` in the launch environment",
    ),
    "skills/agent-harness/references/context-and-settings.md": (
        "**Run ends and start-up (changelog, paraphrased).**",
        "**as much as 30 seconds after** its result",
    ),
    "skills/agent-deploy/references/hosting-options.md": (
        "auto mode reaches Opus 4.6 and Sonnet 4.6 on Bedrock, Agent Platform, Foundry and the Claude apps gateway",
        "`CLAUDE_STREAM_IDLE_TIMEOUT_MS` now extends the five-minute connection cap",
    ),
    "skills/agent-sdk/references/environment.md": (
        "**0.2.184** (2026-11-18, bundles 2.1.327) ships the `PermissionUpdate` wire fix",
        "**0.2.185–0.2.187**",
        "**2.1.330 sends 22**",
        "`served_by_anthropic: true`",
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


def test_the_pins_moved_to_0_2_187_and_2_1_330():
    # Moved forward on 2026-12-01 (docs read at 2.1.334, pins unchanged, release 0.2.9).
    # Moved forward on 2026-11-28 (0.2.189 / 2.1.332 / release 0.2.8).
    import agent_sdk_skills as plugin

    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert (plugin.SDK_TARGET, plugin.CLI_BUNDLED_WITH_TARGET) == ("0.2.200", "2.1.353")
    assert plugin.DOCS_READ_AT_CLI == "2.1.353"
    assert plugin.SDK_MIN_SUPPORTED == "0.2.140", "the minimum does not move with the pin"
    assert 'DOCS_READ_AT_CLI = "2.1.353"' in read("runner/agent_sdk_evals/__init__.py")
    assert _runner().DOCS_READ_AT_CLI == "2.1.353"


def test_the_docs_re_read_is_dated_next_to_the_constant():
    note = "docs re-read 2026-11-21 (53 pages changed, 0 new), cli 2.1.330"
    assert note in flat(read("lib/agent_sdk_skills/__init__.py"))
    assert note in flat(read("runner/agent_sdk_evals/__init__.py"))


def test_the_library_records_the_0_2_184_fix_as_shipped():
    # Moved forward on 2026-11-28 (0.2.189 / 2.1.332 / release 0.2.8).
    text = flat(read("lib/agent_sdk_skills/__init__.py"))
    assert "0.2.184 (2026-11-18, cli 2.1.327) ships that `permissionupdate` wire fix" in text
    assert "`8ed58af`" in text and "fixed in 0.2.184" in text
    assert "unreleased on `main`" not in text, "the 2026-11-17 comment is history now"
    assert "267 on +38" in text and "checked 2026-11-21" in text
    assert "`claudeagentoptions` 2430, `client_app` 2902" in text
    assert "all of its `updated_permissions` or none" in text
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert "claude-agent-sdk 0.2.200, 52 fields" in text, "the OPTION_NAMES comment"


def test_the_release_is_0_2_7_everywhere_lane_a_owns():
    # Moved forward on 2026-12-01 (docs read at 2.1.334, pins unchanged, release 0.2.9).
    # Moved forward on 2026-11-28 (0.2.189 / 2.1.332 / release 0.2.8).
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


def test_the_fixtures_carry_0_2_7_and_the_new_pins():
    """Synthetic fixtures follow the pin; the measured `init_2_1_3xx` traces are history."""
    # Moved forward on 2026-12-01 (docs read at 2.1.334, pins unchanged, release 0.2.9).
    # Moved forward on 2026-11-28 (0.2.189 / 2.1.332 / release 0.2.8).
    for aggregate in (PLUGIN_ROOT / "tests" / "fixtures" / "results").glob("*/aggregate.json"):
        payload = json.loads(aggregate.read_text(encoding="utf-8"))
        assert (payload["runner_version"], payload["sdk_version"], payload["cli_version"]) == (
            # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
            "0.2.14",
            "0.2.200",
            "2.1.353",
        ), aggregate
    for config in (PLUGIN_ROOT / "tests").rglob("eval_config.json"):
        if "stale_runner" in config.parts:
            continue  # stale on purpose (0.0.1)
        assert json.loads(config.read_text(encoding="utf-8"))["runner_version"] == "0.2.14", config
    assert "claude-agent-sdk==0.2.200" in read("tests/fixtures/agents/ci_ready/requirements.txt")


def test_the_stubs_report_the_new_pins():
    # Moved forward on 2026-11-28 (0.2.189 / 2.1.332 / release 0.2.8).
    stub = read("tests/fixtures/stubs/claude_agent_sdk/__init__.py")
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert '__version__ = "0.2.200"' in stub and '__cli_version__ = "2.1.353"' in stub
    assert '__cli_version__ = "2.1.353"' in read(
        "tests/fixtures/stubs/claude_agent_sdk/_cli_version.py"
    )
    fake = read("tests/fixtures/bin/fake_sdk.py")
    assert '"FAKE_SDK_VERSION", "0.2.200"' in fake and '"FAKE_SDK_CLI_VERSION", "2.1.353"' in fake


def test_the_sdk_venv_and_the_live_command_name_the_pin():
    # Moved forward on 2026-11-28 (0.2.189 / 2.1.332 / release 0.2.8).
    conftest = read("tests/conftest.py")
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert 'SDK_VENV_NAME = "casdk-venv-0.2.200"' in conftest
    assert 'SDK_VENV_FALLBACK = "casdk-venv-0.2.193"' in conftest, (
        "the previous pin stays a fallback"
    )
    assert "casdk-venv-0.2.200/bin/python" in read("tests/runner/test_live.py")


def test_the_surface_test_measured_the_new_pin():
    # Moved forward on 2026-11-28 (0.2.189 / 2.1.332 / release 0.2.8).
    text = read("tests/lib/test_sdk_surface_live.py")
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert 'MEASURED_SDK = "0.2.200"' in text and 'MEASURED_CLI = "2.1.353"' in text
    assert "Re-run 2026-11-21 against 0.2.187" in text
    assert '"PermissionUpdate": (148, "class PermissionUpdate:")' in text
    # Moved forward on 2026-12-20 (the 0.2.200 numbers: +8 from 292, -14 at the class).
    assert '"PermissionResultAllow": (304, "class PermissionResultAllow:")' in text
    assert '"ClaudeAgentOptions": (2601, "class ClaudeAgentOptions:")' in text
    assert '"ResultMessage": (1962, "class ResultMessage:")' in text
    assert '"client_app": (3126, "client_app: str | None = None")' in text
    assert "def test_permission_update_to_dict_has_the_0_2_184_shape" in text


def test_the_runner_stale_rubric_names_0_2_7():  # awaits lane B
    # 0.2.7 at this sync; the rubric follows the current runner (0.2.8 from 2026-11-28).
    from agent_sdk_skills import RUNNER_VERSION

    assert RUNNER_VERSION in read("plugin-evals/runner-stale/graders/criteria.md")


def test_the_source_labels_name_the_new_wheel():
    # Moved forward on 2026-11-28 (0.2.189 / 2.1.332 / release 0.2.8).
    assert (
        read("lib/agent_sdk_skills/evalcase.py").count(
            '_SRC_OPTIONS = "claude_agent_sdk types.py:2601 ClaudeAgentOptions (0.2.200) (52 fields)"'
        )
        == 1
    )
    for relative in ("lib/agent_sdk_skills/budget.py", "lib/agent_sdk_skills/graders.py"):
        assert "types.py:1962 ResultMessage (0.2.200)" in read(relative), relative
    for relative in (
        "skills/agent-review/scripts/_checks.py",
        "skills/agent-review/scripts/lint_agent.py",
        "skills/agent-harness/scripts/lint_harness.py",
    ):
        text = read(relative)
        assert (
            "claude-agent-sdk 0.2.200 types.py" in text and "claude-agent-sdk 0.2.183" not in text
        ), relative
    checks = read("skills/agent-review/scripts/_checks.py")
    # Moved forward on 2026-12-20 (the 0.2.200 numbers).
    for label in (
        "types.py:333 (HookEvent), :775-862 (HookJSONOutput)",
        "types.py:889 (HookMatcher)",
        "types.py:2654 (permission_mode)",
        "types.py:913 (HookMatcher.on_failure)",
        "types.py:877 (HookCallback)",
    ):
        assert label in checks, label


# -- 2. the surface and the moved lines -------------------------------------------


def test_the_shift_map_moves_the_anchors_the_plan_names():
    s174 = _load("tests/skills/test_sync_0_2_174.py", "sync_0_2_174_for_11_21")
    shift = s174.shift_0_2_187
    assert [shift(n) for n in (25, 138, 146, 261, 866, 1728, 1767, 1786, 1790, 2392, 2864)] == [
        25,
        138,
        148,
        296,
        904,
        1766,
        1805,
        1824,
        1828,
        2430,
        2902,
    ]
    # Moved forward on 2026-12-05 and 2026-12-13: the class end follows the 0.2.190 and
    # 0.2.193 shifts too; on 2026-12-20 it is the new last field (3142 on 0.2.200).
    assert s174.CLASS_END == {2786: 3142}
    with pytest.raises(ValueError):
        shift(170)  # inside the replaced `to_dict` hunk


def test_the_stub_permission_update_sends_the_0_2_184_shape():
    import subprocess

    probe = (
        "import json; from claude_agent_sdk.types import PermissionRuleValue as R, "
        "PermissionUpdate as U, PermissionResultAllow as A;"
        "print(json.dumps([U(type='addRules', rules=[R('WebSearch')], behavior='allow').to_dict(),"
        " list(A.__dataclass_fields__)]))"
    )
    proc = subprocess.run(
        [sys.executable, "-c", probe],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=PLUGIN_ROOT / "tests" / "fixtures" / "stubs",
    )
    assert proc.returncode == 0, proc.stderr
    wire, allow_fields = json.loads(proc.stdout)
    assert wire == {
        "type": "addRules",
        "destination": "session",
        "rules": [{"toolName": "WebSearch"}],
        "behavior": "allow",
    }
    assert "ruleContent" not in wire["rules"][0], "0.2.183 and earlier sent null here"
    assert allow_fields == ["behavior", "updated_input", "updated_permissions"]


#: 0.2.183 anchors 0.2.184 moved (CONTRACTS §23.2). None is a current 0.2.187 line:
#: 2392, 2864, 1728, 1790 and 1767 hold other text on 0.2.187 that nothing cites.
#: `types.py:1728` and `` `:1728` `` left out since 2026-12-20: 0.2.200's `SystemInitData`
#: sits at 1728 again.
PRE_SHIFT = (
    "types.py:2392",
    "types.py:2864",
    "types.py:1790",
    "types.py:1767-1786",
    "`:1767-1786`",
    "2392-2864",
    "`:2864`",
    "types.py:146",
    "types.py:261",
)


def _scanned():
    """Every tracked text file a citation can live in, except the history: the runner
    CHANGELOG and the `RENUMBERED`/`STALE`/`CITED` tables of the sync tests."""
    roots = [SKILLS, PLUGIN_ROOT / "lib", PLUGIN_ROOT / "runner", PLUGIN_ROOT / "tests"]
    files = [
        p
        for root in roots
        for p in root.rglob("*")
        if p.is_file() and p.suffix in (".md", ".py") and "__pycache__" not in p.parts
    ]
    files += [PLUGIN_ROOT / "README.md", PLUGIN_ROOT / "THIRD_PARTY_NOTICES.md"]
    return [
        p for p in files if p.name != "CHANGELOG.md" and not re.match(r"test_sync_.*\.py$", p.name)
    ]


def test_no_tracked_file_cites_a_pre_shift_types_py_line():  # partly awaits lanes B/C
    offenders = []
    for path in _scanned():
        text = path.read_text(encoding="utf-8")
        for anchor in PRE_SHIFT:
            if re.search(re.escape(anchor) + r"(?![\d-])", text):
                offenders.append(f"{path.relative_to(PLUGIN_ROOT)}: {anchor}")
    assert offenders == []


# -- 3. the runner ----------------------------------------------------------------


def test_the_result_block_carries_the_uuid_fields_only_when_present():
    _runner()
    from agent_sdk_evals import SCHEMA_AGGREGATE, SCHEMA_RESULT
    from agent_sdk_evals.results import result_projection

    assert SCHEMA_RESULT == "agent-sdk-skills.result/1", "additive keys, same schema"
    assert SCHEMA_AGGREGATE == "agent-sdk-skills.aggregate/1"
    echoed = result_projection({"user_message_uuid": "u1", "user_message_uuids": ["u0", "u1"]})
    assert (echoed["user_message_uuid"], echoed["user_message_uuids"]) == ("u1", ["u0", "u1"])
    plain = result_projection({"subtype": "success", "user_message_uuids": None})
    assert "user_message_uuid" not in plain and "user_message_uuids" not in plain


def test_the_capture_and_session_cite_the_2_1_330_measurements():
    capture = flat(read("runner/agent_sdk_evals/capture.py"))
    assert "20 on 2.1.326 and 2.1.327, 22 on 2.1.330" in capture
    assert "`served_by_anthropic` (2.1.330)" in capture
    session = flat(read("runner/agent_sdk_evals/session.py"))
    # 1805-1824 until 0.2.190; 1990-2009 on 0.2.193 (2026-12-13); 2001-2021 on 0.2.200.
    assert "types.py:2001-2021" in session
    assert "2.1.326 (bundled with 0.2.183), 2.1.327 and 2.1.330" in session
    assert "never re-sends one" in session, "the 2.1.327 same-uuid fix is noted"


def test_an_empty_hook_return_is_no_decision_in_the_lint_text():
    checks = read("skills/agent-review/scripts/_checks.py")
    assert "makes no decision, so the normal permission flow applies." in checks
    assert "allows without changes" not in checks
    assert "makes no decision, so the normal permission flow applies" in flat(
        read("lib/agent_sdk_skills/options_ast.py")
    )
    for root in ("lib", "runner", "skills"):
        for path in (PLUGIN_ROOT / root).rglob("*.py"):
            text = flat(path.read_text(encoding="utf-8"))
            assert not re.search(r"`?return \{\}`?[^.]{0,40}\ballows?\b", text), path


def test_the_deferred_resume_variable_is_named_where_the_fix_is_given():
    for relative in (
        "lib/agent_sdk_skills/budget.py",
        "lib/agent_sdk_skills/trace.py",
        "lib/agent_sdk_skills/trajectory.py",
        "lib/agent_sdk_skills/__init__.py",
        "runner/agent_sdk_evals/__init__.py",
    ):
        text = flat(read(relative))
        assert "claude_code_disable_deferred_tool_resume=1" in text, relative
        assert "settings `env`" in text, relative


def test_the_changelog_records_the_release():
    text = read("runner/agent_sdk_evals/CHANGELOG.md")
    assert "## 0.2.7 — 2026-11-21" in text
    assert text.index("## 0.2.7 — 2026-11-21") < text.index("## 0.2.6 — 2026-11-15")
    section = flat(text.split("## 0.2.7 — 2026-11-21", 1)[1].split("## 0.2.6", 1)[0])
    for needle in (
        "0.2.187",
        "2.1.330",
        "`8ed58af`",
        "`valueerror`",
        '`destination: "session"`',
        "all of its updates or none",
        "still allows the call",
        "+38",
        "`types.py:148`",
        "`:1766`",
        "`:2430`",
        "`:2902`",
        "`user_message_uuid` and `user_message_uuids`",
        "byte for byte",
        "`agent-sdk-skills.result/1`",
        "22 `capabilities`",
        "`withdrawn_tools_v1`",
        "`get_usage_detached_v1`",
        "`served_by_anthropic`",
        "makes no decision",
        '`"onfailure": "block"`',
        "`claude_code_disable_deferred_tool_resume=1`",
        "`claude_code_fork_subagent=0`",
        "question is open",
        "30 s",
        "full disk",
        "`sessionstart`",
        "zsh `=cmd`",
        "`max_tokens`",
        "2.1.329",
        "fallback to billed classifier requests",
        "`claude plugin eval`",
        "same uuid",
        "`claude-sonnet-4-5`",
        'docs_read_at_cli = "2.1.330"',
    ):
        assert needle in section, needle


# -- 4. the 2.1.330 init fixture (CONTRACTS §23.5-6) --------------------------------


def _lines(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def test_the_2_1_330_init_fixture_pair_exists_and_is_scrubbed():
    for name in ("init_2_1_330.script.jsonl", "init_2_1_330.trace.jsonl"):
        text = (TRACES / name).read_text(encoding="utf-8")
        assert "sk-ant" not in text and "/Users/" not in text and "/private/var" not in text, name


def test_the_2_1_330_init_has_twenty_two_capabilities():
    init = _lines(TRACES / "init_2_1_330.script.jsonl")[0]
    assert (init["__class__"], init["subtype"]) == ("SystemMessage", "init")
    capabilities = init["data"]["capabilities"]
    assert len(capabilities) == len(set(capabilities)) == 22
    assert init["data"]["claude_code_version"] == "2.1.330"
    assert init["data"]["served_by_anthropic"] is True, "the new undeclared key, as measured"
    older = _lines(TRACES / "init_2_1_326.script.jsonl")[0]["data"]["capabilities"]
    assert set(capabilities) - set(older) == {"get_usage_detached_v1", "withdrawn_tools_v1"}
    assert set(older) <= set(capabilities)
    trace_init = [e for e in _lines(TRACES / "init_2_1_330.trace.jsonl") if e["type"] == "init"][0]
    assert trace_init["cli_version"] == "2.1.330" and trace_init["capabilities"] == capabilities
    assert "served_by_anthropic" not in trace_init


def test_the_2_1_330_result_echoes_the_uuid_the_user_event_carries():
    trace = _lines(TRACES / "init_2_1_330.trace.jsonl")
    assert [e["type"] for e in trace] == ["user", "init", "assistant_text", "result"]
    user, result = trace[0], trace[-1]
    assert user["uuid"] == "0000000000004000a000000000000330"
    assert result["user_message_uuid"] == user["uuid"]
    assert result["user_message_uuids"] == [user["uuid"]]


def test_the_fixture_is_registered_and_the_tests_read_it():
    # Moved forward on 2026-11-28 (0.2.189 / 2.1.332 / release 0.2.8).
    readme = flat(read("tests/fixtures/README.md"))
    assert (
        "`traces/init_2_1_330.*`" in readme
        and "11, 13, 14, 15, 19, 20, 22, 23 and 25 `capabilities`" in readme  # 25 from 2026-12-05
    )
    assert "**`traces/init_2_1_330.script.jsonl`**" in readme
    assert "init_2_1_330" in read("tests/runner/test_runner_capture.py")
    assert "init_2_1_330" in read("tests/lib/test_trace.py")


# -- 5. the model policy -----------------------------------------------------------


def test_the_dateless_sonnet_4_5_alias_retires_with_its_snapshot():
    # Moved forward on 2026-12-01: both ids retired together on 2026-11-30, so they
    # left DEPRECATED_MODELS for RETIRED_MODELS side by side (deprecations page, read
    # 2026-12-01; still a deprecated model on Amazon Bedrock).
    import agent_sdk_skills as plugin
    from agent_sdk_skills.env import classify_model_id, model_retirement_date

    runner = _runner()
    for copy in (plugin.RETIRED_MODELS, runner.RETIRED_MODELS):
        assert "claude-sonnet-4-5" in copy and "claude-sonnet-4-5-20250929" in copy
    assert dict(runner.DEPRECATED_MODELS) == dict(plugin.DEPRECATED_MODELS)
    assert (
        classify_model_id("claude-sonnet-4-5")
        == classify_model_id("claude-sonnet-4-5-20250929")
        == "retired"
    )
    assert model_retirement_date("claude-sonnet-4-5") is None
    assert "claude-sonnet-4-5" not in plugin.ALIAS_MODELS, "a retired id, not a CLI alias"
    assert '"claude-sonnet-4-5": ("2026-11-30", "Amazon Bedrock `bedrock-runtime`")' in read(
        "skills/agent-review/scripts/_checks.py"
    )


# -- 6. the 46 articles -----------------------------------------------------------

ARTICLE_46 = "https://claude.dev/blog/chaos-loop-claude-docs-launch/"
DATE_46 = "2026-11-17"
TITLE_46 = (
    'Using a "chaos loop" to harden the Claude Docs launch: '
    "60 server errors across billions of requests"
)


def _articles_1_45():
    s17 = _load("tests/skills/test_sync_2026_11_17.py", "sync_2026_11_17_for_11_21")
    return s17._articles_1_44() + (s17.ARTICLE_45,)


def test_there_are_forty_six_distinct_articles():
    assert len(set(_articles_1_45())) == 45
    assert len(set(_articles_1_45() + (ARTICLE_46,))) == 46
    assert ARTICLE_46.endswith("/"), "written as its canonical"


def test_third_party_notices_lists_all_forty_six():  # awaits lane B
    notices = read("THIRD_PARTY_NOTICES.md")
    missing = [u for u in _articles_1_45() + (ARTICLE_46,) if u not in notices]
    assert missing == []
    hygiene = _load("tests/test_plugin_hygiene.py", "plugin_hygiene_2026_11_21")
    distinct = {m.group(0).rstrip(".,;:") for m in hygiene.ARTICLE_URL.finditer(notices)}
    assert len(distinct & set(_articles_1_45() + (ARTICLE_46,))) == 46
    assert DATE_46 in notices


@pytest.mark.parametrize(
    "relative",
    (
        "skills/eval-simulation/references/fault-injection.md",
        "skills/agent-design/references/agent-loop.md",
    ),
)
def test_article_46_lands_where_the_plan_puts_it(relative):  # awaits lane C
    text = read(relative)
    assert ARTICLE_46 in text, relative
    following = re.compile(
        re.escape(ARTICLE_46) + r">?\)?\s*\(\s*\"" + re.escape(TITLE_46) + r"\",\s*" + DATE_46
    )
    assert following.search(text), (
        f"{relative}: {ARTICLE_46} not followed by its title and {DATE_46}"
    )
    assert "claude code practice" in flat(text), "framed as the team's Claude Code practice"


def test_article_46_is_dated_and_framed_wherever_it_is_cited():  # awaits lanes B/C
    """#46 never mentions the Agent SDK (plan article table): every citing file says
    whose practice it is and carries the date."""
    citing = [p for p in skill_docs() if ARTICLE_46 in p.read_text(encoding="utf-8")]
    assert len(citing) >= 2, citing
    undated = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in citing
        if DATE_46 not in p.read_text(encoding="utf-8")
    ]
    assert undated == [], f"{ARTICLE_46} without {DATE_46} in {undated}"
    unframed = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in citing
        if "claude code" not in flat(p.read_text(encoding="utf-8"))
        or not re.search(r"\bteam\b", flat(p.read_text(encoding="utf-8")))
    ]
    assert unframed == [], unframed


def test_the_readme_states_the_new_pins_and_read_date():  # awaits lane B
    text = flat(read("README.md"))
    # 0.2.187 / 2.1.330 / 2026-11-21 and 46 articles at this sync; the README follows the
    # current pins (0.2.189 / 2.1.332 / 2026-11-28 and 51 from 2026-11-28).
    from agent_sdk_skills import DOCS_READ_AT_CLI, SDK_TARGET

    assert SDK_TARGET in text and DOCS_READ_AT_CLI in text
    assert re.search(r"\b(4[6-9]|[5-9]\d) published anthropic articles", text)


# -- 7. lane needles --------------------------------------------------------------


def _sentences_matching(pattern: str):
    """(file, sentence) for every sentence of a skill `.md` file that matches."""
    rx = re.compile(pattern)
    found = []
    for path in sorted(SKILLS.rglob("*.md")):
        for sentence in re.split(r"(?<=[.!?])\s+", flat(path.read_text(encoding="utf-8"))):
            if rx.search(sentence):
                found.append((str(path.relative_to(PLUGIN_ROOT)), sentence))
    return found


def test_the_permission_update_fix_is_never_called_unreleased():  # awaits lane B
    """Only a dated history sentence (naming 0.2.183 or 0.2.184) may still say so."""
    offenders = [
        (f, s[:160])
        for f, s in _sentences_matching(r"unreleased")
        if ("permissionupdate" in s or "8ed58af" in s or "rulecontent" in s)
        and not ("0.2.184" in s or "0.2.183" in s)
    ]
    assert offenders == []


def test_no_skill_file_says_an_empty_hook_return_allows_the_call():  # awaits lane B
    assert [f for f, _ in _sentences_matching(r"`\{\}`[^.]{0,120}allow the tool to proceed")] == []
    assert [f for f, _ in _sentences_matching(r"return(?:s|ing)? `\{\}` (?:to|that) allow")] == []


def test_no_skill_file_says_skill_hooks_last_the_rest_of_the_session():  # awaits lane B
    assert [
        f
        for f, s in _sentences_matching(r"rest of the session")
        if "skill" in s and "hook" in s and "/clear" not in s
    ] == []


def test_no_skill_file_caps_the_auto_compact_window_at_one_million():  # awaits lanes B/C
    assert (
        _sentences_matching(r"from 100,?000 to 1,?000,?000|100k to 1m|100,000[–-]1,000,000") == []
    )


def test_no_skill_file_presents_the_max_tokens_retry_removal_as_current():  # awaits lane B
    offenders = [
        (f, s[:160])
        for f, s in _sentences_matching(r"2\.1\.329")
        if "retry" in s and ("remov" in s or "dropp" in s) and "2.1.330" not in s
    ]
    assert offenders == []


LANE_PRESENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    # from .dev/lanes/2026-11-21/lane-{B,C}-needles.md; each greps (flattened, lower-cased).
    # Version-current needles moved to the 2026-11-28 wording (lane-B-needles.md §3, 2026-11-28).
    # Lane B's secure-deployment "the sandbox is off for the session" is left out: the
    # paragraph was trimmed after the needles were written (the footer still names it).
    # lane B
    (
        "skills/agent-harness/references/permission-model.md",
        (
            "whole-tool rules in `updated_permissions`, fixed in 0.2.184",
            'serialises as `{"toolName": "WebSearch", "ruleContent": null}`',
            'omits `ruleContent` when `rule_content` is None, defaults `destination` to `"session"`',
            "with **none** applied and a warning logged (`types.py:304-312`)",  # 296-304 on 0.2.193
            '`rule_content=""` is still sent as `"ruleContent": ""`',
            "**Rules you pass add to the files' rules:**",
            "**Check the parameters Claude sends**",
            "in a Bash command Claude Code can analyze",
            "The first-read prompt for a read outside the working directories doesn't appear in Agent SDK sessions",
            "tools marked `_meta[\"anthropic/requiresUserInteraction\"]`. Don't rely on it to stop a mod's own tool calls",
            "a `permissions.ask` match can still run when a `PermissionRequest` hook or a mod allows it",
            "**2.1.327–2.1.330 (changelog, paraphrased).**",
            "moved the boundary of a working directory",
            "no longer lets a plugin's permission hook override its own deny rules",
            "`destructiveHint: true` in a custom tool's annotations",
            "`enforceAnthropicSignIn` (2.1.329, managed only)",
            "Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.",
        ),
    ),
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "**`return {}` makes no decision**",
            "**An `updatedInput` replaces the whole input.**",
            "from **2.1.328** an `mcp_tool` hook takes it too",
            "an MCP failure is a server that isn't connected or a tool that returns an error",
            "**Skill-frontmatter hooks** don't run before the skill is invoked and are removed on exit or at `/clear`/`/resume`",
            "a **managed-settings** `PostToolUse` hook also runs after some failed calls",
            '`behavior: "allow"` can\'t approve what a deny rule refuses unless a mod overrides the rule',
            "**`PermissionDenied` `reason`**",
            "`background_tasks` lists a Monitor as `monitor`",
            "an erroring `PreToolUse` hook stops refusing the script's call",
            "`CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` in the launch environment",
            "The pinned 0.2.189 (bundled CLI 2.1.332) has all of this",
            "## Claude Code changes that reach hook authors (2.1.299–2.1.334)",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            "listing a tool doesn't pre-approve it",
            "with it the subagent also gets Read, Write and Edit",
            "**Which level a subagent runs at**",
            "the spawning subagent waits only for a **foreground** nested subagent",
            "subagents also wait for their own subagents by default with `CLAUDE_CODE_FORK_SUBAGENT=0`",
            "`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`",
            '"Don\'t rely on other built-in tools in a background subagent"',
            "`SubagentHandback` if they report through it",
            "`propose_skills`",
            "The built-in Explore and Plan agents can finish without an agent ID",
            "a token count of 100000 or more; the docs dropped the upper bound on 2026-11-21",
            "a subagent resumed by a sibling follows the session's permission settings",
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        (
            "`claude mcp add-json <name> -` takes the JSON on stdin",
            "`Can't add to .mcp.json: it lists servers at the top level`",
            "or about a day for some servers (`/mcp` shows `retrying`)",
            "**For a server you write** (docs 2026-11-21)",
            "send `pollIntervalMs` 10000–30000 for jobs over a minute, 2000 for shorter ones",
            "cloud sessions get tasks only where Anthropic turned them on",
            "or a `-p` run with nothing to answer the prompt",
            "TypeScript diverges, Python doesn't follow (0.2.189)",
            "deprecates `createSdkMcpServer()` servers in an agent's `mcpServers`",
        ),
    ),
    (
        "skills/agent-harness/references/context-and-settings.md",
        (
            "**Lists merge, single values override**",
            "the tool flags `--tools`/`--allowedTools`/`--disallowedTools`",
            "skips a deferred tool call on a `-p` resume",
            "**Run ends and start-up (changelog, paraphrased).**",
            "**as much as 30 seconds after** its result",
            "`CLAUDE_CODE_DISABLE_PROXY_SCHEME_REPAIR=1` restores the refusal",
            "and 2026-11-21 on 2.1.330: the uuid comes back",
            "from 0.2.7 its `.result.json` `result` block carries the",
            "a token count of `100000` or more",
            "stay relative to the primary working directory after a `cd`",
        ),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "`claude-agent-sdk` 0.2.189 (`ClaudeAgentOptions`, `types.py:2430-2902`",
            "**Fixed in 0.2.184** (`PermissionUpdate.to_dict()`, `types.py:148-232`)",
            '"Limits the main agent\'s skills"',
            "Its rules **add to** those in the settings files the session loads",
            '`dontAsk` = "Deny calls that would otherwise prompt"',
            "A `PreToolUse` callback returning `{}` makes no decision, so the normal permission flow applies",
            "CLI 2.1.330 sends 22 (`get_usage_detached_v1` and `withdrawn_tools_v1` added",
            "`served_by_anthropic` on 2.1.330",
            "Pass `mcp_servers`, `settings`, `tools`, `allowed_tools` and `disallowed_tools` again",
        ),
    ),
    (
        "skills/agent-review/references/model-policy.md",
        (
            "**As of 2026-12-01**",
            "`claude-sonnet-4-5-20250929`, `claude-sonnet-4-5`",
            "`There's an issue with the selected model`",
            "`Your organization limits effort for <model>`",
            "`API Error: 400 Invalid effort level`",
            "**Subagents** take the first of `CLAUDE_CODE_EFFORT_LEVEL`",
            "put back in 2.1.330",
            "`CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT=0` restores the full prompt for all models",
        ),
    ),
    (
        "skills/agent-review/references/review-checklist.md",
        (
            "Not flagged: `return {}` — no decision, so the normal permission flow applies",
            "limits the main agent's skills and adds the enabled ones to `allowed_tools`",
        ),
    ),
    (
        "skills/agent-review/references/load-check.md",
        ("the **0.2.187** wheel bundles **2.1.330** and PATH `claude` is 2.1.330",),
    ),
    (
        "skills/agent-harness/SKILL.md",
        ("It makes no decision, so the normal permission flow applies",),
    ),
    ("skills/agent-sdk/SKILL.md", ("`claude-agent-sdk` 0.2.189 with bundled Claude Code 2.1.332",)),
    (
        "skills/agent-deploy/references/hosting-options.md",
        (
            "**Enterprise Admin Console** can be signed in with `claude auth login`",
            "auto mode reaches Opus 4.6 and Sonnet 4.6 on Bedrock, Agent Platform, Foundry and the Claude apps gateway",
            "ends the turn when it is closed with a question still open",
            "`CLAUDE_STREAM_IDLE_TIMEOUT_MS` now extends the five-minute connection cap",
            "`Sign-in ends: between <date> and <date>`",
            "The 2.1.332 bundled with the pinned 0.2.189 carries all of it",
        ),
    ),
    (
        "skills/agent-deploy/references/cost-controls.md",
        (
            "roughly $125,000 at Fable 5.2 list price",
            "$3,000–10,000 for a two-week push on a small stack",
            "`CLAUDE_CODE_SUBAGENT_EFFORT` sets the default effort subagents run at",
            "the auto-compact window takes any count of 100000 tokens or more",
            "dropped in 2.1.329 and restored in 2.1.330",
        ),
    ),
    (
        "skills/agent-deploy/references/secure-deployment.md",
        (
            "`CLAUDE_CODE_DISABLE_SHELL_HEAD_START=1`",
            "**Claude Code 2.1.327–2.1.330 for a deployment**",
            "Managed `enforceAnthropicSignIn` (2.1.329",
            "pass permission allow rules and sandbox allowlists too (docs 2026-11-21) unless the `allowManaged*Only` locks are set",
            "`allowManagedModsOnly` (2.1.328",
            "a `PermissionRequest` rewrite to a sandbox-excluded command runs outside it",
            "Claude in Chrome refuses to upload some credential files",
        ),
    ),
    (
        "skills/agent-deploy/references/observability-otel.md",
        (
            "## Telemetry the agent reads",
            '"pick a scenario, run the harness, read the telemetry, propose a fix"',
            "rows scanned against rows returned",
            "**`OTEL_RESOURCE_INCLUDE_HOST=1`** (2.1.326+, documented 2026-11-21)",
            "not to metric datapoints",
            "`host.id` is the OS machine ID, **not hashed**",
            "from 2.1.323 the **policy** it matched",
            "`total_tool_uses`, which excludes `SubagentHandback` calls",
            "`/status` and `claude doctor` say when an OTel exporter has no endpoint",
        ),
    ),
    (
        "skills/agent-debug/references/failure-shapes.md",
        (
            "## messages Claude Code prints",
            "`returned updatedInput that failed schema validation`",
            "`Classifier unavailable`",
            "`Error: bypassPermissions not supported in restricted mode`",
            "`This shell -c script runs rm and could not be checked`",
            "`Warning: this sign-in` (stderr, `-p` text output)",
            "`No data arrived`",
            "`Usage credits ran out before the response was finished.`",
            "`Invalid JSON provided to --settings`",
            "can exit up to 30 s after its result",
            "from 0.2.7 the case's `.result.json` `result` block carries the uuid(s)",
        ),
    ),
    (
        "skills/agent-debug/references/triage.md",
        ('see "messages Claude Code prints" in `failure-shapes.md`',),
    ),
    (
        "skills/agent-debug/references/evidence.md",
        (
            "from runner 0.2.7 the `.result.json` `result` block carries them too",
            "`Warning: this sign-in` appears on `-p` text stderr",
        ),
    ),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "`claude-agent-sdk` **0.2.189** with its bundled Claude Code **2.1.332**",
            "read at Claude Code **2.1.332**",
            "**0.2.184** (2026-11-18, bundles 2.1.327) ships the `PermissionUpdate` wire fix",
            "**0.2.185–0.2.187**",
            "**2.1.330 sends 22**",
            "`served_by_anthropic: true`",
            "The natively installed `claude` on the build machine is **2.1.334**",
            "**New on 2026-11-21**",
            "`CLAUDE_CODE_FULL_SIGN_IN_LINK=1`",
            "`CLAUDE_CODE_SUBAGENT_HISTORY=0`",
            "`CLAUDE_CODE_STRICT_INLINE_SHELL_RM_PROMPT=1`",
            "`CLAUDE_CODE_LOOP_KEEPALIVE=1`",
            "`CLAUDE_CODE_DISABLE_SHELL_HEAD_START=1`",
            "Bash in zsh no longer stops at a word starting with `=`",
            "`CLAUDE_CODE_DISABLE_THINKING=1` now leaves `thinking` out of subagent turns and the compaction summary",
        ),
    ),
    (
        "skills/agent-sdk/references/glossary.md",
        (
            "**Chaos loop**",
            "**Goal drift**",
            "**No decision**",
            "**Lists merge**",
            "which from 2.1.328 leaves a subagent waiting for its own subagents",
        ),
    ),
    ("skills/agent-sdk/references/capability-map.md", ("Plugin 0.2.7 follows SDK 0.2.187",)),
    (
        "skills/eval-run/references/running-in-ci.md",
        (
            "**up to 30 seconds after its result**",
            "from runner 0.2.7 the case's `.result.json` `result` block carries",
            "`Warning: this sign-in` on stderr",
        ),
    ),
    ("skills/eval-run/references/cost-estimation.md", ("runner 0.2.7 also writes the matched",)),
    (
        "skills/eval-ci/references/subscription-and-secrets.md",
        (
            "`Sign-in ends: between <d1> and <d2>`",
            "`CLAUDE_CODE_FULL_SIGN_IN_LINK=1`",
            "if `/login` saved an **API key** and `CI` isn't set",
            "**Enterprise Admin Console** signs in with `claude auth login` (2.1.330)",  # reworded 2026-12-05 (window check),
        ),
    ),
    (
        "plugin-evals/README.md",
        (
            "On 2026-11-21 the local `claude` is **2.1.330**",
            "`claude plugin eval` now keeps its own deny rules even when the plugin under test ships a permission hook",
        ),
    ),
    (
        "plugin-evals/runner-stale/graders/criteria.md",
        ("`0.2.9` for the other side of the mismatch",),
    ),
    (
        "README.md",
        (
            "52 published Anthropic articles",
            "documentation read at Claude Code 2.1.334 (2026-12-01)",
            "Release 0.2.9, checked against `claude-agent-sdk` 0.2.189",
            "From runner 0.2.7 the per-case `.result.json`",
        ),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "Snapshot: `c34ea6b` (`main` on 2026-12-01",
            "Snapshot: `7b7ce75` (`main` on 2026-12-01 = tag `v2.1.334`",
            "Snapshot: `8ad5de647d4f0f50c95d74aabc8aa20a3f70cdd3`",
            "Snapshot: `e4bb5d9` (2026-11-17, unmoved on 2026-11-21",
            "and article 46 on 2026-11-21",
            '| 46 | "Using a "chaos loop" to harden the Claude Docs launch',
            "and on **2026-11-21** at Claude Code **2.1.330**",
        ),
    ),
    # lane C
    (
        "skills/eval-simulation/references/fault-injection.md",
        (
            "## A scenario menu and two invariants",
            'https://claude.dev/blog/chaos-loop-claude-docs-launch/ ("Using a "chaos loop" to harden the Claude Docs launch: 60 server errors across billions of requests", 2026-11-17,',
            "That is the team's Claude Code practice",
            '"pick a scenario, run the harness, read the',
            "**A written menu.**",
            "**Invariants first, held under every fault.**",
            "**Each result names its scenario.**",
            "**Fixes behind a flag.**",
            "(`tags: [chaos]`, run with `--tag chaos`)",
            "`updatedInput` replaces the whole input",
            "`CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` in the options' `env`",
            "Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.",
        ),
    ),
    (
        "skills/agent-design/references/agent-loop.md",
        (
            "**Ask before what is hard to undo.**",
            "https://claude.dev/blog/chaos-loop-claude-docs-launch/",
            "the Claude Docs team's Claude Code practice, no Agent SDK mention",
            '"Before the loop',
            "are the guard against goal drift",
            "subagent-decisions.md#a-harness-written-for-the-task",
            "a written instruction is not a",
            "Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.",
        ),
    ),
    (
        "skills/agent-design/references/subagent-decisions.md",
        (
            "waits for it only if it runs in the foreground",
            "no longer sends a subagent's own subagents to the background",
            "Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.",
        ),
    ),
    (
        "skills/agent-design/references/memory-design.md",
        (
            "also enables Read, Write and Edit for it",
            "denies every call that would otherwise prompt",
        ),
    ),
    (
        "skills/agent-design/references/context-engineering.md",
        (
            "skills only, not its subagents'",
            "(100,000 tokens or more; no upper bound in the docs read 2026-11-21)",
        ),
    ),
    (
        "skills/agent-design/references/long-running-harness.md",
        ("(100,000 tokens or more; no upper bound in the docs read 2026-11-21)",),
    ),
    (
        "skills/eval-criteria/references/grader-catalog.md",
        (
            "**Invariants from a fault run become graders.**",
            "https://claude.dev/blog/chaos-loop-claude-docs-launch/",
            "Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.",
        ),
    ),
    (
        "skills/agent-create/references/eval-ready-architecture.md",
        ("Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.",),
    ),
    (
        "skills/eval-create/references/golden-traces.md",
        ("Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.",),
    ),
    (
        "skills/eval-create/references/memory-and-multiturn.md",
        ("Re-read 2026-11-21 against claude-agent-sdk 0.2.187 / Claude Code 2.1.330 docs.",),
    ),
)

LANE_ABSENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    # each greps zero times
    # lane B
    (
        "skills/agent-harness/references/permission-model.md",
        ("unreleased): until a release carries it", "doesn't work on SDK 0.2.183 and earlier:**"),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "fixed on SDK `main` `8ed58af`, unreleased",
            "types.py:2392-2864",
            "Adds the Skill tool to `allowed_tools` automatically",
            "outranks user/project/local settings",
        ),
    ),
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "**`return {}` means allow, unchanged.**",
            "the pinned 0.2.183 (bundled cli 2.1.326)",
            "(2.1.299–2.1.326)",
        ),
    ),
    ("skills/agent-harness/SKILL.md", ("It means allow, unchanged.",)),
    (
        "skills/agent-review/references/review-checklist.md",
        (
            "`return {}` (allow, unchanged)",
            "configures everything including allowing the Skill tool",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            "(100000–1000000 tokens)",
            "unless the definition sets `background=True` or fork mode is off",
        ),
    ),
    (
        "skills/agent-harness/references/context-and-settings.md",
        (
            "from `100000` to `1000000` tokens",
            "Whatever you pass **overrides** user, project and local filesystem settings",
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        ("has no such call at 0.2.183", "typescript diverges, python doesn't follow (0.2.183)"),
    ),
    ("skills/agent-review/references/model-policy.md", ("as of 2026-11-17",)),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "SDK `main` (`8ed58af`, 2026-11-17, unreleased)",
            "is **2.1.327** (npm `next`",
            "`claude-agent-sdk` **0.2.183** with its bundled Claude Code",
        ),
    ),
    ("skills/agent-sdk/SKILL.md", ("0.2.183 with bundled Claude Code 2.1.326",)),
    (
        "README.md",
        (
            "45 published anthropic articles",
            "documentation read at claude code 2.1.326 (2026-11-17)",
            "Release 0.2.6",
        ),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        ("snapshot: `8ed58af`", "snapshot: `2e33617`", "snapshot: `ce8b2629"),
    ),
    ("plugin-evals/runner-stale/graders/criteria.md", ("`0.2.6` for the other side",)),
    ("skills/agent-deploy/references/cost-controls.md", ("0.2.182 `ModelUsage` TypedDict",)),
    ("skills/agent-deploy/references/observability-otel.md", ("0.2.182 `ModelUsage` TypedDict",)),
    # lane C
    ("skills/agent-design/references/context-engineering.md", ("100,000–1,000,000",)),
    ("skills/agent-design/references/long-running-harness.md", ("100,000–1,000,000",)),
    (
        "skills/agent-design/references/memory-design.md",
        ("denies everything not pre-approved", "`dontAsk` denies what is not pre-approved"),
    ),
)


@pytest.mark.parametrize("relative,needles", LANE_PRESENT, ids=[r for r, _ in LANE_PRESENT])
def test_lane_facts_are_present(relative, needles):  # awaits lanes B/C
    text = flat(read(relative))
    later = any(note in text for note in LATER_REREAD_NOTES)
    missing = [
        n
        for n in needles
        if flat(n) not in text
        and not _superseded_2026_12_13(relative, n)
        and not _superseded_2026_12_20(relative, n)
        and not (later and flat(n).startswith(NEW_NOTE))
        and n not in SUPERSEDED_2026_12_05.get(relative, ())
        and n not in SUPERSEDED_2026_12_08.get(relative, ())
    ]
    assert missing == [], f"{relative}: missing {missing}"


@pytest.mark.parametrize("relative,needles", LANE_ABSENT, ids=[r for r, _ in LANE_ABSENT])
def test_lane_stale_wording_is_gone(relative, needles):  # awaits lanes B/C
    text = flat(read(relative))
    present = [n for n in needles if flat(n) in text]
    assert present == [], f"{relative}: still says {present}"
