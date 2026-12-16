# Changelog

All notable user-visible changes to this personal harness configuration repository.

## [Unreleased]

### Added — fresh bootstrap from the live machine (2026-12-16)

- Rebuilt the repository from scratch as a portable capture of the live DSH `0.3.0-rc.2` setup after intentionally resetting the previous repository history.
- Captured the `desktop` profile byte-for-byte: `cordis.patch.yml`, `package.json`, `pnpm-workspace.yaml` and `pnpm-lock.yaml`, including the OpenCode Go provider/account name reference, default model, permission presets, CUA, plugin market, free-search and compaction-manager pipeline settings.
- Captured the shipped default `web` profile files for completeness.
- Recorded the three installed npm plugins at exact versions — `dsh-compaction-manager@0.4.0`, `dsh-free-search@1.2.2`, `dsh-opencode-go@0.6.3` — in `harness/manifest.json` and `harness/plugins/registry.yaml`, without vendoring them.
- Captured three personal skills (`affinity-design`, `orca-cli`, `orca-computer-use`) and the three pinned third-party skill packs (43 selected skills total). Live personal skill directories were backed up under `~/.dsh/backups/my-dsh-20261216T044202Z/` and replaced by symlinks into the repo.
- Captured the 10-helper `~/Documents/Agents` workspace source plus `README.md`, and archived the nonstandard extra utility `dsh-set-9router-key.py` under `agents/extras/` as reference-only.
- Kept the previous global rule manual as clearly marked reference copies under `harness/instructions/` with paths updated to `~/Documents/Agents`; they are not deployed or auto-loaded.
- Added stdlib-only tooling: `./bin/dsh check|capture|apply|doctor|skills|link` and `tools/provision_agents.py`, with a new manifest format supporting multiple profiles, npm plugin pins and a frozen lockfile install.
- Added a refreshed `SETUP.md`, `README.md`, `AGENTS.md`, architecture/workflow/secrets/troubleshooting/host-readiness docs, ADRs 0001–0004 and generated `machine/inventory.json` (credential reference names only).
- Verified a clean replication into a temporary `HOME`: provisioning, `apply --with-plugins` (cloned all three packs and installed all three npm plugins), and `doctor`.

### Removed

- The previous snapshot's personal bundles (`btw`, `pinned-workspaces`, MCP configuration bundles), external MCP servers and 0.2.2-era instructions were not carried into this fresh repo because they are not present in the live `0.3.0-rc.2` profiles. The previous snapshot's GitHub `main` was intentionally replaced with this fresh history on 2026-12-16 with the owner's approval.
