# Host readiness

Observed on the originating Mac on 2026-12-16 (`~/Documents/Agents/bin/preflight`, exit 0 with 5 warnings).

## Captured configuration

| Item | State |
|---|---|
| DSH | Desktop `0.3.0-rc.2`, macOS arm64 |
| Profiles captured | `desktop` (active composition) and `web` (shipped default) |
| Plugins | three third-party npm bundles; no personal bundles; no MCP rows |
| Global instruction files | `~/.agents/AGENTS.md` and `~/.agents/RULES.md` are absent. Reference copies under `harness/instructions/` are not deployed |
| Helper workspace | `~/Documents/Agents` exists (`0700` layout), with the 10 tracked helpers plus an extra nonstandard `dsh-set-9router-key.py` |
| Locks | `bin/` and the 10 standard helpers carry `chflags uchg`; the extra helper was not listed in the existing `state/provision.json` |
| Skill packs | 3 pinned packs at the expected commits; 43 selected links verified against `~/Documents/Agents/tools/skill-packs` |

The extra `dsh-set-9router-key.py` utility is archived at `agents/extras/` in this repo, not installed by the provisioner. It is not referenced by the captured profile, lacks a shebang, and targets an older block-style `refs:` layout; the live credential store currently uses an inline `refs: {OPENCODE_API_KEY: ...}` mapping. Do not run it against the live store without reviewing and updating it first.

## Preflight warnings (host-level, not repo drift)

1. `newton` SSH multiplexing not configured (it was expected to be optional/host-specific).
2. `gitleaks` missing, so pre-commit secret scanning cannot run.
3. Global `core.hooksPath` unset.
4. Retention LaunchAgent not installed.
5. An unlocked agent Markdown file exists at `~/.omp/agent/AGENTS.md`.

The helper workspace PATH is already wired on this host. Shell `PATH`, SSH configuration and LaunchAgents are deliberately outside this repository's automated provisioning.

## Credentials

`~/.dsh/.credentials.yaml` (mode `0600`) contains stored reference names including `OPENCODE_API_KEY`, which matches the desktop profile's `apiKeyEnv`. Values are never captured.

## Reference rules

[`harness/instructions/AGENTS.md`](../harness/instructions/AGENTS.md) and [`harness/instructions/RULES.md`](../harness/instructions/RULES.md) are retained as reference copies of the previous global operating manual, with paths updated to `~/Documents/Agents`. They are not auto-loaded on this host and `bin/dsh apply` does not link them. If you choose to deploy them later, add explicit symlink artifacts to `harness/manifest.json` and review the stale/overlapping guidance first.
