# The credential CI uses, and what it costs

The runner starts a real Claude Code CLI child per case. That child needs a
credential, and which one you pick decides what a nightly run spends, who it is
billed to, and whether the secret can be shared across an organization.

## The two secrets

| Secret | Minted by | What a run spends | Scope |
|---|---|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | `claude setup-token`, locally | the usage limits of that person's Claude plan | one person |
| `ANTHROPIC_API_KEY` | the Claude Console | money, per token | an organization |

Both are plain repository secrets passed as `env:` on the step. The generated
workflows write the OAuth line active and the API-key line commented, so the
switch is a two-line edit in either direction, and `--auth api-key` generates
the reverse.

## `claude setup-token`

Run it on a machine where you are already logged in:

```bash
claude setup-token
```

It opens the same browser authorization flow as `/login` and prints a
long-lived token to the terminal. It does **not** save the token anywhere —
copy it straight into the repository secret. Available on Pro, Max, Team and
Enterprise plans.

The token is long-lived, not permanent (the documented lifetime is a year), and
it can be revoked. When the gate starts failing at the credential — every case
`NOT_EVALUATED`, exit 2, or an auth error in the step log — the first thing to
check is whether the token expired. Re-run `claude setup-token` and replace the
secret; nothing else in the workflow changes. From Claude Code 2.1.318 a **stored**
claude.ai sign-in announces its end: `claude -p` text output prints a one-line
stderr warning starting 10 days before it, `claude -p` JSON carries
`credential_expires_at`, `claude auth status` shows `loginExpiresAt`, and the
failure at the limit says so and names `claude auth login` and `claude
setup-token`. The `authentication` page now documents it (2026-11-21): `claude
auth status --text` (2.1.318+) prints `Sign-in ends: between <d1> and <d2>` —
sign in again before the earlier date, since the login can end there, and using
Claude Code doesn't extend it — and when the later date is under 10 days away a
`claude -p` text run prints `Warning: this sign-in` on stderr (the errors page
lists it too). Whether a token passed as `CLAUDE_CODE_OAUTH_TOKEN` counts as a
stored login neither page says (an API key prints nothing, measured 2026-11-21),
so grep the step log for the warning but keep your own renewal date.
`CLAUDE_CODE_FULL_SIGN_IN_LINK=1` (2.1.330; shell or user settings) prints the
full claude.ai login URL instead of the short one, for a script that reads it. Pass the token in
the job's environment: from the docs read 2026-11-04 the OAuth variables are
ignored in a project or local settings file's `env`.

