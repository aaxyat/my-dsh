# SETUP

Replicate this DeepSeek Harness setup on a fresh macOS machine.

**If you are an AI agent doing a replication task: follow this file top to bottom.** It is the self-contained runbook; everything needed is here.

## 1. Facts

| Fact | Value |
|---|---|
| Source of truth | This repository. Live files under `~/.dsh`, `~/.agents` and `~/Documents/Agents` are deployment targets. |
| Captured DSH | DeepSeek Harness Desktop `0.3.0-rc.2`, macOS arm64, profiles `desktop` (primary) and `web` (shipped default). |
| Captured plugins | npm: `dsh-compaction-manager@0.4.0`, `dsh-free-search@1.2.2`, `dsh-opencode-go@0.6.3`, `dsh-theme@1.0.1`; personal link: `@local/secure-input@2.0.0` from `harness/plugins/secure-input/` (desktop profile only). |
| Captured skills | Personal: `affinity-design`, `orca-cli`, `orca-computer-use`. Pinned packs: `mattpocock` (20), `anthropic` (7), `cursor` (16) = 43 linked skills. |
| MCP servers | None configured. |
| Helper workspace | `~/Documents/Agents`, 10 helpers from `agents/bin/`, provisioned by `tools/provision_agents.py`. |
| Global rule copies | `harness/instructions/` are reference only; not linked into `~/.agents` and not auto-loaded. |
| Credential referenced by profile | `OPENCODE_API_KEY` (account `Main`, `apiKeyEnv`). Actual value is never in this repo. |
| CLI | `./bin/dsh` → `tools/dshctl.py`, Python 3 standard library only. |
| Plugin install | `pnpm install --frozen-lockfile` in each profile declaring dependencies, run by `apply --with-plugins`. |
| Tested toolchain | Python `3.15.2`, Node `v26.15.0`, pnpm `12.25.1`, git; DSH bundles/pnpm runtimes under `~/.dsh/dsh-runtimes` are also auto-detected if present. |
| Credentials/state excluded | `~/.dsh/.credentials.yaml` values, `sessions/`, `storages/`, `cache/`, `node_modules/`, `.plugin-manager/`, generated `cordis.yml`, and all mutable workspace data/tools. |

## 2. Prerequisites on the target Mac

- DeepSeek Harness Desktop `0.3.0-rc.2` installed at `/Applications/DeepSeek Harness.app` (or set `DSH_APP`).
- `python3`, `git`, Node.js and `pnpm` available on `PATH`. If pnpm is elsewhere, set `DSHCTL_PNPM` to its command.
- Network access to GitHub (skill pack clones) and the npm registry on first apply.
- Git credentials for GitHub (only needed when pushing changes back to the repository).

## 3. Steps

### 3.1 Install the app and create profiles

Install DeepSeek Harness Desktop `0.3.0-rc.2`, launch it once so `~/.dsh/profiles/desktop` exists, then quit it. The shipped app may create default profile files whose content differs from this captured setup; that is expected.

### 3.2 Clone this repository

```sh
git clone https://github.com/aaxyat/my-dsh.git ~/Documents/Projects/my-dsh
cd ~/Documents/Projects/my-dsh
```

The fresh `main` branch is published on GitHub. The previous 0.2.2-era history was intentionally replaced and is not part of the current repository.

### 3.3 Provision the helper workspace

```sh
python3 tools/provision_agents.py --dry-run
python3 tools/provision_agents.py
```

Expected: `layout 9 directories at 0700`, `files 10 installed`, `record .../state/provision.json`, and on macOS a `chflags uchg` lock on `bin/` and its helpers. Idempotent. A conflict means installed helpers/README differ from `agents/`; review the diff and only then use `--force`.

### 3.4 Preview and deploy the DSH setup

```sh
./bin/dsh doctor
./bin/dsh apply --dry-run
./bin/dsh apply --with-plugins
```

What `apply --with-plugins` does:

1. Copies the captured desktop and web profile files into `~/.dsh/profiles/`. Creates a missing generated `cordis.yml` skeleton for each profile.
2. Links the three personal skills into `~/.agents/skills/`.
3. Clones/checks out the three pinned skill packs into `~/Documents/Agents/tools/skill-packs/` and links their 43 selected skills into `~/.agents/skills/`. Existing links owned by other tools are left alone; collisions are refused.
4. Runs `pnpm install --frozen-lockfile` in the desktop profile to install the four npm plugins at the exact lockfile versions and the `@local/secure-input` link dependency.

