# Workflow

## Change lifecycle

| Situation | Action |
|---|---|
| Setting changed in the DSH app / plugin installed via UI | `./bin/dsh capture`, inspect `git diff`, run `./bin/dsh check`, commit |
| Edit profile patch or lockfile in repo | `./bin/dsh apply --dry-run`, then `./bin/dsh apply` (add `--with-plugins` when dependencies changed), then `./bin/dsh doctor` |
| Live profile differs and you did not expect it | Stop. Compare `./bin/dsh capture --dry-run` and `git diff`; apply refuses to overwrite differing files without `--force` |
| Add or update personal skill | Add under `harness/skills/<name>/SKILL.md`, run `./bin/dsh check`, then `./bin/dsh link` (use `--force` only after reviewing conflicts; it backs up what it replaces) |
| Update a pinned third-party pack | Edit `harness/skills/packs.json` with a reviewed full commit SHA and selection, run `./bin/dsh skills sync`, then `./bin/dsh skills status` |
| Change helper scripts | Edit `agents/bin/*`, run `./bin/dsh check`, test, then `python3 tools/provision_agents.py --dry-run` and `--force` to install/unlock/relock |
| Add MCP server | Add the row to the profile patch (or a bundle), record it in `harness/mcp/servers.yaml`, restart DSH and verify the tool catalog |

## Commands and guarantees

### `./bin/dsh check`

Offline repository validation. It checks manifest structure, captured profile JSON/YAML hygiene, plugin pins against `package.json`/bundles, skill front matter, Markdown relative links, secret patterns, required docs and inventory timestamps. It must finish with zero errors.

### `./bin/dsh capture`

Whitelisted live-to-repo copy for declared `copy` artifacts plus regeneration of `machine/inventory.json`. It does not follow arbitrary files, does not copy `node_modules`, `cordis.yml`, sessions, storages, caches or credentials. Use `--dry-run` to see what would change.

### `./bin/dsh apply`

Repo-to-machine deployment:

1. Copies declared profile files. Identical files are left alone. Differing regular files are reported as conflicts unless `--force` is given, in which case the existing file is backed up under `~/.dsh/backups/my-dsh-<timestamp>/` before replacement.
2. Creates missing generated `cordis.yml` skeletons; an existing one is left to DSH.
3. Links personal skills from `harness/skills/` into `~/.agents/skills/`. Conflicts require `--force`, which backs up existing files/directories first. `--no-link` skips this and skill packs.
4. Syncs pinned skill packs unless `--no-packs`. Pack clones live at `~/Documents/Agents/tools/skill-packs/<pack>`; only links owned by this sync are pruned.
5. With `--with-plugins`, runs `pnpm install --frozen-lockfile` in every captured profile that declares dependencies. Requires Node.js and pnpm on `PATH` (or `DSHCTL_PNPM`).

### `./bin/dsh doctor`

Read-only health report. Prints warnings for missing/drifted files, absent or wrong-version plugins, outdated pack links, missing helper workspace files or missing credential store. `doctor` exits 0 even with warnings; read the output.

### `./bin/dsh skills sync|status`

`status` reports each pinned pack's checkout commit and selected/linked/stale/missing skills without touching the network. `sync` fetches missing pinned commits (or uses `--offline` existing clones), refuses collisions, and links only skills listed in `harness/skills/packs.json`.

## Conventions

- UTF-8, LF, two-space indent for YAML/JSON, final newline.
- POSIX `sh` wrappers; Python 3 standard library only for logic.
- Markdown relative links must resolve; one H1 per file; no emoji headers.
- Conventional Commits (`feat`, `fix`, `docs`, `chore`, `refactor`, `test`), imperative subject at most 72 characters. Commit only when asked or as part of an explicitly requested bootstrap.
