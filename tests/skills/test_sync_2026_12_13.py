"""What the 2026-12-13 sync changed: SDK 0.2.193 / Claude Code 2.1.346, the renumbering, six articles.

Tests for the sixteenth upstream sync. The pins move to claude-agent-sdk 0.2.193 (PyPI only, the
code of v0.2.192) with its bundled Claude Code 2.1.346, and the docs were re-read at 2.1.346 (90 of
91 pages changed, most by a front-matter block; five new). 0.2.191 moved every `types.py` line past
312 (3025 -> 3230 lines), fixed the deferred-call resume for the bundled CLI, merged the `sandbox`
option into `settings` and declared 13 sandbox keys (exports 159 -> 167). `main`-only options are
labelled "unreleased on `main` as of 2026-12-13". Six more Anthropic articles (70-75), release
0.2.13. Written from the plan (`~/.claude/plans/sync-2026-12-13-plan.md`),
`.dev/UPSTREAM-DELTA-2026-12-13.md` and `.dev/CONTRACTS.md` §28; lane B's needles come from
`.dev/lanes/2026-12-13/lane-B-needles.md`, lane A's from `lane-A-needles.md`.

1. **Version and pins**: release 0.2.13; SDK 0.2.193 / CLI 2.1.346; docs and CI at 2.1.346.
2. **The renumbering**: rows present, old tokens absent (full tokens only).
3. **The surface**: 13 sandbox keys, 167 exports, `OPTION_NAMES` still 50.
4. **Stale wording** gone, unreleased labels present.
5. **The 75 Anthropic articles** and the 68 references.
6. **Needles** of lanes A and B.

Moved forward on 2026-12-20 (release 0.2.14, claude-agent-sdk 0.2.200 / Claude Code 2.1.353): the
pins, release, counts (52 options, 168 exports, 82 articles, 69 references) and the citations are
checked at their current values; the 0.2.193 citation of each renumbered row is mapped through
:data:`SHIFTED_2026_12_20`; the "unreleased on `main`" labels are gone because all three changes
shipped in 0.2.194; replaced needles are in :data:`SUPERSEDED_2026_12_20`.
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

NEW_NOTE = "re-read 2026-12-13 against claude-agent-sdk 0.2.193 / claude code 2.1.346 docs"
UNRELEASED = "unreleased on `main` as of 2026-12-13"


#: Needles the 2026-12-20 sync superseded (release 0.2.14: claude-agent-sdk 0.2.200 / Claude
#: Code 2.1.353; the three `main`-only changes shipped in 0.2.194, the pins and the references'
#: version lines moved); `test_sync_2026_12_20.py` pins the new wording. Compared flattened and
#: lower-cased.
SUPERSEDED_2026_12_20: dict[str, tuple[str, ...]] = {
    # the deferred-call paragraph was rewritten around the docs' SDK resume recipe
    "skills/agent-harness/references/hooks-catalog.md": (
        "**0.2.191 fixes both** (`57b4e4b`)",
        "with any cli other than the bundled one (`cli_path`, or one found on `path` when the "
        "wheel bundles none; 2.1.261+) or a custom `transport`, still pass the flag",
        "the deny held in 3 of 3 and an allow on an empty stream ran; the doubled flag is harmless",
    ),
    # Python still passes servers in argv on the new pin
    "skills/agent-harness/references/mcp-patterns.md": ("python 0.2.193 still passes",),
    # the two options are table rows from 0.2.194
    "skills/agent-review/references/options-reference.md": (
        "**unreleased on `main` as of 2026-12-13**",
    ),
    # the pin line, read date, export count and capability history moved to 0.2.200 / 2.1.353
    "skills/agent-sdk/references/environment.md": (
        "`claude-agent-sdk` **0.2.193** with its bundled claude code **2.1.346**",
        "read at claude code **2.1.346**",
        "159 → 167 exports",
        "**2.1.346 sends the same 27**",
    ),
    # the snapshots moved to `a1ee244` (v0.2.200) and `2e0468c` (2.1.353); the old ones are
    # now "previously ..."
    "THIRD_PARTY_NOTICES.md": (
        "snapshot: `fbab8c5` (`main` on 2026-12-13",
        "snapshot: `2c55fe5` (`main` on 2026-12-13; tag `v2.1.346` = `893f3dd`",
    ),
    # S2: `wait_for_background_agents` shipped in 0.2.194
    "skills/agent-design/references/tool-design.md": ("unreleased on `main` as of 2026-12-13",),
    # renumbered to 0.2.200 by lane A (`types.py:1994-2021`, `types.py:1936`)
    "skills/agent-debug/references/failure-shapes.md": ("types.py:1983-2009",),
    "skills/agent-deploy/references/observability-otel.md": ("types.py:1925",),
    # the pin sentence now reads "the pinned 0.2.200 bundles 2.1.353"
    "skills/agent-debug/references/evidence.md": ("the pinned 0.2.193 bundles 2.1.346",),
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


# -- 1. version and pins ------------------------------------------------------------


def test_the_pins_moved_to_0_2_193_and_2_1_346():
    """0.2.193 / 2.1.346 on 2026-12-13; moved forward to 0.2.200 / 2.1.353 on 2026-12-20."""
    import agent_sdk_skills as plugin

    assert (plugin.SDK_TARGET, plugin.CLI_BUNDLED_WITH_TARGET) == ("0.2.200", "2.1.353")
    assert plugin.SDK_MIN_SUPPORTED == "0.2.140", "the minimum does not move with the pin"
    assert plugin.DOCS_READ_AT_CLI == _runner().DOCS_READ_AT_CLI == "2.1.353"


def test_the_docs_re_read_is_dated_next_to_the_constant():
    for relative in ("lib/agent_sdk_skills/__init__.py", "runner/agent_sdk_evals/__init__.py"):
        text = code_flat(relative)
        assert "docs re-read 2026-12-13 (90 of 91 pages changed" in text, relative
        assert "2.1.340-2.1.346 changelogs folded" in text, relative


def test_the_library_records_the_0_2_191_to_0_2_193_releases():
    text = code_flat("lib/agent_sdk_skills/__init__.py")
    for needle in (
        "0.2.191 (2026-12-10, cli 2.1.341)",
        "0.2.193 (pypi 2026-12-11, no git tag; code = 0.2.192)",
        "`types.py` 3025 -> 3230 lines",
        "`claudeagentoptions` 2615, `client_app` 3108; checked 2026-12-13",
        "`ask_when_auto_mode_cannot_check`",
        # superseded 2026-12-20: the two options shipped in 0.2.194, 52 fields on 0.2.200
        "`wait_for_background_agents` (field 33, after",
        "claude-agent-sdk 0.2.200, 52 fields",
    ):
        assert needle in text, needle


def test_the_release_is_0_2_13_everywhere_lane_a_owns():
    """0.2.13 on 2026-12-13; moved forward to 0.2.14 on 2026-12-20."""
    import agent_sdk_skills as plugin

    assert plugin.__version__ == plugin.RUNNER_VERSION == _runner().RUNNER_VERSION == "0.2.14"
    for relative in (
        "runner/agent_sdk_evals/VERSION",
        "tests/fixtures/agents/ci_ready/evals/runner/agent_sdk_evals/VERSION",
    ):
        assert read(relative).strip() == "0.2.14", relative
    assert json.loads(read(".claude-plugin/plugin.json"))["version"] == "0.2.14"
    assert 'version = "0.2.14"' in read("pyproject.toml")
    assert 'return "0.2.14"' in read("tests/fixtures/bin/fake_sdk.py")
    assert "`0.2.14` for the other side" in flat(
        read("plugin-evals/runner-stale/graders/criteria.md")
    )


def test_the_fixtures_carry_0_2_13_and_the_new_pins():
    for aggregate in (PLUGIN_ROOT / "tests" / "fixtures" / "results").glob("*/aggregate.json"):
        payload = json.loads(aggregate.read_text(encoding="utf-8"))
        assert (payload["runner_version"], payload["sdk_version"], payload["cli_version"]) == (
            "0.2.14",
            "0.2.200",
            "2.1.353",
        ), aggregate
    assert "claude-agent-sdk==0.2.200" in read("tests/fixtures/agents/ci_ready/requirements.txt")


def test_the_stubs_the_venv_and_ci_follow_the_pin():
    stub = read("tests/fixtures/stubs/claude_agent_sdk/__init__.py")
    # moved forward on 2026-12-20: pin 0.2.200 / 2.1.353, fallback venv 0.2.193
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


def test_the_surface_test_measured_the_new_pin_and_keys_the_fallback_on_0_2_190():
    text = read("tests/lib/test_sdk_surface_live.py")
    # Moved forward on 2026-12-20: the pin is 0.2.200 and the fallback 0.2.193, so `line_on`
    # maps 0.2.200 numbers back to 0.2.193 (the 2026-12-13 map back to 0.2.190 is history).
    assert 'MEASURED_SDK = "0.2.200"' in text and 'MEASURED_CLI = "2.1.353"' in text
    assert "Re-run 2026-12-13 against 0.2.193" in text
    assert '"client_app": (3126, "client_app: str | None = None")' in text
    surface = _load("tests/lib/test_sdk_surface_live.py", "surface_live_12_13")
    assert set(surface.PREVIOUS_PIN_SHIFT) == {"0.2.193"}, "0.2.190 dropped"
    assert surface.line_on("0.2.200", 3126) == 3126
    for new, old in ((327, 319), (913, 905), (1353, 1345), (1368, 1360), (2489, 2477)):
        assert surface.line_on("0.2.193", new) == old, new
    for new, old in ((2647, 2662), (2601, 2615), (3117, 3099), (3126, 3108), (25, 25)):
        assert surface.line_on("0.2.193", new) == old, new
    with pytest.raises(AssertionError):
        surface.line_on("0.2.193", 2882)  # `wait_for_background_agents`: no 0.2.193 line


def test_the_changelog_records_the_release():
    text = read("runner/agent_sdk_evals/CHANGELOG.md")
    assert text.index("## 0.2.13 — 2026-12-13") < text.index("## 0.2.12 — 2026-12-08")
    section = flat(text.split("## 0.2.13 — 2026-12-13", 1)[1].split("## 0.2.12", 1)[0])
    for needle in (
        "`claude-agent-sdk` 0.2.193",
        "claude code 2.1.346",
        "`types.py:2615`",
        "`types.py:3108`",
        "exports 159 -> 167",
        "**no runner code change.**",
        UNRELEASED,
        "27 capabilities",
    ):
        assert needle in section, needle


def test_the_session_docstring_names_the_unreleased_wait():
    """Unreleased on 2026-12-13; superseded 2026-12-20: shipped in 0.2.194, runner-owned."""
    text = flat(read("runner/agent_sdk_evals/session.py"))
    assert "`wait_for_background_agents`" in text and UNRELEASED not in text
    assert "claude-agent-sdk 0.2.194 adds an opt-in" in text
    assert "it does not wait for background bash" in text


# -- 2. the renumbering ---------------------------------------------------------------

#: (file, the 0.2.193 citation, the 0.2.190 one it replaced), from
#: `.dev/measured/2026-12-13/types-renumber.md`. Full tokens only, never a bare number.
RENUMBERED = (
    ("lib/agent_sdk_skills/__init__.py", "`types.py:2615` of", "`types.py:2430` of"),
    (
        "lib/agent_sdk_skills/__init__.py",
        "`types.py:3108` on 0.2.193",
        "`types.py:2903` on 0.2.190",
    ),
    ("lib/agent_sdk_skills/budget.py", "types.py:1951 ResultMessage (0.2.193)", "types.py:1766"),
    ("lib/agent_sdk_skills/graders.py", "types.py:1951 ResultMessage (0.2.193)", "types.py:1766"),
    ("lib/agent_sdk_skills/evalcase.py", "types.py:2615 ClaudeAgentOptions", "types.py:2430"),
    ("lib/agent_sdk_skills/options_ast.py", "`types.py:1360` of", "`types.py:1192`"),
    ("lib/agent_sdk_skills/options_ast.py", "`types.py:1345` of 0.2.193", "`types.py:1177`"),
    ("lib/agent_sdk_skills/options_ast.py", "`types.py:905` of 0.2.193", "`types.py:904`"),
    ("runner/agent_sdk_evals/session.py", "`types.py:1990-2009` on 0.2.193", "types.py:1805-1824"),
    ("runner/agent_sdk_evals/faults.py", "`types.py:905`", "`types.py:904`"),
    ("skills/agent-review/scripts/_checks.py", "0.2.193 types.py:905 (", "types.py:904 ("),
    ("skills/agent-review/scripts/_checks.py", "types.py:2669 (permission_mode)", "types.py:2484"),
    ("skills/agent-review/scripts/_checks.py", ":767-854 (HookJSONOutput)", ":766-853"),
    ("skills/agent-review/scripts/_checks.py", "0.2.193 __init__.py:275", "__init__.py:267"),
    ("skills/agent-review/scripts/lint_agent.py", "0.2.193 types.py:3019", "types.py:2814"),
    ("skills/agent-review/scripts/lint_agent.py", "0.2.193 types.py:2796", "types.py:2611"),
    ("skills/agent-harness/scripts/lint_harness.py", "0.2.193 types.py:2846", "types.py:2661"),
    ("skills/agent-harness/scripts/gen_hook.py", "`types.py:655`, `:666`", "`types.py:654`"),
    ("skills/agent-review/references/options-reference.md", "types.py:2615-3108", "2430-2903"),
    ("skills/agent-review/references/review-checklist.md", "`:2615-3108`", "`:2430-2903`"),
    ("skills/agent-review/references/review-checklist.md", "`__init__.py:275`", "__init__.py:267"),
    (
        "skills/agent-review/references/model-policy.md",
        "`types.py:2714` (`model`)",
        "types.py:2529",
    ),
    ("skills/agent-review/references/load-check.md", "`types.py:2958` (`skills`)", "types.py:2773"),
    ("skills/agent-harness/references/hooks-catalog.md", "`types.py:325-338`", "types.py:324-337"),
    ("skills/agent-harness/references/hooks-catalog.md", "`:2823-2834`", "`:2638-2649`"),
    ("skills/agent-harness/references/permission-model.md", "`:2477-2566`", "`:2292-2381`"),
    ("skills/agent-harness/references/permission-model.md", "`:319`", "`:318`"),
    ("skills/agent-harness/references/mcp-patterns.md", "`types.py:1454`", "types.py:1269"),
    ("skills/agent-harness/references/mcp-patterns.md", "`__init__.py:275`", "__init__.py:267"),
    ("skills/agent-harness/references/mcp-patterns.md", "subprocess_cli.py:871-885", ":714-728"),
    ("skills/agent-harness/references/context-and-settings.md", "`types.py:2945`", "types.py:2760"),
    ("skills/agent-harness/references/subagent-design.md", "`types.py:2939`", "types.py:2754"),
    ("skills/agent-deploy/references/secure-deployment.md", "`types.py:2945`", "types.py:2760"),
    (
        "skills/agent-deploy/references/secure-deployment.md",
        "session_resume.py:365-393",
        ":352-380",
    ),
    ("skills/agent-deploy/references/hosting-options.md", "subprocess_cli.py:452", "cli.py:320"),
    ("skills/agent-deploy/references/hosting-options.md", "`:3072` (`session_store`)", "`:2867`"),
    ("skills/agent-deploy/references/cost-controls.md", "`types.py:2694`", "types.py:2509"),
    ("skills/agent-deploy/references/observability-otel.md", "`types.py:1925`", "types.py:1740"),
    ("skills/agent-debug/references/failure-shapes.md", "`types.py:1983-2009`", "1798-1824"),
    ("skills/agent-sdk/references/environment.md", "`types.py:3108` in 0.2.193", "types.py:2903"),
    (
        "skills/eval-run/references/cost-estimation.md",
        "`types.py:3099` in 0.2.193",
        "types.py:2894",
    ),
    ("tests/fixtures/stubs/claude_agent_sdk/__init__.py", "`types.py:905` of 0.2.193", ":904"),
    ("tests/skills/test_agent_review_scripts.py", "0.2.193 types.py:905", "types.py:904"),
    ("tests/skills/test_agent_harness_scripts.py", "0.2.193 types.py:2846", "types.py:2661"),
    ("tests/lib/test_options_ast.py", "`types.py:905`", "`types.py:904`"),
)


#: The 0.2.193 citation of a row above -> what it reads after the 2026-12-20 renumbering to
#: 0.2.200 (`.dev/measured/2026-12-20/types-renumber.md`; difflib over the two installed
#: `types.py` files; `subprocess_cli.py` 452 -> 501 and 871-885 -> 920-934, `__init__.py`
#: 275 -> 276; the `ClaudeAgentOptions` range ends at its new last field, 3142). Labels moved to
#: 0.2.200 in the same pass. A token missing here did not move (`session_resume.py`).
SHIFTED_2026_12_20 = {
    "`types.py:2615` of": "`types.py:2601` of",
    "`types.py:3108` on 0.2.193": "`types.py:3126` on 0.2.200",
    "types.py:1951 ResultMessage (0.2.193)": "types.py:1962 ResultMessage (0.2.200)",
    "types.py:2615 ClaudeAgentOptions": "types.py:2601 ClaudeAgentOptions",
    "`types.py:1360` of": "`types.py:1368` of",
    "`types.py:1345` of 0.2.193": "`types.py:1353` of 0.2.200",
    "`types.py:905` of 0.2.193": "`types.py:913` of 0.2.200",
    "`types.py:1990-2009` on 0.2.193": "`types.py:2001-2021` on 0.2.200",
    "`types.py:905`": "`types.py:913`",
    "0.2.193 types.py:905 (": "0.2.200 types.py:913 (",
    "types.py:2669 (permission_mode)": "types.py:2654 (permission_mode)",
    ":767-854 (HookJSONOutput)": ":775-862 (HookJSONOutput)",
    "0.2.193 __init__.py:275": "0.2.200 __init__.py:276",
    "0.2.193 types.py:3019": "0.2.200 types.py:3037",
    "0.2.193 types.py:2796": "0.2.200 types.py:2781",
    "0.2.193 types.py:2846": "0.2.200 types.py:2831",
    "`types.py:655`, `:666`": "`types.py:663`, `:674`",
    "types.py:2615-3108": "types.py:2601-3142",
    "`:2615-3108`": "`:2601-3142`",
    "`__init__.py:275`": "`__init__.py:276`",
    "`types.py:2714` (`model`)": "`types.py:2699` (`model`)",
    "`types.py:2958` (`skills`)": "`types.py:2976` (`skills`)",
    "`types.py:325-338`": "`types.py:333-346`",
    "`:2823-2834`": "`:2808-2819`",
    "`:2477-2566`": "`:2489-2578`",
    "`:319`": "`:327`",
    "`types.py:1454`": "`types.py:1462`",
    "subprocess_cli.py:871-885": "subprocess_cli.py:920-934",
    "`types.py:2945`": "`types.py:2963`",
    "`types.py:2939`": "`types.py:2957`",
    "subprocess_cli.py:452": "subprocess_cli.py:501",
    "`:3072` (`session_store`)": "`:3090` (`session_store`)",
    "`types.py:2694`": "`types.py:2679`",
    "`types.py:1925`": "`types.py:1936`",
    "`types.py:1983-2009`": "`types.py:1994-2021`",
    "`types.py:3108` in 0.2.193": "`types.py:3126` in 0.2.200",
    "`types.py:3099` in 0.2.193": "`types.py:3117` in 0.2.200",
    "0.2.193 types.py:905": "0.2.200 types.py:913",
}


@pytest.mark.parametrize(
    "relative,new,old", RENUMBERED, ids=[f"{Path(r).name}:{n}" for r, n, _ in RENUMBERED]
)
def test_the_citation_moved_to_its_0_2_193_line(relative, new, old):
    text = read(relative)
    current = SHIFTED_2026_12_20.get(new, new)
    assert current in text, f"{relative}: {current} missing (0.2.193: {new})"
    assert old not in text, f"{relative}: still cites {old}"
    if current != new:
        assert new not in text, f"{relative}: still cites the 0.2.193 {new}"


def test_the_renumber_artifacts_are_on_disk():
    measured = PLUGIN_ROOT / ".dev" / "measured" / "2026-12-13"
    if not measured.is_dir():
        pytest.skip(".dev/ is git-ignored build notes; absent in CI and in installed copies")
    report = (measured / "types-renumber.md").read_text(encoding="utf-8")
    assert "problems: 0" in report and "3025 -> 3230 lines" in report
    proof = (measured / "scripts" / "check_citations.out.md").read_text(encoding="utf-8")
    assert "Mismatches (count or text): 0." in proof


def test_the_frozen_history_keeps_its_numbers():
    """The CHANGELOG's older entries and the older sync tables are history."""
    assert read("runner/agent_sdk_evals/CHANGELOG.md").count("types.py:2813") >= 2
    assert "types.py:2430-2902" in read("tests/skills/test_sync_2026_11_28.py")
    assert "Re-run 2026-12-05 against 0.2.190" in read("tests/lib/test_sdk_surface_live.py")


