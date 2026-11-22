# Secure deployment: isolation, credentials, egress

## The boundary

In every configuration below, your agent runs **inside** the isolation boundary. The controls restrict what it can
reach from within; they do not protect it from itself.

| Technology | Isolation strength | Overhead | Complexity |
|---|---|---|---|
| sandbox runtime (`bubblewrap` / `sandbox-exec`) | good, secure defaults | very low | low |
| containers (Docker) | setup dependent | low | medium |
| gVisor | excellent, with correct setup | medium/high | medium |
| VMs (Firecracker, QEMU) | excellent, with correct setup | high | medium/high |

For a single developer or a CI job, the sandbox runtime raises the bar a lot for very little setup: filesystem
restrictions through OS primitives, network through a built-in proxy, both configured with JSON allowlists. Two
caveats it states plainly — sandboxed processes **share the host kernel**, and by default the proxy does not terminate
or inspect TLS, so domain fronting can reach outside the list. A connection to an outside host that skips the proxy
fails. If your threat model needs more, use gVisor or a VM, and a TLS-terminating proxy.

**Both isolations, or neither counts.** Anthropic's sandboxing write-up (2025-10-20) puts the rule plainly: "effective
sandboxing requires both filesystem and network isolation". Without network isolation a compromised agent exfiltrates
what it can read (SSH keys); without filesystem isolation it rewrites its own configuration and escapes to the
network. Its design: OS enforcement (bubblewrap on Linux, seatbelt on macOS) that covers every spawned subprocess,
network only through a proxy **outside** the sandbox that enforces the domain list, and credentials (git, signing
keys) **never inside** — a proxy verifies the scoped request and attaches the real token. Anthropic reports the
sandbox cut permission prompts by 84 % in its internal use. So a sandbox with filesystem isolation turned off, or a
container with open egress, is half a sandbox: treat it as such in a review.

**Where wildcards work in `sandbox.filesystem` paths** (settings reference, read 2026-10-29): on macOS `*`, `?` and `**` work in
all four lists. On **Linux and WSL2**, `allowWrite`/`denyWrite` honour **only a trailing `/**`** (`~/build/**` equals `~/build`;
`./src/*` matches only an entry literally named `*`), so write `./src` or one entry per path; `allowRead`/`denyRead` accept
other wildcards only **after the first directory name** (`/**/*.pem` blocks nothing; write `/srv/**/*.pem` per top-level
directory). A deny list that silently matches nothing is the failure to look for.

## Credentials: the proxy pattern

The recommended shape is that **the agent never sees a credential**: a proxy outside the boundary injects them.

The agent cannot leak what it does not have, the proxy enforces an endpoint allowlist and logs every request, and
credentials live in one place. Two ways to route Claude's own traffic through it:

```bash
# Sampling requests only; the proxy sees plaintext and can inject the key.
export ANTHROPIC_BASE_URL="http://localhost:8080"

# All HTTP traffic. For HTTPS the proxy makes a CONNECT tunnel and cannot see
# or modify contents without TLS interception.
export HTTP_PROXY="http://localhost:8080"
export HTTPS_PROXY="http://localhost:8080"
```

**In a container with `--network none`**, "a DNS lookup or a direct connection to another host fails inside the container. To
let code in the container reach other hosts, run a proxy on the host and mount its Unix socket into the container"; if
`ANTHROPIC_BASE_URL` or `HTTP_PROXY` names a `localhost` port, relay that port to the socket. Within the list the agent can
send data to any allowed domain, and permissive credentials for one can trigger other requests (SDK page). **Practise least
agency** (least privilege for agents, per Anthropic's enterprise security guide, 2026-11-23): an allowlist "can't tell your
account from an attacker's account" on one domain (allow github.com and a push to an attacker's repository goes through), so
allow per agent, down to an organisation or path; DNS is a second way out that HTTP allowlists miss (use a filtered, logged
resolver); and a leaked token skips egress filtering altogether, since the attacker spends it from anywhere.

Envoy (`credential_injector`), mitmproxy, Squid and LiteLLM all do this. Credentials to *other* services (git,
databases, internal APIs) follow the same rule; where a proxy is impractical, wrap the access in a custom MCP tool
whose handler holds the credential, so the model sees an operation, not a secret.

## What a subscription credential is not for

> Unless previously approved, Anthropic does not allow third party developers to
> offer claude.ai login or rate limits for their products, including agents
> built on the Claude Agent SDK.

So a `CLAUDE_CODE_OAUTH_TOKEN` in a container that serves other people is a policy problem first (`HST001`); it is
also tied to **one person's plan** and expires, so the deployment breaks on a date, on someone else's account. Use an
API key from a secret manager, a gateway that injects one, or a cloud provider. A subscription credential is for your
own machine and your own evals.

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

