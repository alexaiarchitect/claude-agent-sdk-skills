"""What the 2026-12-08 sync changed: docs at Claude Code 2.1.339, a measured SDK bug, nine articles.

Tests for the fifteenth upstream sync, a docs-only one: the pins stay at
claude-agent-sdk 0.2.190 with its bundled Claude Code 2.1.337 while the docs were
re-read at 2.1.339 on 2026-12-08 (31 of 91 pages changed, none new). Auto mode's
built-in check is ending, its first-read prompt is gone, `CLAUDE.md` at the filesystem
root is not loaded, and SDK 0.2.190 can run a deferred tool call on resume before the
hooks exist (measured). Nine more Anthropic articles (61-69), the new
`harness-pruning.md` and release 0.2.11. Written from the plan
(`.claude/plans/write-detailed-plan-on-quiet-ladybug.md`),
`.dev/UPSTREAM-DELTA-2026-12-08.md` and `.dev/CONTRACTS.md` §27. The needle tuples are
plain data; lane B's come from `.dev/lanes/2026-12-08/lane-B-needles.md`.

1. **Version and pins**: release 0.2.11; the SDK pins unmoved; docs and CI at 2.1.339.
2. **The runner**: no code change; the comments and the CHANGELOG entry.
3. **Stale wording**: statements the 2.1.339 docs made wrong are gone everywhere.
4. **The 69 Anthropic articles** and the 68 references.
5. **Needles** of lanes A and B.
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

NEW_NOTE = "re-read 2026-12-08 against claude-agent-sdk 0.2.190 / claude code 2.1.339 docs"

#: Footers a later sync may write instead of this one's.
LATER_REREAD_NOTES = (
    "re-read 2026-12-13 against claude-agent-sdk 0.2.193 / claude code 2.1.346 docs",
    "re-read 2026-12-20 against claude-agent-sdk 0.2.200 / claude code 2.1.353 docs",
)


#: Needles the 2026-12-13 sync superseded (release 0.2.13: claude-agent-sdk 0.2.193 / Claude
#: Code 2.1.346, six more articles); `test_sync_2026_12_13.py` pins the new wording. Compared
#: flattened and lower-cased.
SUPERSEDED_2026_12_13: dict[str, tuple[str, ...]] = {
    "skills/agent-harness/references/permission-model.md": (
        "(`askWhenAutoModeCannotCheck`, `autoModeUnchecked`); Python 0.2.190 has neither",
        "so don't give it those tools",
    ),
    "skills/agent-harness/references/hooks-catalog.md": (
        "**On resume, 0.2.190 can run the deferred call before your hooks exist**",
        "the call ran in 4 of 4 resumes although the hook would have denied it",
        '`extra_args={"await-initialize": None}` the hook ran first and its deny held in 3 of 3',
        "0.2.190 also closes stdin at once",
        "unreleased on 2026-12-08",
        "an `http` hook's host must be in `sandbox.network.allowedDomains`",
        "(2.1.299–2.1.339)",
    ),
    "skills/agent-harness/references/context-and-settings.md": (
        "can also run **before your hooks exist**",
    ),
    "skills/agent-harness/references/subagent-design.md": (
        "choose a dearer model than the session's for a subagent less often",
    ),
    "skills/agent-deploy/references/hosting-options.md": (
        "not yet bundled, 0.2.190 carries 2.1.337",
    ),
    "skills/agent-sdk/references/environment.md": (
        "read at Claude Code **2.1.339**",
        "SDK `main` (`57b4e4b`, 2026-12-07) is two commits past the tag",
    ),
    "skills/eval-run/references/running-in-ci.md": (
        "From 2.1.339 (changelog, paraphrased; **not** in the bundled 2.1.337",
    ),
    "README.md": (
        "Release 0.2.12, checked against claude-agent-sdk 0.2.190",
        "documentation read at Claude Code 2.1.339 (2026-12-08)",
        "in 69 published Anthropic articles",
    ),
    "THIRD_PARTY_NOTICES.md": (
        "Snapshot: `57b4e4b` (`main` on 2026-12-08,",
        "Snapshot: `ca994f5` (`main` on 2026-12-08; tag `v2.1.339` = `ce0c995`",
    ),
    "skills/agent-review/references/options-reference.md": (
        "a call that your `PreToolUse` hook deferred runs again before the SDK has registered that hook",
        "init 27 capabilities on 2.1.339",
    ),
}


def _superseded_2026_12_13(relative: str, needle: str) -> bool:
    entries = SUPERSEDED_2026_12_13.get(relative, ())
    return " ".join(needle.split()).lower() in {" ".join(e.split()).lower() for e in entries}


#: Needles the 2026-12-20 sync superseded (release 0.2.14: claude-agent-sdk 0.2.200 / Claude
#: Code 2.1.353; 0.2.194 added two options, so 52); `test_sync_2026_12_20.py` pins the new
#: wording. Compared flattened and lower-cased.
SUPERSEDED_2026_12_20: dict[str, tuple[str, ...]] = {
    "skills/agent-review/SKILL.md": ("| All 50 options, grouped",),
    "skills/eval-criteria/references/grader-catalog.md": ("Nothing in the 50 options",),
    "skills/agent-harness/references/permission-model.md": (
        "**Auto mode's check is moving to the server (docs 2026-12-08, changelog 2.1.339).**",
        "`CLAUDE_CODE_AUTO_MODE_SERVER=0` only stops Claude Code asking the server",
        "forwards the `anthropic-beta` header and the `safeguards` field",
    ),
    "skills/agent-sdk/references/environment.md": ("**2.1.339 sends 27**",),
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


def test_the_sdk_pins_did_not_move():
    import agent_sdk_skills as plugin

    assert (plugin.SDK_TARGET, plugin.CLI_BUNDLED_WITH_TARGET) == ("0.2.200", "2.1.353")
    assert plugin.SDK_MIN_SUPPORTED == "0.2.140"
    # 50 options at this sync; 52 from 0.2.194 (moved forward 2026-12-20).
    assert len(plugin.OPTION_NAMES) == 52 and len(plugin.PYTHON_HOOK_EVENTS) == 10


def test_the_docs_were_read_at_2_1_339():
    import agent_sdk_skills as plugin

    assert plugin.DOCS_READ_AT_CLI == _runner().DOCS_READ_AT_CLI == "2.1.353"
    assert 'claude-code-version: "2.1.353"' in read(".github/workflows/ci.yml")
    for relative in ("lib/agent_sdk_skills/__init__.py", "runner/agent_sdk_evals/__init__.py"):
        text = code_flat(relative)
        assert "docs re-read 2026-12-08 (31 of 91 pages changed, 0 new), cli 2.1.339" in text
        assert "2.1.338 was never published" in text, relative
        assert "`57b4e4b`" in text, relative


def test_the_release_is_0_2_11_everywhere():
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


def test_the_aggregates_carry_the_release_and_the_unmoved_pins():
    for aggregate in (PLUGIN_ROOT / "tests" / "fixtures" / "results").glob("*/aggregate.json"):
        payload = json.loads(aggregate.read_text(encoding="utf-8"))
        assert (payload["runner_version"], payload["sdk_version"], payload["cli_version"]) == (
            "0.2.14",
            "0.2.200",
            "2.1.353",
        ), aggregate


# -- 2. the runner --------------------------------------------------------------------


def test_the_changelog_records_a_docs_only_release():
    text = read("runner/agent_sdk_evals/CHANGELOG.md")
    assert text.index("## 0.2.11 — 2026-12-06") < text.index("## 0.2.10 — 2026-12-05")
    section = flat(text.split("## 0.2.11 — 2026-12-06", 1)[1].split("## 0.2.10", 1)[0])
    for needle in (
        "a docs-only release",
        "**no runner code changed**",
        "31 of 91 pages changed",
        "`57b4e4b`",
        "the call ran in 4 of 4 resumes although the hook would have denied it",
        '`extra_args={"await-initialize": none}` (claude code 2.1.261+)',
        "held in 3 of 3",
        "`claude_code_auto_mode_server=0` now only stops asking the server",
        "`permissions.blockreadsoutsideworkingdirectories: true`",
        "27 capabilities",
        "`rewind_replaces_restart_v1` and `draft_activity_no_model_request_v1`",
        "a duration such as `60s` is ignored",
        "stack limit of 540 kb or more",
        '`docs_read_at_cli = "2.1.339"`',
    ):
        assert needle in section, needle


def test_the_runner_never_resumes_so_the_deferred_bug_cannot_reach_a_case():
    import agent_sdk_skills as plugin

    for name in ("resume", "continue_conversation"):
        assert name in plugin.RUNNER_OWNED_OPTIONS
    assert _runner().RUN_ENV_DEFAULTS == {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    assert "the runner owns `resume` and never resumes a session" in code_flat(
        "runner/agent_sdk_evals/__init__.py"
    )


def test_case_env_reaches_the_agent_and_redact_env_only_the_scaffold():
    """`child_env()` feeds `run_scaffold` and nothing else. From 0.2.12 the case's `env`
    also goes into the agent's options; `trace.redact_env` still cannot hide a key there."""
    _runner()
    from agent_sdk_evals import session

    doc = flat(session.child_env.__doc__)
    assert "the environment of the case's `scaffold_script`, and of nothing else" in doc
    assert "`trace.redact_env` does not hide a key from the agent" in doc
    source = read("runner/agent_sdk_evals/session.py")
    assert source.count("child_env(case, config)") == 1
    assert "run_scaffold(case.scaffold_script, cwd, env)" in source
    assert "env=run_options_env(options, case.env)" in source, "the agent's environment"
    assert "documentation correction: a case's `env` and `trace.redact_env` reach" in flat(
        read("runner/agent_sdk_evals/CHANGELOG.md")
    )