def test_no_reference_cites_types_py_under_an_older_label():
    offenders = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in list(SKILLS.rglob("*.md")) + list(SKILLS.rglob("*.py"))
        if re.search(r"0\.2\.1(8\d|90) `?types\.py:", p.read_text(encoding="utf-8"))
    ]
    assert offenders == []


# -- 3. the surface --------------------------------------------------------------------


def test_the_option_names_stay_fifty():
    """Fifty on 0.2.193 (2026-12-13); superseded 2026-12-20: 0.2.194 added the two `main`
    options, so the list is 52, `client_app` second to last."""
    import agent_sdk_skills as plugin

    assert len(plugin.OPTION_NAMES) == 52 and plugin.OPTION_NAMES[-2] == "client_app"
    assert plugin.OPTION_NAMES[-1] == "ask_when_auto_mode_cannot_check"
    names = list(plugin.OPTION_NAMES)
    assert names[names.index("verbatim_prompts") + 1] == "wait_for_background_agents"
    assert tuple(_runner().OPTION_NAMES) == tuple(plugin.OPTION_NAMES)


def test_the_linter_accepts_the_thirteen_declared_sandbox_keys():
    from agent_sdk_skills.options_ast import (
        SANDBOX_DECLARED_KEYS,
        SANDBOX_FORWARDED_KEYS,
        SANDBOX_MANAGED_ONLY_KEYS,
        sandbox_problems,
    )

    assert len(SANDBOX_DECLARED_KEYS) == 13
    for key in ("credentials", "ripgrep", "allowAppleEvents", "enableWeakerNetworkIsolation"):
        assert key in SANDBOX_DECLARED_KEYS and sandbox_problems({key: {}}) == [], key
    assert set(SANDBOX_FORWARDED_KEYS) == {"allowNestedUserNamespaces", "allowNewRepositories"}
    assert set(SANDBOX_MANAGED_ONLY_KEYS) == {"bwrapPath", "socatPath"}
    assert "managed settings only" in sandbox_problems({"socatPath": "/usr/bin/socat"})[0]


