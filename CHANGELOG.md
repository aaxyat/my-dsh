# Changelog

All notable user-visible changes to this personal harness configuration repository.

## [Unreleased]

### Published — npm `dsh-secret-input@2.0.0` (2026-12-17)

- Published the standalone plugin to npm as [`dsh-secret-input@2.0.0`](https://www.npmjs.com/package/dsh-secret-input) under the `aaxyat` account with MIT license, repository metadata, 13 tarball files (27.6 kB packed / 98.1 kB unpacked), and no test or profile files. Verified registry metadata (`latest: 2.0.0`, shasum `605196a5f8b3bdbc3b90978c9eb4d8522d5c561c`) after npm's asynchronous ingestion created and then superseded the `0.0.0-stage` placeholder.

### Changed — secure input v2: compact one-dialog, one-time default, optional 10-minute remember (2026-12-17)

- Redesigned [`@local/secure-input`](harness/plugins/secure-input/README.md) to `2.0.0`. The agent now calls `http` or `run` directly; one compact modal collects the secret and executes the requested action immediately. The old separate `request` step was removed.
- **Send once is the default:** submitting performs the HTTP header send or command once and overwrites the submitted Host-memory buffer in a `finally` path; no lease is stored. An unchecked-by-default **Remember for 10 minutes** checkbox opts into the Session-scoped zeroable Host-memory lease, with the button changing to **Send & remember** / **Run & remember**. Entering a new value under an already-remembered name replaces and zeroes the old lease; cancelling a pending dialog does not clear existing leases.
- Dialog is now a smaller modal with a requester/kind subline, two-line reason preview, short action preview, masked field, checkbox and collapsed **Details** disclosure (full reason, URL/method/header/origins or command/cwd/timeout/exposures, warnings). Remembered command reuse skips the input dialog and shows only a compact **Approve command** card; remembered HTTP reuse within approved origins needs no dialog.
- Rewrote host tests for v2: 10/10 pass, covering one-time HTTP deletion, opt-in remembered HTTP reuse/origin binding/redirect refusal/redaction, one-time env/file/stdin command runs, temp cleanup reporting, timeout, remembered approval + cancel/expiry + lease-capped deadlines, session isolation, buffer zeroing and route/tool wiring.
- Live-verified on DSH desktop after reload: one-time run returned `remembered:false` with redacted output and status showed no stored secrets; checkbox-toggled run returned `remembered:true` with 10-minute expiry; remembered reuse showed a compact approval-only card and redacted output; `forget` returned `remaining:0`. Docs, manifest/registry, ADR, README/SETUP/HANDOFF updated; changes remain uncommitted.

### Added — secure input personal plugin v1 and live drift capture (2026-12-17, v1 flow superseded above)

- Added the personal [`@local/secure-input`](harness/plugins/secure-input/README.md) bundle under `harness/plugins/secure-input/`: one `secure_input` Host tool, four owner-authenticated exact Fetch routes, a frame-wide masked `shell.overlay` dialog with en/zh copy and a plugin icon, and Node built-in tests.
- Secrets are entered only through the masked dialog, held as zeroable Host-memory buffers for 10 minutes, bound to the requesting Session, and returned to the agent only as receipts/status. HTTP use is limited to origins shown and approved at entry; host-run commands use env, owner-only temporary files or stdin and require an explicit approval dialog per run; returned output is exact-value redacted and capped.
- Added [`docs/secure-input.md`](docs/secure-input.md) and [ADR 0005](docs/decisions/0005-secure-input-broker.md), and updated architecture, layout, secrets, README, SETUP and HANDOFF documentation. Verified 11/11 host tests, live `plugin_manager` installation (`application: applied`, no warnings), live tool and overlay registration, masked dummy entry, command approval + redaction and forget cleanup.
- Post-review hardening: corrected dialog/README/metadata claims about transient copies and approved-process access; documented best-effort temp cleanup and added `tempFileCleanup` reporting; capped approval lifetime at the earliest referenced lease and revalidated on approve; added requesting-session label and queued-request count; displayed the human label; exact timeout formatting and focus restoration. A user-facing lease revocation panel remains future work.
- Captured the already-live `dsh-theme@1.0.1` bundle and `web` search-provider patch in the desktop profile, manifest/registry and inventory. Fixed `doctor` to report local `link:` dependencies as `ok` instead of comparing their package version to the `link:` specifier.
- Known boundary: the plugin prevents accidental model exposure, not access by a hostile same-OS-user process; the captured local link dependency is machine-local. Live skill-pack link ownership drifted outside this change and was not modified.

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
