"""Drive one run: build the options, talk to the agent, capture everything.

The capture loop is the one the SDK's own docs use and the one P-1 measured,
with one addition from runner 0.2.6: every prompt goes out as a user-message
dict carrying a fresh `uuid`, and the loop drains until the result that answers
it (:func:`send_and_drain`):

    async with ClaudeSDKClient(options) as client:
        await client.query(one(user_message(prompt, uid)))
        async for message in client.receive_response():
            capture.add(message)
        # ...again while the last result answered another turn (at most 3 times)

`receive_response()` stops after the *next* `ResultMessage`, which need not be
the one for this prompt; `receive_messages()` never terminates, so it is not
used here. claude-agent-sdk 0.2.183+ (`types.py:2001-2021` on 0.2.200, `ResultMessage`):
`user_message_uuid` is the "``uuid`` of the user message that started this turn
(the last one, if several were merged to start it). On an injected turn, the
last user message taken in while it was running", and it "Covers only messages
sent as dicts with a top-level ``uuid`` string; prompts passed as a plain string
have none. Use a new uuid for every message, as the CLI can skip one whose uuid
it has already seen." It is "Set on error results too"; `user_message_uuids`
lists every uuid the turn took in (at most 64). `origin` describes only what
*started* a turn, so a prompt answered inside an injected turn (a task
notification, say) comes back under that turn's `origin`. Measured 2026-11-17,
2026-11-21 and 2026-11-28: Claude Code 2.1.326 (bundled with 0.2.183), 2.1.327 and 2.1.330
(bundled with 0.2.187), and 2.1.332 (bundled with 0.2.189), echo a dict prompt's `uuid` verbatim in `user_message_uuid`
and `user_message_uuids` (also on the first `AssistantMessage`); a plain-string
prompt gets `None` for both. Before 2.1.327, resuming a headless session could drop
stored messages if, after a kill, a prompt was repeated with a uuid it had already
used (fixed there); the runner mints a fresh uuid for every prompt and never
re-sends one, so it neither relied on nor triggered that bug. On a CLI or SDK
that does not echo the uuid the result is accepted when `origin` is
`None` or `{"kind": "human"}` (the docs' best effort), which is what the runner
did before, so behaviour there is unchanged.

The headless docs read 2026-11-28 (Claude Code 2.1.332) no longer promise that a
`result` is the last message of a run: something like a task notification may
arrive after it and open a further turn, so a reader should pick results out by
type. Runner 0.2.8 changes no code for this. `receive_response()` returns at the
first `ResultMessage`, the uuid match decides whether that result is ours, and a
turn opened afterwards is either drained as foreign (at most `MAX_FOREIGN_RESULTS`)
or left unread when the client closes. claude-agent-sdk 0.2.194 adds an opt-in
`wait_for_background_agents` that makes `receive_response()` keep reading until
Claude Code reports idle, yielding every later turn's `ResultMessage` too (it does
not wait for background Bash). Runner 0.2.14 keeps this drain loop and makes the
option runner-owned, so a case cannot turn it on: one `receive_response()` would then
hold several results, and the loop matches one result to each prompt's uuid. The
cost-tracking docs (read 2026-12-20) say why that matters for cost: with several
results per call, `total_cost_usd` and `model_usage` are running totals (keep the
last nonzero value, never sum them) while `usage.output_tokens` is per turn.

Claude Code 2.1.333 (changelog, 2026-11-30; read 2026-12-01, not bundled with the
pinned 0.2.189) adds two things a run could meet once a later SDK bundles it, and
runner 0.2.9 changes no code for either. Its stream-json output may carry
`{"type": "keep_alive"}` lines: claude-agent-sdk 0.2.189 `parse_message` returns
`None` for an unknown type and both clients skip it, so the capture never sees one
(and :func:`agent_sdk_skills.trace.load_trace` keeps such a line as a `system` event
rather than raising). And when the host process exits while no subagent is
running, an SDK session now stops what it left running in the background
(commands, monitors, wakeups); setting `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`
keeps them. The runner reads every result
before it closes the client, so nothing it grades was still running in the
background. 2.1.333 and 2.1.334 also put an undeclared `written_at` timestamp on
`init` and `result`: `ResultMessage` ignores it (measured 2026-12-01 on 2.1.333) and
the capture copies no undeclared key.

Claude Code 2.1.337 (bundled with the pinned 0.2.190; read 2026-12-05) ends a `-p` or
SDK run with `is_error: true` when auto mode never got to review one of its actions, unless
`CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` is in the launch environment. The SDK
then raises `ResultError` with the raw result in `.data`, and runner 0.2.10 reports a
result whose `permission_denials` carry `auto_mode_unchecked` as its own kind,
`unchecked_action` (:func:`unchecked_actions`), rather than a generic error. Runs in
the runner's default `dontAsk` mode are not affected: measured 2026-12-05 on 2.1.337,
a `dontAsk` denial is a `permission_denied` system message (reason type `mode`) and
the result keeps `is_error: false`. Two shapes the TypeScript SDK 0.3.337 names are
not typed in Python 0.2.190: a `task_notification` whose task was still running when
the session resumed (`unfinished_at_resume`, with a task type) parses as a
`TaskNotificationMessage` without `reason`/`task_type` fields (its parser needs
`output_file` and `summary`), so those details stay in `.data`; and the transcript
or session-store `api-request-route` entries (naming the API provider a turn used)
never reach a client, while :func:`agent_sdk_skills.trace.load_session` keeps an
entry type it does not know as a bookkeeping `system` event and never raises.

A scripted multi-turn case loops `query()` on the *same* client, which is why
`total_cost_usd` has to be diffed rather than summed — it is a session running
total.

Exception mapping is CONTRACTS section 8. `ResultError` is caught **before**
`ProcessError` because it subclasses it, and it is the useful one: it carries
`terminal_reason`, `subtype` and `api_error_status`, so the runner branches on
fields instead of matching strings. Its `data` is the raw result, and
`data["stop_reason"]` is read first: a refusal or a deferred tool missing on
resume ends with `is_error=True` on `subtype="success"` and is not an API error
(Python SDK docs, Claude Code 2.1.310). `MessageParseError` is deliberately not
imported — it is not exported from the package root — so `ClaudeSDKError` is the
catch-all.
"""