def test_the_stub_exports_the_eight_sandbox_types():
    stub = read("tests/fixtures/stubs/claude_agent_sdk/__init__.py")
    for name in (
        "SandboxTlsTerminateConfig",
        "SandboxFilesystemConfig",
        "SandboxCredentialsConfig",
        "SandboxCredentialFileEntry",
        "SandboxCredentialEnvVarEntry",
        "SandboxAwsPair",
        "SandboxSigv4Config",
        "SandboxRipgrepConfig",
    ):
        assert f'"{name}"' in stub and f"class {name}(TypedDict" in stub, name
    # 167 on 0.2.193; 168 from 0.2.195 (`SDKControlSetPermissionModeResponse`)
    assert "the wheel's 168 exports" in stub


def test_interrupt_is_documented_as_a_typescript_callback_not_a_python_event():
    import agent_sdk_skills as plugin

    for path in (PLUGIN_ROOT / "lib", SKILLS / "agent-review" / "scripts"):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    import _checks

    assert "Interrupt" not in plugin.PYTHON_HOOK_EVENTS
    sentence = flat(_checks.SETTINGS_ONLY_HOOK_EVENTS["Interrupt"])
    assert "the typescript sdk takes it as a callback" in sentence
    assert "not in the python hookevent literal as of 0.2.193" in sentence