def test_no_script_or_reference_counts_49_options():
    """Current counts only: "49 fields from 0.2.174 to 0.2.180" is correct history."""
    for path in [*SKILLS.rglob("*.py"), *SKILLS.rglob("*.md")]:
        assert not re.search(r"\b(the|all) 49\b", flat(path.read_text(encoding="utf-8"))), path


def test_the_capture_comment_counts_27_capabilities():
    capture = code_flat("runner/agent_sdk_evals/capture.py")
    assert (
        "27 on 2.1.339 with `rewind_replaces_restart_v1` and `draft_activity_no_model_request_v1`"
        in capture
    )


# -- 3. statements the 2.1.339 docs made wrong ----------------------------------------


def _sentences(pattern: str):
    rx = re.compile(pattern)
    found = []
    for path in sorted(SKILLS.rglob("*.md")) + [PLUGIN_ROOT / "README.md"]:
        for sentence in re.split(r"(?<=[.!?])\s+", flat(path.read_text(encoding="utf-8"))):
            if rx.search(sentence):
                found.append((str(path.relative_to(PLUGIN_ROOT)), sentence))
    return found


def test_auto_mode_server_0_is_never_offered_as_a_way_to_keep_the_classifier():
    assert _sentences(r"auto_mode_server=0`? keeps") == []
    mentions = _sentences(r"auto_mode_server=0")
    assert mentions, "the variable is still documented"
    for relative, sentence in mentions:
        assert re.search(r"only stops|no longer", sentence), (relative, sentence[:200])


