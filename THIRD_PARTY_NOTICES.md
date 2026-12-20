# Third-party notices

This plugin distills and adapts material from the following projects. Their
copyright notices are reproduced below as required by their licenses. A copy of
the Apache License 2.0, under which this plugin itself is released, is in
`LICENSE`.

Every claim in this plugin's references was read at one of the snapshots named
below, or on the documentation pages cited in each reference's `Sources:`
footer. The commit id is given so any statement can be checked against the
exact tree it came from.

## Claude Agent SDK for Python (`anthropics/claude-agent-sdk-python`)

    Copyright (c) Anthropic, PBC
    Licensed under the MIT License
    https://github.com/anthropics/claude-agent-sdk-python

Snapshot: `a1ee244` (`v0.2.200`, 2026-12-18, CLI 2.1.353; `v0.2.194` = `4f18525` (2026-12-15, CLI 2.1.347) released `ae0240b`
`ask_when_auto_mode_cannot_check`, `cbb3dae` `wait_for_background_agents` and `fbab8c5`; 0.2.195 (PyPI only, no git tag, CLI 2.1.348;
its wheel compared file by file on 2026-12-20, equal to `09f7eee`) released `33f3d43` (#1648), `ad9a695` (#1633) and `a627e7d` (#1634);
`v0.2.196` = `2ce3157` released `c3ed7cf` (#1632); `v0.2.198` = `8433741` released `9f55f01` (#1663); `v0.2.197`, `v0.2.199` and
`v0.2.200` bump the bundled CLI only; every `types.py` line from 292 on was renumbered). Previously `fbab8c5` (`main` on 2026-12-13; unreleased past 0.2.193: `ae0240b` `ask_when_auto_mode_cannot_check`, `cbb3dae`
`wait_for_background_agents`, `fbab8c5` `disconnect()` ending a running message loop). The pinned **0.2.193** (PyPI 2026-12-11, no git
tag; its code is `v0.2.192` = `a9cb124`, 2026-12-11, plus the version files at `99a8a0f`) bundles CLI 2.1.346; `v0.2.191` = `72107ab`
(2026-12-10, CLI 2.1.341) released `57b4e4b`, `6a1d71e`, the `sandbox` merge (`8411d8e`), the blank-deny message (`767883a`) and the
store-resume login (`c80cb8b`), declared the sandbox keys and moved every `types.py` line past 312 (renumbered); no CHANGELOG entry,
see https://github.com/anthropics/claude-agent-sdk-python/compare/v0.2.190...v0.2.192. Previously `57b4e4b` (`main` on 2026-12-08, two unreleased commits past tag `v0.2.190` = `ffa7c11`: `57b4e4b` passes
`--await-initialize` on a resume with the bundled CLI, so a deferred tool call waits for the hooks, and `6a1d71e` (`main` on
2026-12-05) no longer sends `--continue` when a `session_store` is set; neither touches `types.py`). The pinned `v0.2.190` (`ffa7c11`, 2026-12-04) bundles CLI
2.1.337; it adds one docstring line to `ClaudeAgentOptions.settings` (so `types.py` citations from line 2569 were renumbered
+1) and passes valued options to the CLI as one `--flag=value` argument; no CHANGELOG entry, see
https://github.com/anthropics/claude-agent-sdk-python/compare/v0.2.189...v0.2.190. Previously `c34ea6b` (`main` on
2026-12-01, two CLI-bump commits past tag `v0.2.189` = `6c1b03f`). `v0.2.189` (`6c1b03f`, 2026-11-25) bundles CLI 2.1.332. `v0.2.188` = `6fc539e`
(2026-11-23, CLI 2.1.331) and `v0.2.189` only bump the version files and the bundled CLI: `types.py`, `_internal/query.py`,
`client.py` and `__init__.py` are byte-identical to 0.2.187, so no citation moved; neither has a CHANGELOG entry, see
https://github.com/anthropics/claude-agent-sdk-python/compare/v0.2.187...v0.2.189. Previously `3184360` (tag `v0.2.187`,
2026-11-20, which `main` equalled; it bundles CLI 2.1.330). `v0.2.184` = `cd08fa0`
(2026-11-18, CLI 2.1.327) released the `PermissionUpdate.to_dict()` wire fix (`8ed58af`), so `types.py` grew by 38
lines and every citation was renumbered again; `v0.2.185`–`v0.2.187` only bump the bundled CLI to 2.1.328–2.1.330;
none has a CHANGELOG entry, see https://github.com/anthropics/claude-agent-sdk-python/compare/v0.2.183...v0.2.187.
Previously `8ed58af` (`main` on 2026-11-17, then unreleased) with the release `v0.2.183` = `3e19ce8`, 2026-11-16,
which bundles CLI 2.1.326 and adds `user_message_uuid`/
`user_message_uuids` to three message types, so `types.py` grew by 51 lines and every citation was renumbered
again (0.2.183 has no CHANGELOG entry; see
https://github.com/anthropics/claude-agent-sdk-python/compare/v0.2.182...v0.2.183); previously `4720d36` (`main`
on 2026-11-14) with the release `v0.2.182` = `32e9611`, 2026-11-13, which
bundled CLI 2.1.325 and added the `client_app` option, so `types.py` grew by 21 lines and every citation
was renumbered; `v0.2.180` and `v0.2.181` lie between; none of 0.2.179–0.2.182 has a CHANGELOG entry, see
https://github.com/anthropics/claude-agent-sdk-python/releases/tag/v0.2.182; previously
`2209f2c134fee914c0f75733b631a5fc238ca846` = `v0.2.179` on 2026-11-08, then `3be907edb9c86269d30d1427a77937dd788d6419` on 2026-11-04, `main` =
`v0.2.178`, which bundles CLI 2.1.318; `v0.2.177` added `HookMatcher.on_failure`,
13 lines in `types.py` plus its handling in `_internal/query.py`, so every
`types.py:N` citation is re-pinned to 0.2.178 (+11 from line 855, +13 from line
2321); previously `e0da9b95223d3d112bfbccad41d2a32bad923bb5` on 2026-11-02 (after
`v0.2.176`, `types.py` byte-identical to 0.2.174 then),
`27858cbba9ecee26a06a90b8d39d3b5596121d11` on 2026-10-29,
`0e89b298e771259378a6cd3734e00d323dff5703` on 2026-10-24, `f93e29cc` after
`v0.2.168`, `b6e9d12f` and `bbf09e3c`, which was `v0.2.162`). Behaviour was
measured against the installed `claude-agent-sdk` **0.2.200 wheel (bundled CLI 2.1.353)** on 2026-12-20 (the local CLI was 2.1.349;
the API key answered 401 that day, so only checks that make no model request ran), the 0.2.193 wheel (bundled CLI 2.1.346) on 2026-12-13 (the local CLI was
2.1.346 too), the 0.2.190 wheel (bundled CLI 2.1.337) on 2026-12-05 (the local CLI was
2.1.337 too) and again on 2026-12-08 (the local CLI was 2.1.339), the 0.2.189 wheel (bundled CLI 2.1.332) on 2026-11-28 (the local
CLI was 2.1.332 too) and again on 2026-12-01 (the local CLI was 2.1.334; 2.1.333 and 2.1.334 were run directly or
through `cli_path`), the 0.2.187 wheel (bundled CLI 2.1.330) on 2026-11-21 (the local CLI was 2.1.330 too), the 0.2.183 wheel (bundled CLI 2.1.326) on 2026-11-17 (and the local CLI 2.1.327), the 0.2.182 wheel (bundled CLI 2.1.325) on 2026-11-14, the 0.2.179 wheel (bundled CLI
2.1.319) on 2026-11-08, the 0.2.178 wheel (bundled CLI 2.1.318) on 2026-11-04, the 0.2.176 wheel (bundled CLI 2.1.316) on 2026-11-02,
and the 0.2.174 wheel (bundled CLI 2.1.310) up to 2026-10-29; earlier
figures in this plugin's references name the wheel they came from (0.2.174 with
CLI 2.1.310, 0.2.168 with CLI 2.1.301, 0.2.165 with CLI 2.1.294, or 0.2.162 with
CLI 2.1.285). Names first released in 0.2.166 are
marked "0.2.166+" as a version gate, because the plugin still supports 0.2.140.