# -- 4. stale wording and labels -------------------------------------------------------


def _lane_a_docs():
    roots = ("agent-harness", "agent-sdk", "agent-review", "agent-deploy", "eval-run")
    return [p for r in roots for p in (SKILLS / r).rglob("*.md")]


@pytest.mark.parametrize(
    "pattern",
    (
        "not yet bundled",
        "unreleased on 2026-12-08",
        "unreleased on 2026-12-05",
        "no docs page names it",
        "changelog only):**",
        "`rmdir`, `mv`, `cp`",
        "pass that flag on every resume",
    ),
)
def test_stale_wording_is_gone_from_lane_a_docs(pattern):
    offenders = [
        str(p.relative_to(PLUGIN_ROOT)) for p in _lane_a_docs() if pattern in flat(p.read_text())
    ]
    assert offenders == [], pattern


def test_no_skill_or_library_file_calls_2_1_340_to_2_1_346_unbundled():
    for p in list(SKILLS.rglob("*.md")) + list((PLUGIN_ROOT / "lib").rglob("*.py")):
        text = flat(p.read_text(encoding="utf-8"))
        assert "not yet bundled" not in text, p


@pytest.mark.parametrize(
    "relative",
    (
        "skills/agent-harness/references/permission-model.md",
        "skills/agent-harness/references/subagent-design.md",
        "skills/agent-review/references/options-reference.md",
        "skills/agent-sdk/references/environment.md",
        "runner/agent_sdk_evals/session.py",
    ),
)
def test_main_only_sdk_changes_carry_the_dated_label(relative):
    """Present on 2026-12-13; superseded 2026-12-20: all three shipped in 0.2.194, so the
    label is gone and the release is named instead."""
    text = flat(read(relative))
    assert UNRELEASED not in text, relative
    assert "0.2.194" in text, relative