def test_the_classifier_fallback_is_still_documented_with_its_limit():
    text = flat(read("skills/agent-harness/references/permission-model.md"))
    assert '"claude code can fall back to its own classifier requests"' in text
    assert "the api may already refuse those" in text


def test_no_file_describes_a_first_read_prompt():
    assert _sentences(r"first-read prompt") == []


def test_claude_md_at_the_filesystem_root_is_said_to_be_skipped():
    for relative in (
        "skills/agent-harness/references/context-and-settings.md",
        "skills/agent-deploy/references/hosting-options.md",
    ):
        text = flat(read(relative))
        assert "filesystem root" in text and "/app/claude.md" in text, relative
    assert _sentences(r"claude\.md[^.]{0,60}every parent directory") == []


def test_2_1_339_is_never_called_bundled():
    """The pinned wheel carries 2.1.337; nothing may say that it has 2.1.339."""
    assert _sentences(r"bundle[sd]? (claude code |cli )?\**2\.1\.339") == []
    assert _sentences(r"bundled (with|in)[^.;]{0,40}2\.1\.339") == []


# -- 4. the articles and the references -----------------------------------------------

#: number -> (URL, og:title, date, files that must cite it), from the plan's table and
#: `.dev/lanes/2026-12-08/lane-B-needles.md`.
ARTICLES_61_69 = {
    61: (
        "https://claude.dev/blog/unhobbling-agent-harnesses/",
        "Unhobbling agent harnesses",
        "2026-12-08",
        (
            "skills/agent-design/references/harness-pruning.md",
            "skills/agent-sdk/references/glossary.md",
        ),
    ),
    62: (
        "https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents",
        "How Anthropic's engineers turn ideas into AI agents",
        "2026-12-07",
        (
            "skills/eval-create/references/case-taxonomy.md",
            "skills/eval-ci/references/maturity.md",
        ),
    ),
    63: (
        "https://claude.dev/blog/our-prs-doubled-every-45-days/",
        "Our PRs doubled every 45 days. Here's how code review kept up.",
        "2026-12-08",
        ("skills/eval-create/references/case-taxonomy.md",),
    ),
    64: (
        "https://claude.com/resources/articles/auto-mode-in-production",
        "Running auto mode in production",
        "2026-08-07",
        ("skills/agent-harness/references/permission-model.md",),
    ),
    65: (
        "https://claude.com/resources/articles/building-agents-that-reach-production-systems-with-mcp",
        "Building agents that reach production systems with MCP",
        "2026-04-22",
        ("skills/agent-harness/references/mcp-patterns.md",),
    ),
    66: (
        "https://www.anthropic.com/research/prompt-injection-defenses",
        "Mitigating prompt injections in browser use",
        "2025-11-24",
        ("skills/eval-create/references/adversarial-cases.md",),
    ),
    67: (
        "https://claude.com/resources/articles/improving-skill-creator-test-measure-and-refine-agent-skills",
        "Improving skill-creator: Test, measure, and refine Agent Skills",
        "2026-03-03",
        ("skills/agent-design/references/harness-pruning.md",),
    ),
    68: (
        "https://www.anthropic.com/research/property-based-testing",
        "Finding bugs with Claude and property-based testing",
        "2026-01-14",
        ("skills/eval-criteria/references/grader-catalog.md",),
    ),
    69: (
        "https://www.anthropic.com/research/measuring-agent-autonomy",
        "Measuring AI agent autonomy in practice",
        "2026-02-18",
        ("skills/agent-design/references/long-running-harness.md",),
    ),
}


