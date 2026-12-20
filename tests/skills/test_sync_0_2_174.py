"""What the 0.2.174 sync changed in the plugin-side scripts and references.

Tests for the 2026-10-24 sync (claude-agent-sdk 0.2.174, bundled CLI 2.1.310;
docs and changelog read at Claude Code 2.1.310). Seeded from the plan and
`.dev/UPSTREAM-DELTA-2026-10-24.md`; lane B's own assertions extend it.

1. **Twelve `types.py` citations moved by one** (0.2.169 added a docstring line
   at 2558): every one is renumbered and none of the old numbers is left.
2. **No reference states 0.2.168 / 2.1.302 docs as the current pin.**
3. **New facts land where they belong**: `claude_code.safety_event` (2.1.307),
   forked subagents (2.1.302), the `stop_reason`-first rule for
   `ResultMessage.is_error`, the new env vars; none of the eight env vars the
   docs removed is cited.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SKILLS = PLUGIN_ROOT / "skills"

NEW_NOTE = "re-read 2026-10-24 against claude-agent-sdk 0.2.174 / claude code 2.1.310 docs"
#: A later sync may replace the note above with its own; either shows a re-read.
LATER_REREAD_NOTES = (
    "re-read 2026-10-29 against claude-agent-sdk 0.2.174 / claude code 2.1.312 docs",
    "re-read 2026-11-02 against claude-agent-sdk 0.2.176 / claude code 2.1.316 docs",
    "re-read 2026-11-04 against claude-agent-sdk 0.2.178 / claude code 2.1.318 docs",
    "re-read 2026-11-05 against claude-agent-sdk 0.2.178 / claude code 2.1.318 docs",
    "re-read 2026-11-08 against claude-agent-sdk 0.2.179 / claude code 2.1.319 docs",
    "re-read 2026-11-14 against claude-agent-sdk 0.2.182 / claude code 2.1.325 docs",
    "re-read 2026-11-17 against claude-agent-sdk 0.2.183 / claude code 2.1.326 docs",
    "re-read 2026-11-21 against claude-agent-sdk 0.2.187 / claude code 2.1.330 docs",
    "re-read 2026-11-28 against claude-agent-sdk 0.2.189 / claude code 2.1.332 docs",
    "re-read 2026-12-01 against claude-agent-sdk 0.2.189 / claude code 2.1.334 docs",
    "re-read 2026-12-13 against claude-agent-sdk 0.2.193 / claude code 2.1.346 docs",
    "re-read 2026-12-20 against claude-agent-sdk 0.2.200 / claude code 2.1.353 docs",
)


#: Needles the 2026-12-13 sync superseded (release 0.2.13: claude-agent-sdk 0.2.193 / Claude
#: Code 2.1.346, six more articles); `test_sync_2026_12_13.py` pins the new wording. Compared
#: flattened and lower-cased.
SUPERSEDED_2026_12_13: dict[str, tuple[str, ...]] = {
    "skills/agent-harness/references/permission-model.md": ("denywrite",),
    "skills/agent-harness/references/context-and-settings.md": ("sshhostcommands",),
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
        "before v2.1.302, these runs could start in auto mode",
        "never match",
    ),
    "skills/agent-harness/references/hooks-catalog.md": ("16,384",),
}


def _superseded_2026_12_20(relative: str, needle: str) -> bool:
    entries = SUPERSEDED_2026_12_20.get(relative, ())
    return " ".join(needle.split()).lower() in {" ".join(e.split()).lower() for e in entries}


def flat(text: str) -> str:
    return " ".join(text.split()).lower()


def read(relative: str) -> str:
    return (PLUGIN_ROOT / relative).read_text(encoding="utf-8")


def skill_files():
    return [p for p in SKILLS.rglob("*") if p.is_file() and p.suffix in (".md", ".py")]


# -- 1. the twelve renumbered citations --------------------------------------


def shift_0_2_177(line: int) -> int:
    """0.2.177 added `HookMatcher.on_failure` (13 lines): lines up to 854 stay,
    855-2320 move by 11, 2321 on by 13 (measured 2026-11-04 against 0.2.178)."""
    return line if line <= 854 else line + 11 if line <= 2320 else line + 13


#: Every renumbering since this sync, applied in order to a 0.2.174 citation to
#: get the one the file must carry now. A later sync that moves lines appends here.
def shift_0_2_182(line: int) -> int:
    """0.2.181/0.2.182 against 0.2.178-0.2.180 (measured 2026-11-14): lines up to 191
    stay, 196-2478 move by 2, 2505-2673 by 4, 2675-2807 by 5, 2808 on by 21."""
    if line <= 191:
        return line
    if line <= 2478:
        return line + 2
    if line <= 2503:
        return line + 3
    if line <= 2673:
        return line + 4
    if line <= 2807:
        return line + 5
    return line + 21


def shift_0_2_183(line: int) -> int:
    """0.2.183 against 0.2.182 (measured 2026-11-17): lines up to 1358 stay,
    1364-1402 move by 10, 1403-1741 by 20, 1746-1755 by 41, 1756 on by 51 (the
    lines between are replaced hunks no 0.2.174 citation points into)."""
    if line <= 1358:
        return line
    if 1364 <= line <= 1402:
        return line + 10
    if 1403 <= line <= 1741:
        return line + 20
    if 1746 <= line <= 1755:
        return line + 41
    if line >= 1756:
        return line + 51
    raise ValueError(f"types.py:{line} sits in a hunk 0.2.183 replaced")


def shift_0_2_187(line: int) -> int:
    """0.2.184 (= 0.2.187) against 0.2.183 (measured 2026-11-21): lines up to 142 stay,
    143-161 move by 2, 162-163 by 5, 165-166 by 20, 167-168 by 21, 186-187 by 23, 191
    by 26, 197 by 27, 198-266 by 35, 267 on by 38 (the lines between are hunks the
    `PermissionUpdate` wire fix replaced, which no 0.2.174 citation points into)."""
    if line <= 142:
        return line
    for low, high, by in (
        (143, 161, 2),
        (162, 163, 5),
        (165, 166, 20),
        (167, 168, 21),
        (186, 187, 23),
        (191, 191, 26),
        (197, 197, 27),
        (198, 266, 35),
    ):
        if low <= line <= high:
            return line + by
    if line >= 267:
        return line + 38
    raise ValueError(f"types.py:{line} sits in a hunk 0.2.184 replaced")


def shift_0_2_190(line: int) -> int:
    """0.2.190 against 0.2.189 (measured 2026-12-05): one docstring line added inside
    `ClaudeAgentOptions.settings`, so lines up to 2568 stay and 2569 on move by one."""
    return line + 1 if line >= 2569 else line


def shift_0_2_193(line: int) -> int:
    """0.2.191 (= 0.2.193) against 0.2.190 (measured 2026-12-13 with difflib): up to 312
    stay, 313-1150 move by 1, 1175-1194 by 168, 1241-2797 by 185, 2803 on by 205 (the
    lines between are the sandbox hunks, which no 0.2.174 citation points into)."""
    if line <= 312:
        return line
    for low, high, by in ((313, 1150, 1), (1175, 1194, 168), (1241, 2797, 185)):
        if low <= line <= high:
            return line + by
    if line >= 2803:
        return line + 205
    raise ValueError(f"types.py:{line} sits in a hunk 0.2.191 replaced")


def shift_0_2_200(line: int) -> int:
    """0.2.200 against 0.2.193 (measured 2026-12-20 with difflib): up to 291 stay;
    292-1614 move by 8 (`ToolPermissionContext.auto_mode_unchecked`), 1616-1995 by 11,
    2001-2567 by 12, 2594-2624 by -14 (`_configure_can_use_tool` left `types.py`),
    2627-2896 by -15, 2897-3123 by 18 (`wait_for_background_agents`), then 36 to 44 past
    `ask_when_auto_mode_cannot_check` and the control-protocol additions."""
    if line <= 291:
        return line
    for low, high, by in (
        (292, 1614, 8),
        (1616, 1995, 11),
        (2001, 2567, 12),
        (2594, 2624, -14),
        (2627, 2896, -15),
        (2897, 3123, 18),
        (3124, 3139, 36),
        (3140, 3151, 37),
        (3152, 3155, 38),
    ):
        if low <= line <= high:
            return line + by
    if line >= 3156:
        return line + 44
    raise ValueError(f"types.py:{line} sits in a hunk 0.2.194-0.2.198 replaced")


# Moved forward on 2026-12-05: 0.2.190 joins the chain; on 2026-12-13, 0.2.193; on
# 2026-12-20, 0.2.200.
LATER_SHIFTS = (
    shift_0_2_177,
    shift_0_2_182,
    shift_0_2_183,
    shift_0_2_187,
    shift_0_2_190,
    shift_0_2_193,
    shift_0_2_200,
)
#: 0.2.188 and 0.2.189 (measured 2026-11-28): `types.py` byte-identical to 0.2.187,
#: so the map is the identity and no shift function joins the tuple.
SHIFT_0_2_189_IS_IDENTITY = True


#: A range that ended at the last `ClaudeAgentOptions` field keeps ending there:
#: 0.2.174's `task_budget` (2786) is followed by `client_app` from 0.2.181
#: (2813 on 0.2.181-0.2.182, 2864 on 0.2.183, 2902 on 0.2.184-0.2.189, 2903 on 0.2.190,
#: 3108 from 0.2.191). From 0.2.194 the last field is `ask_when_auto_mode_cannot_check`
#: (3142 on 0.2.200), so the range ends there.
CLASS_END = {2786: 3142}


def current(citation: str) -> str:
    def _shift(match: re.Match) -> str:
        line = int(match.group(0))
        if line in CLASS_END:
            return str(CLASS_END[line])
        for shift in LATER_SHIFTS:
            line = shift(line)
        return str(line)

    return re.sub(r"\d+", _shift, citation)


#: (file, the 0.2.174 citation it carried, how many times at least). History:
#: the file must now carry `current(citation)`, i.e. the same symbol's line in
#: the pinned wheel.
RENUMBERED = (
    ("skills/agent-deploy/references/hosting-options.md", ":2759", 1),
    ("skills/agent-deploy/references/secure-deployment.md", "types.py:2653", 1),
    ("skills/agent-harness/references/context-and-settings.md", "types.py:2653", 1),
    ("skills/agent-harness/references/subagent-design.md", "types.py:2647", 1),
    ("skills/agent-harness/references/subagent-design.md", ":2563-2573", 1),
    ("skills/agent-review/references/load-check.md", "types.py:2665", 1),
    ("skills/agent-review/references/model-policy.md", ":2728", 1),
    ("skills/agent-review/references/options-reference.md", "types.py:2326-2786", 2),
    ("skills/agent-review/references/review-checklist.md", ":2706", 1),
    ("skills/agent-review/references/review-checklist.md", ":2326-2786", 1),
    ("skills/agent-review/scripts/lint_agent.py", "types.py:2706", 1),
)


@pytest.mark.parametrize(
    "relative, citation, times", RENUMBERED, ids=[f"{Path(r).name}{c}" for r, c, _ in RENUMBERED]
)
def test_each_moved_citation_carries_its_0_2_174_line(relative, citation, times):
    expected = current(citation)
    assert read(relative).count(expected) >= times, (
        f"{relative}: expected {expected} (was {citation})"
    )


def test_the_later_shift_moves_what_the_measurement_says():
    # Moved forward on 2026-12-13 (0.2.193: +1 from 313, +185 past the sandbox keys) and
    # on 2026-12-20 (0.2.200: +8 from 292, -15 inside the options class, class end 3142).
    assert current("types.py:2326-2786") == "types.py:2601-3142"
    assert current(":2563-2573") == ":2840-2850"
    assert current(":840") == ":889" and current(":1126") == ":1353"
    assert SHIFT_0_2_189_IS_IDENTITY and len(LATER_SHIFTS) == 7, (
        "0.2.189 adds no shift (2026-11-28); 0.2.190, 0.2.193 and 0.2.200 add one each"
    )


#: The 0.2.168 numbers that moved; written so they cannot match the new ones
#: (`:2326-2785` vs `:2326-2786`, `:2562-2572` vs `:2563-2573`).
# `types.py:2664` (0.2.168's `agents`) is left out: it is 0.2.182's `agents` line.
# `:2705`` (0.2.168's `fallback_model`) left out on 2026-12-20: it is 0.2.200's
# `fallback_model` line again (`model-policy.md`).
STALE = (
    "types.py:2646",
    "types.py:2652",
    "types.py:2705",
    ":2727`",
    ":2758`",
    ":2562-2572",
    ":2326-2785",
)


def test_no_moved_citation_is_left_at_its_0_2_168_value():
    offenders = [
        f"{p.relative_to(PLUGIN_ROOT)}: {old}"
        for p in skill_files()
        for old in STALE
        if old in p.read_text(encoding="utf-8")
    ]
    assert offenders == []


def test_every_types_py_citation_is_labelled_0_2_174_not_0_2_168():
    pattern = re.compile(r"0\.2\.168`?\s+`?types\.py")
    offenders = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in skill_files()
        if pattern.search(p.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_the_scripts_cite_the_0_2_174_wheel():
    for relative in (
        "skills/agent-review/scripts/_checks.py",
        "skills/agent-review/scripts/lint_agent.py",
        "skills/agent-harness/scripts/lint_harness.py",
    ):
        text = read(relative)
        assert "claude-agent-sdk 0.2.168" not in text, relative
        # 0.2.174 at this sync; the label follows the pin from 0.2.178 (2026-11-04).
        from agent_sdk_skills import SDK_TARGET

        assert f"claude-agent-sdk {SDK_TARGET}" in text, relative


# -- 2. the current pin ------------------------------------------------------

#: References the plan has lane B re-read in this sync.
REREAD = (
    "agent-deploy/references/cost-controls.md",
    "agent-deploy/references/hosting-options.md",
    "agent-deploy/references/observability-otel.md",
    "agent-deploy/references/secure-deployment.md",
    "agent-harness/references/context-and-settings.md",
    "agent-harness/references/hooks-catalog.md",
    "agent-harness/references/mcp-patterns.md",
    "agent-harness/references/permission-model.md",
    "agent-harness/references/subagent-design.md",
    "agent-review/references/load-check.md",
    "agent-review/references/model-policy.md",
    "agent-review/references/options-reference.md",
    "agent-review/references/review-checklist.md",
)


@pytest.mark.parametrize("name", REREAD)
def test_every_reference_re_read_in_this_sync_carries_the_new_note(name):
    text = flat((SKILLS / name).read_text(encoding="utf-8"))
    assert any(note in text for note in (NEW_NOTE, *LATER_REREAD_NOTES))


def test_no_reference_names_2_1_302_docs_without_the_2_1_310_re_read():
    """A dated history note may stay; the latest re-read must be 2.1.310."""
    offenders = []
    for path in SKILLS.rglob("*.md"):
        text = flat(path.read_text(encoding="utf-8"))
        if ("2.1.302 docs" in text or "read at 2.1.302" in text) and not any(
            v in text for v in ("2.1.310", "2.1.312", "2.1.316", "2.1.318")
        ):
            offenders.append(str(path.relative_to(PLUGIN_ROOT)))
    assert offenders == []


def test_the_readme_states_the_new_pin():
    text = flat(read("README.md"))
    # 0.2.174 / 2.1.310 at this sync; follows the current pin from 0.2.176 on.
    from agent_sdk_skills import CLI_BUNDLED_WITH_TARGET, SDK_TARGET

    assert SDK_TARGET in text and CLI_BUNDLED_WITH_TARGET in text
    assert "checked against `claude-agent-sdk` 0.2.168" not in text
    assert "documentation read at 2.1.302" not in text


# -- 3. new facts ------------------------------------------------------------


def test_the_otel_reference_names_the_safety_event():
    assert "claude_code.safety_event" in read(
        "skills/agent-deploy/references/observability-otel.md"
    )


def test_the_subagent_reference_covers_forked_subagents():
    text = read("skills/agent-harness/references/subagent-design.md")
    assert "fork" in text.lower()
    assert "Agent(fork)" in text
    assert "CLAUDE_CODE_FORK_SUBAGENT" in text


def test_the_options_reference_says_read_stop_reason_before_is_error():
    text = read("skills/agent-review/references/options-reference.md")
    for needle in ("stop_reason", "refusal", "tool_deferred_unavailable", "is_error"):
        assert needle in text, needle


def test_the_hooks_reference_carries_the_0_2_169_and_new_notification_facts():
    text = read("skills/agent-harness/references/hooks-catalog.md")
    assert "plugin_notification" in text
    assert "SessionStart" in text and "Setup" in text and "include_hook_events" in text


def test_the_model_policy_names_the_api_version_that_removed_sampling_params():
    text = read("skills/agent-review/references/model-policy.md")
    assert "2026-10-21" in text and "temperature" in text


def test_allow_nested_user_namespaces_is_documented_as_a_security_boundary():
    for relative in (
        "skills/agent-harness/references/context-and-settings.md",
        "skills/agent-deploy/references/secure-deployment.md",
    ):
        assert "allowNestedUserNamespaces" in read(relative), relative


#: New env vars (docs env-vars page, 2.1.310) and the reference each belongs in.
NEW_ENV_VARS = (
    ("CLAUDE_CODE_AUTO_MODE_MODEL", "skills/agent-harness/references/permission-model.md"),
    (
        "CLAUDE_CODE_DISABLE_MOUNTED_DRIVE_RM_PROMPT",
        "skills/agent-harness/references/permission-model.md",
    ),
    (
        "CLAUDE_CODE_DISABLE_MOUNTED_DRIVE_RM_PROMPT",
        "skills/agent-deploy/references/secure-deployment.md",
    ),
    ("CLAUDE_CODE_WARN_DISK_FREE_GIB", "skills/agent-deploy/references/secure-deployment.md"),
    ("CLAUDE_CODE_WARN_MEMORY_FREE_GIB", "skills/agent-deploy/references/secure-deployment.md"),
    (
        "CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS",
        "skills/agent-deploy/references/cost-controls.md",
    ),
)


@pytest.mark.parametrize(
    "variable, relative", NEW_ENV_VARS, ids=[f"{v}@{Path(r).name}" for v, r in NEW_ENV_VARS]
)
def test_each_new_env_var_is_documented_where_it_applies(variable, relative):
    assert variable in read(relative)


#: The eight variables the 2.1.310 env-vars page no longer lists.
REMOVED_ENV_VARS = (
    "CLAUDE_AFK_COUNTDOWN_MS",
    "CLAUDE_AFK_TIMEOUT_MS",
    "CLAUDE_CODE_DISABLE_ADMIN_ENV_UNION",
    # `CLAUDE_CODE_MAX_TOOL_USE_CONCURRENCY` left out since 2026-12-20: Claude Code 2.1.348
    # brought it back and the env-vars page lists it again.
    "CLAUDE_CODE_TEAM_TEARDOWN_PARK_TIMEOUT_MS",
    "CLAUDE_CODE_USE_NATIVE_FILE_SEARCH",
    "CLAUDE_DISABLE_ADOPT",
    "FALLBACK_FOR_ALL_PRIMARY_MODELS",
)


def test_no_removed_env_var_is_cited():
    sources = skill_files() + [PLUGIN_ROOT / "README.md"]
    offenders = [
        f"{p.relative_to(PLUGIN_ROOT)}: {v}"
        for p in sources
        for v in REMOVED_ENV_VARS
        if v in p.read_text(encoding="utf-8")
    ]
    assert offenders == []


def test_the_runner_stale_rubric_names_the_new_runner_version():
    # 0.1.4 at this sync; follows the current RUNNER_VERSION from 0.2.0 on.
    from agent_sdk_skills import RUNNER_VERSION

    assert RUNNER_VERSION in read("plugin-evals/runner-stale/graders/criteria.md")


# -- lane B's assertions (2026-10-24) ----------------------------------------
# Every needle is compared lower-cased against the whitespace-flattened file.

LANE_B_PRESENT = (
    (
        "skills/agent-review/scripts/_checks.py",
        ("#which-mode-a-non-interactive-run-starts-in", "in claude code v2.1.302"),
    ),
    (
        "skills/agent-review/references/review-checklist.md",
        ("read by hand", 'e.data.get("stop_reason") == "refusal"', "tool_deferred_unavailable"),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            'e.data.get("stop_reason") == "refusal"',
            "api_timeout_ms",
            "15 s",
            "allownestedusernamespaces",
        ),
    ),
    (
        "skills/agent-harness/references/permission-model.md",
        (
            "in claude code v2.1.302 or later",
            "before v2.1.302, these runs could start in auto mode",
            "claude sonnet 5",
            "can miss some commands",
            "dangerous rm operation on mounted drive path",
            "still runs in plan mode",
            "denywrite",
            "never match",
        ),
    ),
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "1,024",
            "16,384",
            "requires non-interactive mode with the `-p` flag",
            "tool_deferred_unavailable",
            "powershell",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            'subagent_type: "fork"',
            "async_launched",
            "first 32 distinct names",
            "before python sdk v0.2.169",
        ),
    ),
    (
        "skills/agent-harness/references/context-and-settings.md",
        ("claude_code_auto_compact_window", "200k", "sshhostcommands", "skill list"),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        ("setmcpservers", "idempotent", "elicitation"),
    ),
    (
        "skills/agent-deploy/references/observability-otel.md",
        ("sent_back", "parent_agent_id", "otel_exporter_otlp_headers", "safety_stops"),
    ),
    ("skills/agent-deploy/references/cost-controls.md", ("/usage", "recommendations")),
    ("skills/agent-deploy/references/hosting-options.md", ("2.1.310", "less memory")),
    (
        "skills/agent-review/references/model-policy.md",
        ("between_tools",),
    ),  # "as of" date moves each sync
    ("README.md", ("before v2.1.302, these runs could start in auto mode",)),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "0e89b298e771259378a6cd3734e00d323dff5703",
            "318b7e6ac4e726e88a4ad326214866a93c373b1b",
            "0.2.174 wheel",
            "2026-10-24",
        ),
    ),
    ("skills/eval-criteria/references/grader-catalog.md", ("tool_deferred_unavailable",)),
    ("skills/eval-analyze/references/result-schema.md", ("tool_deferred_unavailable",)),
    ("skills/eval-simulation/references/fault-injection.md", ("tool_deferred_unavailable",)),
    ("skills/agent-sdk/references/glossary.md", ("tool_deferred_unavailable", "agent(fork)")),
    ("skills/agent-debug/references/evidence.md", ("stop_reason", "0.2.170")),
    # The router's pin sentence moves each sync (0.2.176 / 2.1.316 from 2026-11-02).
    ("skills/agent-sdk/SKILL.md", ("with bundled claude code",)),
    ("skills/agent-sdk/references/environment.md", ("0.2.174",)),
    ("skills/agent-review/SKILL.md", ("stop_reason",)),
    ("plugin-evals/README.md", ("2.1.310 help",)),
)


@pytest.mark.parametrize("relative, needles", LANE_B_PRESENT, ids=[r for r, _ in LANE_B_PRESENT])
def test_lane_b_facts_are_present(relative, needles):
    text = flat(read(relative))
    missing = [
        n
        for n in needles
        if n.lower() not in text
        and not _superseded_2026_12_13(relative, n)
        and not _superseded_2026_12_20(relative, n)
        and not _superseded_2026_12_20(relative, n)
    ]
    assert missing == [], f"{relative}: missing {missing}"


LANE_B_ABSENT = (
    ("skills/agent-harness/references/context-and-settings.md", ("startdirectory", "`unshare`")),
    ("skills/agent-review/references/model-policy.md", ("as of 2026-10-17",)),
    (
        "skills/eval-criteria/references/grader-catalog.md",
        ("assert it with `terminal` on `stop_reason`",),
    ),
    (
        "skills/eval-simulation/references/fault-injection.md",
        ("a `terminal` grader on `stop_reason`",),
    ),
    ("skills/agent-harness/references/mcp-patterns.md", ("set_mcp_servers()",)),
)


@pytest.mark.parametrize("relative, needles", LANE_B_ABSENT, ids=[r for r, _ in LANE_B_ABSENT])
def test_lane_b_retired_wording_is_gone(relative, needles):
    text = flat(read(relative))
    present = [n for n in needles if n.lower() in text]
    assert present == [], f"{relative}: still says {present}"


def test_no_reference_says_the_docs_have_not_caught_up_with_2_1_302():
    pattern = re.compile(
        r"(?i)starting-mode table|has not caught up with 2\.1\.302|does not show yet"
    )
    offenders = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in SKILLS.rglob("*.md")
        if pattern.search(p.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_opt013_cites_the_docs_sentence_on_the_headless_default():
    import json
    import subprocess
    import sys

    lint = SKILLS / "agent-review" / "scripts" / "lint_agent.py"
    proc = subprocess.run(
        [
            sys.executable,
            str(lint),
            str(PLUGIN_ROOT / "tests" / "fixtures" / "agents" / "ci_ready"),
            "--json",
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.stdout, proc.stderr
    opt013 = [f for f in json.loads(proc.stdout)["findings"] if f["id"] == "OPT013"]
    assert len(opt013) == 1
    source = flat(opt013[0]["source"])
    assert "manual mode" in source
    assert "permission-modes#which-mode-a-non-interactive-run-starts-in" in source