def test_the_acceptedits_row_says_mv_asks():
    text = flat(read("skills/agent-harness/references/permission-model.md"))
    assert "from 2.1.340 every `mv` asks" in text and "`bash(mv *)`" in text
    assert "measured 2026-12-13 on 2.1.346: `mv` reached `can_use_tool`" in text


def test_await_initialize_note_covers_any_unbundled_cli():
    """Reworded on 2026-12-20 when the deferred-call paragraph was rewritten."""
    text = flat(read("skills/agent-harness/references/hooks-catalog.md"))
    assert "with another cli (`cli_path`; 2.1.261+) or a custom `transport`" in text


# -- 5. the 75 articles and the 68 references -------------------------------------------

ARTICLES_70_75 = {
    70: (
        "https://claude.com/resources/articles/async-tools",
        "Keep agents working while they wait for tools",
        "2026-12-09",
        (
            "skills/agent-design/references/tool-design.md",
            "skills/agent-deploy/references/hosting-options.md",
        ),
    ),
    71: (
        "https://www.anthropic.com/research/multi-agent-governance",
        "The political economy of multi-agent governance",
        "2026-12-09",
        ("skills/agent-harness/references/subagent-design.md",),
    ),
    72: (
        "https://www.anthropic.com/research/long-running-claude",
        "Long-running Claude for scientific computing",
        "2026-03-23",
        (),
    ),
    73: (
        "https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more",
        "Steering Claude Code: when to use CLAUDE.md, skills, hooks, and subagents",
        "2026-06-18",
        ("skills/agent-harness/references/context-and-settings.md",),
    ),
    74: (
        "https://claude.com/resources/articles/the-advisor-strategy",
        "The advisor strategy: Give Sonnet an intelligence boost with Opus",
        "2026-04-09",
        (
            "skills/agent-review/references/model-policy.md",
            "skills/agent-deploy/references/cost-controls.md",
        ),
    ),
    75: (
        "https://www.anthropic.com/research/trustworthy-agents",
        "Trustworthy agents in practice",
        "2026-04-09",
        (
            "skills/agent-deploy/references/secure-deployment.md",
            "skills/agent-harness/references/permission-model.md",
        ),
    ),
}


