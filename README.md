# my-dsh

Personal, portable source of truth for my [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (DSH) setup. It captures the live profile configuration, installed plugins, skills, credentials references and helper workspace so the setup can be reviewed, rebuilt and replicated on another Mac.

This repository is configuration and small harness tooling, not the DSH application itself.

## Current snapshot (2026-12-17)

| Surface | Captured state |
|---|---|
| DSH | `0.3.0-rc.2` on macOS (arm64) |
| Profiles | `desktop` (primary) and `web` (shipped default, no extra plugins) |
| Provider / default model | `dsh-opencode-go` / `deepseek-v4.1-flash`, reasoning effort `max` (see the captured patch for the live value) |
| Third-party plugins | `dsh-compaction-manager@0.4.0`, `dsh-free-search@1.2.2`, `dsh-opencode-go@0.6.3`, `dsh-theme@1.0.1` |
| Personal plugins / MCP servers | `@local/secure-input@2.0.0` (linked from `harness/plugins/secure-input/`); no MCP servers |
| Published artifacts | GitHub `aaxyat/dsh_secret_Input`; npm `dsh-secret-input@2.0.0` (MIT) |
| Credentials referenced by config | `OPENCODE_API_KEY` via `apiKeyEnv`; value stays outside this repo |
| Skill packs | 3 pinned packs, 43 linked third-party skills (`mattpocock`, `anthropic`, `cursor`) |
| Personal skills | 3 real directories captured: `affinity-design`, `orca-cli`, `orca-computer-use` |
| Shared skill tree | Other pre-existing OMP links in `~/.agents/skills` are intentionally not managed here |
| Helper workspace | `~/Documents/Agents`: 10 provisioned helpers from `agents/bin/`; one extra live utility archived under `agents/extras/` |
| Global instruction files | Reference copies under `harness/instructions/`; not currently linked into `~/.agents` |

## Principles

1. **Repository is the source of truth.** Live files under `~/.dsh`, `~/.agents` and `~/Documents/Agents` are deployment targets. Differences are resolved deliberately with `capture` or `apply`/`doctor`.
2. **No secrets, ever.** `~/.dsh/.credentials.yaml`, API keys, OAuth/session data, caches and conversation history never enter Git.
3. **Everything deployed is declared.** `harness/manifest.json` lists each copied profile file, plugin, skill pack and workspace source.
4. **Conservative deploys.** `apply` backs up files it replaces with `--force` and refuses to overwrite differing live files otherwise.
5. **Small portable tooling.** POSIX `sh` wrapper and Python 3 standard library only.

## Quick start on a new machine

See [SETUP.md](SETUP.md) for the complete one-file runbook. In short:

```sh
python3 tools/provision_agents.py --dry-run
python3 tools/provision_agents.py
./bin/dsh doctor
./bin/dsh apply --dry-run
./bin/dsh apply --with-plugins
```

Then restore `OPENCODE_API_KEY` in DSH's own credential store or environment and restart DSH.

## Daily loop

```sh
# Changed a setting in the DSH app or installed a plugin?
./bin/dsh capture          # live profile files -> harness/profile + inventory
./bin/dsh check            # validate repo (also runs in CI)
git diff
git add -A && git commit -m "chore(profile): ..."

# Edited the repo first?
./bin/dsh apply --dry-run
./bin/dsh apply --with-plugins
./bin/dsh doctor
```

## Commands

| Command | Purpose |
|---|---|
| `./bin/dsh check` | Validate manifest, captured profiles, plugin pins, skill packs, Markdown links, secrets and inventory freshness. Needs no live DSH state. |
| `./bin/dsh capture [--dry-run]` | Copy only whitelisted live profile files into `harness/profile/` and regenerate `machine/inventory.json`. Never copies credentials, sessions, caches or `node_modules`. |
| `./bin/dsh apply [--dry-run] [--force] [--with-plugins]` | Deploy captured profile files, create missing generated `cordis.yml` skeletons, sync pinned skill packs, and optionally install each profile's npm dependencies from its lockfile. |
| `./bin/dsh doctor` | Report DSH version, profile drift, installed plugin versions, skill-pack links, workspace helpers and credential-store health. |
| `./bin/dsh skills status` / `sync [--offline]` | Inspect or materialize the pinned skill packs into `~/Documents/Agents/tools/skill-packs` and link selected skills into `~/.agents/skills`. |
| `python3 tools/provision_agents.py [--dry-run] [--force]` | Provision/update the helper workspace at `~/Documents/Agents` without touching its data. |

`make check`, `make doctor`, `make capture`, `make apply`, `make apply-dry` and `make link` wrap the common commands.

## Layout

```
bin/dsh                     CLI entry point -> tools/dshctl.py
tools/dshctl.py             capture / apply / check / doctor / skills
tools/provision_agents.py   install helpers from agents/ into ~/Documents/Agents
agents/                     helper workspace source (scripts + README)
harness/manifest.json       declared captured artifacts and plugin pins
harness/profile/desktop/    exact cordis.patch.yml, package.json, lockfile, pnpm workspace
harness/profile/web/        exact default web profile files
harness/plugins/            third-party registry + personal secure-input bundle
harness/skills/             personal skills + pinned third-party packs.json
harness/mcp/servers.yaml    MCP server inventory (currently empty)
harness/instructions/       legacy global rule reference copies (currently not deployed)
machine/inventory.json      generated snapshot of the machine that produced this repo
docs/                       architecture, workflow, secrets, troubleshooting, ADRs
```

## Managed vs not managed

**Captured and reproducible:** desktop and web profile files, npm plugin versions and lockfiles, pinned third-party skill packs, personal skills, helper workspace scripts, manifest and tooling.

**Deliberately excluded:** DSH application binaries, `~/.dsh/.credentials.yaml` values, sessions, workspace storages, caches, `node_modules`, `.plugin-manager` logs, generated `cordis.yml`, and the large mutable contents of `~/Documents/Agents/data`, `tmp`, `logs`, `state` and `tools`.

## Documentation

- [SETUP.md](SETUP.md) — fresh-machine replication runbook
- [docs/architecture.md](docs/architecture.md) — how DSH loads profiles, plugins and skills
- [docs/workflow.md](docs/workflow.md) — change lifecycle and common recipes
- [docs/secrets.md](docs/secrets.md) — credential rules and rotation
- [docs/secure-input.md](docs/secure-input.md) — masked secret dialog, 10-minute leases and host-side use
- [docs/troubleshooting.md](docs/troubleshooting.md) — common failures
- [docs/host-readiness.md](docs/host-readiness.md) — current host notes and warnings
- [docs/decisions/README.md](docs/decisions/README.md) — architecture decisions
- [HANDOFF.md](HANDOFF.md) — current state and next actions
- [CHANGELOG.md](CHANGELOG.md) — user-visible history

## License

Personal configuration published for portability; no reuse license is granted for the repository configuration, except the MIT-licensed plugin under [`harness/plugins/secure-input/`](harness/plugins/secure-input/LICENSE).