Three points from the docs and changelog read 2026-11-17. `CLAUDE_CODE_OAUTH_REFRESH_TOKEN`
(with `CLAUDE_CODE_OAUTH_SCOPES`, exchanged by `claude auth login`) **works once**, because
the exchange replaces it: it is no substitute for a `setup-token` secret. When a stored login
expires and another saved credential exists (an `ant auth login` profile, say), requests
switch to it and are **billed to that credential's organization** (`claude.ai login ended ·
usage now billed to …`) instead of failing — check a CI runner's saved credentials so a
lapsed login cannot move spend silently; with no other credential the run fails with
`Login reached its time limit`. And from 2.1.326 `--bare` started with an API key that was
never approved can't move to the background.

From the docs read 2026-11-21: if `/login` saved an **API key** and `CI` isn't set, Claude Code
uses that key ahead of a profile or federation source, so a self-hosted runner with a saved key
and no `CI` variable bills that key (`/logout` removes it). An organization run from Anthropic's
**Enterprise Admin Console** signs in with `claude auth login` (2.1.330), which applies that
organization's settings and its cloud provider or gateway; the errors page has seven rows for
that sign-in's failures, and managed `enforceAnthropicSignIn` (2.1.329) can require it. From
2.1.327 a nested `claude` started with its own token is no longer refused by `forceLoginOrgUUID`,
and child commands not handed the session's token stop inheriting `CLAUDE_CODE_OAUTH_SCOPES`.

From 2.1.332 (changelog) `claude auth login` **exits 1** when it can't save a claude.ai login (a leftover lock file, a
full disk) instead of reporting success, so a CI step that logs in can trust its exit code; and on self-hosted runners a
`CLAUDE_CODE_OAUTH_TOKEN` prefix may end `oat02-` as well as `oat01-`: mask the whole secret, not a prefix pattern.
Skills shipped by MCP servers are not supported in GitHub Actions, the Agent SDK or `claude -p`, nor behind `apiKeyHelper`,
`ANTHROPIC_AUTH_TOKEN` or a custom `ANTHROPIC_BASE_URL` (`mcp`, 2026-11-28): an eval job never sees them.

Two settings from the 2026-12-01 docs. **`claude mcp add --web`** (2.1.330+) adds a connector that lives on claude.ai and
needs a claude.ai login on a Pro, Max or Ultra plan, and from 2.1.332 on a Team or Enterprise plan too (`mcp`, 2026-12-05,
which adds a section for those plans); it needs flag fetching (so not on a third-party provider or the apps gateway), and
`claude mcp remove` can't remove it — an API-key CI job has no use for it. A `CLAUDE_CODE_OAUTH_TOKEN` still can't fetch
claude.ai connectors (`authentication`, 2026-12-05), though the session-storage page no longer repeats it. **Usage attribution:** `attributionProject` (2.1.305+, any settings file; `chan_`
ids from 2.1.318) names the claude.ai Project usage is reported under, the launch variable `CLAUDE_CODE_ATTRIBUTION_PROJECT`
beats it and the organization's default, and managed `attributionProjectPolicy` governs whether it may be set. A `-p` or
SDK run prints no startup line for it and reads it from repository settings only once the workspace is trusted, so a CI
job that must bill to one Project sets the variable in the job's environment.

## The one-person caveat

An OAuth token authenticates *as the person who minted it*. Every eval run in CI
draws on that person's plan usage limits, appears in their usage, and stops
working when they leave or change plan. For a personal repository that is fine
and is the cheapest way to run evals in CI at all.

For an organization-wide secret it is the wrong shape, and Anthropic's own
guidance says so: for a secret shared across repositories, authenticate with an
API key from the Console rather than an OAuth token, precisely because the token
is tied to one subscription. The same applies to a repository several people
merge into — the gate's cost lands on one of them.

A third option avoids storing a long-lived secret at all: workload identity
federation, where the workflow's GitHub OIDC token is exchanged for Claude API
access through a Console service account. That is an input shape of
`claude-code-action` (`anthropic_federation_rule_id`,
`anthropic_organization_id`, and optionally `anthropic_service_account_id` and
`anthropic_workspace_id`, with `id-token: write` on the job), not something a
plain `env:` step can use today.

## The policy note

Anthropic's terms do not allow a Claude subscription to be offered to third
parties' use of a product. Running your own evals in your own CI on your own
plan is your own use. Wiring a subscription token into a service other people
call is not, and that is the line `/agent-sdk:agent-deploy` restates for hosted
and multi-tenant deployments: those need an API key or a cloud provider.

## Quota, not dollars

On a subscription the runner's dollar figure is an **API-equivalent estimate**;
the binding limit is quota. The runner records rate-limit events: `allowed` and
`allowed_warning` are informational and the suite continues, and only `rejected`
stops it — marking the remaining runs `NOT_EVALUATED` and exiting 3, which the
workflow treats as neutral. `--max-cost-usd` is still worth passing: on a
subscription it is an estimate-based ceiling on quota rather than on a bill
(`CI031`).

Keep `--concurrency 1` on a token. Parallel sessions share one plan's limits, so
they reach `rejected` sooner and buy nothing (`CI022`).

## Cloud providers

`CLAUDE_CODE_USE_BEDROCK=1`, `CLAUDE_CODE_USE_VERTEX=1` and
`CLAUDE_CODE_USE_FOUNDRY=1` switch the backend; the credential is then that
cloud's, usually minted from the job's OIDC token. `lint_workflows.py` accepts
one of these instead of a Claude credential and does not raise `CI021`, but it
cannot verify the provider's own wiring. Export the **provider's own variables**
into the job as well — the AWS, Google Cloud or Azure credentials the backend
needs — because a suite inherits them through `env` and `claude plugin eval` now
says the same for its CI credentials. A missing provider variable surfaces as an
auth failure inside the first session, not as a configuration error.

A provider switch has a second effect worth knowing in CI: a session on a
third-party provider, or one holding a gateway token, never receives the
interactive feature flags, so on Claude Code **2.1.285–2.1.301** it starts in
**`auto`** permission mode when `permission_mode` is unset — and `auto` drops
broad allow rules (2.1.302 starts it in `default`). Set the mode explicitly in the agent's options (`dontAsk` for
an unattended suite); this plugin's runner forces `"dontAsk"` when the options
leave it unset, and the lint reports the omission as `OPT013`.

## The other shape: `claude-code-action`

`anthropics/claude-code-action@v1` runs Claude Code itself in a job and accepts
`claude_code_oauth_token` or `anthropic_api_key` as inputs (with `id-token:
write` on the job for its default GitHub App authentication, and `actions: read`
to let it read CI results). It can install this plugin through
`plugin_marketplaces` and `plugins`, and run `/agent-sdk:eval-run` as its
`prompt` in automation mode.

That is genuinely useful for a written summary on a pull request. It is not a
gate: an agent decides what to run, so the verdict is not reproducible and a
prompt change silently changes what is checked. `lint_workflows.py` reports
`CI060` (info) when it is the only eval-shaped job. Use the plain step for the
gate, and the action, if at all, for the narrative.

---

Sources: `https://code.claude.com/docs/en/github-actions` (secret names, the
`claude_code_oauth_token` and `anthropic_api_key` inputs, the organization
guidance that an OAuth token is tied to one subscription, federation inputs,
`id-token: write`); `https://code.claude.com/docs/en/authentication`
(`claude setup-token`, the one-year token, which plans have it);
`https://code.claude.com/docs/en/env-vars` (the backend switches);
`https://code.claude.com/docs/en/agent-sdk/quickstart` (the third-party note);
`https://code.claude.com/docs/en/permission-modes` ("Tool calls denied in `claude -p` and Agent SDK runs"); `https://code.claude.com/docs/en/plugin-evals` (cloud-provider
variables in CI). Re-read 2026-10-11 against claude-agent-sdk 0.2.165 / Claude
Code 2.1.296 docs. The 2.1.302 unset-mode rule is stated at
<https://code.claude.com/docs/en/permission-modes#which-mode-a-non-interactive-run-starts-in>
(and in the CHANGELOG); re-read 2026-10-24 against claude-agent-sdk 0.2.174 /
Claude Code 2.1.310 docs. The sign-in expiry signals per the Claude Code
`CHANGELOG.md` 2.1.318; `https://code.claude.com/docs/en/settings-reference`
(variables Claude Code ignores in `env`); `https://code.claude.com/docs/en/authentication`
("After the login expires"), `https://code.claude.com/docs/en/env-vars` (the refresh token) and
`https://code.claude.com/docs/en/errors`, read 2026-11-17; the 2.1.326 changelog (`--bare`).
Re-read 2026-11-14 against claude-agent-sdk 0.2.182 / Claude Code 2.1.325 docs.
Re-read 2026-11-17 against claude-agent-sdk 0.2.183 / Claude Code 2.1.326 docs.
<https://code.claude.com/docs/en/authentication> ("Authentication", 2026-11-21, "Check when a stored login ends",
Enterprise Admin Console sign-in, a `/login`-saved API key and `CI`), <https://code.claude.com/docs/en/errors>
("Error reference", 2026-11-21, `Warning: this sign-in` and the Admin Console rows),
<https://code.claude.com/docs/en/env-vars> ("Environment variables", 2026-11-21, `CLAUDE_CODE_FULL_SIGN_IN_LINK`),
<https://code.claude.com/docs/en/settings-reference> ("All settings", 2026-11-21, `enforceAnthropicSignIn`), the
2.1.327 and 2.1.330 changelog sections; <https://code.claude.com/docs/en/mcp> ("Connect Claude Code to tools via MCP",
2026-11-28, where MCP skills aren't supported; 2026-12-01, `claude mcp add --web`; 2026-12-05, Team and Enterprise
v2.1.332+), <https://code.claude.com/docs/en/authentication> (2026-12-05, setup-token and connectors),
<https://code.claude.com/docs/en/agent-sdk/session-storage> (2026-12-05), the 2.1.332 changelog section (`claude
auth login`, `oat02-`); <https://code.claude.com/docs/en/settings-reference> and <https://code.claude.com/docs/en/env-vars>
(2026-12-01, `attributionProject`, `attributionProjectPolicy`, `CLAUDE_CODE_ATTRIBUTION_PROJECT`).
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.
Re-read 2026-12-01 against claude-agent-sdk 0.2.189 / Claude Code 2.1.334 docs.
Re-read 2026-12-05 against claude-agent-sdk 0.2.190 / Claude Code 2.1.337 docs.