def test_there_are_seventy_five_distinct_articles_in_the_notices():
    notices = read("THIRD_PARTY_NOTICES.md")
    rows = [line for line in notices.splitlines() if re.match(r"\| \d+ \|", line)]
    # 75 on 2026-12-13; 82 from 2026-12-20 (articles 76-82)
    assert [int(r.split("|")[1]) for r in rows] == list(range(1, 83))
    for number, (url, title, date, _) in ARTICLES_70_75.items():
        row = rows[number - 1]
        assert url in row and date in row and f'"{title}"' in row, number
    assert "articles 70–75 on 2026-12-13" in notices


@pytest.mark.parametrize("number", sorted(ARTICLES_70_75))
def test_the_article_is_cited_with_its_title_and_date(number):
    url, title, date, landings = ARTICLES_70_75[number]
    following = re.compile(
        re.escape(url.lower()) + r">?\)?\s*\(\s*\"" + re.escape(flat(title)) + r"\",\s*" + date
    )
    for relative in landings:
        assert following.search(flat(read(relative))), f"{relative}: #{number}"
    undated = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in skill_docs()
        if url in (text := p.read_text(encoding="utf-8")) and date not in text
    ]
    assert undated == []


@pytest.mark.parametrize("number", sorted(ARTICLES_70_75))
def test_the_notices_row_names_exactly_the_files_that_cite_the_article(number):
    url = ARTICLES_70_75[number][0]
    row = next(
        line
        for line in read("THIRD_PARTY_NOTICES.md").splitlines()
        if line.startswith(f"| {number} |")
    )
    named = set(re.findall(r"`([a-z-]+/(?:references/[a-z-]+|SKILL)\.md)`", row.rsplit("|", 2)[1]))
    citing = {
        str(p.relative_to(SKILLS)) for p in skill_docs() if url in p.read_text(encoding="utf-8")
    }
    assert named == citing


def test_no_benchmark_figure_from_the_advisor_article():
    for relative in (
        "skills/agent-review/references/model-policy.md",
        "skills/agent-deploy/references/cost-controls.md",
    ):
        section = flat(read(relative))
        assert not re.search(r"advisor[^.]{0,200}\d+(\.\d+)? ?%", section), relative


def test_there_are_68_references_within_the_size_cap():
    references = sorted(SKILLS.glob("*/references/*.md"))
    # 68 on 2026-12-13; 69 from 2026-12-20 (`agent-design/references/unattended-runs.md`)
    assert len(references) == 69
    sizes = {p.name: len(p.read_text(encoding="utf-8").splitlines()) for p in references}
    assert {n: s for n, s in sizes.items() if not 25 <= s <= 250} == {}
    long_skills = {
        p.parent.name: n
        for p in SKILLS.glob("*/SKILL.md")
        if (n := len(p.read_text(encoding="utf-8").splitlines())) > 200
    }
    assert long_skills == {}


def test_the_readme_states_the_pins_the_read_and_the_article_count():
    """Moved forward on 2026-12-20 (release 0.2.14, 82 articles)."""
    text = flat(read("README.md"))
    assert "release 0.2.14, checked against claude-agent-sdk 0.2.200" in text
    assert "documentation read at claude code 2.1.353 (2026-12-20)" in text
    assert "in 82 published anthropic articles" in text


# -- 6. lane needles --------------------------------------------------------------------