from __future__ import annotations

import asyncio
import dataclasses
import os
import shutil
import tempfile
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import FAILED, NOT_EVALUATED, PASSED, RUN_ENV_DEFAULTS
from .capture import Capture, looks_like_usage_limit, rate_limit_payload, result_outcome
from .loader import Case, Config, resolve_permission_mode


@dataclass
class RunOutcome:
    """Everything one run produced, graded or not."""

    run: int
    case: str
    capture: Capture
    cwd: Path | None = None
    cwd_kept: bool = False
    mock_calls: list[dict[str, Any]] = field(default_factory=list)
    simulated_user_turns: list[str] = field(default_factory=list)
    rubric_checks: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None
    error_kind: str | None = None
    not_evaluated: bool = False
    exit_hint: int = 0
    extra_cost_usd: float = 0.0

    @property
    def rate_limit(self) -> dict[str, Any] | None:
        return self.capture.rate_limit

    @property
    def rejected(self) -> bool:
        return self.capture.rejected_rate_limit is not None


#: exception class name -> (exit code, what to tell the user)
EXCEPTION_MAP: dict[str, tuple[int, str]] = {
    "CLINotFoundError": (
        2,
        "the Claude Code CLI could not be found; install the SDK in this "
        "project's interpreter: python3 -m venv .venv && "
        ".venv/bin/pip install claude-agent-sdk",
    ),
    "CLIConnectionError": (2, "could not connect to the Claude Code CLI"),
    "CLIJSONDecodeError": (2, "the CLI emitted a line the SDK could not parse"),
    "ProcessError": (2, "the CLI subprocess failed"),
    "ClaudeSDKError": (2, "the SDK raised an error"),
}


def unchecked_actions(data: Any) -> list[str]:
    """The `auto_mode_unchecked` reasons on a raw result's `permission_denials`.

    Claude Code 2.1.337 ends a `-p` or SDK run with `is_error: true` when auto mode
    never got to review one of its actions (opt-out: `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1`);
    the TypeScript SDK 0.3.337 types the reason on the denial as `auto_mode_unchecked`
    (`no_check_in_session` or `no_verdict`). Python 0.2.190 types the list as
    `list[Any]`, so the key arrives as sent. Not reproduced live (2026-12-05: a
    `dontAsk` denial carries no such key and leaves `is_error` false), so this
    reads the documented shape defensively: a dict entry with a truthy value.
    """
    if not isinstance(data, dict):
        return []
    denials = data.get("permission_denials")
    if not isinstance(denials, list):
        return []
    found = []
    for denial in denials:
        if isinstance(denial, dict) and denial.get("auto_mode_unchecked"):
            found.append(str(denial["auto_mode_unchecked"]))
    return found