Used as the authoritative source for the options, message types, hooks and
custom-tool API described in this plugin's references and implemented against
by the runner package. No source files are redistributed. The test fixture
`tests/fixtures/sessions/sdk_parallel_tools.jsonl` was written by hand in the
transcript shape of the SDK's `tests/test_sessions.py::_parallel_tool_turn`
(MIT); no code or data was copied.

## Claude Code (`anthropics/claude-code`)

    Copyright (c) Anthropic, PBC
    Proprietary license; see LICENSE.md in that repository
    https://github.com/anthropics/claude-code

Snapshot: `2e0468c` (`main` on 2026-12-19; tag `v2.1.353` = `fbe9d92`, tags `v2.1.347`–`v2.1.353`; its CHANGELOG read for
2.1.347–2.1.353 and paraphrased, 2.1.350 and 2.1.351 carrying no detail; nothing under its `mods/` was read or copied); previously `2c55fe5` (`main` on 2026-12-13; tag `v2.1.346` = `893f3dd`, with `v2.1.340`, `v2.1.341` and `v2.1.345` and no
2.1.342–2.1.344; its CHANGELOG read for 2.1.340–2.1.346 and paraphrased); previously `ca994f5` (`main` on 2026-12-08; tag
`v2.1.339` = `ce0c995`, no 2.1.338; its CHANGELOG read for 2.1.339 and paraphrased); previously `1546571` (`main` on 2026-12-05; tag `v2.1.337` = `b7726e0`, tag `v2.1.336` = `d0f20d0`, tag `v2.1.335` =
`82f1e00`, and `main` moved after the last tag by `mods/` commits only; its CHANGELOG read for 2.1.335–2.1.337 and
paraphrased; nothing under its `mods/` was read or copied); previously `7b7ce75` at 2.1.334 on 2026-12-01 (= tag `v2.1.334`;
tag `v2.1.333` = `372f636`), `0853251` at 2.1.332 on
2026-11-28 (tag `v2.1.332` = `eb8e6d2`, tag `v2.1.331` = `bd07f2a`, `main` moved after the tag by `mods/` commits only); `26a5b52` at 2.1.330 on 2026-11-21 (tag `v2.1.330` = `e791a1c`,
`main` moved after it by `mods/` commits and `b5cbc65`), `2e33617` at 2.1.326
on 2026-11-17 (tag `v2.1.326` = `bc1e8a8`), `f1f87e5` at 2.1.325 on 2026-11-14, then `0ed94698aa0aeee471465fc9c867c2e8434c4d68` at 2.1.319 on 2026-11-08, then
`26382c08758260c9f5deb2019d8fe851f89fa9ae` at 2.1.318 on 2026-11-04, then `1a0f9a9d18e1272d3fbaa817d192b6b057bba623` at 2.1.316 on
2026-11-02, `58d6da1e34d6cd1c6379dcbf568bd66f5f9b6102` at 2.1.312 on
2026-10-29, `318b7e6ac4e726e88a4ad326214866a93c373b1b` at 2.1.310 on
2026-10-24, `c017428c` at 2.1.302, `3deb8736` at 2.1.296 and `732e167e` at
2.1.285). Consulted for the changelog and the hooks examples. At this snapshot
`plugins/` holds only a README: Anthropic's plugins, including the
`agent-sdk-dev` plugin this plugin refers to, are developed in
`anthropics/claude-plugins-official` (`plugins/agent-sdk-dev`, Apache-2.0, with
an explicit version since 2026-10-26), and the `claude-code-plugins` marketplace
installs them from there; nothing from either repository is included. No files
are redistributed; the repository's own license terms apply to its contents.

## Claude Cookbooks (`anthropics/claude-cookbooks`)

    Copyright (c) Anthropic, PBC
    Licensed under the MIT License
    https://github.com/anthropics/claude-cookbooks

Snapshot: `5484c26` (2026-12-09, read 2026-12-13: adds PR-review cookbooks for the Agent SDK and Managed Agents;
`claude_agent_sdk/pr_review_crew/pr_review_crew.ipynb` is cited by `skills/agent-deploy/references/secure-deployment.md` and
`skills/agent-create/references/eval-ready-architecture.md`); previously `8ad5de647d4f0f50c95d74aabc8aa20a3f70cdd3` (2026-11-20, read 2026-11-21 and unmoved on 2026-11-28, 2026-12-01, 2026-12-05 and 2026-12-08: one commit moves six CI workflows to `claude-code-action` v1,
outside the directories this plugin reads); previously `ce8b2629efe8b24048b127b4c79af1e9cbab93d4` (2026-11-04, read
2026-11-05 and unmoved on 2026-11-08, 2026-11-14 and 2026-11-17: the two new commits add a Managed Agents "dreaming" cookbook under `managed_agents/` and
fix a registry duplicate, outside the directories this plugin reads; previously
`785d7a06457b` from 2026-11-02, read 2026-11-04, whose `claude_agent_sdk/` notebooks
moved to Haiku 5.5 defaults and pass `setting_sources=[]` explicitly;
`c43f56d0360b9b1f631bd090fd199231d4c880cc` from 2026-10-29,
`a162e0184e71` from 2026-10-17, `9c1e493d` and `d7265d6a`).
The `claude_agent_sdk/` notebooks informed the hooks, MCP, session and hosting
guidance; the `tool_evaluation/` notebook informed the tool-description advice;
the OpenTelemetry tracing cookbook (`observability/opentelemetry_tracing.ipynb`)
is cited by `skills/agent-deploy/references/observability-otel.md`.
No notebook content is redistributed.

## Agent Skills (`anthropics/skills`)

    Copyright (c) Anthropic, PBC
    https://github.com/anthropics/skills

Snapshot: `c82f95b` (2026-12-05: two new commits touch `skills/claude-api/**` only, outside the `skill-creator` content used
here; unmoved on 2026-12-08); previously `e4bb5d9` (2026-11-17, unmoved on 2026-11-21, 2026-11-28 and 2026-12-01: two commits of 2026-11-14/16 touch the
office-document skills' scripts only); previously `2c5958ecac7cee2b583967a2c4981d0f4a75c579` (2026-11-08: the new commit moved the
Office skills to Apache 2.0, license files only), then
`ca45fc496a3436251f191354091d557da31c15b5` from 2026-10-29, unmoved on
2026-11-02, 2026-11-04 and 2026-11-05, whose one new commit touched `mcp-builder` only; before that `dbd4588f`, unmoved from
2026-10-09 to 2026-10-24, and `8a1541c4`. The `skill-creator` content is
byte-identical across all three). The grader design (burden of
proof on the expectation, no partial credit, critique of weak assertions)
informed this plugin's `llm` grader and rubric guidance. Per-skill license
files apply to that repository's contents; nothing from it is redistributed.