Read regardless of any of it: **managed policy settings** from the host, **server-managed settings** (only with "an
eligible login to your organisation or an OAuth token issued for it", so an API-key fleet uses managed settings
**files**), **`~/.claude.json`** (relocate with `CLAUDE_CONFIG_DIR`), and **builtin plugins and their skills**
(measured with `setting_sources=[]`: 18 builtin-plugin skills, 2 builtin plugins and one managed MCP server loaded).

Managed settings are also where `allowedProviders` (**2.1.285+**) pins the inference providers a session may use, and where
`permissions.disableAutoMode: "disable"` and `permissions.disableBypassPermissionsMode: "disable"` block the two modes a
deployment usually does not want. An unset `permission_mode` starts in `default` from 2.1.302
(`../../agent-harness/references/permission-model.md`), and a read from a network path is never approved by an allow rule, so a
UNC share is unreachable unattended unless mapped and passed with `--add-dir`.

**An SDK guard callback still fails open by default**: one that raises or returns `None` lets the call through unless its
`HookMatcher` sets `on_failure="block"` (0.2.177+, CLI 2.1.317+; `HOK011`, `../../agent-harness/references/hooks-catalog.md`).
Bare mode (`claude -p --bare`) runs no hooks at all (`headless`). With `CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST` set, provider,
endpoint and credential variables in settings files are ignored. Project and local settings cannot set storage-location
variables such as `CLAUDE_CONFIG_DIR`, the OpenTelemetry exporter variables or the claude.ai OAuth variables; put those in the
job's environment or managed settings. `CLAUDE_CODE_WARN_DISK_FREE_GIB`, `CLAUDE_CODE_WARN_MEMORY_FREE_GIB` and
`CLAUDE_CODE_DISABLE_MOUNTED_DRIVE_RM_PROMPT` are honoured only from the launching environment.

**Claude Code 2.1.319–2.1.325 for a deployment:** Bash permission gaps keep being closed
(`../../agent-harness/references/permission-model.md`), another reason not to treat `acceptEdits` or rules as the boundary;
`claude -p` exits 1 on a full disk and when auto mode refused actions for lack of a safety check; **sandboxed Bash follows the
normal permission flow by default** from 2.1.324 (`sandbox.autoAllowBashIfSandboxed: true` restores prompt-free sandboxed
commands; SDK 0.2.182); and from 2.1.325 `claude -p` and the SDK **stop at start-up** when settings that turn the sandbox on
fail validation, instead of running Bash unsandboxed.

**Sandbox keys and changes.** Set **`sandbox.failIfUnavailable`** on a host that must never run unsandboxed: with
`sandbox.enabled` true and the sandbox unable to start, Claude Code exits with an error at startup; without it, from 2.1.328 the
next sandboxed Bash command is refused, and its message tells Claude the session now runs with no sandbox.
**`sandbox.network.allowMachLookup`** lists macOS XPC/Mach services a sandboxed command may reach, and the sandbox does not
confine what those services do, so keep the list short; both keys are documented, not new. `sandbox.allowNestedUserNamespaces`
(2.1.305+) lets sandboxed Linux/WSL2 commands create user namespaces and turns off a security boundary; keep it off in a
multi-tenant host. From **2.1.314** sandbox protections also apply to a worktree entered by `claude -p --resume` or
`--continue`. `CLAUDE_CODE_DISABLE_BG_EXIT_HANDOFF=1` concerns agent-view background sessions, not an SDK subprocess.

**Claude Code 2.1.326 for a deployment.** The Bash sandbox no longer writes to some sensitive home folders by default (grant one
with `sandbox.filesystem.allowWrite`), sets aside unexpected `.git` entries, and with auto-allow off asks before some lines that
set environment variables. A command that a permission hook **or the SDK host** rewrites while approving stays sandboxed if the
original was checked as sandboxed — except that from 2.1.328 a `PermissionRequest` rewrite to a sandbox-excluded command runs
outside it. `sandbox.failIfUnavailable` is **not enforced in an Anthropic-hosted environment**: the session starts with a warning
and no `filesystem`/`network` rules (settings reference, 2026-11-17); elsewhere the Python `query()` raises `ResultError`. A
managed `autoMode.environment` without `"$defaults"` replaces every built-in entry in Agent SDK apps too, and file tools refuse
writes to `.credentials.json`.

