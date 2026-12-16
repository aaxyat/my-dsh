# AGENTS.md — working rules for `my-dsh`

This file is loaded by DeepSeek Harness whenever the working directory is inside this repository. It governs work on this repo itself; the archived general manual in [`harness/instructions/AGENTS.md`](harness/instructions/AGENTS.md) is not currently deployed or auto-loaded.

## 1. What this repository is

The canonical, portable source of truth for one person's DeepSeek Harness (DSH) setup:

- captured profile configuration in `harness/profile/<profile>/` (`desktop` and `web`)
- pinned third-party npm plugins recorded in [`harness/plugins/registry.yaml`](harness/plugins/registry.yaml) and [`harness/manifest.json`](harness/manifest.json), never vendored
- personal skills in `harness/skills/<name>/` and pinned third-party skill packs in [`harness/skills/packs.json`](harness/skills/packs.json)
- MCP inventory in [`harness/mcp/servers.yaml`](harness/mcp/servers.yaml) (currently empty)
- helper workspace source in `agents/` with its provisioner `tools/provision_agents.py`
- capture/deploy/validation tooling in `bin/dsh` and `tools/dshctl.py`

It is not the DSH source tree and not an application. Do not add product code here.

## 2. Start every session with

1. Read [`HANDOFF.md`](HANDOFF.md) — current state, decisions, next actions.
2. Read [`docs/architecture.md`](docs/architecture.md) if touching configuration semantics.
3. Run `./bin/dsh check` and `git status --short --branch`.
4. Understand every pending change before editing or committing.

**Replication tasks:** read [`SETUP.md`](SETUP.md) instead of this list and follow it verbatim.

If `HANDOFF.md` and the code disagree, the code wins; fix `HANDOFF.md`.

## 3. Never commit a secret

- Live credentials live in `~/.dsh/.credentials.yaml` or the launching environment, never here.
- Config references keys by name only, e.g. `apiKeyEnv: OPENCODE_API_KEY`.
- `.env` and `.env.*` are ignored except `.env.example`, which holds empty names only.
- Never print credential values, OAuth/session state or full credential-store lines into tool output or commits. Only names/counts are safe.
- If you see a key-like string, stop and report it instead of committing.

Policy: [`docs/secrets.md`](docs/secrets.md).

## 4. Source-of-truth discipline

| Situation | Do this |
|---|---|
| Setting changed in the DSH app / plugin installed there | `./bin/dsh capture`, review `git diff`, `./bin/dsh check`, commit |
| Repo profile file edited | `./bin/dsh apply --dry-run`, `./bin/dsh apply` (add `--with-plugins` when deps changed), `./bin/dsh doctor` |
| Live file differs and you are unsure | Stop. Show the difference. Do not guess or blindly `--force`. |
| Adding/changing a deployed artifact | Update `harness/manifest.json` first, then implement and document |
| Personal skill edited | Live edits flow through the symlink; new/changed skills: `./bin/dsh link` (conflicts require review + `--force`, which backs up) |
| Pinned skill pack updated | Review upstream, edit `harness/skills/packs.json` (full commit SHA + selection), `./bin/dsh skills sync`, `status` |
| Helper script changed | Edit `agents/bin/*`, test, `python3 tools/provision_agents.py --dry-run`, then `--force` to replace differing installed files after unlocking; review the diff first because it replaces rather than backs up |

`apply` refuses to overwrite differing live files without `--force`. Treat that as a design signal, not an obstacle.

## 5. Placement

- Captured DSH profile files → `harness/profile/<profile>/`
- Third-party npm plugin → pin in profile `package.json` + `pnpm-lock.yaml`, record in `harness/plugins/registry.yaml` and manifest `plugins`; do not vendor
- Personal bundle → `harness/plugins/<name>/` (none currently)
- Personal skill → `harness/skills/<kebab-name>/SKILL.md` (+ optional `references/`, `scripts/`)
- Pinned skills → `harness/skills/packs.json` only, no vendoring
- MCP server → profile patch row + `harness/mcp/servers.yaml`
- Helper workspace → `agents/`; optional non-provisioned utilities → `agents/extras/` with explanation
- Deployed artifacts inventory → `harness/manifest.json`
- Generated snapshot → `machine/inventory.json` only via `./bin/dsh capture`
- Structural decisions → `docs/decisions/NNNN-*.md`
- Status → `HANDOFF.md` only; do not create new status files

If something does not fit, propose a location in `HANDOFF.md` before adding a new top-level directory.

## 6. Conventions

- POSIX `sh` wrappers, Python 3 stdlib only for logic; no third-party Python packages.
- UTF-8, LF, two-space YAML/JSON indent, final newline; `.editorconfig` records this.
- kebab-case for skill/plugin dirs; canonical names `AGENTS.md`, `HANDOFF.md`, `README.md`, `SETUP.md`, `CHANGELOG.md`.
- Markdown: relative links, one H1, no emoji headers; every internal link must resolve (`check` verifies).
- Commits: Conventional Commits, imperative subject ≤ 72 chars, one logical change per commit. Do not commit/push unless the user asked.
- Hooks/history: never rewrite published history or force-push without explicit owner confirmation.

## 7. Verification before saying done

For every change:

```sh
./bin/dsh check
```

When deployment or live machine is affected:

```sh
./bin/dsh apply --dry-run
./bin/dsh doctor
```

Also exercise behavior you changed (for example, test `apply --with-plugins` in a temporary `HOME` rather than mutating the live machine when validating scripting changes). Report observed results, not expected ones. `check` must pass with zero errors. Do not weaken a check to silence a failure.

## 8. Documentation duties

Consequential changes update in the same commit:

1. `HANDOFF.md` — state, next actions, session log.
2. `CHANGELOG.md` under `## [Unreleased]`.
3. Relevant `docs/` page or ADR.
4. `harness/manifest.json` if artifacts/plugins changed.
5. [`SETUP.md`](SETUP.md) if any setup path, command, version or fact changed.

## 9. Destructive actions

Require explicit confirmation from the user before:

- `git push --force`, history rewrite, branch deletion, changing repository visibility/ownership
- deleting or rewriting `~/.dsh` credentials, sessions, storages or profiles in a way that loses data
- deleting or overwriting files under `~/Documents/Agents/data`, `state`, `logs` or existing skill trees that belong to other tools
- installing a new plugin that executes host code outside the workspace sandbox

Routine reversible repo edits, `check`, committing locally when asked, and dry-runs do not need confirmation. On this machine a soft-delete `rm` shim may be first on `PATH`; use Python/safe tooling for repo scripts and follow the user's workspace rules for manual deletions.

## 10. Ambiguity

Ask one focused question with a recommended default. Do not invent user preferences, model providers, plugins or MCP servers. For small reversible choices take the conservative option and record it in `HANDOFF.md`.