## Code with Claude workshops (`anthropics/cwc-workshops`)

    Copyright 2026 Anthropic PBC
    Licensed under the Apache License, Version 2.0
    https://github.com/anthropics/cwc-workshops

Snapshot: `2c65d16c6de16f8f24117d539a712ea706b5dee7` (2026-11-04, read 2026-11-05 and unmoved on
2026-11-08, 2026-11-14, 2026-11-17, 2026-11-21, 2026-11-28, 2026-12-01, 2026-12-05 and 2026-12-08: the
new commit adds a `building-blocks/` code-along for the Messages API, outside the part
this plugin reads; previously `4c34ec4863df` from 2026-10-17, unmoved to 2026-11-04,
and `068b84bb`). The
`eval-driven-agent-development` workshop's code-versus-judge grader split and
baseline comparison informed the grader catalog. No files are redistributed.

## Claude Agent SDK demos (`anthropics/claude-agent-sdk-demos`)

    Copyright (c) Anthropic, PBC
    No repository-level license file at the snapshot
    https://github.com/anthropics/claude-agent-sdk-demos

Snapshot: `826b268506a5f3707623c9e6140b200befcbebae` (unmoved since 2026-03-13; re-checked 2026-11-05, 2026-11-08, 2026-11-17, 2026-11-21, 2026-11-28, 2026-12-01, 2026-12-05 and 2026-12-08). Used as
example projects for the read-only sweep that checks this plugin's static
readers on real code. Nothing is redistributed.

## Documentation

