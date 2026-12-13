# Environment: credentials, cost basis, `.env`, and picking a Python

## The credential is decided by the subprocess, not your code

`query()` and `ClaudeSDKClient` spawn a bundled `claude` binary and talk to it over stdio. That process authenticates
the way Claude Code does, in this order:

| Credential | How it is set | What pays | What `total_cost_usd` means |
|---|---|---|---|
| API key | `ANTHROPIC_API_KEY` in the subprocess environment | the API, per token | an estimate of the bill |
| Subscription token | `CLAUDE_CODE_OAUTH_TOKEN`, minted with `claude setup-token` | the plan's usage limits | an API-equivalent estimate |
| Stored login | `claude login` once; kept in the keychain (or `CLAUDE_CONFIG_DIR`) | the plan's usage limits | an API-equivalent estimate |
| Cloud provider | `CLAUDE_CODE_USE_BEDROCK=1`, `_VERTEX=1` (Google Cloud's Agent Platform), `_FOUNDRY=1`, `_ANTHROPIC_AWS=1` or `_ANTHROPIC_GOOGLE_CLOUD=1` (Claude Models on Google Cloud, Anthropic managed; 2.1.307+) plus that cloud's credentials | that provider | that provider's price table |

Two rules from the docs that surprise people:

- **The API key wins.** "When set, this key is used instead of your Claude Pro, Max, Ultra, Team, or Enterprise
  subscription even if you are logged in. In non-interactive mode the key is always used when present." To run on the
  subscription, `unset ANTHROPIC_API_KEY`.
- **The SDK does not load `.env` files.** "The SDK reads the key from the environment of the process that runs your
  agent; it doesn't load `.env` files automatically." Your app must load it (for example with `python-dotenv`) before
  calling the SDK. `check_env.py` reads `.env` anyway, and says so, because that is where the value usually is.

`ANTHROPIC_BASE_URL` routes traffic through a gateway that can inject the key
outside the container; `agent-deploy` recommends that pattern for hosting.

## Subscription use: what it is for

The quickstart states: "Unless previously approved, Anthropic does not allow third party developers to offer claude.ai
login or rate limits for their products, including agents built on the Claude Agent SDK." Your own agents and evals on
your own plan are personal use; an agent you host for other people is not. `agent-deploy` therefore asks for an API key
or a provider for anything multi-tenant, and a `CLAUDE_CODE_OAUTH_TOKEN` in CI is fine for a personal repository (the
token is tied to the plan of whoever ran `claude setup-token`).

On a subscription the real ceiling is the plan's session and weekly usage limits, which are distinct from HTTP 429 rate
limits. The runner records `RateLimitEvent`s and usage-limit errors in the trace, marks the affected runs
`NOT_EVALUATED`, and exits 3 rather than reporting them as failures.

## The model

This plugin's convention is `CLAUDE_MODEL` in `.env`, read by `agent.py:build_options()` with `claude-sonnet-5-5` as the
fallback. Claude Code itself reads `ANTHROPIC_MODEL` and the `model` setting, and when nothing sets a model a session
starts on Claude Code's default for the account type (Opus 5.5 on the API and on every plan, unless a model is saved in
user settings; measured 2026-11-10 with an API key: `claude-opus-5-5`). From Claude Code 2.1.321 the `fable` alias
resolves to Fable 5.2 and `best` to the same model as `opus`. Pin the model in the agent and in `evals/eval_config.json`
so a run and its evals agree; the reviewer grades ids against the deprecations page: `retired` is an error, `retiring` a
warning, aliases (`sonnet`, `opus`) are accepted but move. `haiku` moved recently: on the Anthropic API it resolves to
**`claude-haiku-5-5`** from Claude Code 2.1.293 (Bedrock, Vertex, Foundry and Claude Platform on AWS still get Haiku
4.5, which is retiring). Haiku 5.5 is `current` in this plugin's policy and is the cheap judge option; the judge default
stays `claude-sonnet-5-5`.