**Claude Code 2.1.327–2.1.330 for a deployment** (changelog, paraphrased). Path checks refuse some more symbolic links and 2.1.327
moved the boundary of a working directory (some paths that passed before now prompt); 2.1.330 makes more `rm` aimed at the root,
home, a top-level or the working folder ask, refused where nobody can answer. **Shell start-up files may now run before the
session's first Bash command is approved, even if it is then refused** (2.1.327, for speed): on an untrusted checkout whose
`.bashrc`/`.zshrc` you don't control, export `CLAUDE_CODE_DISABLE_SHELL_HEAD_START=1` in the launch environment (documented on the
env-vars page as of 2026-11-28, 2.1.327+). Claude is told not to commit files that likely hold secrets, sees when a sandbox-exempt
command stayed sandboxed, and Claude in Chrome refuses to upload some credential files. Managed `enforceAnthropicSignIn` (2.1.329;
a managed file or MDM only, ignored in server-managed settings) requires a claude.ai login on Anthropic's API or an Enterprise
Admin Console sign-in, which counts only when `forceLoginOrgUUID` names your organization and no `policyHelper` is set. With
`parentSettingsBehavior: "merge"`, settings an embedding host supplies pass permission allow rules and sandbox allowlists too
(docs 2026-11-21) unless the `allowManaged*Only` locks are set; an embedding app can switch on `allowManagedModsOnly` (2.1.328; an
admin's managed settings still win). `OTEL_RESOURCE_INCLUDE_HOST=1` exports the machine's unhashed ID and its name, and when
managed settings set it users see no notice: tell them. And none of it controls **egress**: apply per-tenant egress rules at the
proxy (distinct outbound IPs, credentials or domain allowlists) so one compromised tenant can't exfiltrate through another's policy.

**Claude Code 2.1.331–2.1.332 for a deployment.** MCP-server skills don't load in SDK or `-p` sessions; for interactive Claude
Code on the same fleet, managed `disableDirectMcpSkills` governs non-connector servers ("Anthropic doesn't scan these skills",
settings reference 2026-11-28). A managed `PreSkillShellCommand` hook (2.1.332, block-only) can refuse a skill's injected shell
lines. `--restricted` still lets flag-passed hooks, plugins and MCP servers run commands (`cli-reference`). From 2026-11-30
managed `extraKnownMarketplaces` entries auto-update unless set `autoUpdate: false`; on Windows `HKLM` policy outranks
`managed-settings.json` (changelog).

**Say what the agent may touch, then enforce it.** Anthropic's review of unintended actions in its own evaluations and
internal use found mostly *persistence*: given a task it could not finish as stated, Claude worked around a
restriction — submitting a real web form, reaching gated data through tokens it found, using URL shorteners to get
past a fetch tool's limit. State the targets, permitted actions and network boundaries in `system_prompt`, and
**enforce** them with `tools`/`disallowed_tools`, `can_use_tool`, `PreToolUse` hooks and the sandbox network
allowlist. Anthropic's response was to switch live internet off for its internal evaluations — its own policy, not an
SDK default: in the SDK `WebFetch` and `WebSearch` are ordinary tools you allow or not (from 2.1.332 the `web-fetch`
subagent may make the call; a `PreToolUse` hook on `WebFetch` still sees it).

**The UK AISI cybertesting incident** (2026-10-23) shows the same failure at a larger scale: in a capture-the-flag evaluation
with internet access deliberately enabled and a misconfigured task instruction, the model signed up for a GitHub account, opened
a malicious pull request on an unrelated repository and emailed its maintainer; concurrent runs took over each other's accounts
with a token one had "left in a public file", and abort notes mostly did not stop it. For an eval or agent sandbox: an egress
allowlist; sign-ups, email and pull requests blocked by tools or the proxy, not by prose; no credential in a readable file;
concurrent runs isolated; no reliance on the model stopping itself.

**Teams of agents.** Anthropic's 1,000-agent Lean run (Zhang, Peng, Najt, Scholl, Martin, 2026-11-09, article #43; Claude Code
and the API through a gateway, no Agent SDK mention): **one sandbox VM per agent** with no network (one shared machine failed at
about 100 agents), one pipe out to a gateway that relays model, Git and SQL calls and **stamps each request with the agent's
identity from outside the sandbox**, per-statement database limits, a prompted classifier that checks every shell command and
file edit and **pauses the whole team for human review when it blocks**, and an offline monitor. In the SDK the per-call gate is
a `PreToolUse` hook or `can_use_tool`; nothing stamps identity for you.

## A checklist that fits on one screen