LANE_A_PRESENT = (
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "**0.2.191 fixes both** (`57b4e4b`)",
            "with any cli other than the bundled one (`cli_path`, or one found on `path` when the wheel bundles none; 2.1.261+) or a custom `transport`, still pass the flag",
            "the deny held in 3 of 3 and an allow on an empty stream ran; the doubled flag is harmless",
            "**`interrupt`** (2.1.335+, hooks page 2026-12-13)",
            "`context_window.context_window_size`",
            "inside a subagent, only that subagent stops",
            "a `stop` hook cannot keep claude working",
            "hook approvals in auto mode",
        ),
    ),
    (
        "skills/agent-harness/references/permission-model.md",
        (
            "from 2.1.340 every `mv` asks",
            "auto mode checks sandboxed bash like any command",
            "`ask_when_auto_mode_cannot_check=true`",
            "`toolpermissioncontext.auto_mode_unchecked`",
            "`updated_permissions` dropped",
            "permission to use <tool> has been denied.",
            "`sandbox-setup`",
            "oversight from each step to the whole strategy",
            "browser and simulator mcp actions",
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        (
            "`anthropic/maxresultsizechars`",
            "`[redacted]`",
            "`tools.listchanged`",
            "`toggle_mcp_server(name, false)`",
            "python 0.2.193 still passes",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            "`wait_for_background_agents=true`",
            "share one api rate limit and tool quota",
            "a `context: fork` skill reports hitting `maxturns`",
            "frontmatter is over 64 kb",
            "only before 2.1.329",
        ),
    ),
    (
        "skills/agent-harness/references/context-and-settings.md",
        (
            "**which channel for which instruction.**",
            "from 0.2.191 the two merge key by key",
            "can override the `env` option",
            "`--allow-account-switch`",
            "fixed in 0.2.191 for the bundled cli",
        ),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "**0.2.191+** passes `--await-initialize` itself",
            "merges into `settings`' `sandbox` block",
            "13 keys are declared",
            "**unreleased on `main` as of 2026-12-13**",
            "0.2.191+ no longer sends `--continue`",
            "the sdk docstring still says `true`",
        ),
    ),
    (
        "skills/agent-review/references/model-policy.md",
        (
            "## the advisor strategy",
            "`advisor_20260301`",
            "`advisormodel` setting and the `--advisor` flag",
            "the python sdk has no option for it",
            "cryptanalysis",
            "`lockedefortlevel`".replace("efort", "effort"),
        ),
    ),
    (
        "skills/agent-deploy/references/cost-controls.md",
        ("**some** helper calls", "an **advisor**", "`max_uses`"),
    ),
    (
        "skills/agent-deploy/references/hosting-options.md",
        (
            '`async_tools: {"type": "enabled"}`',
            "runtime is billed even while a call waits",
            "`always_ask`",
            "`claude_securestorage_config_dir`",
            "`customheadershelper`",
            "(bundled from sdk 0.2.193)",
        ),
    ),
    (
        "skills/agent-deploy/references/secure-deployment.md",
        (
            "**four layers, none of them a guarantee.**",
            "merges into `settings`' `sandbox` block",
            '`sandbox.credentials.preset: "none"`',
            "read-only inside the sandbox",
            "**a worked example on untrusted input**",
            "claude_code_shell_prefix",
            "`verbatim_prompts=true`",
            "`5484c26`",
        ),
    ),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "`claude-agent-sdk` **0.2.193** with its bundled claude code **2.1.346**",
            "read at claude code **2.1.346**",
            "159 → 167 exports",
            "**2.1.346 sends the same 27**",
        ),
    ),
    (
        "skills/agent-sdk/references/glossary.md",
        ("a typescript sdk callback", "0.2.191 fixed that for the bundled cli"),
    ),
    (
        "skills/eval-run/references/running-in-ci.md",
        ("**2.1.340–2.1.346 for a ci job**", "`bash(mv *)`", "bundled from sdk 0.2.193"),
    ),
    (
        "skills/eval-run/references/exit-codes.md",
        ("when a skill or custom command cannot build its prompt",),
    ),
    ("plugin-evals/README.md", ("on 2026-12-13 the local and bundled `claude` are **2.1.346**",)),
    (
        "README.md",
        ("release 0.2.13 moves the pins to claude-agent-sdk 0.2.193",),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "snapshot: `fbab8c5` (`main` on 2026-12-13",
            "snapshot: `2c55fe5` (`main` on 2026-12-13; tag `v2.1.346` = `893f3dd`",
            "snapshot: `5484c26` (2026-12-09",
            "on **2026-12-13** at claude code **2.1.346**",
        ),
    ),
)

LANE_A_ABSENT = (
    ("skills/agent-harness/references/hooks-catalog.md", ("pass that flag on every resume",)),
    ("skills/agent-harness/references/permission-model.md", ("python 0.2.190 has neither",)),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "`failifunavailable`, `filesystem` (`denywrite`) and `allownestedusernamespaces` "
            "(2.1.305) are forwarded",
            "unreleased on 2026-12-05",
        ),
    ),
    ("skills/agent-sdk/references/environment.md", ("npm `next`; 2.1.338 was never published",)),
    ("skills/agent-deploy/references/hosting-options.md", ("not yet bundled, 0.2.190",)),
)