`permission_mode` deserves the same deliberate treatment as the model. Left unset, a headless session that fetches no
feature flags — a gateway or third-party provider, telemetry off, the first run after an upgrade — starts in **`auto`**
on Claude Code 2.1.285–2.1.301, where a classifier reviews each call and broad allow rules are dropped; 2.1.302 starts
it in `default`. Pass `"dontAsk"` for unattended work or `"default"` to keep prompting; `lint_agent.py` reports the
omission as `OPT013`, and this plugin's runner forces `"dontAsk"` when the options leave it unset.

## Mods: a plugin class this plugin does not cover

Claude Code 2.1.292 introduced **mods** — a plugin class written in TypeScript that registers handlers (`tool.check`
among them) against the session, with its own ten-page documentation set under `/docs/en/plugins/mods/`, its own `claude
plugin test` command for `*.test.ts` files, a manifest `types` field pointing at a `.d.ts`, and a `gatingHooks` section
in `claude plugin validate --json`. **Nothing in this plugin addresses mods**: its skills, linters and runner are about
the Python Agent SDK and about skill/agent/hook plugins. The one place a mod shows up here is the permission model,
where a mod's `tool.check` answers *after* the rules and the `PreToolUse` hooks and can replace their answer —
documented as the seventh step in `../../agent-harness/references/permission-model.md`. If a project's question is
really about a mod, say so and send them to the upstream docs rather than answering from these skills.

## Which Python runs the SDK

The plugin's scripts are stdlib-only and never import `claude_agent_sdk`. Anything that must (the runner copy in
`evals/runner/`, the load probe) is run through an interpreter resolved in this order:

1. `$AGENT_SDK_PYTHON`
2. a virtualenv (`.venv`, `venv`, `.env`) at or above the project that imports `claude_agent_sdk`
3. a `python3` on `PATH` that imports it
4. `uv run --with "claude-agent-sdk>=<minimum>" python`, when `uv` exists
5. none: the script prints the venv commands and exits 2

```bash
python3 -m venv .venv && .venv/bin/pip install claude-agent-sdk
export AGENT_SDK_PYTHON=.venv/bin/python
```

The runner's own `whoami` subcommand prints the credential kind the subprocess
will inherit, so a `--dry-run` shows the billing path before anything starts.