def _articles_1_60():
    s1205 = _load("tests/skills/test_sync_2026_12_05.py", "sync_2026_12_05_for_12_08")
    return s1205._articles_1_52() + tuple(url for url, _, _ in s1205.ARTICLES_53_60.values())


def test_there_are_sixty_nine_distinct_articles_in_the_notices():
    every = _articles_1_60() + tuple(url for url, *_ in ARTICLES_61_69.values())
    assert len(set(every)) == 69
    notices = read("THIRD_PARTY_NOTICES.md")
    assert [u for u in every if u not in notices] == []
    for number, (url, title, date, _) in ARTICLES_61_69.items():
        row = next(line for line in notices.splitlines() if line.startswith(f"| {number} |"))
        assert url in row and date in row and f'"{title}"' in row, number


@pytest.mark.parametrize("number", sorted(ARTICLES_61_69))
def test_the_article_is_cited_with_its_title_and_date(number):
    url, title, date, landings = ARTICLES_61_69[number]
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


@pytest.mark.parametrize("number", sorted(ARTICLES_61_69))
def test_the_notices_row_names_exactly_the_files_that_cite_the_article(number):
    url = ARTICLES_61_69[number][0]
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


def test_no_customer_name_from_the_auto_mode_article():
    offenders = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in skill_docs()
        if re.search(r"\b(Nuro|Gusto|Garner Health)\b", p.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_there_are_68_references_within_the_size_cap():
    references = sorted(SKILLS.glob("*/references/*.md"))
    # 68 at this sync; moved forward on 2026-12-20: `agent-design/references/unattended-runs.md`
    # makes 69.
    assert len(references) == 69
    sizes = {p.name: len(p.read_text(encoding="utf-8").splitlines()) for p in references}
    assert {n: s for n, s in sizes.items() if not 25 <= s <= 250} == {}


def test_the_new_reference_is_routed_and_mapped():
    assert "harness-pruning.md" in read("skills/agent-design/SKILL.md")
    for name in ("capability-map", "glossary"):
        assert "harness-pruning.md" in read(f"skills/agent-sdk/references/{name}.md"), name
    # "68 in all" at this sync; the count follows the references (69 from 2026-12-20).
    count = len(list(SKILLS.glob("*/references/*.md")))
    assert f"{count} in all" in read("skills/agent-sdk/references/capability-map.md")


# -- 5. needles -----------------------------------------------------------------------

LANE_A_PRESENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "skills/agent-harness/references/permission-model.md",
        (
            "**Auto mode's check is moving to the server (docs 2026-12-08, changelog 2.1.339).**",
            "`CLAUDE_CODE_AUTO_MODE_SERVER=0` only stops Claude Code asking the server",
            "forwards the `anthropic-beta` header and the `safeguards` field",
            "(`askWhenAutoModeCannotCheck`, `autoModeUnchecked`); Python 0.2.190 has neither",
            "A file-tool read **outside** them needs approval",
            "unless `permissions.blockReadsOutsideWorkingDirectories` is `true` (docs 2026-12-08)",
            "**Around `auto`, not instead of it**",
            "so don't give it those tools",
        ),
    ),
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "**On resume, 0.2.190 can run the deferred call before your hooks exist**",
            "the call ran in 4 of 4 resumes although the hook would have denied it",
            '`extra_args={"await-initialize": None}` the hook ran first and its deny held in 3 of 3',
            "0.2.190 also closes stdin at once",
            "unreleased on 2026-12-08",
            "an `http` hook's host must be in `sandbox.network.allowedDomains`",
            "could hold an **earlier** turn's reply",
            "(2.1.299–2.1.339)",
        ),
    ),
    (
        "skills/agent-harness/references/context-and-settings.md",
        (
            "because `/CLAUDE.md` is skipped (`memory`, 2026-12-08)",
            "can also run **before your hooks exist**",
            "**Always start with the default model and effort level**",
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        (
            "**API, CLI or MCP?**",
            "group tools around **intent**",
            "a search tool and an execute tool whose script runs in the server's sandbox",
            "its first use per connector fails in `dontAsk`",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        ("choose a dearer model than the session's for a subagent less often",),
    ),
    (
        "skills/agent-deploy/references/hosting-options.md",
        (
            "copy it to `/app/CLAUDE.md`, not `/CLAUDE.md`",
            "a stack limit of 540 KB or more",
            "`vm.overcommit_memory=2`",
            "not yet bundled, 0.2.190 carries 2.1.337",
            "**workload authorization grants** (beta on request, 2026-12-08)",
        ),
    ),
    (
        "skills/agent-deploy/references/observability-otel.md",
        (
            '`delivery.mode: "mid_turn"`',
            "join only `user_prompt` events without `delivery.mode`",
            "the time to the **first stream event**",
            '`decisionClassification: "config"`',
        ),
    ),
    (
        "skills/agent-deploy/references/cost-controls.md",
        ("only where the server's free check doesn't reach the session",),
    ),
    (
        "skills/agent-debug/references/failure-shapes.md",
        (
            "`Auto mode can't check actions in this session, so this one needs your approval`",
            "`No data for <n>s. The site or this network isn't answering.`",
            "**ran on resume and no `PreToolUse` hook saw it**",
            "2.1.339's 27",
        ),
    ),
    (
        "skills/agent-debug/references/evidence.md",
        ("sends 27 capabilities and the same 32 `init` keys",),
    ),
    (
        "skills/agent-debug/references/triage.md",
        ("a deferred call ran on resume and the `PreToolUse` hook never saw it",),
    ),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "read at Claude Code **2.1.339**",
            "SDK `main` (`57b4e4b`, 2026-12-07) is two commits past the tag",
            "**2.1.339 sends 27**",
            "**New on 2026-12-08**",
            "a duration such as `60s` is ignored",
        ),
    ),
    (
        "skills/agent-sdk/references/glossary.md",
        ("**Harness pruning**", "**Deferred call (resume)**"),
    ),
    (
        "skills/agent-sdk/references/capability-map.md",
        ("Plugin 0.2.11 still follows SDK 0.2.190", "Plugin 0.2.12 passes a case's `env`"),
    ),
    (
        "skills/eval-run/references/running-in-ci.md",
        ("From 2.1.339 (changelog, paraphrased; **not** in the bundled 2.1.337", "write `60000`"),
    ),
    (
        "README.md",
        (
            "Release 0.2.12, checked against claude-agent-sdk 0.2.190",
            "documentation read at Claude Code 2.1.339 (2026-12-08)",
            "in 69 published Anthropic articles",
        ),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "Snapshot: `57b4e4b` (`main` on 2026-12-08,",
            "Snapshot: `ca994f5` (`main` on 2026-12-08; tag `v2.1.339` = `ce0c995`",
            "and articles 61–69 on 2026-12-08",
            "on **2026-12-08** at Claude Code **2.1.339**",
        ),
    ),
    ("plugin-evals/README.md", ("On 2026-12-08 the local `claude` is **2.1.339**",)),
)