def classify_exception(exc: BaseException) -> tuple[int, str, str]:
    """Return (exit code, kind, message). `ResultError` is checked first."""
    name = type(exc).__name__
    if name == "ResultError":
        subtype = getattr(exc, "subtype", None)
        reason = getattr(exc, "terminal_reason", None)
        status = getattr(exc, "api_error_status", None)
        text = getattr(exc, "result", None) or str(exc)
        data = getattr(exc, "data", None)
        stop_reason = data.get("stop_reason") if isinstance(data, dict) else None
        outcome = result_outcome(subtype, True, stop_reason)
        if outcome == "refusal":
            return (
                1,
                "refusal",
                (
                    f"the model declined the request (stop_reason='refusal', subtype={subtype!r}, "
                    f"terminal_reason={reason!r}): {text}"
                ),
            )
        if outcome == "tool_deferred":
            return (
                1,
                "tool_deferred",
                (
                    "a deferred tool was not available when the session resumed "
                    f"(stop_reason='tool_deferred_unavailable', subtype={subtype!r}): {text}"
                ),
            )
        unchecked = unchecked_actions(data)
        if unchecked:
            return (
                1,
                "unchecked_action",
                (
                    "auto mode never got to review one of its actions, so the CLI ended the run with "
                    f"is_error (auto_mode_unchecked={', '.join(unchecked)}; subtype={subtype!r}, "
                    f"terminal_reason={reason!r}); put CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1 "
                    f"in the options' env only if that is acceptable: {text}"
                ),
            )
        if looks_like_usage_limit(str(text), status):
            return (
                3,
                "usage_limit",
                (
                    f"the run hit a usage limit (subtype={subtype!r}, terminal_reason={reason!r}, "
                    f"api_error_status={status!r}): {text}"
                ),
            )
        return (
            1,
            "result_error",
            (
                f"the run ended in an error result (subtype={subtype!r}, "
                f"terminal_reason={reason!r}, api_error_status={status!r}): {text}"
            ),
        )
    for candidate in type(exc).__mro__:
        if candidate.__name__ in EXCEPTION_MAP:
            code, note = EXCEPTION_MAP[candidate.__name__]
            detail = f"{note}: {exc}"
            extra = []
            for attribute in ("exit_code", "stderr", "line", "original_error", "cli_path"):
                value = getattr(exc, attribute, None)
                if value:
                    extra.append(f"{attribute}={value!r}")
            if extra:
                detail += " [" + ", ".join(extra) + "]"
            return code, candidate.__name__, detail
    return 2, name, f"{name}: {exc}"


