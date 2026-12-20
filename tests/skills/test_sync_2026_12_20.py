"""What the 2026-12-20 sync changed: SDK 0.2.200 / Claude Code 2.1.353, two options, seven articles.

Tests for the seventeenth upstream sync. The pins move to claude-agent-sdk 0.2.200 with its bundled
Claude Code 2.1.353, and the docs were re-read at 2.1.353 (65 pages changed, none added). 0.2.194
released the two options that were `main`-only on 2026-12-13 (`wait_for_background_agents`,
`ask_when_auto_mode_cannot_check`: 52 options) and moved every `types.py` line from 292 on (3230 ->
3274 lines); 0.2.195 (PyPI only, no git tag) made `set_permission_mode()` return the mode in effect
(exports 167 -> 168); 0.2.196 stops the CLI on a cancelled close; 0.2.198 honours `NotRequired` tool
inputs. Seven more Anthropic articles (76-82), one new reference (`unattended-runs.md`, 69 in all),
release 0.2.14. Written from the plan (`~/.claude/plans/sync-2026-12-20-plan.md`),
`.dev/UPSTREAM-DELTA-2026-12-20.md` and `.dev/CONTRACTS.md` §29; both lanes' needles are copied
here as literals (the lane files under the git-ignored `.dev/` are never read at run time).

1. **Version and pins**: release 0.2.14; SDK 0.2.200 / CLI 2.1.353; docs and CI at 2.1.353.
2. **The renumbering**: rows present, old tokens absent (full tokens only).
3. **The surface**: 52 option names in order, `wait_for_background_agents` runner-owned, 168 exports.
4. **Stale wording** gone: no "unreleased on `main`", no `-> None` claim, no "take patch releases
   continuously", the multi-defer warning, "0.2.193 has neither"; the advisor deprecation stated.
5. **The 82 Anthropic articles** and the 69 references.
6. **Needles** of lanes A and B.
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

NEW_NOTE = "re-read 2026-12-20 against claude-agent-sdk 0.2.200 / claude code 2.1.353 docs"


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


def test_the_pins_moved_to_0_2_200_and_2_1_353():
    import agent_sdk_skills as plugin

    assert (plugin.SDK_TARGET, plugin.CLI_BUNDLED_WITH_TARGET) == ("0.2.200", "2.1.353")
    assert plugin.SDK_MIN_SUPPORTED == "0.2.140", "the minimum does not move with the pin"
    assert plugin.DOCS_READ_AT_CLI == _runner().DOCS_READ_AT_CLI == "2.1.353"


def test_the_docs_re_read_is_dated_next_to_the_constant():
    for relative in ("lib/agent_sdk_skills/__init__.py", "runner/agent_sdk_evals/__init__.py"):
        text = code_flat(relative)
        assert "docs re-read 2026-12-20 (65 pages changed, 0 new), cli 2.1.353" in text, relative
        assert "2.1.347-2.1.353" in text, relative


def test_the_library_records_the_0_2_194_to_0_2_200_releases():
    text = code_flat("lib/agent_sdk_skills/__init__.py")
    for needle in (
        "0.2.194 (2026-12-15, cli 2.1.347) adds `wait_for_background_agents`",
        "`option_names` is 52",
        "0.2.195 (pypi only, no git tag",
        "wheel compared 2026-12-20",
        "0.2.196 (cli 2.1.349) stops the cli when a close is cancelled",
        "0.2.198 (cli 2.1.351) honours `notrequired` tool inputs",
        "`types.py` 3230 -> 3274 lines",
        "`claudeagentoptions` 2601-3142",
        "claude-agent-sdk 0.2.200, 52 fields",
    ):
        assert needle in text, needle
    assert "unreleased; `option_names` stays 50" not in text


def test_the_release_is_0_2_14_everywhere_lane_a_owns():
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
    for config in list((PLUGIN_ROOT / "tests" / "fixtures").rglob("eval_config.json")) + list(
        (PLUGIN_ROOT / "tests" / "runner" / "fixtures").rglob("eval_config.json")
    ):
        if "stale_runner" in config.parts:
            continue  # deliberately old: the DEP001/CFG050 fixture
        assert json.loads(config.read_text(encoding="utf-8"))["runner_version"] == "0.2.14", config


def test_the_fixtures_carry_0_2_14_and_the_new_pins():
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


def test_the_surface_test_measured_the_new_pin_and_keys_the_fallback_on_0_2_193():
    text = read("tests/lib/test_sdk_surface_live.py")
    assert 'MEASURED_SDK = "0.2.200"' in text and 'MEASURED_CLI = "2.1.353"' in text
    assert "Re-run 2026-12-20 against 0.2.200" in text
    assert '"client_app": (3126, "client_app: str | None = None")' in text
    surface = _load("tests/lib/test_sdk_surface_live.py", "surface_live_12_20")
    assert set(surface.PREVIOUS_PIN_SHIFT) == {"0.2.193"}, "0.2.190 dropped"
    assert surface.line_on("0.2.200", 3126) == 3126
    for new, old in ((25, 25), (304, 296), (913, 905), (1368, 1360), (1962, 1951), (2001, 1990)):
        assert surface.line_on("0.2.193", new) == old, new
    for new, old in ((2601, 2615), (2654, 2669), (2831, 2846), (3037, 3019), (3126, 3108)):
        assert surface.line_on("0.2.193", new) == old, new
    for new_only in (292, 2882, 3142):  # the 0.2.194 fields: no 0.2.193 line
        with pytest.raises(AssertionError):
            surface.line_on("0.2.193", new_only)


def test_the_changelog_records_the_release():
    text = read("runner/agent_sdk_evals/CHANGELOG.md")
    assert text.index("## 0.2.14 — 2026-12-20") < text.index("## 0.2.13 — 2026-12-13")
    section = flat(text.split("## 0.2.14 — 2026-12-20", 1)[1].split("## 0.2.13", 1)[0])
    for needle in (
        "`claude-agent-sdk` 0.2.200",
        "claude code 2.1.353",
        "`types.py:2601-3142`",
        "**52 option names.**",
        "**`wait_for_background_agents` is runner-owned**",
        "**no behaviour change in the session loop.**",
        "`ce05c75`",
        "exports 167 -> 168",
    ):
        assert needle in section, needle


def test_the_session_docstring_says_the_wait_is_released_and_runner_owned():
    text = flat(read("runner/agent_sdk_evals/session.py"))
    assert "claude-agent-sdk 0.2.194 adds an opt-in `wait_for_background_agents`" in text
    assert "makes the option runner-owned" in text
    assert "keep the last nonzero value, never sum them" in text


# -- 2. the renumbering ---------------------------------------------------------------

#: (file, a full token on 0.2.200 numbering, the 0.2.193 token it replaced). Full tokens
#: only: a bare number would collide (old 296 is new 304, old 304 is new 312).
RENUMBERED = (
    ("skills/agent-review/references/options-reference.md", "types.py:2601-3142", "types.py:2615-3108"),
    ("skills/agent-review/references/review-checklist.md", "`:2601-3142` (the 52 fields)", "`:2615-3108`"),
    ("lib/agent_sdk_skills/__init__.py", "`types.py:3126` on 0.2.200", "`types.py:3108` on 0.2.193"),
    ("lib/agent_sdk_skills/__init__.py", "`types.py:913` on 0.2.200", "`types.py:905` on 0.2.193"),
    ("lib/agent_sdk_skills/budget.py", "types.py:1962 ResultMessage (0.2.200)", "types.py:1951"),
    ("lib/agent_sdk_skills/graders.py", "types.py:1962 ResultMessage (0.2.200)", "types.py:1951"),
    ("lib/agent_sdk_skills/evalcase.py", "types.py:2601 ClaudeAgentOptions (0.2.200) (52 fields)", "types.py:2615"),
    ("lib/agent_sdk_skills/options_ast.py", "`types.py:1368` of claude-agent-sdk", "`types.py:1360`"),
    ("lib/agent_sdk_skills/options_ast.py", "`types.py:1353` of 0.2.200", "`types.py:1345`"),
    ("lib/agent_sdk_skills/mocks.py", "0.2.200 __init__.py:506-544", "__init__.py:485-523"),
    ("runner/agent_sdk_evals/session.py", "`types.py:2001-2021` on 0.2.200", "`types.py:1990-2009`"),
    ("runner/agent_sdk_evals/faults.py", "`types.py:913`", "`types.py:905`"),
    ("skills/agent-review/scripts/_checks.py", "0.2.200 types.py:913 (HookMatcher.on_failure)", "types.py:905"),
    ("skills/agent-review/scripts/_checks.py", ":775-862 (HookJSONOutput)", ":767-854"),
    ("skills/agent-review/scripts/_checks.py", "0.2.200 __init__.py:276 (SdkMcpTool)", "__init__.py:275"),
    ("skills/agent-review/scripts/lint_agent.py", "0.2.200 types.py:3037", "types.py:3019"),
    ("skills/agent-review/scripts/lint_agent.py", "0.2.200 types.py:2781", "types.py:2796"),
    ("skills/agent-harness/scripts/lint_harness.py", "0.2.200 types.py:2831", "types.py:2846"),
    ("skills/agent-harness/scripts/gen_hook.py", "`types.py:663`, `:674`", "`types.py:655`"),
    ("skills/agent-harness/references/hooks-catalog.md", "`types.py:333-346`", "`types.py:325-338`"),
    ("skills/agent-harness/references/permission-model.md", "`types.py:304-312`", "`types.py:296-304`"),
    ("skills/agent-harness/references/permission-model.md", "`:327` (`CanUseTool`)", "`:319` (`CanUseTool`)"),
    ("skills/agent-harness/references/mcp-patterns.md", "`__init__.py:276` (`SdkMcpTool`)", "`__init__.py:275`"),
    ("skills/agent-harness/references/mcp-patterns.md", "subprocess_cli.py:920-934", "subprocess_cli.py:871-885"),
    ("skills/agent-harness/references/mcp-patterns.md", "`client.py:517` (`get_mcp_status`)", "`client.py:471`"),
    ("skills/agent-harness/references/context-and-settings.md", "`types.py:2963` (`setting_sources`)", "`types.py:2945`"),
    ("skills/agent-harness/references/subagent-design.md", "`types.py:2957`", "`types.py:2939`"),
    ("skills/agent-deploy/references/hosting-options.md", "subprocess_cli.py:501", "subprocess_cli.py:452"),
    ("skills/agent-deploy/references/secure-deployment.md", "`types.py:2963` (`setting_sources`)", "`types.py:2945`"),
    ("skills/agent-deploy/references/cost-controls.md", "`types.py:2679` (`max_turns`)", "`types.py:2694`"),
    ("skills/agent-deploy/references/observability-otel.md", "`types.py:1936` (`ModelUsage`)", "`types.py:1925`"),
    ("skills/agent-debug/references/failure-shapes.md", "`types.py:1994-2021`", "`types.py:1983-2009`"),
    ("skills/agent-review/references/model-policy.md", "`types.py:2699` (`model`)", "`types.py:2714`"),
    ("skills/agent-review/references/load-check.md", "`types.py:2976` (`skills`)", "`types.py:2958`"),
    ("skills/eval-run/references/cost-estimation.md", "(`types.py:3117` in 0.2.200)", "`types.py:3099`"),
    ("tests/fixtures/stubs/claude_agent_sdk/__init__.py", "`types.py:913` of 0.2.200", "`types.py:905`"),
    ("tests/lib/test_options_ast.py", "`types.py:913`", "`types.py:905`"),
    ("tests/skills/test_agent_review_scripts.py", "0.2.200 types.py:877 (HookCallback)", "types.py:869"),
    ("tests/skills/test_agent_harness_scripts.py", "0.2.200 types.py:2831", "types.py:2846"),
)  # fmt: skip


@pytest.mark.parametrize(
    "relative,new,old", RENUMBERED, ids=[f"{Path(r).name}:{n}" for r, n, _ in RENUMBERED]
)
def test_the_citation_moved_to_its_0_2_200_line(relative, new, old):
    text = read(relative)
    assert new in text, f"{relative}: {new} missing"
    assert old not in text, f"{relative}: still cites {old}"


def test_the_renumber_artifacts_are_on_disk():
    measured = PLUGIN_ROOT / ".dev" / "measured" / "2026-12-20"
    if not measured.is_dir():
        pytest.skip(".dev/ is git-ignored build notes; absent in CI and in installed copies")
    report = (measured / "types-renumber.md").read_text(encoding="utf-8")
    assert "problems: 0" in report and "3230 -> 3274 lines" in report
    proof = (measured / "scripts" / "check_citations.out.md").read_text(encoding="utf-8")
    assert "Mismatches (count or text): 0." in proof
    assert "Numbers at HEAD: 159; now: 159" in proof


def test_the_frozen_history_keeps_its_numbers():
    """The CHANGELOG's older entries and the surface test's re-run log are history."""
    changelog = read("runner/agent_sdk_evals/CHANGELOG.md")
    assert "`types.py:2615`" in changelog and "`types.py:3108`" in changelog  # the 0.2.13 entry
    assert "Re-run 2026-12-13 against 0.2.193" in read("tests/lib/test_sdk_surface_live.py")


def test_no_reference_cites_types_py_under_an_older_label():
    offenders = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in list(SKILLS.rglob("*.md")) + list(SKILLS.rglob("*.py"))
        if re.search(r"0\.2\.1(8\d|9\d) `?types\.py:", p.read_text(encoding="utf-8"))
    ]
    assert offenders == []


# -- 3. the surface --------------------------------------------------------------------

FIFTY_ON_0_2_193 = (
    "tools", "allowed_tools", "system_prompt", "mcp_servers", "strict_mcp_config",
    "permission_mode", "continue_conversation", "resume", "session_id", "max_turns",
    "max_budget_usd", "disallowed_tools", "model", "fallback_model", "betas",
    "permission_prompt_tool_name", "cwd", "cli_path", "settings", "add_dirs", "env",
    "extra_args", "max_buffer_size", "debug_stderr", "stderr", "can_use_tool", "hooks", "user",
    "include_partial_messages", "include_hook_events", "forward_subagent_text",
    "verbatim_prompts", "fork_session", "resume_session_at", "resume_drops_turn", "agents",
    "setting_sources", "skills", "sandbox", "plugins", "max_thinking_tokens", "thinking",
    "effort", "output_format", "enable_file_checkpointing", "session_store",
    "session_store_flush", "load_timeout_ms", "task_budget", "client_app",
)  # fmt: skip


def test_the_option_names_are_fifty_two_in_declaration_order():
    import agent_sdk_skills as plugin

    names = list(plugin.OPTION_NAMES)
    assert len(names) == 52 and names[-1] == "ask_when_auto_mode_cannot_check"
    assert names[names.index("verbatim_prompts") + 1] == "wait_for_background_agents"
    assert [
        n
        for n in names
        if n not in ("wait_for_background_agents", "ask_when_auto_mode_cannot_check")
    ] == list(FIFTY_ON_0_2_193)
    assert tuple(_runner().OPTION_NAMES) == tuple(plugin.OPTION_NAMES)


def test_wait_for_background_agents_is_runner_owned_and_the_other_is_overridable():
    import agent_sdk_skills as plugin

    runner = _runner()
    for module in (plugin, runner):
        assert "wait_for_background_agents" in module.RUNNER_OWNED_OPTIONS
        assert "wait_for_background_agents" not in module.OVERRIDABLE_OPTIONS
        assert "ask_when_auto_mode_cannot_check" in module.OVERRIDABLE_OPTIONS


def test_the_stub_mirrors_the_0_2_194_and_0_2_195_surface():
    stub = read("tests/fixtures/stubs/claude_agent_sdk/__init__.py")
    assert "the stub mirrors a subset of the wheel's 168 exports" in flat(stub)
    assert '"ToolPermissionContext", "SDKControlSetPermissionModeResponse"' in stub
    assert "auto_mode_unchecked: bool = False" in stub
    assert "-> SDKControlSetPermissionModeResponse | None:" in stub
    assert "wait_for_background_agents: bool = False" in stub
    assert "ask_when_auto_mode_cannot_check: bool = False" in stub


def test_the_offline_checks_are_on_disk():
    live = PLUGIN_ROOT / ".dev" / "measured" / "2026-12-20" / "live"
    if not live.is_dir():
        pytest.skip(".dev/ is git-ignored build notes; absent in CI and in installed copies")
    new = json.loads((live / "offline-0.2.200.json").read_text(encoding="utf-8"))
    old = json.loads((live / "offline-0.2.193.json").read_text(encoding="utf-8"))
    assert (new["options"], new["exports"], old["options"], old["exports"]) == (52, 168, 50, 167)
    assert new["s6_required"] == {"Total": ["path"], "Partial": ["path"]}
    assert old["s6_required"]["Total"] == ["limit", "path"]


# -- 4. stale wording and new statements -----------------------------------------------


def _sentences(pattern: str):
    rx = re.compile(pattern)
    found = []
    for path in sorted(SKILLS.rglob("*.md")) + [PLUGIN_ROOT / "README.md"]:
        for sentence in re.split(r"(?<=[.!?])\s+", flat(path.read_text(encoding="utf-8"))):
            if rx.search(sentence):
                found.append((str(path.relative_to(PLUGIN_ROOT)), sentence[:200]))
    return found


def test_no_unreleased_on_main_label_is_left():
    offenders = []
    roots = [SKILLS, PLUGIN_ROOT / "lib", PLUGIN_ROOT / "runner"]
    files = [PLUGIN_ROOT / "README.md"] + [
        p for root in roots for p in root.rglob("*") if p.suffix in (".md", ".py")
    ]
    for path in files:
        if path.name == "CHANGELOG.md":
            continue  # the 0.2.13 entry is history
        if "unreleased on `main`" in flat(path.read_text(encoding="utf-8")):
            offenders.append(str(path.relative_to(PLUGIN_ROOT)))
    assert offenders == []


@pytest.mark.parametrize(
    "pattern",
    (
        r"still returns `none`",
        r"take patch releases continuously",
        r"it is ignored with a warning",
        r"0\.2\.193 has neither",
        r"all 50 options",
        r"the 50 fields",
    ),
)
def test_stale_wording_is_gone(pattern):
    assert _sentences(pattern) == []


def test_the_advisor_deprecation_is_stated():
    for relative in (
        "skills/agent-review/references/model-policy.md",
        "skills/agent-deploy/references/cost-controls.md",
    ):
        text = flat(read(relative))
        assert "deprecated and turn" in text and "january 2027" in text, relative
        assert "claude_code_enable_deprecated_advisor=1" in text, relative


def test_the_concurrency_default_is_given_from_both_sources():
    for relative in (
        "skills/agent-harness/references/subagent-design.md",
        "skills/agent-deploy/references/cost-controls.md",
        "skills/agent-sdk/references/environment.md",
    ):
        text = flat(read(relative))
        assert "at least 20" in text and "64" in text and "2.1.349" in text, relative


def test_the_auto_mode_date_and_the_sdk_denial_are_stated():
    text = flat(read("skills/agent-harness/references/permission-model.md"))
    assert "2027-02-16 18:00 utc" in text
    assert "by default, the agent sdk it is a **denial**" in text
    assert "auto mode needs a newer version of claude code" in text


# -- 5. the 82 articles and the 69 references -------------------------------------------

ARTICLES_76_82 = {
    76: (
        "https://claude.dev/blog/rethinking-claude-code-best-practices/",
        "Rethinking Claude Code best practices",
        "2026-12-16",
    ),
    77: (
        "https://claude.com/resources/articles/how-teams-evaluate-new-models",
        "How six teams evaluate new models",
        "2026-12-17",
    ),
    78: (
        "https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start",
        "The path to an AI-native SDLC: where and how to start",
        "2026-12-17",
    ),
    79: (
        "https://claude.com/resources/articles/subagents-in-claude-code",
        "How and when to use subagents in Claude Code",
        "2026-04-07",
    ),
    80: (
        "https://claude.com/resources/articles/how-to-configure-hooks",
        "Claude Code power user customization: How to configure hooks",
        "2025-12-11",
    ),
    81: (
        "https://claude.com/resources/articles/getting-started-with-loops",
        "Loop engineering: Getting started with loops",
        "2026-06-30",
    ),
    82: (
        "https://claude.com/resources/articles/building-agents-with-skills-equipping-agents-for-specialized-work",
        "Building agents with Agent Skills",
        "2026-01-22",
    ),
}

#: Lane A's landings (lane B's are in its needles below).
LANE_A_LANDINGS = {
    76: (
        "skills/agent-harness/references/permission-model.md",
        "skills/agent-deploy/references/secure-deployment.md",
        "skills/agent-harness/references/hooks-catalog.md",
    ),
    77: ("skills/agent-review/references/model-policy.md",),
    79: ("skills/agent-harness/references/subagent-design.md",),
    80: ("skills/agent-harness/references/hooks-catalog.md",),
    82: ("skills/agent-harness/references/context-and-settings.md",),
}


def test_there_are_eighty_two_distinct_articles_in_the_notices():
    notices = read("THIRD_PARTY_NOTICES.md")
    rows = [line for line in notices.splitlines() if re.match(r"\| \d+ \|", line)]
    assert [int(r.split("|")[1]) for r in rows] == list(range(1, 83))
    for number, (url, title, date) in ARTICLES_76_82.items():
        row = rows[number - 1]
        assert url in row and date in row and f'"{title}"' in row, number
    assert "articles 76–82 on 2026-12-20" in notices
    assert "61, 63 and 76, anthropic's developer blog" in flat(notices)


@pytest.mark.parametrize("number", sorted(ARTICLES_76_82))
def test_the_article_is_cited_with_its_title_and_date(number):
    url, title, date = ARTICLES_76_82[number]
    following = re.compile(
        re.escape(url.lower()) + r">?\)?\s*\(\s*\"" + re.escape(flat(title)) + r"\",\s*" + date
    )
    citing = [p for p in skill_docs() if url in p.read_text(encoding="utf-8")]
    assert citing, f"#{number} is cited nowhere"
    for path in citing:
        assert following.search(flat(path.read_text(encoding="utf-8"))), f"{path.name}: #{number}"
    for relative in LANE_A_LANDINGS.get(number, ()):
        assert url in read(relative), f"{relative}: #{number}"


@pytest.mark.parametrize("number", sorted(ARTICLES_76_82))
def test_the_notices_row_names_exactly_the_files_that_cite_the_article(number):
    url = ARTICLES_76_82[number][0]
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


def test_no_company_figures_from_articles_77_and_78():
    """Customer stories, cited for method only: no percentage within a sentence that cites them."""
    for url in (ARTICLES_76_82[77][0], ARTICLES_76_82[78][0]):
        for path in skill_docs():
            text = flat(path.read_text(encoding="utf-8"))
            for sentence in re.split(r"(?<=[.!?])\s+", text):
                if url in sentence:
                    assert not re.search(r"\d+(\.\d+)? ?%", sentence.split(url)[1][:300]), path


def test_there_are_69_references_within_the_size_cap():
    references = sorted(SKILLS.glob("*/references/*.md"))
    assert len(references) == 69
    assert (SKILLS / "agent-design" / "references" / "unattended-runs.md").is_file()
    sizes = {p.name: len(p.read_text(encoding="utf-8").splitlines()) for p in references}
    assert {n: s for n, s in sizes.items() if not 25 <= s <= 250} == {}
    long_skills = {
        p.parent.name: n
        for p in SKILLS.glob("*/SKILL.md")
        if (n := len(p.read_text(encoding="utf-8").splitlines())) > 200
    }
    assert long_skills == {}


def test_the_readme_states_the_pins_the_read_and_the_article_count():
    text = flat(read("README.md"))
    assert "release 0.2.14, checked against claude-agent-sdk 0.2.200" in text
    assert "documentation read at claude code 2.1.353 (2026-12-20)" in text
    assert "in 82 published anthropic articles" in text
    assert "`unattended-runs.md`" in text


# -- 6. lane needles --------------------------------------------------------------------

#: Lane A (`.dev/lanes/2026-12-20/lane-A-needles.md`, copied here as literals).
LANE_A_PRESENT = (
    ("skills/agent-review/references/options-reference.md", (
        "# `ClaudeAgentOptions`: all 52 fields",
        "52 from 0.2.194 (`wait_for_background_agents`, `ask_when_auto_mode_cannot_check`)",
        "| `ask_when_auto_mode_cannot_check` | `bool` | `False` | O | 0.2.194+, Claude Code 2.1.339+",
        "| `wait_for_background_agents` | `bool` | `False` | R | 0.2.194+, Claude Code 2.1.284+",
        "SDK source and CHANGELOG, not on the Python page as of 2026-12-20",
        "a rejected API key gave `Invalid API key · Fix external API key` on 2.1.353",
        "an MCP tool is pre-approved by its full name `mcp__<server>__<tool>`",
        "CLI 2.1.353 sends 33",
    )),
    ("skills/agent-sdk/references/environment.md", (
        "`claude-agent-sdk` **0.2.200** with its bundled Claude Code **2.1.353**",
        "docs re-read 2026-12-20: 65 pages changed, none new",
        "**0.2.195** (PyPI only, no git tag, CLI 2.1.348; wheel compared 2026-12-20)",
        "**0.2.196** (CLI 2.1.349): the CLI is stopped even when `disconnect()`/`close()` is cancelled",
        "**0.2.198** (CLI 2.1.351)",
        "**33 on 2.1.353**",
        "**New on 2026-12-20**",
        "`CLAUDE_CODE_MAX_TOOL_USE_CONCURRENCY` (2.1.348+",
        "Numeric variables now accept `2e3` and `64_000`",
    )),
    ("skills/agent-harness/references/permission-model.md", (
        "**Auto mode's check moves to the server; Claude Code's own requests end 2027-02-16 18:00 UTC**",
        "`API Error: 400 Auto mode needs a newer version of Claude Code`",
        "**`ask_when_auto_mode_cannot_check=True`** (0.2.194+, Claude Code 2.1.339+",
        "any custom auto mode block rule in the session still deny",
        "**Switching mode mid-session.**",
        "then a plain `Exception` for `bypassPermissions` in a session not started with it",
        "a read-only Bash command **with shell syntax** no longer does so",
        "`ls $(pwd)` and `echo ${HOME}` reached `can_use_tool`",
        "**`xargs` (2.1.347):**",
        "the sources disagree as of 2026-12-20, so use `disallowed_tools`",
        "**Old allow rules in an unattended run.**",
    )),
    ("skills/agent-harness/references/hooks-catalog.md", (
        "**Pick the event from the job** (article 80",
        "**Several deferred calls in one response** (2.1.349+)",
        "**Resuming from an SDK app** (hooks page, 2026-12-20)",
        "an `attachments` array for images and documents",
        "From 2.1.353 it can block a subagent that reports through `SubagentHandback`",
        "An `agent` hook on this event is skipped",
        "**A `Stop` check that runs the tests** must exit 2",
        "**2.1.347–2.1.353** (changelog, paraphrased; hooks page 2026-12-20)",
        "put the secret in a variable at the start of the command",
    )),
    ("skills/agent-harness/references/subagent-design.md", (
        "the condition to delegate on",
        "the 2.1.349 changelog raises it to 64",
        "set `wait_for_background_agents=True` (0.2.194+",
        "from 2.1.352 background subagents in `-p`/SDK resume as soon as their command",
        "combined subagent descriptions over 15,000 tokens raise a warning",
    )),
    ("skills/agent-harness/references/mcp-patterns.md", (
        "**Optional inputs (0.2.198):**",
        "`required` was `[\"limit\", \"path\"]` on 0.2.193, `[\"path\"]` on 0.2.200",
        "generally available from 2.1.353",
        "its MCP servers load only with `\"user\"` (user scope) or `\"local\"` (local scope)",
        "with input kept open until the task ends",
        "**TypeScript diverges, Python doesn't follow (0.2.200).**",
    )),
    ("skills/agent-harness/references/context-and-settings.md", (
        "a `cwd` the app does not trust",
        "From 2.1.347 a set `CLAUDE_CONFIG_DIR` also stops `~/.claude` instructions loading",
        "add `@~/.claude/CLAUDE.md` to keep it",
        "**Forks** (`fork_session()`): from 0.2.195",
        "roughly a hundred tokens each, article 82's figure",
    )),
    ("skills/agent-deploy/references/secure-deployment.md", (
        "**Bash sandboxing is not a security boundary**",
        "**Working directories you don't trust**",
        "a user-level hook with a relative command (`./check.sh`) still runs the directory's file",
        "**Deny rules for what can't be undone** (article 76)",
        "`sandbox.network.allowLocalPorts` (macOS, 2.1.352)",
    )),
    ("skills/agent-deploy/references/hosting-options.md", (
        "**Patch releases can include breaking changes**",
        "**A cancelled close used to leave Claude Code running.**",
        "from 0.2.196 (#1632)",
        "`x-api-key` is now set only by",
        "the API's TLS certificates move to P-384 keys and TLS 1.3 will be required",
    )),
    ("skills/agent-deploy/references/cost-controls.md", (
        "**One call, several results**",
        "keep the **last nonzero** value and never sum results",
        "\"0.025x to 0.1x\"",
        "**deprecated and turns off starting January 2027**",
        "can keep waiting on, or resume, a command that reached the two-hour limit",
    )),
    ("skills/agent-review/references/model-policy.md", (
        "**With each new model, sweep every effort level",
        "are **deprecated and turn off starting January 2027**",
        "`CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK=1` makes the request fail instead",
        "Sonnet 4.6 left the `/model` list on Pro, Max and Ultra on 2026-12-17",
    )),
    ("skills/agent-sdk/references/glossary.md", (
        "**Mode switch (`set_permission_mode()`)**",
        "**Background-agent wait (`wait_for_background_agents`)**",
        "**Unchecked-call question (`ask_when_auto_mode_cannot_check`)**",
        "**Conversation reset**",
    )),
    ("skills/agent-sdk/references/capability-map.md", (
        "Plugin 0.2.14 follows SDK 0.2.200",
        "eight references there, 69 in all",
    )),
    ("skills/eval-run/references/running-in-ci.md", (
        "**2.1.347–2.1.353 for a CI job**",
        "a stderr line starting `Background tasks still running`",
    )),
    ("skills/eval-run/references/exit-codes.md", (
        "A `success` result can itself be an error",
        "The runner grades `is_error` as an error",
    )),
    ("skills/agent-review/SKILL.md", ("| All 52 options, grouped,",)),
    ("plugin-evals/README.md", (
        "On 2026-12-20 the local `claude` is **2.1.349**",
        "`--trust-plugin` skips the first-run trust prompt",
    )),
    ("THIRD_PARTY_NOTICES.md", (
        "Snapshot: `a1ee244` (`v0.2.200`, 2026-12-18, CLI 2.1.353",
        "Snapshot: `2e0468c` (`main` on 2026-12-19; tag `v2.1.353` = `fbe9d92`",
        "**0.2.200 wheel (bundled CLI 2.1.353)** on 2026-12-20",
        "and on **2026-12-20** at Claude Code **2.1.353** (65 pages changed, none added",
    )),
    ("runner/agent_sdk_evals/__init__.py", (
        "Read 2026-12-20 against the Claude Code 2.1.347-2.1.353 changelogs",
    )),
    ("lib/agent_sdk_skills/trace.py", ("claude-agent-sdk 0.2.198 types it `Any`",)),
)  # fmt: skip

LANE_A_ABSENT = (
    ("skills/agent-review/references/options-reference.md", (
        "**Unreleased on `main` as of 2026-12-13**",
        "all 50 fields",
        "`main`\nhas two more",
    )),
    ("skills/agent-sdk/references/environment.md", (
        "Python's `set_permission_mode()` still returns `None`",
        "Unreleased on `main` as of 2026-12-13 (`fbab8c5`, 52 options)",
    )),
    ("skills/agent-harness/references/permission-model.md", (
        "0.2.193 has neither",
        "unreleased on `main` as of 2026-12-13",
        "**Auto mode's check is moving to the server (docs 2026-12-08, changelog 2.1.339).**",
    )),
    ("skills/agent-harness/references/hooks-catalog.md", (
        "with several in one turn it is ignored with a warning",
        "Python's `HookMatcher` is unchanged in 0.2.193",
    )),
    ("skills/agent-harness/references/subagent-design.md", (
        "SDK `main` adds `wait_for_background_agents=True`",
        "at least 20 at once (docs 2026-12-01; ultracode sessions exempt)",
    )),
    ("skills/agent-harness/references/mcp-patterns.md", (
        "public beta, named `<server>:<skill>`",
        "Python 0.2.193 still passes",
        "connects on its first tool call",
    )),
    ("skills/agent-deploy/references/hosting-options.md", ("Take patch releases continuously",)),
    ("skills/agent-deploy/references/cost-controls.md", (
        "10 % of base input, **except 5 % on Opus 5.5 and Sonnet 5.5**",
        "at least 20 at once (docs 2026-12-01)",
    )),
    ("runner/agent_sdk_evals/session.py", ("unreleased on `main` as of 2026-12-13",)),
)  # fmt: skip

LANE_A_REREAD = (
    "skills/agent-review/references/options-reference.md",
    "skills/agent-sdk/references/environment.md",
    "skills/agent-sdk/references/glossary.md",
    "skills/agent-sdk/references/capability-map.md",
    "skills/agent-harness/references/permission-model.md",
    "skills/agent-harness/references/hooks-catalog.md",
    "skills/agent-harness/references/subagent-design.md",
    "skills/agent-harness/references/mcp-patterns.md",
    "skills/agent-harness/references/context-and-settings.md",
    "skills/agent-deploy/references/secure-deployment.md",
    "skills/agent-deploy/references/hosting-options.md",
    "skills/agent-deploy/references/cost-controls.md",
    "skills/agent-review/references/model-policy.md",
    "skills/eval-run/references/running-in-ci.md",
    "skills/eval-run/references/exit-codes.md",
)

#: Lane B (`.dev/lanes/2026-12-20/lane-B-needles.md`, copied here as literals).
LANE_B_PRESENT = (
    ("skills/agent-design/references/unattended-runs.md", (
        '# Unattended runs: what takes over when nobody watches',
        '## The jobs a person used to do',
        '## Approving and saying no',
        '## Loop kinds and their stop rules',
        '## Starting work',
        '## What still needs a person',
        '## In this plugin',
        '`/goal`, `/loop` and `/schedule` are interactive Claude Code commands',
        'a timed-out `Stop` callback counts as no decision',
        'exit 1, which test runners return, reads as a broken hook',
        '"Edit(/tests/acceptance/**)"',
        'a specific one like `Bash(git push *)` also lets `git push --force` through',
        'the SDK has no scheduler',
        'in your dispatcher it is a semaphore',
        '(2025-10-20, article #13)',
        'https://claude.dev/blog/rethinking-claude-code-best-practices/ ("Rethinking Claude Code best practices", 2026-12-16,',
        'https://claude.com/resources/articles/getting-started-with-loops ("Loop engineering: Getting started with loops", 2026-06-30,',
        'its event list predates the current hooks page',
        'Written 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs',
    )),
    ("skills/agent-design/SKILL.md", (
        '[unattended-runs.md](references/unattended-runs.md)',
        'Runs nobody watches: who takes over steering, approving, saying no, checking and starting work',
    )),
    ("skills/agent-design/references/harness-pruning.md", (
        'Instruction files (CLAUDE.md, skills, `system_prompt`) gather three more kinds of dead weight',
        'Give each rule you keep its reason',
        'https://claude.dev/blog/rethinking-claude-code-best-practices/ ("Rethinking Claude Code best practices", 2026-12-16,',
    )),
    ("skills/agent-design/references/agent-loop.md", (
        '[unattended-runs.md](unattended-runs.md#loop-kinds-and-their-stop-rules)',
        'https://claude.com/resources/articles/getting-started-with-loops ("Loop engineering: Getting started with loops", 2026-06-30,',
    )),
    ("skills/agent-design/references/context-engineering.md", (
        '(2026-01-22, article #82)',
        "These are the article's estimates; measure your own.",
        '("Building agents with Agent Skills", 2026-01-22,',
    )),
    ("skills/agent-design/references/tool-design.md", (
        '**Tool, MCP server or skill.**',
        'has its `Required`/`NotRequired` keys honoured from claude-agent-sdk 0.2.198 (#1663)',
        '**From claude-agent-sdk 0.2.194** (`cbb3dae`)',
        '`CLAUDE_CODE_SDK_READS_SESSION_STATE=0`',
        'not on the Python docs page as of 2026-12-20',
        'does not let a case set the option',
        'The Agent SDK exposes none of it: 0.2.200 has no',
        'commit/cbb3dae (released in v0.2.194, read 2026-12-20,',
        'Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs',
    )),
    ("skills/agent-design/references/subagent-decisions.md", (
        'about ten or more files to read just to gather context, or three or more pieces of work',
        '(2026-04-07, article #79)',
        'the sources disagree. The Claude Code changelog for 2.1.349',
        'raises the default from 20 to 64 (32 on machines with 4 GB of memory or less)',
        '[unattended-runs.md](unattended-runs.md#starting-work)',
        'https://claude.com/resources/articles/subagents-in-claude-code ("How and when to use subagents in Claude Code", 2026-04-07,',
        'https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.349, read 2026-12-20',
    )),
    ("skills/agent-design/references/long-running-harness.md", (
        '([unattended-runs.md](unattended-runs.md) maps what takes over each job)',
        'not on the env-vars page as of 2026-12-20',
    )),
    ("skills/agent-debug/references/failure-shapes.md", (
        '0.2.193 and earlier raise it (leave the loop first); from 0.2.194 (`fbab8c5`) the loop just ends',
        'Claude Code still running after a cancelled close',
        'From 0.2.196 (#1632, `c3ed7cf`) the CLI is stopped anyway',
        'From 2027-02-16 18:00 UTC Claude Code 2.1.345+ sends none of its own',
        '`Auto mode needs a newer version of Claude Code`',
        '`Invalid API key · Fix external API key`',
        'then `query()` raised `ResultError`',
        '`fbab8c5` (released in v0.2.194, `disconnect()` inside a loop)',
        'types.py:1994-2021',
        're-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs',
    )),
    ("skills/agent-debug/references/triage.md", (
        'harness (SDK 0.2.193 and earlier)',
        'from 0.2.194 the loop ends and unread messages are dropped',
        'credentials / quota, not the agent',
        'Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs',
    )),
    ("skills/agent-debug/references/evidence.md", (
        'typed `Any` from claude-agent-sdk 0.2.198',
        'A `success` result can also be an API failure',
        'the pinned 0.2.200 bundles 2.1.353',
        'before 2.1.352 a resumed headless or SDK session could lose earlier conversation',
        'Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs',
    )),
    ("skills/agent-deploy/references/observability-otel.md", (
        '**2.1.347–2.1.353 (changelog) and docs 2026-12-20:**',
        '`request_status` `cancelled` or `failed`',
        '`cost_usd` is per attempt, so sum every event for a total',
        '`query_source: "auto_mode"`',
        '`OTEL_LOG_TOOL_NAMES`',
        '`OTEL_LOG_TOOL_DETAILS=0`',
        '`CLAUDE_CODE_PROPAGATE_TRACEPARENT=1`',
        "nest under that Agent call's `claude_code.tool.execution` span",
        'OpenTelemetry export is out of beta',
        'neither of which is on the 0.2.200',
        'types.py:1936',
        're-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs',
    )),
    ("skills/eval-analyze/references/result-schema.md", (
        'a `success` result with `is_error: true` is an API failure',
        'the runner grades on `is_error`',
        'Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs',
    )),
    ("skills/eval-analyze/references/efficiency.md", (
        'when one call yields several results, the last nonzero value',
    )),
    ("skills/eval-criteria/references/budgets-and-efficiency.md", (
        'One call can also yield several results',
        'keep the last nonzero value, never sum them',
        'is summed across results',
    )),
    ("skills/eval-criteria/references/rubric-authoring.md", (
        '## Grade the steps, not only the answer',
        '**Traps for confident claims.**',
        '**Misses and false alarms together.**',
        '("How six teams evaluate new models", 2026-12-17,',
    )),
    ("skills/eval-criteria/references/grader-catalog.md", (
        'Nothing in the 52 options',
        '52 options from 0.2.194',
    )),
    ("skills/eval-create/references/case-schema.md", (
        'all 52 `ClaudeAgentOptions` fields (claude-agent-sdk 0.2.200;',
        '`wait_for_background_agents` (from runner 0.2.14)',
        '`ask_when_auto_mode_cannot_check` may be set but has no effect in the runner',
    )),
    ("skills/eval-create/references/memory-and-multiturn.md", (
        'none of the 52 options and none of the seven message types',
    )),
    ("skills/eval-create/references/managing-cases.md", (
        '## When every model passes',
        '## Where new cases come from',
        '"retire" means moving the case to `regression`',
        'each correction is a candidate case',
    )),
    ("skills/eval-ci/references/maturity.md", (
        '## When a new model arrives',
        '## Reducing review on evidence',
        '**Sweep `effort` again.**',
        '**Shadow mode for every new gate.**',
        '**Re-run the eval set** whenever a rule, a skill or the model changes.',
    )),
    ("skills/eval-ci/references/workflows.md", (
        'From Claude Code 2.1.347 (bundled with claude-agent-sdk 0.2.194+), a read-only',
        'which is why it, not the session, is the gate',
        'A required job that a condition can skip counts as passed',
        'to 2.1.353 on 2026-12-20',
        'Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs',
    )),
)  # fmt: skip

LANE_B_ABSENT = (
    ("skills/agent-design/references/tool-design.md", (
        'unreleased on `main` as of 2026-12-13',
        '0.2.193 and `main` have no',
    )),
    ("skills/agent-design/references/subagent-decisions.md", (
        'default at least 20 running at once',
    )),
    ("skills/agent-design/references/long-running-harness.md", (
        'not on the env-vars page as of 2026-12-13',
    )),
    ("skills/agent-debug/references/failure-shapes.md", (
        'unreleased as of 2026-12-13',
        'types.py:1983-2009',
        '(`main`, unreleased, `disconnect()` inside a loop)',
    )),
    ("skills/agent-debug/references/triage.md", (
        'on `main`, unreleased as of 2026-12-13',
    )),
    ("skills/agent-debug/references/evidence.md", (
        'the pinned 0.2.193 bundles 2.1.346',
    )),
    ("skills/agent-deploy/references/observability-otel.md", (
        'types.py:1925',
        'neither of which is on the 0.2.193',
        'forwards `TRACEPARENT` to every Bash',
    )),
    ("skills/eval-criteria/references/grader-catalog.md", (
        'Nothing in the 50 options',
    )),
    ("skills/eval-create/references/case-schema.md", (
        'all 50 `ClaudeAgentOptions` fields',
    )),
    ("skills/eval-create/references/memory-and-multiturn.md", (
        'none of the 50 options',
    )),
)  # fmt: skip

LANE_B_REREAD = (
    "skills/agent-design/references/tool-design.md",
    "skills/agent-debug/references/failure-shapes.md",
    "skills/agent-debug/references/triage.md",
    "skills/agent-debug/references/evidence.md",
    "skills/agent-deploy/references/observability-otel.md",
    "skills/eval-analyze/references/result-schema.md",
    "skills/eval-ci/references/workflows.md",
)

#: Lane B's `.dev/` needles: checked only where the git-ignored folder exists.
LANE_B_DEV_PRESENT = (
    ('.dev/articles/INDEX.md', (
        '## 2026-12-20 survey (seventeenth sync)',
        '**FOLDED 2026-12-20 as #79**',
        '**FOLDED 2026-12-20 as #80**',
        '**FOLDED 2026-12-20 as #81**',
        '**FOLDED 2026-12-20 as #82**',
        '**Skipped on purpose (2026-12-20).**',
        'https://www.anthropic.com/research/progress-on-flashprove',
    )),
)  # fmt: skip

PRESENT = LANE_A_PRESENT + LANE_B_PRESENT
ABSENT = LANE_A_ABSENT + LANE_B_ABSENT


@pytest.mark.parametrize("relative", LANE_A_REREAD + LANE_B_REREAD)
def test_the_re_read_files_carry_the_new_note(relative):
    assert NEW_NOTE in flat(read(relative)), relative


@pytest.mark.parametrize("relative,needles", PRESENT, ids=[r for r, _ in PRESENT])
def test_this_syncs_facts_are_present(relative, needles):
    text = flat(read(relative))
    missing = [n for n in needles if flat(n) not in text]
    assert missing == [], f"{relative}: missing {missing}"


@pytest.mark.parametrize("relative,needles", ABSENT, ids=[r for r, _ in ABSENT])
def test_the_stale_wording_is_gone(relative, needles):
    text = flat(read(relative))
    present = [n for n in needles if flat(n) in text]
    assert present == [], f"{relative}: still says {present}"


def test_lane_b_dev_notes_are_on_disk():
    """The article digests, the INDEX and `sources.json` live in the git-ignored `.dev/`."""
    dev = PLUGIN_ROOT / ".dev"
    if not dev.is_dir():
        pytest.skip(".dev/ is git-ignored build notes; absent in CI and in installed copies")
    for relative, needles in LANE_B_DEV_PRESENT:
        text = flat((PLUGIN_ROOT / relative).read_text(encoding="utf-8"))
        missing = [n for n in needles if flat(n) not in text]
        assert missing == [], f"{relative}: missing {missing}"
    digests = sorted(p.name[:2] for p in (dev / "articles").glob("[78][0-9]-*.md"))
    assert {"76", "77", "78", "79", "80", "81", "82"} <= set(digests)
    sources = json.loads((dev / "sources.json").read_text(encoding="utf-8"))
    assert sources["updated"] == "2026-12-20"
    ids = {s["id"] for s in sources["sources"]}
    assert {
        "article-rethinking-claude-code-best-practices",
        "docs-agent-sdk-secure-deployment",
    } <= ids