LANE_A_ABSENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "skills/agent-harness/references/permission-model.md",
        ("keeps the built-in classifier", "**Auto mode without feature flags"),
    ),
    (
        "skills/agent-debug/references/failure-shapes.md",
        ("options: accept the cost or leave `auto`",),
    ),
    (
        "skills/agent-sdk/references/environment.md",
        ("agree this time: all **2.1.337**", "is one commit past the tag"),
    ),
    ("README.md", ("release 0.2.10, checked against", "in 60 published anthropic articles")),
    ("THIRD_PARTY_NOTICES.md", ("snapshot: `6a1d71e`", "snapshot: `1546571`")),
)

LANE_A_REREAD = (
    "skills/agent-harness/references/permission-model.md",
    "skills/agent-harness/references/hooks-catalog.md",
    "skills/agent-harness/references/context-and-settings.md",
    "skills/agent-harness/references/mcp-patterns.md",
    "skills/agent-harness/references/subagent-design.md",
    "skills/agent-deploy/references/hosting-options.md",
    "skills/agent-deploy/references/observability-otel.md",
    "skills/agent-deploy/references/cost-controls.md",
    "skills/agent-debug/references/failure-shapes.md",
    "skills/agent-debug/references/evidence.md",
    "skills/agent-debug/references/triage.md",
    "skills/agent-sdk/references/environment.md",
    "skills/agent-sdk/references/glossary.md",
    "skills/agent-sdk/references/capability-map.md",
    "skills/eval-run/references/running-in-ci.md",
)