LANE_A_REREAD = (
    "skills/agent-harness/references/hooks-catalog.md",
    "skills/agent-harness/references/permission-model.md",
    "skills/agent-harness/references/mcp-patterns.md",
    "skills/agent-harness/references/subagent-design.md",
    "skills/agent-harness/references/context-and-settings.md",
    "skills/agent-review/references/options-reference.md",
    "skills/agent-review/references/model-policy.md",
    "skills/agent-deploy/references/cost-controls.md",
    "skills/agent-deploy/references/hosting-options.md",
    "skills/agent-deploy/references/secure-deployment.md",
    "skills/agent-sdk/references/environment.md",
    "skills/agent-sdk/references/glossary.md",
    "skills/agent-sdk/references/capability-map.md",
    "skills/eval-run/references/running-in-ci.md",
    "skills/eval-run/references/exit-codes.md",
)

#: From `.dev/lanes/2026-12-13/lane-B-needles.md` (lane B's own files).
LANE_B_PRESENT = (
    (
        "skills/agent-design/references/tool-design.md",
        (
            "## slow tools",
            "`start_job` returns a job id at once",
            UNRELEASED,
            "`claudeagentoptions.wait_for_background_agents=true`",
            "it does not wait for background bash",
            "`wait_20261101`",
            "`capabilities.async_tools.supported`",
            "the agent sdk exposes none of it",
        ),
    ),
    (
        "skills/agent-design/references/subagent-decisions.md",
        (
            "## when subagents fail together",
            "the inverse is an advisor",
            "a first-claim rule needs claims that expire",
            "for the evidence they saw, not a conclusion",
        ),
    ),
    (
        "skills/agent-design/references/harness-pruning.md",
        ("rules the agents write themselves need it too", "(2026-12-09, article #71)"),
    ),
    (
        "skills/agent-design/references/long-running-harness.md",
        (
            "failed approaches and why",
            "test oracle",
            "commit after each unit of work",
            "from sdk 0.2.191 the sdk passes `--await-initialize` itself when it resumes with the "
            "bundled cli",
            "or with `cli_path` set to another cli (2.1.261+)",
        ),
    ),
    (
        "skills/agent-design/references/memory-design.md",
        ("portable long-term memory", "failed approaches with the reason"),
    ),
    ("skills/agent-design/references/context-engineering.md", ("(2026-06-18, article #73)",)),
    (
        "skills/agent-debug/references/failure-shapes.md",
        (
            "from 0.2.191 the sdk passes `--await-initialize` on a resume with the bundled cli",
            "`anyio.closedresourceerror`",
            "from 2.1.341 the sandbox hides saved ssh and cloud logins",
            "types.py:1983-2009",
        ),
    ),
    (
        "skills/agent-debug/references/triage.md",
        ("upgrade to 0.2.191+, which adds `--await-initialize` with the bundled cli",),
    ),
    (
        "skills/agent-debug/references/session-files.md",
        ("from 0.2.191 only when a session in it records this path",),
    ),
    (
        "skills/agent-deploy/references/observability-otel.md",
        (
            "failed turn now has span status error",
            "`otel_log_system_prompts=1`",
            "`cc_entrypoint`",
            "types.py:1925",
        ),
    ),
    ("skills/agent-debug/references/evidence.md", ("the pinned 0.2.193 bundles 2.1.346",)),
    (
        "skills/agent-create/references/eval-ready-architecture.md",
        ("let code, not the agent, decide what is proven.",),
    ),
    (
        "skills/eval-create/references/case-taxonomy.md",
        ("https://code.claude.com/docs/en/eval-builder",),
    ),
    ("skills/eval-analyze/references/efficiency.md", ("only some helper calls",)),
    ("skills/eval-ci/references/workflows.md", ("from 2.1.346 it is a note",)),
)

LANE_B_ABSENT = (
    (
        "skills/agent-design/references/long-running-harness.md",
        ("on 0.2.190 add", "not in the bundled 2.1.332"),
    ),
    ("skills/agent-debug/references/failure-shapes.md", ("types.py:1798-1824",)),
    ("skills/agent-debug/references/evidence.md", ("the pinned 0.2.189 bundles 2.1.332",)),
    ("skills/agent-deploy/references/observability-otel.md", ("types.py:1740",)),
)

LANE_B_REREAD = (
    "skills/agent-design/references/tool-design.md",
    "skills/agent-debug/references/failure-shapes.md",
    "skills/agent-debug/references/triage.md",
    "skills/agent-deploy/references/observability-otel.md",
    "skills/eval-criteria/references/grader-catalog.md",
    "skills/eval-analyze/references/efficiency.md",
)

PRESENT = LANE_A_PRESENT + LANE_B_PRESENT
ABSENT = LANE_A_ABSENT + LANE_B_ABSENT


@pytest.mark.parametrize("relative", LANE_A_REREAD + LANE_B_REREAD)
def test_the_re_read_files_carry_the_new_note(relative):
    assert NEW_NOTE in flat(read(relative)), relative


@pytest.mark.parametrize("relative,needles", PRESENT, ids=[r for r, _ in PRESENT])
def test_this_syncs_facts_are_present(relative, needles):
    text = flat(read(relative))
    missing = [
        n for n in needles if flat(n) not in text and not _superseded_2026_12_20(relative, n)
    ]
    assert missing == [], f"{relative}: missing {missing}"


@pytest.mark.parametrize("relative,needles", ABSENT, ids=[r for r, _ in ABSENT])
def test_the_stale_wording_is_gone(relative, needles):
    text = flat(read(relative))
    present = [n for n in needles if flat(n) in text]
    assert present == [], f"{relative}: still says {present}"
