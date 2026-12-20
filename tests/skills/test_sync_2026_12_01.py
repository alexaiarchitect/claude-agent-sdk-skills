"""What the 2026-12-01 sync changed in the version, the docs read, the models, the runner notes and the articles.

Tests for the thirteenth upstream sync, a docs-only release: the pins stay at
claude-agent-sdk 0.2.189 with its bundled CLI 2.1.332 (no SDK release since; sdk
`main` `c34ea6b` is two CLI-bump commits ahead), the docs were re-read on 2026-12-01
at Claude Code 2.1.334 (46 pages changed, none new; the 2.1.333 and 2.1.334
changelogs folded), Sonnet 4.5 retired on 2026-11-30 except on Amazon Bedrock, one
more Anthropic article (52) and release 0.2.9 (dated Sunday 2026-11-29), which
changes no runner code. Written from the plan
(`.claude/plans/write-detailed-plan-on-quiet-ladybug.md`, "Phase 1 corrections"),
`.dev/UPSTREAM-DELTA-2026-12-01.md` and `.dev/CONTRACTS.md` §25. The needle tuples
(``LANE_PRESENT``, ``LANE_ABSENT``) are plain data, as in the earlier sync tests.

1. **Version and pins**: release 0.2.9 in every carrier; `DOCS_READ_AT_CLI` 2.1.334
   with the SDK/CLI pins unchanged (CONTRACTS §25.1, widened to 2.1.334 by the
   orchestrator).
2. **The models**: Sonnet 4.5, dated and dateless, is retired, with the Bedrock
   clause in the review message (§25.2); Opus 4.5 stays deprecated.
3. **The runner**: no code change; `keep_alive` lines and the `written_at` key are
   tolerated (§25.5); the 2.1.333/2.1.334 notes; the CHANGELOG entry.
4. **The 52 Anthropic articles**: #52 cited, method only, no customer figure (§25.9).
5. **Stale wording**: "at least 20" (§25.4), no Opus 4.8 in a fast-mode list (§25.3),
   the TS divergence note, the Sonnet 4.5 date.
6. **Lane needles**.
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

NEW_NOTE = "re-read 2026-12-01 against claude-agent-sdk 0.2.189 / claude code 2.1.334 docs"
#: Footers a later sync wrote over this one's (a file re-read again carries the newer note).
LATER_REREAD_NOTES = (
    "re-read 2026-12-05 against claude-agent-sdk 0.2.190 / claude code 2.1.337 docs",
    "re-read 2026-12-13 against claude-agent-sdk 0.2.193 / claude code 2.1.346 docs",
    "re-read 2026-12-20 against claude-agent-sdk 0.2.200 / claude code 2.1.353 docs",
)
SONNET_4_5 = ("claude-sonnet-4-5-20250929", "claude-sonnet-4-5")
OPUS_4_5 = ("claude-opus-4-5-20251101", "claude-opus-4-5")


#: Needles a later sync superseded: the sentence named a version, date or claim
#: that the 2026-12-05 re-read (claude-agent-sdk 0.2.190 / Claude Code 2.1.337)
#: rewrote. Moved forward on 2026-12-05; `test_sync_2026_12_05.py` pins the new wording.
SUPERSEDED_2026_12_05: dict[str, tuple[str, ...]] = {
    "README.md": (
        "Release 0.2.9, checked against `claude-agent-sdk` 0.2.189",
        "documentation read at Claude Code 2.1.334 (2026-12-01)",
        "52 published Anthropic articles",
        "Release 0.2.9 changes no runner code",
    ),
    "THIRD_PARTY_NOTICES.md": (
        "Snapshot: `c34ea6b` (`main` on 2026-12-01",
        "pinned `v0.2.189` (`6c1b03f`, 2026-11-25)",
        "Snapshot: `7b7ce75` (`main` on 2026-12-01",
    ),
    "plugin-evals/runner-stale/graders/criteria.md": ("and `0.2.9` for the other side",),
    "skills/agent-deploy/references/hosting-options.md": (
        "**2026-11-30 to 2026-12-01:** Sonnet 4.5 is retired",
    ),
    "skills/agent-deploy/references/secure-deployment.md": (
        "**2.1.333–2.1.334** (changelog, paraphrased):",
    ),
    "skills/agent-harness/references/context-and-settings.md": (
        "per the changelog that includes `-p` and",
        "the bundled 2.1.332 is unaffected",
        '`extra_args={"autocompact": "1M"}` (documented, not measured)',
        "and 2.1.333, 2026-12-01)",
    ),
    "skills/agent-harness/references/hooks-catalog.md": ("reach hook authors (2.1.299–2.1.334)",),
    "skills/agent-harness/references/mcp-patterns.md": ("can feel (Claude Code 2.1.305–2.1.333):",),
    "skills/agent-harness/references/permission-model.md": (
        "still only announced on 2026-11-28 and 2026-12-01",
    ),
    "skills/agent-review/references/load-check.md": ("PATH `claude` is 2.1.334. Re-read",),
    "skills/agent-review/references/model-policy.md": (
        "**As of 2026-12-01**",
        "alias table unchanged on 2026-12-01",
    ),
    "skills/agent-sdk/references/environment.md": (
        "read at Claude Code **2.1.334** (docs re-read 2026-12-01",
        "before that read at Claude Code **2.1.332**",
        "the build machine is **2.1.334**",
        "SDK `main` (`c34ea6b`) is two CLI-bump commits",
        "so 0.2.190 is expected to bundle 2.1.334",
    ),
    "skills/eval-ci/references/subscription-and-secrets.md": (
        'login on a Pro, Max, or Ultra plan"',
        "`--web isn't available",
    ),
    "skills/eval-run/references/cli-reference.md": ("runner 0.2.9 is unchanged here",),
}


#: Needles the 2026-12-13 sync superseded (release 0.2.13: claude-agent-sdk 0.2.193 / Claude
#: Code 2.1.346, six more articles); `test_sync_2026_12_13.py` pins the new wording. Compared
#: flattened and lower-cased.
SUPERSEDED_2026_12_13: dict[str, tuple[str, ...]] = {
    "skills/agent-harness/references/hooks-catalog.md": ("stops waking Claude after 8 in a row",),
    "skills/agent-harness/references/subagent-design.md": (
        "which 0.2.189 skips as an unknown type",
    ),
    "skills/agent-harness/references/mcp-patterns.md": ("no longer hangs up to 5 minutes",),
    "skills/agent-harness/references/context-and-settings.md": (
        "no longer re-attaches uploads, downloads or saved",
        "holds a run for at most 30 s",
    ),
    "skills/agent-deploy/references/secure-deployment.md": (
        "`--allowedTools`/`--tools` must be one comma-joined value",
        "failures now say why",
        "no longer counts as a sign-in",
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
        "lowers it to **30** on `UserPromptSubmit`, `PreModelSwitch`",
        "an `agent` hook defaults to 60",
    ),
    "skills/agent-harness/references/permission-model.md": (
        "count toward token usage on Enterprise plans",
        "**Countdown (2026-12-01, interactive only):**",
        "a two-minute window (allowed reads in between",
    ),
    "skills/agent-harness/references/subagent-design.md": (
        "at least 20 at once (docs 2026-12-01;",
        "ultracode sessions exempt)",
    ),
    "skills/agent-deploy/references/hosting-options.md": (
        "carries `error.details.error_code: spend_limit_reached`, a timed-out",
    ),
    "skills/agent-deploy/references/cost-controls.md": ("at least 20 at once (docs 2026-12-01)",),
    "skills/agent-sdk/references/environment.md": (
        "**2.1.334 sends 24** (adding the undocumented `lifecycle_idle_v1`)",
    ),
    "skills/agent-design/references/subagent-decisions.md": (
        "default at least 20 running at once",
    ),
}


def _superseded_2026_12_20(relative: str, needle: str) -> bool:
    entries = SUPERSEDED_2026_12_20.get(relative, ())
    return " ".join(needle.split()).lower() in {" ".join(e.split()).lower() for e in entries}


def flat(text: str) -> str:
    return " ".join(text.split()).lower()


def read(relative: str) -> str:
    return (PLUGIN_ROOT / relative).read_text(encoding="utf-8")


def code_flat(relative: str) -> str:
    """A source file flattened with its comment markers (`#`, `#:`) removed, so a
    sentence wrapped across comment lines reads as one."""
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


# -- 1. version and pins ------------------------------------------------------------


def test_the_pins_stay_and_the_docs_were_read_at_2_1_334():
    import agent_sdk_skills as plugin

    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert (plugin.SDK_TARGET, plugin.CLI_BUNDLED_WITH_TARGET) == ("0.2.200", "2.1.353"), (
        "no SDK release since 0.2.189"
    )
    assert plugin.SDK_MIN_SUPPORTED == "0.2.140"
    assert plugin.DOCS_READ_AT_CLI == _runner().DOCS_READ_AT_CLI == "2.1.353"
    assert 'DOCS_READ_AT_CLI = "2.1.353"' in read("runner/agent_sdk_evals/__init__.py")


def test_the_docs_re_read_is_dated_next_to_the_constant():
    note = "docs re-read 2026-12-01 (46 pages changed, 0 new), cli 2.1.334"
    for relative in ("lib/agent_sdk_skills/__init__.py", "runner/agent_sdk_evals/__init__.py"):
        text = code_flat(relative)
        assert note in text, relative
        assert "2.1.333 and 2.1.334 changelogs folded" in text, relative
        assert "sdk main two cli-bump commits ahead" in text, relative


def test_the_library_says_2_1_333_and_2_1_334_are_read_not_bundled():
    text = code_flat("lib/agent_sdk_skills/__init__.py")
    assert "2.1.333 (2026-11-30) and 2.1.334 (2026-12-01) are read but not bundled" in text
    assert "`c34ea6b`" in text and "0.2.190 is expected to bundle 2.1.334" in text
    assert "as they did for the docs-only 0.2.3" in text


def test_the_release_is_0_2_9_everywhere_lane_a_owns():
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


def test_the_fixtures_carry_0_2_9_and_the_unchanged_pins():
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


def test_the_stubs_and_the_venv_keep_the_pin():
    stub = read("tests/fixtures/stubs/claude_agent_sdk/__init__.py")
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert '__version__ = "0.2.200"' in stub and '__cli_version__ = "2.1.353"' in stub
    assert 'SDK_VENV_NAME = "casdk-venv-0.2.200"' in read("tests/conftest.py")
    assert "casdk-venv-0.2.200/bin/python" in read("tests/runner/test_live.py")


def test_the_surface_is_unchanged():
    import agent_sdk_skills as plugin

    # Moved forward on 2026-12-20: 0.2.194 added two options (52), `client_app` now 51st.
    assert len(plugin.OPTION_NAMES) == 52 and plugin.OPTION_NAMES[-2] == "client_app"
    assert len(plugin.PYTHON_HOOK_EVENTS) == 10 and len(plugin.PERMISSION_MODES) == 6
    assert tuple(_runner().OPTION_NAMES) == tuple(plugin.OPTION_NAMES)
    assert _runner().RUN_ENV_DEFAULTS == {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}, (
        "the 400K opt-out is documented, not defaulted"
    )


def test_the_runner_stale_rubric_names_0_2_9():  # awaits lane B
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert "0.2.14" in read("plugin-evals/runner-stale/graders/criteria.md")


# -- 2. the models -------------------------------------------------------------------


def test_sonnet_4_5_is_retired_in_every_copy():
    import agent_sdk_skills as plugin
    from agent_sdk_skills.env import classify_model_id, model_retirement_date

    runner = _runner()
    for model in SONNET_4_5:
        for copy in (plugin.RETIRED_MODELS, runner.RETIRED_MODELS):
            assert model in copy, model
        for copy in (plugin.DEPRECATED_MODELS, runner.DEPRECATED_MODELS):
            assert model not in copy, model
        assert model not in plugin.RETIRING_MODELS
        assert classify_model_id(model) == "retired"
        assert model_retirement_date(model) is None
    assert tuple(runner.RETIRED_MODELS) == tuple(plugin.RETIRED_MODELS)
    assert dict(runner.DEPRECATED_MODELS) == dict(plugin.DEPRECATED_MODELS)
    assert (
        "claude-sonnet-5-5" in plugin.CURRENT_MODELS and plugin.DEFAULT_MODEL == "claude-sonnet-5-5"
    )


def test_the_retired_comment_names_bedrock():
    for relative in ("lib/agent_sdk_skills/__init__.py", "runner/agent_sdk_evals/__init__.py"):
        text = code_flat(relative)
        assert "retired 2026-11-30 on anthropic-operated platforms" in text, relative
        assert "still a deprecated model on amazon bedrock (`bedrock-runtime`)" in text, relative


def test_the_checks_fallback_no_longer_lists_sonnet_4_5_as_deprecated():
    text = read("skills/agent-review/scripts/_checks.py")
    fallback = text.split("except ImportError:", 1)[1].split("\n\n", 1)[0]
    assert "claude-sonnet-4-5" not in fallback.split("DEPRECATED_MODELS =", 1)[1]
    assert (
        '("claude-opus-4-5-20251101", "2027-01-22"),\n        ("claude-opus-4-5", "2027-01-22"),'
        in fallback
    )
    checks = _checks()
    assert set(checks.RETIRED_ELSEWHERE) == set(SONNET_4_5)
    for model in SONNET_4_5:
        assert checks.retirement_date_of(model) is None


@pytest.mark.parametrize("model", SONNET_4_5)
def test_the_review_message_carries_the_bedrock_clause(model):
    severity, sentence = _checks().model_policy_note(model)
    assert severity == "error"
    assert sentence == (
        f"{model} is retired on the Claude API since 2026-11-30 "
        "(still served as deprecated on Amazon Bedrock `bedrock-runtime`)"
    )


def test_other_retired_ids_keep_the_plain_message():
    severity, sentence = _checks().model_policy_note("claude-3-5-sonnet-20241022")
    assert (severity, sentence) == (
        "error",
        "claude-3-5-sonnet-20241022 is retired and no longer served",
    )


@pytest.mark.parametrize("model", OPUS_4_5)
def test_opus_4_5_stays_deprecated_until_2027_01_22(model):
    import agent_sdk_skills as plugin
    from agent_sdk_skills.env import classify_model_id

    assert plugin.DEPRECATED_MODELS[model] == _runner().DEPRECATED_MODELS[model] == "2027-01-22"
    assert classify_model_id(model) == "deprecated"
    assert _checks().model_policy_note(model) == (
        "warn",
        f"{model} is deprecated, retires 2027-01-22",
    )
    assert "claude-opus-4-5-20251101" in plugin.RETIRING_MODELS


def test_the_drift_fixture_now_pins_a_retired_model():
    text = read("tests/fixtures/agents/drift/agent.py")
    assert 'model="claude-sonnet-4-5-20250929"' in text
    assert "retired 2026-11-30 except on amazon bedrock: agt012" in flat(text)


# -- 3. the runner -------------------------------------------------------------------

KEEP_ALIVE_TRACE = (
    '{"type":"system","subtype":"init","session_id":"s","cwd":"/tmp/eval",'
    '"claude_code_version":"2.1.333","written_at":"2026-12-01T22:30:17.297Z","capabilities":["a"]}\n'
    '{"type":"keep_alive"}\n'
    '{"type":"assistant","message":{"role":"assistant","content":[{"type":"text","text":"ok"}]},'
    '"session_id":"s"}\n'
    '{"type":"keep_alive"}\n'
    '{"type":"result","subtype":"success","is_error":false,"num_turns":1,"total_cost_usd":0.001,'
    '"result":"ok","stop_reason":"end_turn","written_at":"2026-12-01T22:30:18.000Z","session_id":"s"}\n'
)


def test_the_trace_loaders_keep_a_keep_alive_line_and_ignore_written_at(tmp_path):
    """CONTRACTS §25.5: a 2.1.333 stream-json `keep_alive` line and the undeclared
    `written_at` key must not make a reader raise or drop the rest."""
    from agent_sdk_skills.trace import load_session, load_trace, result_event, to_summary

    path = tmp_path / "keep_alive.trace.jsonl"
    path.write_text(KEEP_ALIVE_TRACE, encoding="utf-8")
    events = load_trace(path)
    assert len(events) == 5
    kept = [
        e for e in events if e.type == "system" and (e.data or {}).get("subtype") == "keep_alive"
    ]
    assert len(kept) == 2, "kept as system events, never dropped"
    result = result_event(events)
    assert result is not None and result.data.get("subtype") == "success"
    assert to_summary(events)["result"]["outcome"] == "success"
    session = load_session(path)
    assert [e for e in session if (e.data or {}).get("subtype") == "keep_alive"]
    assert not [
        e for e in session if (e.data or {}).get("subtype") in ("parse_error", "load_error")
    ]


def test_the_result_projection_ignores_written_at():
    _runner()
    from agent_sdk_evals.results import result_projection

    projected = result_projection(
        {
            "subtype": "success",
            "is_error": False,
            "num_turns": 1,
            "stop_reason": "end_turn",
            "written_at": "2026-12-01T22:30:18.000Z",
        }
    )
    assert "written_at" not in projected and projected["subtype"] == "success"


def test_the_session_docstring_records_the_2_1_333_changes():
    _runner()
    from agent_sdk_evals import session

    doc = flat(session.__doc__)
    assert '`{"type": "keep_alive"}`' in doc
    assert "`parse_message` returns `none` for an unknown type" in doc
    assert "setting `claude_code_print_bg_wait_ceiling_ms=0` keeps them" in doc
    assert "runner 0.2.9 changes no code for either" in doc
    assert "`written_at`" in doc


def test_the_runner_init_documents_the_2_1_333_and_2_1_334_behaviour():
    text = code_flat("runner/agent_sdk_evals/__init__.py")
    for needle in (
        "`--allowedtools` / `--tools` must arrive as one comma-joined value from 2.1.333",
        "when the host process exits while no subagent is running",
        "setting `claude_code_print_bg_wait_ceiling_ms=0` keeps them",
        "about 400k tokens on most 1m models, `-p` and sdk runs included",
        "`claude_code_auto_compact_window=1000000`",
        "`modelsettings.<model>.autocompactwindow`",
        'extra_args={"autocompact": "1m"}',
    ):
        assert needle in text, needle


def test_the_budget_docstring_warns_about_the_400k_window():
    import agent_sdk_skills.budget as budget

    doc = flat(budget.__doc__)
    assert "about 400k tokens for `-p` and sdk runs too" in doc
    assert "compare efficiency only between runs on the same cli" in doc


def test_the_capture_comment_names_written_at():
    capture = code_flat("runner/agent_sdk_evals/capture.py")
    assert "`written_at` (2.1.333" in capture and "`lifecycle_idle_v1`" in capture


def test_the_deploy_scripts_say_at_least_20():
    for relative in (
        "skills/agent-deploy/scripts/deploy_check.py",
        "skills/agent-deploy/scripts/gen_secure_settings.py",
    ):
        text = flat(read(relative))
        assert "at least 20 concurrent" in text, relative
        assert not re.search(r"(?<!at least )\b20 concurrent", text), relative


def test_the_changelog_records_the_release():
    text = read("runner/agent_sdk_evals/CHANGELOG.md")
    assert "## 0.2.9 — 2026-11-29" in text
    assert text.index("## 0.2.9 — 2026-11-29") < text.index("## 0.2.8 — 2026-11-22")
    section = flat(text.split("## 0.2.9 — 2026-11-29", 1)[1].split("## 0.2.8", 1)[0])
    for needle in (
        "0.2.189",
        "2.1.332",
        "2.1.334",
        "46 pages changed",
        "`c34ea6b`",
        "**no runner code changed**",
        "`claude-sonnet-4-5-20250929`",
        "`claude-sonnet-4-5`",
        "2026-11-30",
        "amazon bedrock (`bedrock-runtime`)",
        "`retired_models`",
        "agt012",
        "opus 4.5 stays `deprecated`",
        "2027-01-22",
        "fast mode no longer covers opus 4.8",
        "fable 5.2, opus 5.5 and opus 5",
        "at least 20",
        "`claude_code_max_concurrent_subagents`",
        '`{"type": "keep_alive"}`',
        "`claude_code_print_bg_wait_ceiling_ms=0`",
        "`--allowedtools`",
        "`written_at`",
        "`lifecycle_idle_v1`",
        "400k",
        "`claude_code_auto_compact_window=1000000`",
        "`modelsettings.<model>.autocompactwindow`",
        '`extra_args={"autocompact": "1m"}`',
        '`"uuid": null`',
        "`claude_code_disable_replayed_thinking_probe=1`",
        "managed `posttooluse` rewrite",
        "`cachewrite5m`",
        "`cachewrite1h`",
        "`longprompt`",
        "fallback to billed classifier requests is still announced",
        'docs_read_at_cli = "2.1.334"',
    ):
        assert needle in section, needle


# -- 4. the 52 articles --------------------------------------------------------------

ARTICLE_52 = (
    "https://claude.com/resources/articles/"
    "how-cresta-turned-cx-expertise-into-an-agent-builder-on-the-claude-agent-sdk"
)
TITLE_52 = "How Cresta turned CX expertise into an agent builder on the Claude Agent SDK"
DATE_52 = "2026-10-05"
LANDS_IN_52 = (
    "skills/eval-run/references/running-in-ci.md",
    "skills/eval-criteria/references/grader-catalog.md",
)
CUSTOMER_FIGURES = ("$100m", "270m", "roughly in half")


def _articles_1_51():
    s28 = _load("tests/skills/test_sync_2026_11_28.py", "sync_2026_11_28_for_12_01")
    return s28._articles_1_46() + tuple(url for url, _, _ in s28.ARTICLES_47_51.values())


def test_there_are_fifty_two_distinct_articles():
    earlier = _articles_1_51()
    assert len(set(earlier)) == 51 and ARTICLE_52 not in earlier
    assert len(set(earlier + (ARTICLE_52,))) == 52


def test_third_party_notices_lists_all_fifty_two():  # awaits lane B
    notices = read("THIRD_PARTY_NOTICES.md")
    every = _articles_1_51() + (ARTICLE_52,)
    assert [u for u in every if u not in notices] == []
    hygiene = _load("tests/test_plugin_hygiene.py", "plugin_hygiene_2026_12_01")
    distinct = {m.group(0).rstrip(".,;:/>") for m in hygiene.ARTICLE_URL.finditer(notices)}
    assert len({u.rstrip("/") for u in every} & distinct) == 52
    assert DATE_52 in notices


@pytest.mark.parametrize("relative", LANDS_IN_52, ids=[Path(r).stem for r in LANDS_IN_52])
def test_article_52_lands_with_a_dated_parenthetical(relative):  # awaits lanes B/C
    text = flat(read(relative))
    following = re.compile(
        re.escape(ARTICLE_52.lower())
        + r">?\)?\s*\(\s*\""
        + re.escape(flat(TITLE_52))
        + r"\",\s*"
        + DATE_52
    )
    assert following.search(text), f"{relative}: #52 not followed by its title and {DATE_52}"


@pytest.mark.parametrize("relative", LANDS_IN_52, ids=[Path(r).stem for r in LANDS_IN_52])
def test_article_52_is_cited_for_its_method_without_customer_figures(relative):  # awaits lanes B/C
    text = flat(read(relative))
    present = [figure for figure in CUSTOMER_FIGURES if figure in text]
    assert present == [], f"{relative}: customer figures {present}"
    for match in re.finditer("cresta", text):
        window = text[max(0, match.start() - 400) : match.end() + 400]
        assert "20%" not in window, f"{relative}: a percentage beside the customer's name"


def test_article_52_is_dated_wherever_it_is_cited():  # awaits lanes B/C
    citing = [p for p in skill_docs() if ARTICLE_52 in p.read_text(encoding="utf-8")]
    assert {str(p.relative_to(PLUGIN_ROOT)) for p in citing} >= set(LANDS_IN_52)
    undated = [
        str(p.relative_to(PLUGIN_ROOT))
        for p in citing
        if DATE_52 not in p.read_text(encoding="utf-8")
    ]
    assert undated == []


def test_the_readme_states_the_read_and_the_article_count():  # awaits lane B
    text = flat(read("README.md"))
    # Moved forward on 2026-12-08 (docs at 2.1.339, release 0.2.11; the pins stay 0.2.190 / 2.1.337).
    assert "0.2.200" in text and "2.1.353" in text and "2026-12-20" in text
    assert "82 published anthropic articles" in text


# -- 5. stale wording -----------------------------------------------------------------


def _sentences_matching(pattern: str):
    """(file, sentence) for every sentence of a skill `.md` file (and the README) that matches."""
    rx = re.compile(pattern)
    found = []
    for path in sorted(SKILLS.rglob("*.md")) + [PLUGIN_ROOT / "README.md"]:
        for sentence in re.split(r"(?<=[.!?])\s+", flat(path.read_text(encoding="utf-8"))):
            if rx.search(sentence):
                found.append((str(path.relative_to(PLUGIN_ROOT)), sentence[:200]))
    return found


def test_no_file_counts_days_to_the_sonnet_4_5_retirement():  # awaits lane B
    assert _sentences_matching(r"two days after this read") == []
    assert _sentences_matching(r"retires 2026-11-30 \(two days") == []


def test_subagent_concurrency_is_at_least_20():  # awaits lanes B/C
    offenders = _sentences_matching(r"(?<!at least )(?<!at least `)\b20`? (concurrent|subagents)")
    assert offenders == []


def test_no_fast_mode_list_names_opus_4_8():  # awaits lane B
    """CONTRACTS §25.3: Opus 4.8 may be named only as the model whose fast mode was removed."""
    removed = (
        "removed",
        "no longer",
        "error",
        "dropped",
        "until 2026-11-30",
        "withdrawn",
        "broken",
    )
    offenders = [
        (f, s)
        for f, s in _sentences_matching(r"fast[- ]mode|`speed: \"fast\"`|fastmode")
        if re.search(r"opus 4\.8|opus-4-8", s) and not any(word in s for word in removed)
    ]
    assert offenders == []


def test_the_ts_divergence_note_moved_past_0_3_326():  # awaits lane B
    assert _sentences_matching(r"0\.3\.326 can send") == []


def test_python_code_names_no_bare_20_subagents():
    offenders = []
    for root in ("lib", "runner", "skills"):
        for path in (PLUGIN_ROOT / root).rglob("*.py"):
            text = flat(path.read_text(encoding="utf-8"))
            if re.search(r"(?<!at least )\b20 (concurrent|subagents)", text):
                offenders.append(str(path.relative_to(PLUGIN_ROOT)))
    assert offenders == []


# -- 6. lane needles ------------------------------------------------------------------


def test_lane_c_frames_article_52_as_a_method_from_a_case_study():
    """lane-C-needles.md §1: the framing and the one attributed quote in grader-catalog."""
    text = flat(read("skills/eval-criteria/references/grader-catalog.md"))
    for phrase in (
        "a team building on the agent sdk reports",
        "customer case study, cited for the method only",
        "our mapping onto the graders above",
        "finishing the task is not the only bar.",
    ):
        assert phrase in text, phrase
    assert text.count(ARTICLE_52.lower()) == 1
    assert "conductor" not in text, "no product name"


LANE_PRESENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    # from .dev/lanes/2026-12-01/lane-{B,C}-needles.md; each greps (flattened, lower-cased).
    # lane B (present)
    (
        "skills/agent-review/references/model-policy.md",
        (
            "**As of 2026-12-01**",
            "**retired 2026-11-30** on Anthropic-operated platforms",
            '"It is available as a deprecated model',
            "Amazon Bedrock `bedrock-runtime` exception",
            "was removed on **2026-11-30** (release notes)",
            "for Fable 5.2, Opus 5.5 and Opus",
            "`Your organization's settings don't allow this model here`",
            "alias table unchanged on 2026-12-01",
        ),
    ),
    (
        "skills/agent-review/references/review-checklist.md",
        (
            "Since 2026-11-30 that includes `claude-sonnet-4-5-20250929`",
            "still serves them as deprecated",
        ),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        (
            "CLI 2.1.334 sends 24 (the undocumented `lifecycle_idle_v1`",
            "an ISO `written_at` timestamp on `init`",
            "Don't pin `tools`, `agents` or `plugins`",
            "\"keep each user's session ID and resume",
            "`continue_conversation=True` only when the app runs",
        ),
    ),
    (
        "skills/agent-review/references/load-check.md",
        (
            "auto-updated to **2.1.334** (npm `latest`;",
            "PATH `claude` is 2.1.334. Re-read",
        ),
    ),
    (
        "skills/agent-harness/references/hooks-catalog.md",
        (
            "reach hook authors (2.1.299–2.1.334)",
            "stops waking Claude after 8 in a row",
            "a **managed** `PostToolUse` rewrite the tool can't use",
            "the reason of a callback that blocks compaction",
            "lowers it to **30** on `UserPromptSubmit`, `PreModelSwitch`",
            "an `agent` hook defaults to 60",
            "`No such file` or `can't open` (any case)",
            "leaves permission prompts in place",
            "**A settings hook's `if`** (hooks guide, 2026-12-01)",
        ),
    ),
    (
        "skills/agent-harness/references/permission-model.md",
        (
            "Rules from every level and the command line",
            "a managed deny can't be lifted by `--allowedTools`",
            "must be one comma-joined value (changelog 2.1.333",
            "still only announced on 2026-11-28 and 2026-12-01",
            "count toward token usage on Enterprise plans",
            "**Countdown (2026-12-01, interactive only):**",
            "a two-minute window (allowed reads in between",
        ),
    ),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            "at least 20 at once (docs 2026-12-01;",
            "ultracode sessions exempt)",
            "When the helper is enabled (a flag,",
            "so never pin them",
            "once its host process is gone",
            "(`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` keeps them)",
            "which 0.2.189 skips as an unknown type",
            "hooks see the subagent's own level after one",
            "tool descriptions of a same-named server",
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        (
            "by default from 0.3.333 (`mcpServersDelivery: 'initialize'`, breaking;",
            "`'argv'` for a CLI older than 2.1.326",
            "`claude mcp add --web` (2.1.330+, a claude.ai login",
            "`claude mcp remove` can't remove it",
            "look for the server as `connected`",
            "can feel (Claude Code 2.1.305–2.1.333):",
            "no longer hangs up to 5 minutes",
        ),
    ),
    (
        "skills/agent-harness/references/context-and-settings.md",
        (
            "**A 1M model no longer means a",
            "compaction runs near 367K",
            "per the changelog that includes `-p` and",
            "the bundled 2.1.332 is unaffected",
            '`extra_args={"autocompact": "1M"}` (documented, not measured)',
            "no longer re-attaches uploads, downloads or saved",
            "waits up to 30 s for a",
            "holds a run for at most 30 s",
            "reconnect with `resume` and the stored session id",
            'A `"uuid": null` input counts as no uuid',
            "stays off (settings page, 2026-12-01)",
            "and 2.1.333, 2026-12-01)",
        ),
    ),
    (
        "skills/agent-deploy/references/hosting-options.md",
        (
            "**2026-11-30 to 2026-12-01:** Sonnet 4.5 is retired",
            "Managed Agents is in beta on Amazon Bedrock",
            "carries `error.details.error_code: spend_limit_reached`, a timed-out",
            "An Enterprise Admin Console OTLP endpoint overrides",
        ),
    ),
    (
        "skills/agent-deploy/references/cost-controls.md",
        (
            "at least 20 at once (docs 2026-12-01)",
            '`Background command "<description>" is still running`',
            "adds `cacheWrite5m`, `cacheWrite1h` and `longPrompt` keys",
            "new accounts get no free credits",
            "the minimum purchase is $5",
            "covers Fable 5.2, Opus 5.5 and Opus 5",
            "count toward token usage on Enterprise plans",
        ),
    ),
    (
        "skills/agent-deploy/references/secure-deployment.md",
        (
            "**2.1.333–2.1.334** (changelog, paraphrased):",
            "`--allowedTools`/`--tools` must be one comma-joined value",
            "failures now say why",
            "no longer counts as a sign-in",
            "when the web-fetch helper is on,",
        ),
    ),
    (
        "skills/agent-deploy/references/observability-otel.md",
        (
            "**Docs 2026-12-01 and 2.1.333:**",
            "even a managed `OTEL_EXPORTER_OTLP_ENDPOINT`",
            "trust a private CA with `NODE_EXTRA_CA_CERTS`",
            "one starting `not sent to` isn't exporting",
            "calls nest under the `REPL` tool span",
            "`new_context` is absent for `REPL`/`Poll`",
            "`claude_code.plugin_event` records (changelog 2.1.333)",
        ),
    ),
    (
        "skills/agent-debug/references/failure-shapes.md",
        (
            "`Claude Code will automatically block this request`",
            "`Your organization's settings don't allow this model here`",
            "retired on 2026-11-30 everywhere but Amazon Bedrock",
            "remove the symlink the error names",
            "the turn continues from the partial output",
            "stream-json output can carry `keep_alive` lines",
            "an earlier compaction is not a bug",
        ),
    ),
    (
        "skills/agent-debug/references/evidence.md",
        (
            "a stream can also hold `keep_alive` lines",
            "skips unknown line types and keys",
        ),
    ),
    (
        "skills/agent-debug/references/triage.md",
        (
            "Sonnet 4.5 retired 2026-11-30 except on Amazon Bedrock",
            "harness (CLI 2.1.333)",
            "compaction near 367K tokens on a 1M model",
        ),
    ),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "read at Claude Code **2.1.334** (docs re-read 2026-12-01",
            "before that read at Claude Code **2.1.332**",
            "the build machine is **2.1.334**",
            "SDK `main` (`c34ea6b`) is two CLI-bump commits",
            "so 0.2.190 is expected to bundle 2.1.334",
            "**2.1.334 sends 24** (adding the undocumented `lifecycle_idle_v1`)",
            "**New on 2026-12-01**",
            "`CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE=1` (2.1.334;",
            "`CLAUDE_CODE_DISABLE_POWERSHELL_PARSER_OVERLAP=1` (changelog 2.1.333)",
            "Not new, but newly used:",
        ),
    ),
    (
        "skills/agent-sdk/references/glossary.md",
        (
            "- **`keep_alive` line** —",
            "- **Countdown (auto mode)** —",
            "- **Attribution project** —",
            "- **Retired model** —",
            "when the helper is enabled (a flag,",
        ),
    ),
    ("skills/agent-sdk/references/capability-map.md", ("Plugin 0.2.9 still follows SDK 0.2.189",)),
    (
        "skills/eval-run/references/running-in-ci.md",
        (
            "same scored task set, unchanged",
            "2026-10-05, rerunning one fixed scored task set",
            "From 2.1.333–2.1.334 (changelog, paraphrased; the bundled",
            "must skip `keep_alive` lines",
        ),
    ),
    (
        "skills/eval-run/references/cost-estimation.md",
        (
            "Runner 0.2.9 changes no code",
            "most 1M models compact near 367K tokens",
        ),
    ),
    ("skills/eval-run/references/cli-reference.md", ("runner 0.2.9 is unchanged here",)),
    (
        "skills/eval-ci/references/subscription-and-secrets.md",
        (
            'login on a Pro, Max, or Ultra plan"',
            "`--web isn't available",
            "the launch variable `CLAUDE_CODE_ATTRIBUTION_PROJECT`",
            "managed `attributionProjectPolicy` governs whether it may be set",
        ),
    ),
    (
        "plugin-evals/README.md",
        (
            "On 2026-12-01 the local `claude` is **2.1.334**",
            "`claude plugin validate` gains a `Runs` list",
        ),
    ),
    ("plugin-evals/runner-stale/graders/criteria.md", ("and `0.2.9` for the other side",)),
    (
        "plugin-evals/agent-review-drift/graders/criteria.md",
        (
            "hard-coded model (Sonnet 4.5, retired 2026-11-30",
            "the hard-coded retired model",
        ),
    ),
    (
        "README.md",
        (
            "Release 0.2.9, checked against `claude-agent-sdk` 0.2.189",
            "documentation read at Claude Code 2.1.334 (2026-12-01)",
            "52 published Anthropic articles",
            "Release 0.2.9 changes no runner code",
        ),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "Snapshot: `c34ea6b` (`main` on 2026-12-01",
            "pinned `v0.2.189` (`6c1b03f`, 2026-11-25)",
            "Snapshot: `7b7ce75` (`main` on 2026-12-01",
            "tag `v2.1.333` = `372f636`",
            "and on **2026-12-01** at Claude Code **2.1.334**",
            "and article 52 on 2026-12-01",
            '| 52 | "How Cresta turned CX expertise',
        ),
    ),
    # lane C (present)
    (
        "skills/eval-criteria/references/grader-catalog.md",
        (
            "**Four axes, not pass/fail alone.**",
            "A team building on the Agent SDK reports",
            "**resource use** (`budget`), one grader per axis",
            "study, cited for the method only).",
            "0.2.189 / Claude Code 2.1.334 docs.",
        ),
    ),
    (
        "skills/agent-design/references/subagent-decisions.md",
        (
            "default at least 20 running at once",
            "sessions with ultracode active are exempt",
            "Whether the helper is enabled is flag-gated",
            "check your own `init` instead of assuming either",
            "0.2.189 / Claude Code 2.1.334 docs.",
        ),
    ),
    (
        "skills/agent-design/references/long-running-harness.md",
        (
            "**When the host goes away** (changelog 2.1.333",
            "`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` in `env`",
            "may write `keep_alive` lines into stream-json output",
            "a 400K window that compacts near 367K",
            "Set the variable to `1000000` to keep",
            # Moved forward on 2026-12-05: 0.2.190 bundles 2.1.337, so lane C rewrote it.
            "0.2.189 bundled 2.1.332 and kept the old one",
            "a callback that blocks keeps its reason",
            "0.2.189 / Claude Code 2.1.334 docs.",
        ),
    ),
    (
        "skills/agent-design/references/context-engineering.md",
        (
            "That window is not the context window",
            "defaults to 400K on most 1M-context models",
            "`1000000` keeps the full 1M",
            "0.2.189 / Claude Code 2.1.334 docs.",
        ),
    ),
    ("skills/agent-design/references/agent-loop.md", ("0.2.189 / Claude Code 2.1.334 docs.",)),
    ("skills/agent-design/references/memory-design.md", ("0.2.189 / Claude Code 2.1.334 docs.",)),
    (
        "skills/eval-ci/references/workflows.md",
        (
            "one comma-joined value each",
            "the suite's own runs are unaffected",
            "0.2.189 / Claude Code 2.1.334 docs.",
        ),
    ),
    ("skills/eval-criteria/references/judge-options.md", ("0.2.189 / Claude Code 2.1.334 docs.",)),
    (
        "skills/eval-criteria/references/budgets-and-efficiency.md",
        ("0.2.189 / Claude Code 2.1.334 docs.",),
    ),
    (
        "skills/eval-create/references/memory-and-multiturn.md",
        ("0.2.189 / Claude Code 2.1.334 docs.",),
    ),
    (
        "skills/eval-simulation/references/user-simulation.md",
        ("0.2.189 / Claude Code 2.1.334 docs.",),
    ),
    (
        "skills/eval-simulation/references/fault-injection.md",
        ("0.2.189 / Claude Code 2.1.334 docs.",),
    ),
    ("skills/agent-create/references/env-and-secrets.md", ("0.2.189 / Claude Code 2.1.334 docs.",)),
)

LANE_ABSENT: tuple[tuple[str, tuple[str, ...]], ...] = (
    # each greps zero times
    # lane B (absent)
    (
        "skills/agent-review/references/model-policy.md",
        (
            "(two days after this read)",
            "**as of 2026-11-28**",
            "fast mode on opus 4.8 is deprecated",
            "fable 5.2, opus 5.5, opus 5 and opus 4.8",
        ),
    ),
    (
        "skills/agent-review/references/review-checklist.md",
        ("was deprecated 2026-09-30 and retires **2026-11-30**",),
    ),
    (
        "skills/agent-review/references/options-reference.md",
        ("on 2.1.332 `tools` no longer lists",),
    ),
    ("skills/agent-harness/references/hooks-catalog.md", ("(2.1.299–2.1.332)",)),
    (
        "skills/agent-harness/references/subagent-design.md",
        (
            "| 20 at once |",
            "in sessions that use it claude reads web pages",
            "on 2.1.332 the `init` `tools` list drops",
        ),
    ),
    (
        "skills/agent-harness/references/mcp-patterns.md",
        (
            "0.3.326 can send",
            "(claude code 2.1.305–2.1.332)",
        ),
    ),
    (
        "skills/agent-harness/references/permission-model.md",
        ("classifier calls count toward usage on enterprise and api/cloud",),
    ),
    (
        "skills/agent-deploy/references/cost-controls.md",
        (
            "| 20 at once |",
            "classifier calls count toward usage on enterprise and api/cloud",
        ),
    ),
    ("skills/agent-deploy/references/secure-deployment.md", ("(from 2.1.332 the `web-fetch`",)),
    (
        "skills/agent-sdk/references/environment.md",
        (
            "the same build 0.2.189 bundles",
            "its `tools` list drops `webfetch` and adds `mcptaskcheck`",
            "the npm `stable` tag is 2.1.326",
        ),
    ),
    ("skills/agent-sdk/references/glossary.md", ("(2.1.332's `init` lists it)",)),
    ("plugin-evals/runner-stale/graders/criteria.md", ("`0.2.8` for the other side",)),
    (
        "plugin-evals/agent-review-drift/graders/criteria.md",
        (
            "the retiring hard-coded model",
            "hard-coded retiring model",
        ),
    ),
    (
        "README.md",
        (
            "51 published anthropic articles",
            "release 0.2.8, checked against",
            "documentation read at claude code 2.1.332 (2026-11-28)",
        ),
    ),
    (
        "THIRD_PARTY_NOTICES.md",
        (
            "snapshot: `6c1b03f` (tag `v0.2.189`",
            "snapshot: `0853251` (`main` on 2026-11-28",
        ),
    ),
    # lane C (absent)
    (
        "skills/agent-design/references/subagent-decisions.md",
        ("`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`, default 20;",),
    ),
    (
        "skills/agent-design/references/context-engineering.md",
        ("summarise a near-full conversation",),
    ),
    (
        "skills/agent-design/references/long-running-harness.md",
        ("monitors and wakeups once the host",),
    ),
    (
        "skills/eval-criteria/references/grader-catalog.md",
        (
            "$100M",
            "270M",
            "roughly in half",
            "20%",
            "Conductor",
        ),
    ),
)


#: Every file lane B touched that carries a re-read footer (lane-B-needles.md §1b).
LANE_B_REREAD = tuple(
    [
        "skills/agent-review/references/model-policy.md",
        "skills/agent-review/references/review-checklist.md",
        "skills/agent-review/references/options-reference.md",
        "skills/agent-review/references/load-check.md",
        "skills/agent-harness/references/hooks-catalog.md",
        "skills/agent-harness/references/permission-model.md",
        "skills/agent-harness/references/subagent-design.md",
        "skills/agent-harness/references/mcp-patterns.md",
        "skills/agent-harness/references/context-and-settings.md",
        "skills/agent-deploy/references/hosting-options.md",
        "skills/agent-deploy/references/cost-controls.md",
        "skills/agent-deploy/references/secure-deployment.md",
        "skills/agent-deploy/references/observability-otel.md",
        "skills/agent-debug/references/failure-shapes.md",
        "skills/agent-debug/references/evidence.md",
        "skills/agent-debug/references/triage.md",
        "skills/agent-sdk/references/environment.md",
        "skills/agent-sdk/references/glossary.md",
        "skills/agent-sdk/references/capability-map.md",
        "skills/agent-sdk/references/sdk-rename-migration.md",
        "skills/eval-run/references/running-in-ci.md",
        "skills/eval-run/references/cost-estimation.md",
        "skills/eval-run/references/cli-reference.md",
        "skills/eval-ci/references/subscription-and-secrets.md",
        "skills/eval-simulation/references/mock-servers.md",
    ]
)


@pytest.mark.parametrize("relative", LANE_B_REREAD, ids=[Path(r).stem for r in LANE_B_REREAD])
def test_lane_b_files_carry_the_new_re_read_note(relative):
    text = flat(read(relative))
    assert any(note in text for note in (NEW_NOTE, *LATER_REREAD_NOTES)), relative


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