Claude Code and Agent SDK documentation at `https://code.claude.com/docs/` and
`https://platform.claude.com/docs/`, first read on 2026-09-30, re-read on
2026-10-11 at Claude Code 2.1.296 (85 pages), on 2026-10-17 at Claude Code
2.1.302 (86 pages, adding `settings-reference`) and on **2026-10-24** at Claude
Code **2.1.310** (the same 86 pages, none added or removed), and on
**2026-10-29** at Claude Code **2.1.312** (the same 86 files, 58 pages changed),
and on **2026-11-02** at Claude Code **2.1.316** (the same 86 files, 31 pages
byte-changed, nine with text changes), with the Messages API page on message
threads (`https://platform.claude.com/docs/en/build-with-claude/message-threads`)
added on 2026-11-02, and on **2026-11-04** at Claude Code **2.1.318** (the same 86
files, 23 pages byte-changed, all with text changes), and re-read on **2026-11-05**,
still at Claude Code 2.1.318 (no CLI release; the pages' lastmod moved on
2026-11-04; the same 86 files, 13 pages with text changes, among them the rewritten
permission-evaluation flow), and on **2026-11-08** at Claude Code **2.1.319** (the same 86 files,
17 pages with text changes, among them the Monitor rule on the SDK hooks page, Python plugin reload
by `/reload-plugins` and the `Write`/`Glob`/`Grep` path-rule heading), and on **2026-11-14** at Claude
Code **2.1.325** (the same 86 files; 37 pages changed by 2026-11-10 and 52 more by 2026-11-14, among
them `permissions.denyInsteadOfPrompting` on the settings page, the `sandbox.autoAllowBashIfSandboxed`
default, `mcp_task` on the Python page, the Fable 5.2 rows of `model-config`, and the models overview's
Fable 5.2 launch; the Fable 5.2 what's-new and prompting-guide pages on `platform.claude.com` and the
launch page https://www.anthropic.com/claude-fable-and-mythos-5-2 (2026-11-09) were read the same day
and are cited as documentation, not counted among the articles below), and on **2026-11-17** at Claude Code
**2.1.326** (47 pages changed by content, among them the rewritten streaming-input page "Send messages to a running
agent", `max_buffer_size` in characters, the hooks page's `continue` and `StopFailure` rows,
`permissions.denyInsteadOfPrompting` beside `dontAsk`, and the new page for Claude Models on Google Cloud
(Anthropic managed)), and on **2026-11-21** at Claude Code **2.1.330** (the same 87 files, 53 pages changed by content,
among them a `PreToolUse` callback's `{}` as no decision, permission rules in `allowed_tools`/`settings` merging with the
settings files, the `skills` option limiting the main agent, `onFailure` on `mcp_tool` hooks, the sign-in end check and
Enterprise Admin Console sign-in, host attributes on the monitoring page, and the platform deprecations page naming the
dateless `claude-sonnet-4-5` among the 2026-11-30 retirements), and on **2026-11-28** at Claude Code **2.1.332** (93
files: the 87 plus `auto-mode-classifier-billing`, `auto-mode-config`, `memory`, `sandboxing` and the platform pricing and
release-notes pages; 54 pages changed by content, among them the `PreSkillShellCommand` hook, the denial of a `-p`
PermissionRequest nobody can answer, skills from MCP servers and where they aren't supported, the built-in `web-fetch`
subagent, `Edit(*)` limited to the working directories, a task notification following a result, and the deprecation of
Claude Opus 4.5 on 2026-11-23 with retirement on 2027-01-22), and on **2026-12-01** at Claude Code **2.1.334** (the same 93
files; 46 pages changed by content and none added or removed, among them Claude Sonnet 4.5 retired on 2026-11-30 except on
Amazon Bedrock, fast mode removed for Opus 4.8, subagent concurrency "at least 20", permission rules combined across
levels, the auto-mode countdown, `attributionProject`, `claude mcp add --web`, and the 400K auto-compact window on most 1M
models), and on **2026-12-05** at Claude Code **2.1.337** (the same 93 files; 67 of 91 pages changed by content and none added
or removed, among them the `hook failed` notice, additive subagent `mcpServers`, the unchecked-action `is_error` and its opt-out
variable, the 400K window for `-p` and SDK sessions on the headless page, `--bare` no longer skipping plugins, the MCP
first-turn wait table, `claude mcp add --web` on Team and Enterprise, and `claude-mythos-preview` deprecated with its
retirement date to be announced), and on **2026-12-08** at Claude Code **2.1.339** (the same 93 files; 31 of 91 pages changed by
content and none added or removed, among them auto mode's fallback classifier requests that the API may refuse, reads outside
the working directories without a first-time prompt, `CLAUDE.md` skipped at the filesystem root, file transfers to connectors
and `delivery.mode` on the monitoring page), and on **2026-12-13** at Claude Code **2.1.346** (98 files; 90 of 91 pages changed,
most only by a new `agent:` front-matter block, and five added: `sandbox-setup`, `sandbox-reference`, `sandbox-troubleshooting` and
`sandbox-admin-config`, split from `sandboxing`, and `eval-builder`; among the content changes the `Interrupt` hook event, hook
approvals in auto mode, auto mode checking sandboxed Bash, hidden sandbox credentials, async tools on the platform pages and
"start with Opus" on the cost pages), and on **2026-12-20** at Claude Code **2.1.353** (65 pages changed, none added; among the
content changes untrusted working directories on the SDK secure-deployment page, the auto-mode billing timeline to 2027-02-16, the
advisor deprecation, several results per call on the cost-tracking page, a `success` result that is an API error, the SDK resume of a
deferred call, and the Python page's `ask_when_auto_mode_cannot_check` row);
every reference names the pages it distills and carries the re-read date in its
`Sources:` footer. The TypeScript SDK repository, whose contents are under
Anthropic's commercial terms, was consulted for its documentation only and
nothing from it is included.

## Cited Anthropic articles

Anthropic's published engineering and product articles supply the design
rationale in this plugin's references; current mechanics are always cited from
the documentation above. They come from three hosts: `anthropic.com` (`/research`, `/news`),
`claude.com`, and, for articles 26–29, 31–43, 45, 46, 50, 61, 63 and 76, Anthropic's developer blog at `claude.dev`
(`https://claude.dev/blog/<slug>/`, canonical URLs with the trailing slash).
Articles 1–14 were read on 2026-10-29 and articles
15–23 on 2026-11-02, and articles 24–25 on 2026-11-04, and articles 26–29 on
2026-11-05, and articles 30–41 on 2026-11-08, and articles 42–44 on 2026-11-10 and 2026-11-14, and article 45 on 2026-11-17, and article 46 on 2026-11-21, and articles 47–51 on 2026-11-28, and article 52 on 2026-12-01, and articles 53–60 on 2026-12-05, and articles 61–69 on 2026-12-08, and articles 70–75 on 2026-12-13, and articles 76–82 on 2026-12-20, each at the canonical URL below
(the older engineering-blog paths under `anthropic.com` now redirect to
`anthropic.com/research/<slug>`). The references **paraphrase** them, with at
most a short attributed quote; no article text is reproduced at length, and the
articles remain Anthropic's.

| # | Article | Canonical URL | Date | Cited by |
|---|---|---|---|---|
| 1 | "Building agents with the Claude Agent SDK" | https://claude.com/resources/articles/building-agents-with-the-claude-agent-sdk | 2025-09-29 | `agent-create/references/eval-ready-architecture.md`, `eval-create/references/case-taxonomy.md`, `eval-create/references/golden-traces.md`, `agent-design` |
| 2 | "Building effective AI agents" (carries its own note that tooling has changed) | https://www.anthropic.com/research/building-effective-agents | 2024-12-19 | `agent-design` |
| 3 | "Effective context engineering for AI agents" | https://www.anthropic.com/research/effective-context-engineering-for-ai-agents | 2025-09-29 | `agent-harness/references/context-and-settings.md`, `agent-sdk/references/glossary.md`, `agent-design` |
| 4 | "Writing effective tools for AI agents" | https://www.anthropic.com/research/writing-tools-for-agents | 2025-09-11 | `agent-harness/references/mcp-patterns.md`, `agent-design` |
| 5 | "Equipping agents with Agent Skills" | https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills | 2025-10-16 | `agent-sdk/references/glossary.md`, `agent-design` |
| 6 | "Code execution with MCP for efficient agents" | https://www.anthropic.com/research/code-execution-with-mcp | 2025-11-04 | `agent-harness/references/mcp-patterns.md`, `agent-design` |
| 7 | "Building agents: When to fold subagents into your main agent loop" | https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop | 2026-10-22 | `agent-harness/references/subagent-design.md`, `agent-sdk/references/glossary.md`, `eval-create/references/case-taxonomy.md`, `eval-create/references/golden-traces.md`, `agent-design` |
| 8 | "Effective harnesses for long-running agents" | https://www.anthropic.com/research/effective-harnesses-for-long-running-agents | 2025-11-26 | `agent-debug/references/failure-shapes.md`, `agent-sdk/references/glossary.md`, `agent-design` |
| 9 | "Harness design for long-running apps" | https://www.anthropic.com/research/harness-design-long-running-apps | 2026-03-24 | `eval-criteria/references/judge-options.md`, `agent-design` |
| 10 | "How we built our multi-agent research system" | https://www.anthropic.com/research/multi-agent-research-system | 2025-06-13 | `agent-harness/references/subagent-design.md`, `agent-deploy/references/hosting-options.md`, `eval-criteria/references/judge-options.md`, `agent-design` |
| 11 | "Scaling Managed Agents with stable interfaces" | https://www.anthropic.com/research/managed-agents | 2026-04-08 | `agent-deploy/references/hosting-options.md`, `agent-design` |
| 12 | "How we built Claude Code auto mode" | https://www.anthropic.com/research/claude-code-auto-mode | 2026-03-25 | `agent-harness/references/permission-model.md` |
| 13 | "Making Claude Code safer with sandboxing" | https://www.anthropic.com/research/claude-code-sandboxing | 2025-10-20 | `agent-deploy/references/secure-deployment.md`, `agent-design/references/unattended-runs.md` |
| 14 | "Infrastructure noise in agentic coding evals" | https://www.anthropic.com/research/infrastructure-noise | 2026-02-05 | `eval-run/references/running-in-ci.md`, `eval-run/references/cost-estimation.md`, `eval-analyze/references/reliability.md` |
| 15 | "Make long-running agents faster with message threads" (a Messages API feature; the article does not mention the Agent SDK) | https://claude.com/resources/articles/message-threads | 2026-11-02 | `agent-harness/references/context-and-settings.md`, `agent-deploy/references/cost-controls.md`, `agent-sdk/references/glossary.md`, `agent-design` |
| 16 | "How AI agents shape experts' judgment calls" | https://www.anthropic.com/research/agents-judgment-calls | 2026-10-27 | `eval-simulation/references/personas.md`, `eval-criteria/references/judge-options.md`, `eval-criteria/references/rubric-authoring.md`, `agent-create/references/eval-ready-architecture.md`, `agent-sdk/references/glossary.md`, `agent-design` |
| 17 | "Investigating unintended model actions in our evaluations and internal use" (corrected 2026-10-12) | https://www.anthropic.com/research/investigating-unintended-model-actions | 2026-10-09 | `agent-deploy/references/secure-deployment.md`, `agent-debug/references/failure-shapes.md`, `eval-create/references/case-taxonomy.md` |
| 18 | "Building a C compiler with parallel Claudes" | https://www.anthropic.com/research/building-c-compiler | 2026-02-05 | `agent-harness/references/subagent-design.md`, `agent-design` |
| 19 | "An update on Claude Code quality reports" | https://www.anthropic.com/research/april-23-postmortem | 2026-04-23 | `agent-debug/references/failure-shapes.md`, `eval-run/references/running-in-ci.md` |
| 20 | "Introducing advanced tool use for Claude" | https://www.anthropic.com/research/advanced-tool-use | 2025-11-24 | `agent-harness/references/mcp-patterns.md`, `agent-sdk/references/glossary.md`, `agent-design` |
| 21 | "LLMs are making formal software verification feasible at a much larger scale" | https://www.anthropic.com/research/formal-verification | 2026-10-22 | `eval-run/references/cost-estimation.md`, `agent-design` |
| 22 | "Donating Agent Skills to the Agentic AI Foundation" | https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation | 2026-10-22 | `agent-sdk/references/glossary.md`, `agent-design` |
| 23 | "Redesigning source control at Anthropic" (updated 2026-10-15) | https://www.anthropic.com/research/redesigning-source-control | 2026-10-13 | `agent-deploy/references/hosting-options.md`, `agent-review/references/review-checklist.md` |
| 24 | "An alignment assessment of the UK AISI cybertesting incident" (Bogdan, Qi, Smilkov, Henighan et al.; an alignment write-up about an external evaluation, not SDK guidance: the isolation rules drawn from it are this plugin's inferences) | https://www.anthropic.com/research/alignment-assessment-ukaisi | 2026-10-23 | `agent-deploy/references/secure-deployment.md`, `agent-debug/references/failure-shapes.md`, `eval-create/references/case-taxonomy.md` |
| 25 | "Manage costs and demonstrate ROI for Claude Code on Google Cloud" (interactive Claude Code behind the Claude apps gateway; only its gateway and OpenTelemetry patterns are cited) | https://claude.com/resources/articles/how-to-manage-costs-and-demonstrate-roi-for-claude-code-on-google-cloud | 2026-10-27 | `agent-deploy/references/cost-controls.md`, `agent-deploy/references/observability-otel.md` |
| 26 | "Automating eval design and hillclimbing with Claude" (Lance Martin; a method written for the `claude-api` skill's `build-eval` and `hillclimb` commands, not the SDK; its prices and API claims are not cited) | https://claude.dev/blog/automating-eval-design-and-hillclimbing/ | 2026-09-28 | `eval-criteria/references/judge-options.md`, `eval-criteria/references/rubric-authoring.md`, `eval-analyze/references/reliability.md`, `eval-analyze/references/diagnosis.md`, `eval-create/references/case-taxonomy.md`, `agent-sdk/references/glossary.md` |
| 27 | "How the Claude Code team does code review" (Osmani, Westlee Lunt, Wang; Claude Code's own review process, not SDK guidance) | https://claude.dev/blog/solving-code-review-at-anthropic/ | 2026-10-15 | `agent-review/references/review-checklist.md`, `agent-harness/references/subagent-design.md`, `eval-create/references/case-taxonomy.md`, `eval-create/references/golden-traces.md` |
| 28 | "Building effective agent automations" (Martin, Avilla; a Managed Agents and `ant` CLI reference implementation: the patterns are cited, not the tooling) | https://claude.dev/blog/building-effective-agent-automations/ | 2026-10-08 | `agent-deploy/references/hosting-options.md`, `agent-deploy/references/cost-controls.md`, `agent-design/references/long-running-harness.md`, `agent-sdk/references/glossary.md` |
| 29 | "Claude Code in the cloud: a field guide to cloud sessions" (Osmani; about Claude Code cloud sessions, which an SDK app does not run in) | https://claude.dev/blog/claude-code-in-the-cloud/ | 2026-10-06 | `agent-deploy/references/hosting-options.md` |
| 30 | "The components of agent memory" (Lance Martin; experiments on Claude Managed Agents, compared with Claude Code's auto memory, no Agent SDK mention: the method is cited, the SDK mapping is ours) | https://www.anthropic.com/research/components-of-agent-memory | 2026-11-06 | `agent-design/references/memory-design.md`, `agent-design/references/context-engineering.md`, `agent-design/references/long-running-harness.md`, `eval-create/references/memory-and-multiturn.md`, `agent-deploy/references/hosting-options.md`, `agent-sdk/references/glossary.md` |
| 31 | "Seeing like an agent: how we design tools in Claude Code" (Thariq Shihipar; Claude Code's own tools, cited for the method, not the tool list) | https://claude.dev/blog/seeing-like-an-agent/ | 2026-04-10 | `agent-design/references/tool-design.md` |
| 32 | "Lessons from building Claude Code: Prompt caching is everything" (Shihipar; Claude Code on the Messages API cache; the SDK mapping is ours) | https://claude.dev/blog/lessons-from-building-claude-code-prompt-caching-is-everything/ | 2026-04-30 | `agent-deploy/references/cost-controls.md`, `eval-analyze/references/efficiency.md`, `agent-sdk/references/glossary.md` |
| 33 | "Using Claude Code: The unreasonable effectiveness of HTML" (Shihipar; the author's own Claude Code practice, one sentence) | https://claude.dev/blog/using-claude-code-the-unreasonable-effectiveness-of-html/ | 2026-05-20 | `agent-design/references/tool-design.md` |
| 34 | "A harness for every task: dynamic workflows in Claude Code" (Shihipar, Sid Bidasaria; Claude Code's Workflow tool, not an SDK API) | https://claude.dev/blog/a-harness-for-every-task-dynamic-workflows-in-claude-code/ | 2026-06-02 | `agent-harness/references/subagent-design.md`, `agent-design/references/subagent-decisions.md` |
| 35 | "Lessons from building Claude Code: How we use skills" (Shihipar; Claude Code skills practice; skill-scoped hooks and marketplaces are Claude Code features) | https://claude.dev/blog/lessons-from-building-claude-code-how-we-use-skills/ | 2026-06-03 | `agent-design/references/context-engineering.md`, `agent-harness/references/context-and-settings.md` |
| 36 | "The new rules of context engineering for Claude 5 generation models" (Shihipar; the >80 % cut is Claude Code's own system prompt, not the SDK preset) | https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models/ | 2026-07-24 | `agent-design/references/context-engineering.md` |
| 37 | "Getting the most out of Opus 5.5 in Claude and Claude Code" (Addy Osmani; Claude apps and Claude Code usage) | https://claude.dev/blog/getting-the-most-out-of-opus-5-5/ | 2026-09-22 | `agent-review/references/model-policy.md`, `agent-design/references/agent-loop.md` |
| 38 | "Using Claude Code: Spending your effort" (Shihipar; Claude Code's `/effort`, which the SDK's `effort` maps to; benchmark figures not cited) | https://claude.dev/blog/spending-your-effort/ | 2026-09-25 | `agent-deploy/references/cost-controls.md`, `agent-review/references/options-reference.md`, `eval-analyze/references/reliability.md`, `agent-sdk/references/glossary.md` |
| 39 | "What a task costs on Opus 5.5" (Osmani; Claude Code costs; no prices copied) | https://claude.dev/blog/what-a-task-costs-on-opus-5-5/ | 2026-09-25 | `agent-deploy/references/cost-controls.md` |
| 40 | "Building with Claude Sonnet 5.5" (Osmani; a Messages API model guide with a Claude Code section; API-only parameters not carried into SDK references) | https://claude.dev/blog/building-with-claude-sonnet-5-5/ | 2026-09-28 | `agent-review/references/model-policy.md`, `agent-deploy/references/cost-controls.md` |
| 41 | "Getting started with Claude Code mods" (Osmani; Claude Code mods, hooks shipped in plugins; nothing from the `mods/` tree of `anthropics/claude-code` is copied) | https://claude.dev/blog/getting-started-with-claude-code-mods/ | 2026-10-01 | `agent-harness/references/hooks-catalog.md` |
| 42 | "Which Claude model should you build with? Fable, Opus, Sonnet, or Haiku" (Osmani; names the Agent SDK and Managed Agents; model ladder, effort before model, cache and thinking-block rules when switching models; benchmark tables not copied) | https://claude.dev/blog/which-claude-model-should-you-build-with/ | 2026-11-09 | `agent-review/references/model-policy.md`, `agent-harness/references/subagent-design.md`, `agent-deploy/references/cost-controls.md`, `agent-design/references/subagent-decisions.md`, `eval-analyze/references/efficiency.md` |
| 43 | "Safely scaling multi-agent teams with Claude Fable 5.2" (Zhang, Peng, Najt, Scholl, Martin; Anthropic's 1,000-agent Lean run on its own harness; no Agent SDK mention) | https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/ | 2026-11-09 | `agent-design/references/subagent-decisions.md`, `agent-design/references/long-running-harness.md`, `agent-design/references/agent-loop.md`, `agent-deploy/references/secure-deployment.md` |
| 44 | "Building strong safety evaluations" (Appel, Frondorf, Hadfield, Hiscott, Jagadish, Longpre, Tucker, Wittmershaus; safety-eval method cited for graders, sampling and reporting; harm taxonomy out of scope; no Agent SDK mention) | https://www.anthropic.com/research/building-strong-safety-evaluations | 2026-11-13 | `eval-criteria/references/grader-catalog.md`, `eval-analyze/references/reliability.md`, `eval-simulation/references/user-simulation.md`, `eval-create/references/memory-and-multiturn.md` |
| 45 | "How the Claude Code team thinks about verification" (Osmani; the Claude Code team's verification practice: end-to-end, property and differential tests, a `verify` skill, three failed rounds then a human, checks out of reach of the change, observe-mode gates, evaluating the reviewers; paraphrased with short attributed quotes; no Agent SDK mention) | https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/ | 2026-11-16 | `agent-design/references/agent-loop.md`, `eval-criteria/references/grader-catalog.md`, `eval-analyze/references/reliability.md`, `eval-ci/references/tiered-pipeline.md`, `agent-harness/references/hooks-catalog.md`, `agent-sdk/references/glossary.md` |
| 46 | "Using a "chaos loop" to harden the Claude Docs launch: 60 server errors across billions of requests" (Nair; the Claude Docs team's practice with one long-running Claude Code session against staging: a written scenario menu, invariants written first, a stop-and-ask list for hard-to-undo decisions, telemetry the agent reads and extends, fixes behind runtime flags; paraphrased with short attributed quotes; cost figures cited once in cost-controls; no Agent SDK mention) | https://claude.dev/blog/chaos-loop-claude-docs-launch/ | 2026-11-17 | `eval-simulation/references/fault-injection.md`, `agent-design/references/agent-loop.md`, `eval-criteria/references/grader-catalog.md`, `agent-deploy/references/observability-otel.md`, `agent-deploy/references/cost-controls.md`, `agent-sdk/references/glossary.md` |
| 47 | "Migrating our Messages API to Rust" (Martin, Eaton, Aminpour, Webb, Mediratta, Trivedi; Anthropic's practice verifying a Python-to-Rust port of a live service with Claude-written code: the existing system as the oracle, one model output replayed into both versions, checkpoint comparison with shape-only fingerprints grouped by fingerprint, an audit of ported tests for weakened assertions, inner/outer/memory loops with a human gate at the seam; paraphrased with short attributed quotes; two test figures cited once in reliability; no Agent SDK mention) | https://www.anthropic.com/research/migrating-api-to-rust | 2026-11-25 | `eval-criteria/references/grader-catalog.md`, `eval-run/references/replay.md`, `eval-analyze/references/reliability.md`, `agent-design/references/agent-loop.md`, `agent-design/references/memory-design.md`, `agent-design/references/subagent-decisions.md`, `agent-harness/references/subagent-design.md`, `agent-sdk/references/glossary.md` |
| 48 | "Building always-on agents" (Hu; Anthropic's architecture guidance for proactive agents: an event inbox as the source of truth with one active worker, timers that write inbox events, memory in its own store with pointers over copies, deferred tool calls, an outbox that starts quiet; the mapping to `query()`/`ClaudeSDKClient`/`resume` is this plugin's; no model-cost figure cited; no Agent SDK mention) | https://claude.com/resources/articles/building-always-on-agents | 2026-11-13 | `agent-design/references/long-running-harness.md`, `agent-design/references/memory-design.md`, `eval-criteria/references/budgets-and-efficiency.md`, `agent-deploy/references/hosting-options.md`, `agent-sdk/references/glossary.md` |
| 49 | "The enterprise guide to securing coding agents" (no author named; Anthropic's security guidance for Claude Code deployments: same-domain allowlists, DNS and leaked tokens as exfiltration routes, least agency, dependencies that act as soon as they load, prompt-injection sources, no allow rule broad enough to run arbitrary code, human approval for irreversible costly actions, hooks that fail open unless `onFailure` blocks; its one Agent SDK mention confirms the Manual default; one short quote, no vendor or competitor figures) | https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents | 2026-11-23 | `agent-deploy/references/secure-deployment.md`, `agent-harness/references/permission-model.md`, `agent-harness/references/hooks-catalog.md`, `agent-review/references/review-checklist.md`, `eval-create/references/adversarial-cases.md` |
| 50 | "A practical guide to shipping with Claude Code" (Osmani; the Claude Code team's practice after a PR is opened: an unattended PR-fixing watch runs whatever the base branch contains, so trusted repos only; its commits skip git hooks, so required checks live in CI; at most 3 pushes per issue; a pattern repeats on at least two PRs before it becomes a rule; fix flaky verification before trusting it; methods only, Claude Ship / approvals / PR Steward product details out of scope; no Agent SDK mention) | https://claude.dev/blog/the-work-after-you-open-a-pr/ | 2026-11-24 | `eval-ci/references/workflows.md`, `eval-analyze/references/reliability.md`, `agent-design/references/agent-loop.md` |
| 51 | "MCP servers can now ship skills, run tasks, and more with Claude" (no author named; a product announcement for Claude and Claude Code: servers that ship skills beside their tools, tasks and elicitation in the apps; the docs say MCP skills are not supported in the Agent SDK or `claude -p`, and the references say so; its tool-search figure is not cited; no Agent SDK mention) | https://claude.com/resources/articles/skills-over-mcp-tasks-and-more | 2026-11-24 | `agent-harness/references/mcp-patterns.md` |
| 52 | "How Cresta turned CX expertise into an agent builder on the Claude Agent SDK" (no author named; series "How startups build with Claude"; a customer case study, cited for its evaluation method only: one fixed set of scored build tasks rerun with the same scoring whenever a new Claude model or a harness change arrives, scored on four axes — outcome, execution path, quality against a curated reference, resource use — which the references map onto existing graders and the held-out set; one short attributed quote; no funding, revenue, deployment-time or effort figures, no customer staff named; names the Agent SDK only as a general-purpose harness, no SDK option or version fact) | https://claude.com/resources/articles/how-cresta-turned-cx-expertise-into-an-agent-builder-on-the-claude-agent-sdk | 2026-10-05 | `eval-run/references/running-in-ci.md`, `eval-criteria/references/grader-catalog.md` |
| 53 | "Containing AI agents with honeytokens" (no author named; Anthropic Safeguards research: private, rotatable canary strings planted where in-scope work never looks, which Claude Enterprise inference hooks check before inference and which halt the response; an Enterprise inference-layer pattern, **adapted** here to SDK `PreToolUse`/`PostToolUse` hooks and planted-canary eval cases, which cover tool results only; one dated replay figure, about 93 % of recorded escapes; no Agent SDK mention) | https://www.anthropic.com/research/honeytokens | 2026-12-03 | `eval-create/references/adversarial-cases.md`, `eval-simulation/references/fault-injection.md`, `agent-deploy/references/secure-deployment.md`, `agent-harness/references/permission-model.md`, `agent-sdk/references/glossary.md` |
| 54 | "Finding logic bugs without general-purpose bug oracles" (Fleischer, Matrosov, Carlini, Nasr; security research cited for its evaluation method only: a patched-versus-unpatched differential grader scored after the run with no mid-run feedback, three runs per item, blind and informed variants, a memorization check with invented-item controls; model and bug counts not cited; no Agent SDK mention) | https://www.anthropic.com/research/finding-logic-bugs | 2026-12-02 | `eval-criteria/references/grader-catalog.md`, `eval-analyze/references/reliability.md`, `eval-analyze/references/diagnosis.md`, `eval-create/references/case-schema.md`, `eval-create/references/golden-traces.md` |
| 55 | "Patterns and problems in multiagent systems" (Carolyn Zou, corresponding author; Anthropic's experiments with long-lived peer agents: identical agents make correlated choices, listeners trust peers too readily and miss facts only one member holds, conflicting goals over a shared resource escalate; the mapping to orchestrated SDK subagents is this plugin's; no figures or per-model results cited; no Agent SDK mention) | https://www.anthropic.com/research/multiagent-systems | 2026-08-13 | `agent-design/references/subagent-decisions.md`, `agent-harness/references/subagent-design.md` |
| 56 | "A statistical approach to model evaluations" (no author named; a 2024 summary of a statistics paper for model benchmarks: standard error of the mean and 95 % intervals, clustered standard errors, resampling each item, paired differences, power analysis; applied here to cases and runs; its 2024 benchmark figures not cited; no Agent SDK mention) | https://www.anthropic.com/research/statistical-approach-to-model-evals | 2024-11-19 | `eval-analyze/references/reliability.md` |
| 57 | "Agent harness design: 3 patterns for harnessing Claude's intelligence" (Lance Martin; Claude API harness-design method: general tools first, let the model orchestrate and manage its own context, promote risky or user-facing actions to dedicated tools, prune what newer models no longer need; the SDK mapping is this plugin's; its caching table repeats #32 and is not cited; benchmark figures not cited; no Agent SDK mention) | https://claude.com/resources/articles/harnessing-claudes-intelligence | 2026-04-02 | `agent-design/references/agent-loop.md`, `agent-design/references/long-running-harness.md` |
| 58 | "Multi-agent coordination patterns: Five approaches and when to use them" (Cara Phillips with contributors; generator-verifier, orchestrator-subagent, agent teams, message bus, shared state; start with orchestrator-subagent, verifier criteria with an iteration cap and fallback, first-class termination for shared state; only orchestrator-subagent maps to SDK `agents=`; no figures; no Agent SDK mention) | https://claude.com/resources/articles/multi-agent-coordination-patterns | 2026-04-10 | `agent-design/references/subagent-decisions.md`, `agent-harness/references/subagent-design.md` |
| 59 | "When to use multi-agent systems (and when not to)" (Cara Phillips with contributors; largely the same advice as #7, cited only where it adds: parallel subagents buy thoroughness rather than speed, try compaction and tool search before splitting, verifiers that declare early victory; Messages API examples on a retired model not copied; token multiplier not cited; no Agent SDK mention) | https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them | 2026-01-23 | `agent-design/references/subagent-decisions.md` |
| 60 | "Common workflow patterns for AI agents" (no author named; a 2026 re-cut of #2 into sequential, parallel and evaluator-optimizer workflows, cited only for its selection rules: a single-agent baseline first, default to sequential, aggregation and stopping criteria decided before building; no figures; no Agent SDK mention) | https://claude.com/resources/articles/common-workflow-patterns-for-ai-agents-and-when-to-use-them | 2026-03-05 | `agent-design/references/agent-loop.md` |
| 61 | "Unhobbling agent harnesses" (Lance Martin; harness anti-patterns for newer models: verification rituals, per-step review, reasoning scaffolds, fixed process, narrow tools, mandatory delegation, undersized budgets, no clock, boosters; what to keep; evals before and after a cut; the SDK option mapping is this plugin's; two figures cited, both from the author's toy support-desk benchmark; no Agent SDK mention) | https://claude.dev/blog/unhobbling-agent-harnesses/ | 2026-12-08 | `agent-design/references/harness-pruning.md`, `agent-design/references/agent-loop.md`, `agent-design/references/long-running-harness.md`, `agent-design/references/subagent-decisions.md`, `agent-design/references/tool-design.md`, `agent-review/references/review-checklist.md`, `agent-sdk/references/glossary.md` |
| 62 | "How Anthropic's engineers turn ideas into AI agents" (Abby Sticha with contributors; a five-phase enterprise process, cited for the agent-shaped check, eval sets from production snapshots, versioned and held-out sets, acceptance criteria agreed before the build, shadow mode and a rollback trigger; no figures; links to the Agent SDK overview, describes no SDK feature) | https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents | 2026-12-07 | `agent-design/references/agent-loop.md`, `eval-create/references/case-taxonomy.md`, `eval-create/references/managing-cases.md`, `eval-ci/references/maturity.md`, `eval-simulation/references/mock-servers.md` |
| 63 | "Our PRs doubled every 45 days. Here's how code review kept up." (Mohamed Hegazy; Anthropic's own practice, cited for labelling cases from outcomes rather than review comments, replaying a classifier on held-out history, describing the system instead of building a decision tree, and feeding outcomes back; products and operational figures not cited; no Agent SDK mention) | https://claude.dev/blog/our-prs-doubled-every-45-days/ | 2026-12-08 | `eval-create/references/case-taxonomy.md`, `eval-analyze/references/reliability.md` |
| 64 | "Running auto mode in production" (Molly Vorwerck; customer stories, cited for method only: deny rules beneath the classifier, messages to other people kept out of automatic approval, leaving auto mode for production infrastructure; no customer name or figure; no Agent SDK mention) | https://claude.com/resources/articles/auto-mode-in-production | 2026-08-07 | `agent-harness/references/permission-model.md` |
| 65 | "Building agents that reach production systems with MCP" (no author named; choosing between a direct API call, a CLI and MCP, tools grouped by intent, a thin code-running surface for very large APIs; adoption and token figures not cited; no Agent SDK mention) | https://claude.com/resources/articles/building-agents-that-reach-production-systems-with-mcp | 2026-04-22 | `agent-harness/references/mcp-patterns.md` |
| 66 | "Mitigating prompt injections in browser use" (no author named; cited for its evaluation method, an adaptive attacker with many attempts per environment and instructions hidden from the user, and for the point that a low success rate is still a risk; its rates belong to one model and product and are not cited; no Agent SDK mention) | https://www.anthropic.com/research/prompt-injection-defenses | 2025-11-24 | `eval-create/references/adversarial-cases.md`, `agent-deploy/references/secure-deployment.md` |
| 67 | "Improving skill-creator: Test, measure, and refine Agent Skills" (no author named; a product update, cited for the with-and-without baseline that shows when a skill is redundant, the split between capability and preference skills, and blind comparison; `skill-creator` is a separate plugin; no figures; no Agent SDK mention) | https://claude.com/resources/articles/improving-skill-creator-test-measure-and-refine-agent-skills | 2026-03-03 | `eval-analyze/references/reliability.md`, `agent-design/references/harness-pruning.md` |
| 68 | "Finding bugs with Claude and property-based testing" (Maaz, DeVoe, Hatfield-Dodds, Carlini; research cited for taking properties from documented behaviour, checking that a passing test is not vacuous, and leaving ambiguous semantics to the owner; bug counts and validity rates not cited; no Agent SDK mention) | https://www.anthropic.com/research/property-based-testing | 2026-01-14 | `eval-criteria/references/grader-catalog.md` |
| 69 | "Measuring AI agent autonomy in practice" (McCain, Millar and others; a usage study, cited for oversight as the ability to intervene rather than approving each action, and for agent-initiated stops as a signal; usage percentages not cited; no Agent SDK mention) | https://www.anthropic.com/research/measuring-agent-autonomy | 2026-02-18 | `agent-design/references/long-running-harness.md`, `eval-analyze/references/diagnosis.md` |
| 70 | "Keep agents working while they wait for tools" (no author named; a product update announcing async tools on the Messages API and, in beta, in Managed Agents, cited for when to answer a slow call later and for the Managed Agents session switch; mechanics from the platform docs; no figures; no Agent SDK mention) | https://claude.com/resources/articles/async-tools | 2026-12-09 | `agent-design/references/tool-design.md`, `agent-deploy/references/hosting-options.md` |
| 71 | "The political economy of multi-agent governance" (Hall, Wang, Zou, McCain, Ganguli; research on Anthropic's own multi-agent systems and controlled experiments, cited for collective failures and the fixes that carried over: a quota or clear rule for a shared resource, a named owner, evidence instead of verdicts, rules that are costly to add; its experiment figures are not cited; no Agent SDK mention) | https://www.anthropic.com/research/multi-agent-governance | 2026-12-09 | `agent-design/references/subagent-decisions.md`, `agent-design/references/harness-pruning.md`, `agent-harness/references/subagent-design.md` |
| 72 | "Long-running Claude for scientific computing" (Siddharth Mishra-Sharma; a multi-day Claude Code project, cited for a progress file that records failed approaches, a test oracle from a reference implementation, a commit after each unit of work, and one sequential agent for a tightly coupled pipeline; no figures; no Agent SDK mention) | https://www.anthropic.com/research/long-running-claude | 2026-03-23 | `agent-design/references/long-running-harness.md`, `agent-design/references/memory-design.md` |
| 73 | "Steering Claude Code: when to use CLAUDE.md, skills, hooks, and subagents" (Michael Segner; which channel carries which instruction by load time, compaction and authority; written for interactive Claude Code, the option mapping is this plugin's; no Agent SDK mention) | https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more | 2026-06-18 | `agent-harness/references/context-and-settings.md`, `agent-design/references/context-engineering.md` |
| 74 | "The advisor strategy: Give Sonnet an intelligence boost with Opus" (no author named; a Claude Platform beta, cited for a cheaper executor consulting a stronger advisor and its separate billing; benchmark figures are for 4.6-era models and customer quotes are not cited; the Python Agent SDK has no option for it) | https://claude.com/resources/articles/the-advisor-strategy | 2026-04-09 | `agent-review/references/model-policy.md`, `agent-deploy/references/cost-controls.md`, `agent-design/references/subagent-decisions.md` |
| 75 | "Trustworthy agents in practice" (no author named; Anthropic's framework applied to products, cited for defences at the model, harness, tools and environment with no single layer a guarantee, plan approval as oversight of the strategy, and calibrating when an agent hands a decision back; no figures; no Agent SDK mention) | https://www.anthropic.com/research/trustworthy-agents | 2026-04-09 | `agent-deploy/references/secure-deployment.md`, `agent-harness/references/permission-model.md`, `agent-design/references/long-running-harness.md` |
| 76 | "Rethinking Claude Code best practices" (Lydia Hallie; a Claude Code playbook for long unattended sessions, cited for who takes over steering, approving, saying no, checking and starting work, the instructions to remove, deny rules before the classifier, the sandbox as no security boundary, a `Stop` check that exits 2, and CI that checks every change alike; its ready-made prompts and study figures are not cited; written for interactive Claude Code, no Agent SDK mention) | https://claude.dev/blog/rethinking-claude-code-best-practices/ | 2026-12-16 | `agent-design/references/unattended-runs.md`, `agent-design/references/harness-pruning.md`, `eval-ci/references/workflows.md`, `agent-harness/references/permission-model.md`, `agent-deploy/references/secure-deployment.md`, `agent-harness/references/hooks-catalog.md` |
| 77 | "How six teams evaluate new models" (no author named; customer stories, cited for method only: tasks from real work, an effort sweep with each new model, weighted criteria with traps for unsupported claims, misses and false alarms counted together, retiring tasks every model passes; no company figures or percentages cited; no Agent SDK mention) | https://claude.com/resources/articles/how-teams-evaluate-new-models | 2026-12-17 | `eval-ci/references/maturity.md`, `eval-criteria/references/rubric-authoring.md`, `eval-create/references/managing-cases.md`, `agent-review/references/model-policy.md` |
| 78 | "The path to an AI-native SDLC: where and how to start" (no author named; cited for method only: one speed target paired with one quality target, changes sorted into risk tiers before review is reduced, a new automated gate started in shadow mode, cases taken from corrections in saved sessions, a policy written as a skill first; customer and Anthropic figures not cited; no Agent SDK mention) | https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start | 2026-12-17 | `eval-ci/references/maturity.md`, `eval-create/references/managing-cases.md`, `agent-design/references/unattended-runs.md` |
| 79 | "How and when to use subagents in Claude Code" (no author named; cited for the signals that delegation pays, about ten files to read or three independent pieces, a fresh-context review, and a `description` that states when to delegate; written for interactive Claude Code, no Agent SDK mention) | https://claude.com/resources/articles/subagents-in-claude-code | 2026-04-07 | `agent-design/references/subagent-decisions.md`, `agent-harness/references/subagent-design.md` |
| 80 | "Claude Code power user customization: How to configure hooks" (no author named; cited for the three jobs of a hook and the event that fits each; its eight-event list and `Stop` output predate the current hooks page and are not followed; no Agent SDK mention) | https://claude.com/resources/articles/how-to-configure-hooks | 2025-12-11 | `agent-harness/references/hooks-catalog.md`, `agent-design/references/unattended-runs.md` |
| 81 | "Loop engineering: Getting started with loops" (Delba de Oliveira and Michael Segner; cited for four loop kinds by trigger, stop condition and usage control; `/goal`, `/loop` and `/schedule` are interactive Claude Code commands, the SDK mapping is this plugin's; no Agent SDK mention) | https://claude.com/resources/articles/getting-started-with-loops | 2026-06-30 | `agent-design/references/unattended-runs.md`, `agent-design/references/agent-loop.md` |
| 82 | "Building agents with Agent Skills" (no author named; cited for the three tiers of progressive disclosure with the article's rough token costs, scripts in a skill that return only their output, and skills beside MCP servers; adoption figures not cited; overlaps articles 5 and 35) | https://claude.com/resources/articles/building-agents-with-skills-equipping-agents-for-specialized-work | 2026-01-22 | `agent-design/references/context-engineering.md`, `agent-design/references/tool-design.md`, `agent-harness/references/context-and-settings.md` |

Two articles cited before this set: "How we contain Claude across products"
(https://www.anthropic.com/research/how-we-contain-claude, 2026-05-25), cited by
`agent-deploy/references/secure-deployment.md`, and "Demystifying evals for AI
agents" (https://www.anthropic.com/research/demystifying-evals-for-ai-agents, 2026-01-09),
cited by `eval-analyze/references/reliability.md` and `diagnosis.md`. Paths in
the last column are under `skills/`; `agent-design` means files of
`skills/agent-design/` (its references and `scripts/_design.py`). Where an
article and today's documentation disagree (for example the auto-mode article's
statement that a headless run is terminated after repeated denials, which the
permission-modes page no longer says, or the advanced-tool-use article, which
predates the Agent SDK's default-on tool search), the references follow the
documentation and say so. Article 22 is the first one under
`anthropic.com/news/`.

## Not included

The plugin's fixtures (a library book reservations domain), templates, runner,
references and eval cases are original work written for this plugin.