async def run_scaffold(script: str, cwd: Path, env: dict[str, str]) -> str:
    """Run a case's `scaffold_script` in the fresh working directory."""
    process = await asyncio.create_subprocess_shell(
        script,
        cwd=str(cwd),
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    out, _ = await process.communicate()
    text = (out or b"").decode("utf-8", errors="replace")
    if process.returncode:
        raise RuntimeError(f"scaffold_script exited {process.returncode}: {text.strip()[-500:]}")
    return text


def make_cwd(case: str, run: int) -> Path:
    return Path(tempfile.mkdtemp(prefix=f"agent-sdk-evals-{case}-{run}-"))


def child_env(case: Case, config: Config) -> dict[str, str]:
    """The environment of the case's `scaffold_script`, and of nothing else.

    A copy of the runner's environment without the `trace.redact_env` names, plus
    the case's `env`. The agent does not get this copy: the SDK starts the CLI with
    the runner's own environment merged with `ClaudeAgentOptions.env`, where
    :func:`run_options_env` puts the case's `env` too. That option can only
    *override* an inherited variable, never remove one. So `trace.redact_env` does
    not hide a key from the agent; unset the key in the shell that starts the
    runner. The `init` event's `api_key_source` is the read-back of what the CLI
    actually resolved.
    """
    env = dict(os.environ)
    for name in config.trace.get("redact_env") or []:
        env.pop(str(name), None)
    env.update(case.env)
    env.setdefault("CLAUDE_AGENT_SDK_CLIENT_APP", "agent-sdk-evals")
    return env


def run_options_env(options: Any, case_env: Mapping[str, str] | None = None) -> dict[str, str]:
    """The `ClaudeAgentOptions.env` a run starts with.

    The agent's own entries, then the case's `env` (from runner 0.2.12; it wins over
    the agent's, so a case can switch something the builder sets), then
    `RUN_ENV_DEFAULTS`, which no agent or case value overrides. The CLI process gets
    it, and so do the commands and stdio MCP servers it starts. An in-process `@tool`
    function or hook runs in the runner's own process and does not: cases run
    concurrently there, so the runner never writes a case's `env` to `os.environ`.
    """
    env = {str(k): str(v) for k, v in (getattr(options, "env", None) or {}).items()}
    env.update({str(k): str(v) for k, v in (case_env or {}).items()})
    env.update(RUN_ENV_DEFAULTS)
    return env


#: How many results for *other* turns one prompt may drain past before the
#: runner stops waiting for its own (the run is then graded on the last result).
MAX_FOREIGN_RESULTS = 3


def user_message(text: str, uid: str) -> dict[str, Any]:
    """The user-message dict `ClaudeSDKClient.query()` streams; the client adds
    `session_id` itself."""
    return {
        "type": "user",
        "message": {"role": "user", "content": text},
        "parent_tool_use_id": None,
        "uuid": uid,
    }


async def one(message: dict[str, Any]) -> Any:
    """A one-item async generator: `query()` takes an async iterable of dicts."""
    yield message


def _answers(result: Any, uid: str) -> bool | None:
    """True when `result` answers the prompt `uid`, False when it is another
    turn's, None for an error result (the turn's outcome whatever its uuid)."""
    if (
        bool(getattr(result, "is_error", False))
        or getattr(result, "subtype", "success") != "success"
    ):
        return None
    echoed = getattr(result, "user_message_uuid", None)
    listed = getattr(result, "user_message_uuids", None) or []
    if uid == echoed or uid in listed:
        return True
    if echoed is None:
        origin = getattr(result, "origin", None)
        return origin is None or (isinstance(origin, dict) and origin.get("kind") == "human")
    return False


async def send_and_drain(client: Any, capture: Capture, text: str) -> None:
    """Send `text` with a fresh uuid and drain until the result that answers it.

    Accepted: a result whose `user_message_uuid` is the sent uuid or whose
    `user_message_uuids` lists it, or one with no uuid whose `origin` is `None`
    or `{"kind": "human"}` (a CLI that does not echo). Drained past, with a
    `runner_note`: a result carrying another uuid, or no uuid and another
    `origin.kind` (an injected turn). An error result ends the drain whatever
    its uuid. After `MAX_FOREIGN_RESULTS` extra drains the runner notes it and
    stops waiting.
    """
    uid = uuid.uuid4().hex
    capture.user_turn(text, uuid=uid)
    await client.query(one(user_message(text, uid)))
    foreign = 0
    while True:
        last = None
        async for message in client.receive_response():
            capture.add(message)
            if hasattr(message, "num_turns") and hasattr(message, "subtype"):
                last = message
        if last is None:
            return  # the stream ended without a result
        verdict = _answers(last, uid)
        if verdict is None or verdict:
            return
        fields = {
            "user_message_uuid": getattr(last, "user_message_uuid", None),
            "user_message_uuids": getattr(last, "user_message_uuids", None),
            "origin": getattr(last, "origin", None),
        }
        if foreign >= MAX_FOREIGN_RESULTS:
            capture.note(
                f"no result for this prompt after {MAX_FOREIGN_RESULTS} results for "
                "other turns; grading the last one",
                sent_uuid=uid,
                **fields,
            )
            return
        capture.note("result for another turn", sent_uuid=uid, **fields)
        foreign += 1


async def drive(client: Any, capture: Capture, prompts: list[str]) -> None:
    """Scripted turns on one client: send, drain to this prompt's result, repeat."""
    for prompt in prompts:
        await send_and_drain(client, capture, prompt)


async def drive_simulated(client: Any, capture: Capture, user: Any) -> list[str]:
    """Persona-driven turns: ask the simulator, send it, drain, repeat."""
    pairs: list[tuple[str, str]] = []
    while True:
        text = await user.next_turn(pairs)
        if text is None:
            break
        pairs.append(("user", text))
        before = len(capture.assistant_texts)
        await send_and_drain(client, capture, text)
        replies = capture.assistant_texts[before:]
        pairs.append(("agent", "\n".join(replies) if replies else "(no reply)"))
    return user.turns


async def run_once(
    case: Case,
    config: Config,
    options: Any,
    *,
    run: int,
    run_id: str,
    sdk: Any,
    mock_calls: list[dict[str, Any]],
    persona: Any = None,
    keep_cwd: bool = False,
    permission_mode_source: str | None = None,
) -> RunOutcome:
    """One attempt at one case. Never raises for an agent-side failure.

    `permission_mode_source` is what `apply_overrides` already decided; it is
    passed in because the answer is no longer readable from the options once the
    mode has been filled in. Omitted (a direct caller), it is resolved here, so
    a session never starts with the mode unset whichever way it was reached.
    """
    if permission_mode_source is None:
        options, permission_mode_source = resolve_permission_mode(options)
    capture = Capture(
        run_id=run_id,
        case=case.name,
        include_thinking=bool(config.trace.get("include_thinking")),
        permission_mode_source=permission_mode_source,
    )
    cwd = make_cwd(case.name, run)
    outcome = RunOutcome(run=run, case=case.name, capture=capture, cwd=cwd, cwd_kept=keep_cwd)
    env = child_env(case, config)
    # Every run gets its own working directory, and the session is pointed at it:
    # the scaffold seeds it, the agent writes into it, and `file_exists` graders
    # read it. Without this the agent would write into the project itself and one
    # run could see another's leftovers. The case's `env` is added to the agent's
    # own, and `RUN_ENV_DEFAULTS` wins over both: Claude Code's auto memory would
    # otherwise carry notes from one run into the next whatever `setting_sources`
    # says.
    options = dataclasses.replace(options, cwd=str(cwd), env=run_options_env(options, case.env))
    user = None
    prompts = case.turns or ([case.prompt] if case.prompt else [])
    if persona is not None:
        from .simulate import SimulatedUser

        user = SimulatedUser(persona, sdk, fallback_model=getattr(options, "model", None))

    async def _attempt() -> None:
        # `timeout_seconds` is wall clock for the whole run, scaffolding included:
        # a scaffold that hangs is just as dead as a session that hangs.
        if case.scaffold_script:
            output = await run_scaffold(case.scaffold_script, cwd, env)
            if output.strip():
                capture.note("scaffold_script output", output=output[-2000:])
        async with sdk.ClaudeSDKClient(options=options) as client:
            if user is not None:
                outcome.simulated_user_turns = await drive_simulated(client, capture, user)
            else:
                await drive(client, capture, prompts)

    try:
        await asyncio.wait_for(_attempt(), timeout=case.timeout_seconds)
    except asyncio.TimeoutError:
        outcome.error = f"the run exceeded timeout_seconds={case.timeout_seconds}"
        outcome.error_kind = "timeout"
        outcome.not_evaluated = False
        capture.note(outcome.error, kind="timeout")
    except BaseException as exc:  # noqa: BLE001 - every failure must be classified, never escape
        code, kind, message = classify_exception(exc)
        outcome.error, outcome.error_kind, outcome.exit_hint = message, kind, code
        capture.note(message, kind=kind)
        if kind == "usage_limit":
            limit = rate_limit_payload(
                {"status": "rejected", "raw": {}}, kind="usage_limit", message=message[:400]
            )
            capture.rate_limit = limit
            capture.rejected_rate_limit = limit
            capture.emit("rate_limit", **limit)
            outcome.not_evaluated = True
        elif code == 2:
            outcome.not_evaluated = True
    finally:
        if user is not None:
            outcome.extra_cost_usd += user.cost_usd
        outcome.mock_calls = list(mock_calls)
    # The working directory survives until the graders that read files have run;
    # `cleanup(outcome)` removes it afterwards unless `--keep-cwd` was given.
    return outcome


def cleanup(outcome: RunOutcome) -> None:
    """Remove the run's temporary directory unless `--keep-cwd` was given."""
    if outcome.cwd_kept or outcome.cwd is None:
        return
    shutil.rmtree(outcome.cwd, ignore_errors=True)
    outcome.cwd = None


def run_status(outcome: RunOutcome, grader_results: list[Any]) -> str:
    """A run passes when every gating grader passed and nothing was inconclusive.

    A `rejected` rate limit makes the run inconclusive whatever the graders said:
    the backend refused part of the work, so the evidence is not about the agent.
    An `allowed_warning` — which fired on every measured run — changes nothing.
    """
    if outcome.not_evaluated or getattr(outcome, "rejected", False):
        return NOT_EVALUATED
    gating = [g for g in grader_results if g.gating]
    if outcome.error and outcome.error_kind == "timeout":
        return FAILED
    if (
        outcome.error
        and outcome.error_kind in ("result_error", "refusal", "tool_deferred", "unchecked_action")
        and not gating
    ):
        return FAILED
    if not gating:
        inconclusive = [g for g in grader_results if g.status == NOT_EVALUATED]
        return NOT_EVALUATED if inconclusive else PASSED
    return PASSED if all(g.status == PASSED for g in gating) else FAILED