The captured `@local/secure-input` dependency is a `link:` to the originating Mac's absolute checkout path. If the target checkout is at a different path or username, reinstall the local bundle from `harness/plugins/secure-input/` with DSH's plugin manager (Plugins > Add plugin) and capture the resulting profile, rather than relying on the captured absolute link. The plugin's runtime behavior and tests do not depend on that path.

On a freshly launched app, the stock preference/package files may differ from the captured ones. `apply` reports those as `CONFLICT`. Read `./bin/dsh apply --dry-run`; if the differing files are just the fresh-install defaults, run `./bin/dsh apply --force --with-plugins`. `--force` first backs up replaced files under `~/.dsh/backups/my-dsh-<timestamp>/`. On a machine already matching this repo, no conflict appears and `applied: 0 change(s)` is expected.

Expected success: zero conflicts and zero plugin installation failures, ending with `applied: N change(s)`.

### 3.5 Restore the credential

Never write the key into this repository. Either:

- Open DSH and add the OpenCode Go API key under the provider/account settings so DSH stores the `OPENCODE_API_KEY` reference itself, or
- Ensure `OPENCODE_API_KEY` is present in the environment that launches DSH (for example via your shell/keychain setup, not a committed file).

The desktop patch refers to it only as `apiKeyEnv: OPENCODE_API_KEY` for account `Main`. Search works keylessly with `dsh-free-search` without any additional keys.

### 3.6 Restart and verify

Quit DSH completely and reopen it so plugins load. Then run:

```sh
./bin/dsh doctor
./bin/dsh skills status
~/Documents/Agents/bin/preflight
```

Expected from `doctor`: version `0.3.0-rc.2`, all seven captured profile files `in sync`, four desktop npm plugins reported `ok`, `@local/secure-input` reported `ok` as a local link, `43 linked, 0 stale, 0 missing`, workspace helpers installed, credential store present with `OPENCODE_API_KEY`. The earlier temporary-HOME smoke test predates the personal bundle; the current linked bundle was installed and exercised live on the originating Mac. If another tool has since replaced the skill-pack links, `doctor` reports that host drift without touching those links. `preflight` may report host-level warnings (SSH multiplexing, gitleaks/hooks, retention LaunchAgent, workspace PATH, unlocked agent Markdown); see `docs/host-readiness.md`.

Optional offline checks:

```sh
./bin/dsh apply --dry-run
./bin/dsh skills status
./bin/dsh check
```

After apply on a fresh machine, `apply --dry-run` should report `0 change(s) would be made`; `./bin/dsh check` validates the repository itself.

## 4. When something fails

| Symptom | Action |
|---|---|
| `pnpm not found` | Install Node.js + pnpm, or set `DSHCTL_PNPM` to the pnpm command. |
| `pnpm install --frozen-lockfile` fails | The repo `package.json` and `pnpm-lock.yaml` disagree or registry access failed. Do not hand-edit the lockfile; fix network or recapture from a known-good machine. |
| `apply` reports conflicts | Read the diff/dry-run output. Use `--force` only after confirming the repo files should replace the live ones; a backup is created. |
| `skills sync` fails on fetch | Check network/GitHub access. Use `./bin/dsh skills status`; existing clones at the pins can be used with `./bin/dsh skills sync --offline`. |
| `skills sync` reports a collision | Another real file/directory or foreign symlink already uses that skill name. Nothing is overwritten; resolve it manually. |
| A plugin is missing or settings do not appear | Confirm `apply --with-plugins` succeeded, the package is in `dsh.profile.bundles`, and DSH was fully restarted. Run `./bin/dsh doctor`. |
| `preflight` fails on layout/lock | Re-run `python3 tools/provision_agents.py`; use `--force` only after reviewing differing local edits. `--no-lock` was not used in real provisioning. |
| A setting in the app was changed later | Run `./bin/dsh capture`, review `git diff`, run `./bin/dsh check`, commit. |

## 5. Daily loop on a configured machine

```sh
./bin/dsh capture     # app changed something -> repo
./bin/dsh apply       # repo changed -> live (add --with-plugins if deps changed)
./bin/dsh doctor      # compare live health against repo
./bin/dsh check       # validate repo before commit
```

Keep this file true: if a path, version, command or setup fact changes, update SETUP.md in the same commit. Do not let it grow into a status log; status lives in `HANDOFF.md`.
