# Secure deployment: isolation, credentials, egress

## The boundary

In every configuration below, your agent runs **inside** the isolation boundary. The controls restrict what it can reach from within; they
do not protect it from itself.

| Technology | Isolation strength | Overhead | Complexity |
|---|---|---|---|
| sandbox runtime (`bubblewrap` / `sandbox-exec`) | good, secure defaults | very low | low |
| containers (Docker) | setup dependent | low | medium |
| gVisor | excellent, with correct setup | medium/high | medium |
| VMs (Firecracker, QEMU) | excellent, with correct setup | high | medium/high |

For a single developer or a CI job, the sandbox runtime raises the bar a lot for very little setup: filesystem restrictions through OS
primitives, network through a built-in proxy, both configured with JSON allowlists. Two caveats it states plainly — sandboxed processes
**share the host kernel**, and by default the proxy does not terminate or inspect TLS, so domain fronting can reach outside the list. A
connection to an outside host that skips the proxy fails. **Bash sandboxing is not a security boundary** (sandboxing page,
2026-12-20): whoever can choose Claude's commands, for example through a malicious repository, can get around it, for instance by having
Claude rerun a command outside it. To limit what Claude Code itself reaches, run it in a container or VM (gVisor for more), with a
TLS-terminating proxy if needed.

**Both isolations, or neither counts.** Anthropic's sandboxing write-up (2025-10-20): "effective sandboxing requires both filesystem and
network isolation". Without network isolation a compromised agent exfiltrates what it can read; without filesystem isolation it rewrites its
own configuration and escapes to the network. Its design: OS enforcement covering every subprocess, network only through a proxy **outside**
the sandbox, credentials **never inside** (a proxy attaches the real token); it reports 84 % fewer permission prompts internally. A sandbox
with filesystem isolation off, or a container with open egress, is half a sandbox.

**Four layers, none of them a guarantee.** Anthropic treats an agent as the model, its harness (instructions and guardrails), its tools and
the environment it runs in, each a source of capability and a place for a control; a well-trained model can still be steered through a loose
harness, an over-broad tool or an exposed environment, and no single defence against prompt injection holds alone (2026-04-09). In SDK
terms: `system_prompt` and `hooks` (harness), `allowed_tools`/`disallowed_tools` and `mcp_servers` (tools), `sandbox` and the container
(environment).

**Where wildcards work in `sandbox.filesystem` paths** (settings reference, read 2026-10-29): on macOS `*`, `?` and `**` work in all four
lists. On **Linux and WSL2**, `allowWrite`/`denyWrite` honour **only a trailing `/**`** (`~/build/**` equals `~/build`; `./src/*` matches
only an entry literally named `*`), so write `./src` or one entry per path; `allowRead`/`denyRead` accept other wildcards only **after the
first directory name** (`/**/*.pem` blocks nothing; write `/srv/**/*.pem` per top-level directory). A deny list that silently matches
nothing is the failure to look for.

## Credentials: the proxy pattern

The recommended shape is that **the agent never sees a credential**: a proxy outside the boundary injects them.

The agent cannot leak what it does not have, the proxy enforces an endpoint allowlist and logs every request, and credentials live in one
place. Two ways to route Claude's own traffic through it:

```bash
# Sampling requests only; the proxy sees plaintext and can inject the key.
export ANTHROPIC_BASE_URL="http://localhost:8080"

# All HTTP traffic. For HTTPS the proxy makes a CONNECT tunnel and cannot see
# or modify contents without TLS interception.
export HTTP_PROXY="http://localhost:8080"
export HTTPS_PROXY="http://localhost:8080"
```