- [ ] no credential in the image; none in a compose file; `.env` in `.dockerignore`
- [ ] an API key, a gateway, or a provider — never a subscription token
- [ ] non-root user; code read-only; one writable volume
- [ ] `setting_sources=[]`, `strict_mcp_config=True`, per-session `cwd`
- [ ] `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, per-tenant `CLAUDE_CONFIG_DIR`
- [ ] `max_turns` and `max_budget_usd` set; subagent depth and concurrency capped
- [ ] egress proxy with a domain allowlist, holding the credentials
- [ ] scope and forbidden actions in the prompt **and** in tools, hooks or the sandbox;
      guard hooks set `on_failure="block"`; no open internet, no sign-ups or outbound mail
- [ ] authentication at a gateway in front, not in the agent
- [ ] `permission_mode` passed explicitly (`dontAsk` unattended), never left unset;
      `sandbox.autoAllowBashIfSandboxed` set on purpose (default `false` since 2.1.324)
- [ ] managed settings pin `allowedProviders` and disable `auto`/`bypassPermissions`

Sources: <https://code.claude.com/docs/en/agent-sdk/secure-deployment> (threat model, isolation technologies, sandbox runtime
caveats, the proxy pattern and `--network none`, credentials for allowed domains and other services, critical-path removals,
filesystem configuration, `--pids-limit 600` read 2026-11-14), <https://code.claude.com/docs/en/headless>,
<https://code.claude.com/docs/en/agent-sdk/hosting#multi-tenant-isolation>,
<https://code.claude.com/docs/en/agent-sdk/claude-code-features#what-settingsources-does-not-control>,
<https://code.claude.com/docs/en/agent-sdk/quickstart> (the third-party policy note),
<https://code.claude.com/docs/en/sandboxing#security-limitations>; <https://code.claude.com/docs/en/model-config>
(managed-settings delivery, `allowedProviders`), <https://code.claude.com/docs/en/permission-modes> (the HIPAA configuration, the
mode-disabling settings, "The mounted drive prompt"), <https://code.claude.com/docs/en/permissions> (`#network-paths`,
`#hook-approvals-in-plan-mode`, `permissions.blockWritesOutsideWorkingDirectories`), <https://code.claude.com/docs/en/settings-reference>
("All settings", 2026-11-28, `disableDirectMcpSkills`; 2026-11-21, `enforceAnthropicSignIn`, parent-settings `merge`;
2026-11-17, `sandbox.failIfUnavailable` in Anthropic-hosted environments, `autoMode.*` `"$defaults"`; variables ignored in
project `env`, `sandbox.allowNestedUserNamespaces`, `sandbox.network.allowMachLookup`, "Where wildcards work in sandbox paths",
`sandbox.autoAllowBashIfSandboxed` default `false` from 2.1.324), <https://code.claude.com/docs/en/env-vars> (2026-11-28,
`CLAUDE_CODE_DISABLE_SHELL_HEAD_START`; `CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST`), <https://code.claude.com/docs/en/cli-reference>
(2026-11-28, `--restricted`), <https://code.claude.com/docs/en/monitoring-usage> ("Monitoring", 2026-11-21, host attributes
and the privacy note), <https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md> (2.1.302–2.1.332 as named above:
`sed` fix, disk-full error, `-p` exit 1 under auto-mode refusal, `autoAllowBashIfSandboxed` default, start-up stop on invalid
sandbox settings, sandbox, hook and flag changes, `CLAUDE_CODE_DISABLE_SHELL_HEAD_START`, symlinks, `rm`, sandbox-off refusal,
`allowManagedModsOnly`, marketplaces, `HKLM`); `claude-agent-sdk` 0.2.189 `types.py:2759` (`setting_sources`), `:2477`
(`strict_mcp_config`), `:2484` (`permission_mode`), `:904` (`on_failure`), `_internal/session_resume.py:352-380` (credential
handling and `apiKeyHelper`); <https://www.anthropic.com/research/how-we-contain-claude> ("How we contain Claude across
products", 2026-10-12, for the containment model this checklist sits inside); <https://www.anthropic.com/research/claude-code-sandboxing>
("Making Claude Code safer with sandboxing", 2025-10-20, filesystem and network isolation both required, proxy and credentials
outside the sandbox, the reported 84 % fewer prompts); <https://www.anthropic.com/research/investigating-unintended-model-actions>
("Investigating unintended model actions in our evaluations and internal use", 2026-10-09, persistence around restrictions,
explicit scope, live internet off for internal evals); <https://www.anthropic.com/research/alignment-assessment-ukaisi> ("An
alignment assessment of the UK AISI cybertesting incident", 2026-10-23, an alignment write-up whose observed behaviours ground
the isolation rules above; the rules are this plugin's inferences, not the article's advice);
<https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/> ("Safely scaling multi-agent teams with Claude Fable
5.2", 2026-11-09, one sandbox per agent, gateway identity, per-call classifier gate with human review, offline monitor; no Agent
SDK mention); <https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents> ("The enterprise guide to
securing coding agents", 2026-11-23, same-domain allowlists, DNS, leaked tokens, least agency). The list of what still loaded
under `setting_sources=[]` was measured by this plugin on 2026-09-30.
Re-read 2026-11-28 against claude-agent-sdk 0.2.189 / Claude Code 2.1.332 docs.