#: From `.dev/lanes/2026-12-08/lane-B-needles.md`.
LANE_B_PRESENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "skills/agent-design/references/harness-pruning.md",
        (
            "# Removing harness structure",
            "## The test for one piece",
            "## What usually has to go",
            "## What to keep",
            "## The procedure",
            "## Show real limits",
            "## Let the agent report harness problems",
            "**Verification rituals**",
            "**Mandatory delegation and fixed roles**",
            "On the author's toy support-desk benchmark",
            "**Hard limits as backstops.**",
            "`/claude-api harness-audit`",
            '`task_budget={"total": 200_000}`',
            "mcp__ops__report_problem",
            '("Unhobbling agent harnesses", 2026-12-08',
            '("Improving skill-creator: Test, measure, and refine Agent Skills", 2026-03-03',
            "Written 2026-12-08 against claude-agent-sdk 0.2.190 / Claude Code 2.1.339 docs.",
        ),
    ),
    (
        "skills/agent-design/SKILL.md",
        (
            "slim down my harness after",
            "(references/harness-pruning.md)",
            "alone, a separate evaluator that checks the finished work once.",
        ),
    ),
    (
        "skills/agent-design/references/agent-loop.md",
        (
            "**The rung also decides when to check.**",
            "**per step, not for the whole process**",
            '("Unhobbling agent harnesses", 2026-12-08',
            '("How Anthropic\'s engineers turn ideas into AI agents", 2026-12-07',
        ),
    ),
    (
        "skills/agent-design/references/long-running-harness.md",
        (
            "## Oversight means being able to step in",
            "`ClaudeSDKClient.interrupt()`",
            "That is the default here: one evaluation of finished work",
            "Let a `PostToolUse` hook add the time left",
            '`extra_args={"await-initialize": None}`',
            '("Unhobbling agent harnesses", 2026-12-08',
            '("Measuring AI agent autonomy in practice", 2026-02-18',
        ),
    ),
    (
        "skills/agent-design/references/subagent-decisions.md",
        (
            "**Say when delegating is worth it; don't require it.**",
            "| a role the prompt says must always be used |",
            "run it once on finished work, not after every step",
            '("Unhobbling agent harnesses", 2026-12-08',
        ),
    ),
    (
        "skills/agent-design/references/tool-design.md",
        (
            "**General first, narrow with a reason.**",
            "**A general tool needs its own boundary**",
            '("Unhobbling agent harnesses", 2026-12-08',
        ),
    ),
    (
        "skills/agent-design/references/context-engineering.md",
        ("[harness-pruning.md](harness-pruning.md)",),
    ),
    (
        "skills/agent-review/references/review-checklist.md",
        (
            "**Is this structure still needed?**",
            "Does it judge safety or quality?",
            "Permission rules, required approvals and hard limits are not candidates.",
            '("Unhobbling agent harnesses", 2026-12-08',
        ),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "a call that your `PreToolUse` hook deferred runs again before the SDK has registered that hook",
            "`await-initialize`: see `resume`",
            "the model sees what is left and paces itself",
            "init 27 capabilities on 2.1.339",
        ),
    ),
    (
        "skills/agent-review/SKILL.md",
        ("| All 50 options, grouped",),
    ),
    (
        "skills/agent-deploy/references/secure-deployment.md",
        (
            "**Plan for the injection that works.**",
            '("Mitigating prompt injections in browser use", 2025-11-24',
        ),
    ),
    (
        "skills/eval-create/references/adversarial-cases.md",
        (
            "**For injection, vary the attack as well.**",
            "| text people don't see (article #66) |",
            '("Mitigating prompt injections in browser use", 2025-11-24',
        ),
    ),
    (
        "skills/eval-create/references/case-taxonomy.md",
        (
            "## Cases from production data",
            "**Two sets, two numbers.**",
            '("How Anthropic\'s engineers turn ideas into AI agents", 2026-12-07',
            '("Our PRs doubled every 45 days. Here\'s how code review kept up.",',
        ),
    ),
    (
        "skills/eval-create/references/managing-cases.md",
        (
            "## Compare runs on the same version of the suite",
            '("How Anthropic\'s engineers turn ideas into AI agents", 2026-12-07',
        ),
    ),
    (
        "skills/eval-create/references/case-schema.md",
        ("reaches the `scaffold_script` and, from runner 0.2.12, the agent's CLI process",),
    ),
    (
        "skills/eval-simulation/references/mock-servers.md",
        (
            "## Mocks that look like production",
            "`agent: agent:build_snapshot_options`",
            '("How Anthropic\'s engineers turn ideas into AI agents", 2026-12-07',
        ),
    ),
    (
        "skills/eval-simulation/references/fault-injection.md",
        ("From runner 0.2.12 a case's `env` reaches the agent's CLI process",),
    ),
    (
        "skills/eval-ci/references/maturity.md",
        (
            "## From a green gate to a live agent",
            "**Run in shadow mode.**",
            "**Write the rollback trigger down**",
            '("How Anthropic\'s engineers turn ideas into AI agents", 2026-12-07',
        ),
    ),
    (
        "skills/eval-analyze/references/reliability.md",
        (
            "**A removal has a different bar.**",
            "## With and without: is this part still needed?",
            "**replay it on history before it decides anything**",
            '("Our PRs doubled every 45 days. Here\'s how code review kept up.", 2026-12-08',
            'refine Agent Skills", 2026-03-03',
        ),
    ),
    (
        "skills/eval-analyze/references/diagnosis.md",
        (
            "**asked and stopped**",
            '("Measuring AI agent autonomy in practice", 2026-02-18',
        ),
    ),
    (
        "skills/eval-criteria/references/grader-catalog.md",
        (
            "**doubt a pass**",
            'https://www.anthropic.com/research/property-based-testing ("Finding',
            "Nothing in the 50 options",
        ),
    ),
)