## Checking before a run

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/check_env.py <project-dir>
```

reports the credential and its source, the cost basis, the interpreter and SDK version, and the model with its policy grade, and
exits 1 with the blockers listed when a run would fail. It also prints which versions the plugin was checked against —
`claude-agent-sdk` **0.2.193** with its bundled Claude Code **2.1.346** — and raises **`ENV003`** at info level when the installed
SDK is *newer* than that target. `ENV003` is never an error: a newer SDK is expected to work, and the note exists so a surprising
behaviour can be attributed to the version gap instead of to the agent. The minimum supported SDK stays 0.2.140. The documentation
behind this plugin's references was read at Claude Code **2.1.346** (docs re-read 2026-12-13: 90 of 91 pages changed, most only by a
new `agent:` front-matter block, and five are new: `sandbox-setup`, `sandbox-reference`, `sandbox-troubleshooting`,
`sandbox-admin-config`, `eval-builder`; before that 2.1.339 on 2026-12-08 and 2.1.337 on 2026-12-05). Read and bundled agree again,
so a 2.1.340–2.1.346 behaviour named in these references reaches an SDK agent on 0.2.193. **0.2.191** (2026-12-10, CLI 2.1.341),
**0.2.192** (2026-12-11, 2.1.345) and **0.2.193** (PyPI 2026-12-11, no git tag, 0.2.192's code, bundles 2.1.346): a resume with the
bundled CLI passes `--await-initialize`, and an empty prompt stream keeps stdin open while a run is under way, so a resumed deferred
call reaches your hooks (`57b4e4b`; with `cli_path` pass the flag yourself; `agent-harness/references/hooks-catalog.md`); with
`session_store` set, `continue_conversation` no longer sends `--continue` (`6a1d71e`); a blank `PermissionResultDeny` message goes
out as a sentence naming the tool; the `sandbox` option merges into `settings` key by key instead of replacing its block, and
`SandboxSettings` declares 13 keys (eight new exported `TypedDict`s, 159 → 167 exports; `agent-deploy/references/secure-deployment.md`);
a store resume keeps the OS credential store login (`CLAUDE_SECURESTORAGE_CONFIG_DIR`). `types.py` grew 205 lines (3,025 → 3,230), so
every citation past line 312 moved. Unreleased on `main` as of 2026-12-13 (`fbab8c5`, 52 options): `ask_when_auto_mode_cannot_check`
(`agent-harness/references/permission-model.md`), `wait_for_background_agents` (`agent-harness/references/subagent-design.md`), and
`disconnect()` ending a running `receive_response()` loop where 0.2.193 raises on the next read. TypeScript-only, not followed here:
`settingsDelivery`, the `/core` exports, `applyFlagSettings()`. **0.2.190** (2026-12-04, bundled 2.1.337) sends most valued options
as one `--flag=value` argument, while `--settings` and plain-valued `extra_args` stay two arguments (argv measured 2026-12-05).
0.2.177 is the first SDK API change since 0.2.166 (`HookMatcher.on_failure`); **0.2.181 and 0.2.182** add the `client_app` option
(the 50th field, `types.py:3108` in 0.2.193; `agent-review/references/options-reference.md`), read the CLI version from its `init`
message and make settings that cannot be loaded raise `CLIConnectionError`; **0.2.183** (2026-11-16) adds `user_message_uuid` and
`user_message_uuids` to `AssistantMessage`, `ResultMessage` (21 fields) and `StreamEvent`
(`agent-harness/references/context-and-settings.md`). **0.2.184** (2026-11-18, bundles 2.1.327) ships the `PermissionUpdate` wire
fix (`8ed58af`): 0.2.183 and earlier sent a whole-tool rule as `"ruleContent": null`, which Claude Code rejected; 0.2.184 omits
`ruleContent` when `rule_content` is None, sends `destination` as `"session"` when unset, raises `ValueError` on a missing
`rules`/`behavior`/`mode`/`directories` or an unknown `type`, and sends an allow's updates all or none
(`agent-harness/references/permission-model.md`); `types.py` grew by 38 lines (2,986 → 3,024), so every line citation moved again.
**0.2.185–0.2.187** (2026-11-19 to 2026-11-20) only bump the bundled CLI to 2.1.328, 2.1.329 and 2.1.330. **0.2.188 and 0.2.189**
(2026-11-23 and 2026-11-25) do the same for 2.1.331 and 2.1.332: `types.py`, `_internal/query.py`, `client.py` and `__init__.py` are
byte-identical to 0.2.187, so no citation moved. No release since 0.2.178 has a changelog entry (see the GitHub release pages). The
TypeScript SDK 0.3.332's `setPermissionMode()` now resolves `{ mode }` and 0.3.333 sends MCP servers in the initialize request by
default; Python's `set_permission_mode()` still returns `None`. The **Ultra** plan appears in every docs list of subscription plans.

A `claude -p` (or SDK) child that cannot start fails loudly: from 2.1.314 `-p` prints the error and exits 1 (it used to
exit 0), and this plugin measured on 2026-11-02 six bad flags or configs that each exited 1 on 2.1.310 and 2.1.316, the
SDK raising `ProcessError` (`exit_code=1`). **`init` capabilities** (read them all with `.get()`, require none): 14 on
2.1.316/2.1.318 (adding `ask_user_question_unanswered_v1`); 2.1.319 sends 15 `capabilities`, adding
`mcp_call_check_permissions_v1` (undocumented; recorded, never required), as does 2.1.321; 2.1.325 sends 19
`capabilities` (four undocumented ones added; `original_cwd`/`additional_directories` dropped); **2.1.326 and 2.1.327
send 20** (adding `silent_resend_files_v1`; 29 keys, 30 with `user_message_uuids` after a uuid-stamped first prompt);
**2.1.330 sends 22** (adding `get_usage_detached_v1` and `withdrawn_tools_v1`) and a new undeclared
`served_by_anthropic: true` key (31 keys with a uuid prompt), the uuid still echoed and the `-p` JSON still 26 keys
(measured 2026-11-21); **2.1.332 sends 23** (adding `mcp_call_soft_error_result_v1`) and a new undeclared
`sandbox_enabled: false` (32 keys with a uuid prompt), the uuid still echoed and the `-p` JSON still 26 keys (measured
2026-11-28); **2.1.333 sends 23** and adds an undocumented ISO `written_at` key to `init` and `result` (33 `init` keys
with a uuid prompt), **2.1.334 sends 24** (adding the undocumented `lifecycle_idle_v1`), the uuid echoed on 2.1.333
(measured 2026-12-01); **2.1.337 sends 25** (`comment_images_v1` and `file_attachments_keep_existing_v1` added,
`silent_resend_files_v1` gone), 33 `init` keys through the SDK and 32 from `-p`, `written_at` on `init` and `result`, no
`keep_alive` line, the uuid echoed (measured 2026-12-05); **2.1.339 sends 27** (`rewind_replaces_restart_v1` and
`draft_activity_no_model_request_v1` added, both undocumented), still 32 keys from `-p` (measured 2026-12-08); **2.1.346 sends the
same 27**, 33 `init` keys through the SDK (measured 2026-12-13). The
`tools`, `agents` and `plugins` lists are flag-gated, not versioned: on the same 2.1.332 binary `WebFetch`,
`McpTaskCheck` and the `web-fetch` agent changed between 2026-11-28 and 2026-12-01
(`agent-harness/references/subagent-design.md`), so never pin them. From 2.1.317 `claude -p` exits 1 when a full disk
loses its transcript or `~/.claude.json` writes, and from 2.1.330 also when its output file sat on a full disk. A stored
claude.ai sign-in: `claude auth status --text` prints `Sign-in ends: between … and …` and a `-p` text run warns on
stderr (`Warning: this sign-in`) when the later date is under 10 days away (absent with an API key, measured
2026-11-21). The `errors` page adds that a `claude -p` start exits 1 while `~/.claude.json` is broken, and when
organization settings fail to load.

**Environment variables new since 2026-11-08** (pass them in `env`; "docs" = on the env-vars page):
`VERTEX_REGION_CLAUDE_FABLE_5_2`, `CLAUDE_CODE_DISABLE_AGENT_PROGRESS_SUMMARIES=1`, `CLAUDE_CODE_RESUME_HINT_COMMAND`,
`CLAUDE_CODE_SYNC_PLUGIN_INSTALL=1` (installs project-enabled plugins for one `-p` run),
`CLAUDE_CODE_PLUGIN_DIR_WATCH=0`, `CLAUDE_CODE_DISABLE_1M_CONTEXT=1`, `CLAUDE_CODE_OVERLOADED_RETRY_MAX_DELAY_MS`,
`CLAUDE_CODE_AUTO_MODE_SERVER`, `CLAUDE_CODE_DISABLE_FEATURE_FLAGS` (supersedes `DISABLE_GROWTHBOOK`),
`CLAUDE_CODE_DISABLE_MCP_TASK_BACKGROUND`, `CLAUDE_CODE_DISABLE_MCP_TASKS` (changelog),
`CLAUDE_CODE_DROP_UNAVAILABLE_DEFERRED_TOOL` and `CLAUDE_CODE_CONFIG_LOCK_WAIT_MS` (all docs, 2.1.318–2.1.325).
`permissions.denyInsteadOfPrompting` (2.1.319+) applies to `-p` runs and skips `can_use_tool`
(`agent-harness/references/permission-model.md`).

**New on 2026-11-17**: `CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD`,
`ANTHROPIC_GOOGLE_CLOUD_{PROJECT,WORKSPACE_ID,LOCATION,BASE_URL}` and `CLAUDE_CODE_SKIP_ANTHROPIC_GOOGLE_CLOUD_AUTH`
(`agent-deploy/references/hosting-options.md`), `CLAUDE_CODE_DISABLE_ULTRATHINK=1`,
`CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1` (also stops the generated-title request in Agent SDK sessions).
`CLAUDE_CODE_OAUTH_REFRESH_TOKEN` (exchanged by `claude auth login`) works **once**, because the exchange replaces it: a
CI job cannot reuse a stored value.

**New on 2026-11-21** (env-vars page read 2026-11-21 unless marked changelog):
`CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME=1` (2.1.328; skips a deferred tool call on a `-p` resume or continue; ignored
in a settings `env` block), `CLAUDE_CODE_DISABLE_PROXY_SCHEME_REPAIR=1` (2.1.327; restores the start-up refusal of a
bare `host:port` proxy when there is no terminal), `CLAUDE_CODE_FULL_SIGN_IN_LINK=1` (2.1.330; the full login URL),
`CLAUDE_CODE_SUBAGENT_EFFORT` (default effort for subagents and workflow agents, not forks or teammates),
`CLAUDE_CODE_SUBAGENT_HISTORY=0`, `CLAUDE_CODE_STRICT_INLINE_SHELL_RM_PROMPT=1` (flags more unchecked `-c` scripts;
launch environment only), `CLAUDE_CODE_LOOP_KEEPALIVE=1`, `OTEL_RESOURCE_INCLUDE_HOST` (now documented, 2.1.326+;
`agent-deploy/references/observability-otel.md`); `CLAUDE_CODE_MAX_OUTPUT_TOKENS` (changelog 2.1.329: set it behind a
gateway with a smaller output limit), `CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT=0` (changelog 2.1.330: the full system prompt
for unrecognised names) and `CLAUDE_CODE_DISABLE_SHELL_HEAD_START=1` (2.1.327: shell start-up files no longer run before the
first Bash command is approved; on the env-vars page from 2026-11-28). `CLAUDE_CODE_DISABLE_THINKING=1` now leaves `thinking` out of
subagent turns and the compaction summary too. From 2.1.328 Bash in zsh no longer stops at a word starting with `=`.

**New on 2026-11-28** (env-vars page read 2026-11-28 unless marked changelog): `CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION=1`
(2.1.331; uncompressed model responses for a proxy that cuts compressed ones; ignored in project and local settings),
`CLAUDE_CODE_DISABLE_SHIP=1` (2.1.331), `VERTEX_REGION_CLAUDE_5_5_SONNET` (changelog 2.1.332: the region `sonnet` and
background requests use on Agent Platform), `OTEL_LOG_ASSISTANT_RESPONSES=1` (changelog 2.1.332: full text sent through
`SendUserMessage` in OTel `tool_input`), `CLAUDE_GATEWAY_IDP_CONNECT_BY_HOSTNAME` (changelog 2.1.331, Claude apps gateway).
`CLAUDE_CODE_MAX_RETRIES` is now documented as capped at 15 (`errors`), `DISABLE_COMPACT` also turns off the rewind menu's
summarize options, and on self-hosted runners a `CLAUDE_CODE_OAUTH_TOKEN` prefix can end `oat02-` as well as `oat01-`
(changelog 2.1.332): update scrubbers that match only `oat01-`. `CLAUDE_CODE_SYNC_SKILLS` is not new; the skills page now
names it.

**New on 2026-12-01** (env-vars page read 2026-12-01 unless marked changelog): `CLAUDE_CODE_ATTRIBUTION_PROJECT` (2.1.305+;
the claude.ai Project usage is reported under, beating the `attributionProject` setting; launch environment only),
`CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE=1` (2.1.334; turns off two retries after a gateway's unrecognised 400/422, not
on a direct Claude API connection), `CLAUDE_CODE_DISABLE_POWERSHELL_PARSER_OVERLAP=1` (changelog 2.1.333). Not new, but
newly used: `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` (default 8) now also stops an `asyncRewake` hook that keeps exiting 2, and
`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` now also keeps an SDK session's background work alive after its host is gone
(changelog 2.1.333). `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` defaults to "at least 20"; on native-1M models
`CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` now makes the default window 1M (the new 400K `auto` window, 2.1.334:
`agent-harness/references/context-and-settings.md`). From 2.1.333 `--allowedTools`/`--tools` must be one comma-joined
value (Python already joins) and stream-json output may carry `keep_alive` lines, which 0.2.189 skips (changelog).

**New on 2026-12-05** (env-vars page read 2026-12-05 unless marked changelog): `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1`
(2.1.337; keeps `is_error` false on a `success` result after auto mode's check could not run for an action; launch environment only;
`agent-harness/references/permission-model.md`), `CLAUDE_CODE_DISABLE_STREAM_DAMAGE_CHECK=1` (2.1.337; turns off the check
for damaged streamed replies), `CLAUDE_CODE_WEBFETCH_SILENCE_MS` (2.1.333+; WebFetch gives up after 30 s without data, `0`
turns the limit off), `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` (changelog 2.1.336 only: the default limit for background shell
commands in SDK and cloud sessions) and `CLAUDE_CODE_RETRY_WATCHDOG_MAX_SUBAGENT_MODEL_LIMIT_WAIT_MS` (on the errors page,
2.1.336). `CLAUDE_CODE_DISABLE_AUTO_MEMORY=0` still forces auto memory on, but its row no longer mentions `--bare`;
`CLAUDE_CODE_SYNC_PLUGIN_INSTALL_TIMEOUT_MS` now covers only the stage that adds marketplaces.

**New on 2026-12-08** (env-vars page read 2026-12-08 unless marked changelog): `CLAUDE_CODE_AUTO_MODE_SERVER=0` is now
described only as no longer asking the server, not as keeping Claude Code's own classifier
(`agent-harness/references/permission-model.md`); `CLAUDE_CODE_WEBFETCH_SILENCE_MS` defaults to `30000` from 2.1.336.
From 2.1.339 (changelog) a number with a unit is read as written (`64k` is 64000) and a duration such as `60s` is
ignored, so the default applies: pass plain milliseconds or token counts in `env`, which mean the same on every version.
`CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG=1` (changelog 2.1.339) silences the question shown when a session continues on
another account.

---

Sources: `https://code.claude.com/docs/en/agent-sdk/quickstart` (setup, the provider switches, the third-party note), `https://code.claude.com/docs/en/env-vars` (`ANTHROPIC_API_KEY`,
`CLAUDE_CODE_OAUTH_TOKEN`), `https://code.claude.com/docs/en/agent-sdk/configuration` (model selection), `https://code.claude.com/docs/en/agent-sdk/cost-tracking` (estimates, usage limits),
`https://code.claude.com/docs/en/agent-sdk/hosting` (auth and secrets), `https://code.claude.com/docs/en/model-config` (default model, the `haiku` alias from 2.1.293),
`https://code.claude.com/docs/en/permission-modes` ("Tool calls denied in `claude -p` and Agent SDK runs"), `https://code.claude.com/docs/en/plugins/mods/overview` (the mod class); this plugin's
`lib/agent_sdk_skills/env.py`, `https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md` (2.1.302 unset-mode default). Re-read 2026-10-11 against claude-agent-sdk 0.2.165 / Claude Code
2.1.296 docs; re-read 2026-10-24 against claude-agent-sdk 0.2.174 / Claude Code 2.1.310 docs. The `-p` startup-failure and Ultra notes per the Claude Code `CHANGELOG.md` (2.1.314) and the
`authentication` docs; exit codes, init `capabilities` and `ultrathink_available` measured by this plugin on 2026-11-02; the 2.1.318 init keys and `-p` JSON keys on 2026-11-04; 2.1.317–2.1.318
changelog entries; `https://code.claude.com/docs/en/errors` (`claude -p` exit 1); the 2.1.319 init measured on 2026-11-08, the 2.1.321 and 2.1.325 inits on 2026-11-10 and 2026-11-14;
`https://code.claude.com/docs/en/env-vars` (read 2026-11-14) and the 2.1.319–2.1.325 changelogs (the variables above); `https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.182`
(and the v0.2.180...v0.2.182 compare: `client_app`, init-message version, fail-closed settings); `https://github.com/anthropics/claude-agent-sdk-python/compare/v0.2.182...v0.2.183` (the uuid fields),
<https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.184> and the v0.2.183...v0.2.187 compare (the `PermissionUpdate` fix, the CLI bumps); the 2.1.326 and 2.1.327 inits and the
npm `next` tag read 2026-11-17; `https://code.claude.com/docs/en/env-vars` and `.../claude-models-on-google-cloud-anthropic-managed` (read 2026-11-17). <https://code.claude.com/docs/en/env-vars>
("Environment variables", 2026-11-21, the variables above), <https://code.claude.com/docs/en/authentication> ("Authentication", 2026-11-21, `Sign-in ends`), the 2.1.327–2.1.330 changelog sections;
the 2.1.330 init, uuid echo and `-p` JSON keys measured 2026-11-21; npm dist-tags read 2026-11-21; <https://github.com/anthropics/claude-agent-sdk-python/compare/v0.2.187...v0.2.189> (version and CLI
bumps only), <https://code.claude.com/docs/en/env-vars> ("Environment variables", 2026-11-28, the variables above), the 2.1.331–2.1.332 changelog sections, the TypeScript SDK `CHANGELOG.md` 0.3.332;
the 2.1.332 init, uuid echo and `-p` JSON keys measured 2026-11-28; npm dist-tags read 2026-11-28; <https://code.claude.com/docs/en/env-vars> ("Environment variables", 2026-12-01, the variables
above), the 2.1.333–2.1.334 changelog sections, the TypeScript SDK `CHANGELOG.md` 0.3.333, the 2.1.333/2.1.334 inits and uuid echo measured 2026-12-01, sdk `main` `c34ea6b`, npm dist-tags and PyPI
read 2026-12-01; <https://code.claude.com/docs/en/env-vars> ("Environment variables", 2026-12-05, the variables above), the 2.1.335–2.1.337 changelog sections, the TypeScript SDK `CHANGELOG.md`
0.3.335–0.3.337, <https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.190> and the v0.2.189...v0.2.190 compare (the `settings` docstring, the `--flag=value` transport), sdk `main`
`6a1d71e`; the 2.1.337 init, uuid echo and transport argv measured 2026-12-05; npm dist-tags and PyPI read 2026-12-05; <https://code.claude.com/docs/en/env-vars> ("Environment variables", 2026-12-08,
the variables above), the 2.1.339 changelog section, sdk `main` `57b4e4b`, the 2.1.339 init from `claude -p` measured 2026-12-08; the 2.1.340–2.1.346 changelog sections,
<https://github.com/anthropics/claude-agent-sdk-python/compare/v0.2.190...v0.2.192> and PyPI 0.2.193 (2026-12-11), sdk `main` `fbab8c5` (unreleased commits `ae0240b`, `cbb3dae`); the 2.1.346 init and
offline transport argv measured 2026-12-13.
Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs.