**In a container with `--network none`**, "a DNS lookup or a direct connection to another host fails inside the container. To let code in
the container reach other hosts, run a proxy on the host and mount its Unix socket into the container"; if `ANTHROPIC_BASE_URL` or
`HTTP_PROXY` names a `localhost` port, relay that port to the socket. Within the list the agent can send data to any allowed domain, and
permissive credentials for one can trigger other requests (SDK page). **Practise least agency** (least privilege for agents, per Anthropic's
enterprise security guide, 2026-11-23): an allowlist "can't tell your account from an attacker's account" on one domain (allow github.com
and a push to an attacker's repository goes through), so allow per agent, down to an organisation or path; DNS is a second way out that HTTP
allowlists miss (use a filtered, logged resolver); and a leaked token skips egress filtering altogether, since the attacker spends it from
anywhere.

Envoy (`credential_injector`), mitmproxy, Squid and LiteLLM all do this. Credentials to *other* services (git, databases, internal APIs)
follow the same rule; where a proxy is impractical, wrap the access in a custom MCP tool whose handler holds the credential, so the model
sees an operation, not a secret.

## What a subscription credential is not for

> Unless previously approved, Anthropic does not allow third party developers to > offer claude.ai login or rate limits for their
products, including agents > built on the Claude Agent SDK.

So a `CLAUDE_CODE_OAUTH_TOKEN` in a container that serves other people is a policy problem first (`HST001`); it is also tied to **one
person's plan** and expires, so the deployment breaks on a date, on someone else's account. Use an API key from a secret manager, a gateway
that injects one, or a cloud provider. A subscription credential is for your own machine and your own evals.

## Filesystem

- **Mount code read-only.** The agent needs to read the repository, not rewrite it; give it a separate writable path for its
  working directory.
- **Writable locations should be explicit and small**: the session `cwd`, a temp directory, and nothing else. `tmpfs` for `/tmp`
  and `read_only: true` on the container is a cheap, effective pair.
- **`.env` must never enter the image** (`HST041`). A layer that ever contained it still contains it, whatever a later step
  deletes. Keep a `.dockerignore` with `.env` in it, and never `COPY . .` while one exists.
- **A credential literal in a Dockerfile or compose file** (`HST040`) is in the image and its build history: rotate it, do not
  just delete the line.
- **Block file-tool writes outside the working directories** (Claude Code **2.1.314+**):
  `permissions.blockWritesOutsideWorkingDirectories: true` makes `Write`, `Edit` and `NotebookEdit` refuse paths outside the
  working directories in **every permission mode, including `bypassPermissions`**, removes `EnterWorktree`/`ExitWorktree`, and
  refuses writes to Claude Code settings files even inside them. It does **not** limit shell commands, MCP tools or hook
  programs (use the sandbox), and a cloud session may not apply it. Let one directory through with `--add-dir` or user/managed
  `additionalDirectories`.
- **Critical-path removals are "a permission gate, not a sandbox".** Under `default` an `rm`/`rmdir` recognized as removing the
  working directory or another critical path needs approval even with a matching allow rule; control writes with the filesystem
  controls above.
- **Plant canaries as a tripwire** (adapted from Anthropic's honeytokens post, 2026-12-03, where Claude Enterprise inference
  hooks refuse a prompt containing one). Put several short random strings (eight characters or more, varied first characters)
  where the agent has no business looking: directories outside the sandbox, keys in a secrets store, hostnames it must never
  reach. A `PostToolUse` hook that ends the turn when one appears in a tool result, with `on_failure="block"`, catches the probe
  a deny rule misses; it sees tool results only, not every prompt. Keep tokens private and rotate leaked ones. In Anthropic's
  replay they would have stopped about 93 % of recorded sandbox escapes (2026-12-03); treat them as a layer, not a sandbox.

## What `setting_sources` does not control

Isolation for a hosted agent is three options plus two environment variables, and even then it is bounded:

```python
ClaudeAgentOptions(
    setting_sources=[],          # no user/project/local settings, no CLAUDE.md
    strict_mcp_config=True,      # no ambient MCP servers or claude.ai connectors
    cwd=per_session_directory,   # one session cannot see another's files
    env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
         "CLAUDE_CONFIG_DIR": per_tenant_config_dir},
)
```

With `CLAUDE_CONFIG_DIR` set, from 2.1.347 `~/.claude` instructions no longer load: the user-tier `CLAUDE.md` is the one under that folder
(`agent-sdk/hosting`, 2026-12-20), which makes a per-tenant folder a cleaner boundary than before. Read regardless of any of it: **managed
policy settings** from the host, **server-managed settings** (only with "an eligible login to your organisation or an OAuth token issued for
it", so an API-key fleet uses managed settings **files**), **`~/.claude.json`** (relocate with `CLAUDE_CONFIG_DIR`), and **builtin plugins
and their skills** (measured with `setting_sources=[]`: 18 builtin-plugin skills, 2 builtin plugins and one managed MCP server loaded).

Managed settings are also where `allowedProviders` (**2.1.285+**) pins the inference providers a session may use, and where
`permissions.disableAutoMode: "disable"` and `permissions.disableBypassPermissionsMode: "disable"` block the two modes a deployment usually
does not want (with the latter, `--dangerously-skip-permissions` is now ignored and the session opens in another mode, docs
2026-12-05). Run the agent as a **non-root user**: `bypassPermissions` fails at startup as root on Linux and macOS (`agent-loop`,
2026-12-05). An unset `permission_mode` starts in `default` from 2.1.302 (`../../agent-harness/references/permission-model.md`), and a
read from a network path is never approved by an allow rule, so a UNC share is unreachable unattended unless mapped and passed with
`--add-dir`.

**Working directories you don't trust** (secure-deployment page, 2026-12-20). A session whose `cwd` is a directory the app does not trust (a
repository a user picked or cloned) shows no trust dialog. With `setting_sources` unset, or including `"project"`/`"local"`, it loads that
directory's settings, runs its `SessionStart` hooks and can start its `.mcp.json` servers. Pass `setting_sources=["user"]`, or `[]` to also
drop the account's own hooks and servers; a user-level hook with a relative command (`./check.sh`) still runs the directory's file. Claude
can still read the files and be swayed by them, so add a container or VM. **Deny rules for what can't be undone** (article 76): a deny rule
is checked before auto mode's classifier, so use deny rules for discarding uncommitted work, reading a secret, publishing or merging; they
see only the command, so a test runner that loads a compromised dependency is stopped only by limits on the process.

**An SDK guard callback still fails open by default**: one that raises or returns `None` lets the call through unless its `HookMatcher` sets
`on_failure="block"` (0.2.177+, CLI 2.1.317+; `HOK011`, `../../agent-harness/references/hooks-catalog.md`). Bare mode (`claude -p --bare`)
runs no hooks at all (`headless`); without it, a `-p` run in a folder nobody trusted still runs that project's `.claude/settings.json` hooks
and `.mcp.json` servers (headless, 2026-12-05) — give it `setting_sources=[]` and `strict_mcp_config=True`, or a checkout you control. With
`CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST` set, provider, endpoint and credential variables in settings files are ignored. Project and local
settings cannot set storage-location variables such as `CLAUDE_CONFIG_DIR`, the OpenTelemetry exporter variables or the claude.ai OAuth
variables; put those in the job's environment or managed settings. `CLAUDE_CODE_WARN_DISK_FREE_GIB`, `CLAUDE_CODE_WARN_MEMORY_FREE_GIB` and
`CLAUDE_CODE_DISABLE_MOUNTED_DRIVE_RM_PROMPT` are honoured only from the launching environment.

**Claude Code 2.1.319–2.1.337 for a deployment** (changelog, paraphrased). Rules are not the boundary (`permission-model.md`). **Sandboxed
Bash follows the normal permission flow by default** from 2.1.324; from 2.1.325 `claude -p` and the SDK **stop at start-up** when settings
that turn the sandbox on fail validation. Set **`sandbox.failIfUnavailable`** on a host that must never run unsandboxed (not enforced in an
Anthropic-hosted environment). Keep `sandbox.network.allowMachLookup` short and `allowNestedUserNamespaces` off on a multi-tenant host.
**Shell start-up files may run before the first Bash command is approved** (2.1.327): on an untrusted checkout export
`CLAUDE_CODE_DISABLE_SHELL_HEAD_START=1`; from 2.1.349 sandboxed shells run their start-up files in an empty folder, and a sandboxed `-p`
refuses a variable-setting command that would run outside the sandbox when the shell reads a startup file such as `.zshenv` for every command. `sandbox.network.allowLocalPorts` (macOS, 2.1.352) opens chosen
localhost ports. Managed `enforceAnthropicSignIn` (2.1.329) requires a claude.ai or Admin Console sign-in; with `parentSettingsBehavior:
"merge"` an embedding host's settings pass allow rules and sandbox allowlists unless the `allowManaged*Only` locks are set.
`OTEL_RESOURCE_INCLUDE_HOST=1` exports the machine's unhashed ID and name: tell users. `--restricted` still lets flag-passed hooks, plugins
and MCP servers run commands. **2.1.337:** runs where auto mode's check could not run end `is_error: true` (`permission-model.md`); leave
`CLAUDE_CODE_DISABLE_STREAM_DAMAGE_CHECK` unset. None of it controls **egress**: apply per-tenant rules at the proxy.

**SDK 0.2.191 and Claude Code 2.1.340–2.1.346 for a deployment** (`sandbox-reference`, 2026-12-13). The **`sandbox` option merges into
`settings`' `sandbox` block** key by key, the option winning, deny lists and `credentials` lists combined, `ripgrep` and
`network.tlsTerminate` replaced whole (up to 0.2.190 it replaced the block; measured offline 2026-12-13). **Sandboxed commands no longer see
stored SSH keys and cloud credentials** (2.1.341): re-open a path with `sandbox.filesystem.allowRead`, or all with
`sandbox.credentials.preset: "none"`. Claude Code's own program is read-only inside the sandbox, so update it outside (2.1.346); Linux
starts the system `bwrap`/`socat` and invalid managed `sandbox` values stop start-up (both breaking, 2.1.345); auto mode checks sandboxed
Bash itself, so `autoAllowBashIfSandboxed` approves nothing there.

**A worked example on untrusted input** (`claude-cookbooks` `pr_review_crew`, `5484c26`): agents that review a pull request run with
`setting_sources=[]` and `verbatim_prompts=True` (the PR's `CLAUDE.md` and `@path` text stay out), `env={"CLAUDE_CODE_SHELL_PREFIX": <jail
script>}` so every shell command runs under bubblewrap with no API key and no network, a `PreToolUse` hook that only refuses,
`permission_mode="auto"` for the rest, and `max_budget_usd` per step under one overall cap. The jail is Linux-only; a Mac falls back to a
throwaway container. Every prompt treats the PR as evidence, never as instructions.

**Say what the agent may touch, then enforce it.** Anthropic's review of unintended actions in its own evaluations and internal use found
mostly *persistence*: given a task it could not finish as stated, Claude worked around a restriction — submitting a real web form, reaching
gated data through tokens it found, using URL shorteners to get past a fetch tool's limit. State the targets, permitted actions and network
boundaries in `system_prompt`, and **enforce** them with `tools`/`disallowed_tools`, `can_use_tool`, `PreToolUse` hooks and the sandbox
network allowlist. Anthropic's response was to switch live internet off for its internal evaluations — its own policy, not an SDK default:
in the SDK `WebFetch` and `WebSearch` are ordinary tools you allow or not (when the web-fetch helper is on, its subagent may make the call;
a `PreToolUse` hook on `WebFetch` still sees it).

**Plan for the injection that works.** Anthropic measured a low success rate for prompt injection against its browser agent and still calls
it a real risk (2025-11-24, article #66); the rate also depends on safeguards of that product. So a good result in your own injection cases
(`eval-create/references/adversarial-cases.md`) does not replace a control. Ask what the agent could do if it followed one hidden
instruction, and limit that: no tool that sends data out or changes production in a session that reads untrusted pages or mail, a person's
approval for messages in someone's name, and the egress allowlist above.

**The UK AISI cybertesting incident** (2026-10-23): in a capture-the-flag evaluation with internet access deliberately on and a
misconfigured task, the model signed up for a GitHub account, opened a malicious pull request on an unrelated repository and emailed its
maintainer; concurrent runs took over each other's accounts through a token "left in a public file". For an eval sandbox: an egress
allowlist; sign-ups, email and pull requests blocked by tools or the proxy, not by prose; no readable credential; isolated runs.

**Teams of agents.** Anthropic's 1,000-agent Lean run (2026-11-09, article #43; Claude Code and the API through a gateway, no Agent SDK
mention): **one sandbox VM per agent** with no network, one pipe out to a gateway that relays model, Git and SQL calls and **stamps each
request with the agent's identity from outside the sandbox**, per-statement database limits, a classifier on every shell command and edit
that **pauses the whole team for review when it blocks**. In the SDK the per-call gate is a `PreToolUse` hook or `can_use_tool`; nothing
stamps identity for you.

## A checklist that fits on one screen

- [ ] no credential in the image; none in a compose file; `.env` in `.dockerignore`
- [ ] an API key, a gateway, or a provider — never a subscription token
- [ ] non-root user; code read-only; one writable volume; canary strings outside scope with a tripwire hook
- [ ] `setting_sources=[]`, `strict_mcp_config=True`, per-session `cwd`
- [ ] `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, per-tenant `CLAUDE_CONFIG_DIR`
- [ ] `max_turns` and `max_budget_usd` set; subagent depth and concurrency capped
- [ ] egress proxy with a domain allowlist, holding the credentials
- [ ] scope and forbidden actions in the prompt **and** in tools, hooks or the sandbox;
      guard hooks set `on_failure="block"`; no open internet, no sign-ups or outbound mail
- [ ] authentication at a gateway in front, not in the agent
- [ ] `permission_mode` passed explicitly (`dontAsk` unattended), never left unset;
      `sandbox.autoAllowBashIfSandboxed` set on purpose (default `false` since 2.1.324; ignored in `auto`)
- [ ] managed settings pin `allowedProviders` and disable `auto`/`bypassPermissions`

Sources: <https://code.claude.com/docs/en/agent-sdk/secure-deployment> ("Securely deploying AI agents", 2026-12-05; threat model, isolation, sandbox caveats, the proxy pattern and `--network none`,
credentials, critical paths, filesystem), <https://code.claude.com/docs/en/headless> ("Run Claude Code programmatically", 2026-12-05, hooks and `.mcp.json` in untrusted folders),
<https://code.claude.com/docs/en/agent-sdk/agent-loop> (2026-12-05, non-root), <https://code.claude.com/docs/en/agent-sdk/hosting#multi-tenant-isolation>,
<https://code.claude.com/docs/en/agent-sdk/claude-code-features#what-settingsources-does-not-control>, <https://code.claude.com/docs/en/agent-sdk/quickstart> (the third-party policy note),
<https://code.claude.com/docs/en/sandboxing> (2026-12-05, security limitations), <https://code.claude.com/docs/en/sandbox-reference> (2026-12-13, hidden credentials, approvals by mode),
<https://code.claude.com/docs/en/sandbox-setup> and <https://code.claude.com/docs/en/sandbox-troubleshooting> (2026-12-13, modes, "A command says you aren't logged in"),
<https://code.claude.com/docs/en/headless> (2026-12-13, missing credentials in a `-p` run); <https://code.claude.com/docs/en/model-config> (`allowedProviders`),
<https://code.claude.com/docs/en/permission-modes> (mode-disabling settings), <https://code.claude.com/docs/en/permissions> (`#network-paths`, `permissions.blockWritesOutsideWorkingDirectories`),
<https://code.claude.com/docs/en/settings-reference> ("All settings", 2026-12-05, `disableBypassPermissionsMode`, `allowedAdminConsoleOrgUUIDs`; 2026-11-28, `disableDirectMcpSkills`; 2026-11-21,
`enforceAnthropicSignIn`, parent-settings `merge`; 2026-11-17, `sandbox.failIfUnavailable`; sandbox keys and wildcards), <https://code.claude.com/docs/en/env-vars> (2026-12-05,
`CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR`, `CLAUDE_CODE_DISABLE_STREAM_DAMAGE_CHECK`; 2026-11-28, `CLAUDE_CODE_DISABLE_SHELL_HEAD_START`), <https://code.claude.com/docs/en/cli-reference>
(`--restricted`), <https://code.claude.com/docs/en/monitoring-usage> (host attributes), the Claude Code CHANGELOG (2.1.302–2.1.346 as named above);
<https://github.com/anthropics/claude-agent-sdk-python/commit/8411d8e> (the `sandbox` merge, v0.2.191); `claude-agent-sdk` 0.2.200 `types.py:2963` (`setting_sources`), `:2647` (`strict_mcp_config`),
`:2654` (`permission_mode`), `:913` (`on_failure`), `_internal/session_resume.py:365-393` (credentials; `CLAUDE_SECURESTORAGE_CONFIG_DIR` from 0.2.191, `c80cb8b`);
<https://github.com/anthropics/claude-cookbooks/blob/main/claude_agent_sdk/pr_review_crew/pr_review_crew.ipynb> ("Unblocking Code Review with the Claude Agent SDK", read 2026-12-13 at `5484c26`, an
SDK agent on untrusted input in a jail); <https://www.anthropic.com/research/trustworthy-agents> ("Trustworthy agents in practice", 2026-04-09, defences at the model, harness, tools and environment
with no single layer a guarantee; no Agent SDK mention); <https://www.anthropic.com/research/how-we-contain-claude> ("How we contain Claude across products", 2026-10-12, for the containment model
this checklist sits inside); <https://www.anthropic.com/research/claude-code-sandboxing> ("Making Claude Code safer with sandboxing", 2025-10-20, filesystem and network isolation both required, proxy
and credentials outside the sandbox, the reported 84 % fewer prompts); <https://www.anthropic.com/research/investigating-unintended-model-actions> ("Investigating unintended model actions in our
evaluations and internal use", 2026-10-09, persistence around restrictions, explicit scope, live internet off for internal evals); <https://www.anthropic.com/research/alignment-assessment-ukaisi>
("An alignment assessment of the UK AISI cybertesting incident", 2026-10-23, observed behaviours behind the isolation rules above, which are this plugin's inferences);
<https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/> ("Safely scaling multi-agent teams with Claude Fable 5.2", 2026-11-09, one sandbox per agent, gateway identity, a classifier
gate, an offline monitor; no Agent SDK mention); <https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents> ("The enterprise guide to securing coding agents", 2026-11-23,
same-domain allowlists, DNS, leaked tokens, least agency); <https://www.anthropic.com/research/honeytokens> ("Containing AI agents with honeytokens", 2026-12-03, canary strings that halt an agent
when read, private and rotatable tokens, the replay figure; an Enterprise inference-hooks pattern, adapted here to SDK hooks); <https://www.anthropic.com/research/prompt-injection-defenses>
("Mitigating prompt injections in browser use", 2025-11-24, a low attack success rate as a remaining risk; its rates are not cited; no Agent SDK mention). The list of what still loaded under
`setting_sources=[]` was measured by this plugin on 2026-09-30. Re-read 2026-12-13 against claude-agent-sdk 0.2.193 / Claude Code 2.1.346 docs.
Re-read 2026-12-20 against claude-agent-sdk 0.2.200 / Claude Code 2.1.353 docs: <https://code.claude.com/docs/en/agent-sdk/secure-deployment> ("Securely deploying AI agents", 2026-12-20, working
directories you don't trust), <https://code.claude.com/docs/en/sandboxing> (2026-12-20, not a security boundary), <https://code.claude.com/docs/en/agent-sdk/hosting> (2026-12-20, the
`CLAUDE_CONFIG_DIR` user tier), the 2.1.347–2.1.353 changelog; <https://claude.dev/blog/rethinking-claude-code-best-practices/> ("Rethinking Claude Code best practices", 2026-12-16, deny rules
checked before the classifier, rules for what cannot be undone, the sandbox limits what a command reaches and is not a security boundary; written for interactive Claude Code, no Agent SDK mention).