LANE_B_ABSENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "skills/agent-design/references/long-running-harness.md",
        (
            "reminder with the remaining `max_budget_usd`",
            "The evaluator is worth its cost only when",
        ),
    ),
    (
        "skills/agent-design/references/subagent-decisions.md",
        (
            "- **Scale effort to complexity**",
            "| keep (verification by a separate context) |",
        ),
    ),
    (
        "skills/agent-design/SKILL.md",
        ("and an evaluator separate from the",),
    ),
    (
        "skills/eval-simulation/references/fault-injection.md",
        ("gate a fix on an `EVAL_`",),
    ),
    (
        "skills/agent-review/SKILL.md",
        ("All 49 options",),
    ),
    (
        "skills/agent-review/references/load-check.md",
        ("against the 49",),
    ),
    (
        "skills/eval-criteria/references/grader-catalog.md",
        ("the 49 options",),
    ),
    (
        "skills/eval-create/references/memory-and-multiturn.md",
        ("the 49 options",),
    ),
)

LANE_B_REREAD = (
    "skills/agent-design/references/long-running-harness.md",
    "skills/agent-design/references/subagent-decisions.md",
    "skills/agent-review/references/review-checklist.md",
    "skills/agent-review/references/options-reference.md",
    "skills/agent-deploy/references/secure-deployment.md",
    "skills/eval-simulation/references/mock-servers.md",
)

PRESENT = LANE_A_PRESENT + LANE_B_PRESENT
ABSENT = LANE_A_ABSENT + LANE_B_ABSENT
REREAD = LANE_A_REREAD + LANE_B_REREAD


@pytest.mark.parametrize("relative", REREAD, ids=[Path(r).stem for r in REREAD])
def test_the_re_read_files_carry_the_new_note(relative):
    text = flat(read(relative))
    assert any(note in text for note in (NEW_NOTE, *LATER_REREAD_NOTES)), relative


@pytest.mark.parametrize("relative,needles", PRESENT, ids=[r for r, _ in PRESENT])
def test_this_syncs_facts_are_present(relative, needles):
    text = flat(read(relative))
    missing = [
        n
        for n in needles
        if flat(n) not in text
        and not _superseded_2026_12_13(relative, n)
        and not _superseded_2026_12_20(relative, n)
    ]
    assert missing == [], f"{relative}: missing {missing}"


@pytest.mark.parametrize("relative,needles", ABSENT, ids=[r for r, _ in ABSENT])
def test_the_stale_wording_is_gone(relative, needles):
    text = flat(read(relative))
    present = [n for n in needles if flat(n) in text]
    assert present == [], f"{relative}: still says {present}"
