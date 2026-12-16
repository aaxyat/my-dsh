# HANDOFF

Living handoff for this repository. Read this first; update it last when the repository changes.

## Snapshot

| Field | Value |
|---|---|
| Status | Freshly bootstrapped from the live machine, validated, committed locally; fresh history not yet pushed |
| As of | 2026-12-16 (Asia/Katmandu) |
| Repository | local `main`, no remote configured; previous history remains at `github.com/aaxyat/my-dsh` (public) |
| DSH desktop | `0.3.0-rc.2` (darwin / arm64) |
| Profiles captured | `desktop` (primary), `web` (shipped default, no extra deps) |
| Third-party npm plugins | `dsh-compaction-manager@0.4.0`, `dsh-free-search@1.2.2`, `dsh-opencode-go@0.6.3` (desktop) |
| Personal plugins / MCP servers | none |
| Provider / account | `dsh-opencode-go`, account `Main`, `apiKeyEnv: OPENCODE_API_KEY`; value only in `~/.dsh/.credentials.yaml` |
| Default model | `deepseek-v4.1-flash`, reasoning effort `max` (captured from live; the running harness may change this in the app — recapture if so) |
| Personal skills | 3: `affinity-design`, `orca-cli`, `orca-computer-use` (now symlinks to this repo) |
| Third-party skill packs | 3 pinned: `mattpocock` 20, `anthropic` 7, `cursor` 16 = 43 linked, 0 stale, 0 missing |
| Shared skill tree | 136 pre-existing OMP symlinks and other unrelated entries in `~/.agents/skills` are untouched and not managed here |
| Global instructions | `~/.agents/AGENTS.md` / `RULES.md` absent live; old manual archived under `harness/instructions/` as reference only, not deployed |
| Helper workspace | `~/Documents/Agents`, 10 standard helpers + README provisioned from `agents/`; extra `agents/bin/dsh-set-9router-key.py` present live but archived at `agents/extras/`, not provisioned |

## What was verified

- `./bin/dsh check` — `OK: all checks passed` (3 personal skills, 3 packs / 43 third-party skills, 62 text files secret-scanned, 54 internal Markdown links).
- `./bin/dsh doctor` on live — exit 0, `OK` with zero warnings: all seven captured profile files in sync, three desktop plugins at pinned versions selected, 43 pack links healthy, workspace helpers match repo, credential store present with ref `OPENCODE_API_KEY`.
- `./bin/dsh apply --dry-run` on live — `0 change(s) would be made`.
- `./bin/dsh skills status` — 3 packs at pinned commits, 43 linked, 0 stale, 0 missing.
- `python3 tools/provision_agents.py --dry-run` on live — exits 0, no conflicts.
- `./bin/dsh link --force` — backed up the three real live skill directories to `~/.dsh/backups/my-dsh-20261216T044202Z/.agents/skills/` and replaced them with symlinks to `harness/skills/<name>`.
- **Clean-machine smoke test** in a temporary `HOME` (`/tmp/my-dsh-fresh.Asp0qA`, now disposable): `provision_agents.py --no-lock` created layout and 10 standard helpers + README; `./bin/dsh apply --with-plugins` cloned all three pinned packs (43 links), created both profiles, and installed all three npm plugins from the lockfile; `doctor` and `skills status` passed (only expected warning was absent credential store in the temp HOME).
- Secret scan: all tracked/untracked text files clean; only credential name `OPENCODE_API_KEY` is recorded.

## Decisions made during bootstrap

| # | Decision | Rationale |
|---|---|---|
| 1 | Capture live state, not stale 0.2.2-era docs | Live machine is DSH 0.3.0-rc.2 with only three npm plugins; old personal bundles/MCP servers are absent and were not resurrected. |
| 2 | Two profiles captured: `desktop` + `web` | Keeps backup of both live profiles; desktop is primary for app. |
| 3 | Third-party plugins pinned by exact npm version + lockfile, reinstalled with `pnpm install --frozen-lockfile` | Reproducible, small repo, no vendoring; requires Node/pnpm on target. |
| 4 | Personal skills copied into `harness/skills/` and symlinked live | Makes repo source of truth; identical content was verified before backup/replace. |
| 5 | Third-party skill packs never vendored; clones live under `~/Documents/Agents/tools/skill-packs` and only selected links managed | Preserves upstream licenses/history, avoids touching OMP-owned skills. |
| 6 | Extra utility `dsh-set-9router-key.py` archived, not provisioned | Not part of the 10-helper workspace contract, lacks shebang, is unreferenced by captured profile, and writes an older block-style `refs:` shape while live store uses inline `refs: {OPENCODE_API_KEY: ...}`. |
| 7 | Archived old global rules as reference only | Live has no symlinks; banner added and paths updated to `~/Documents/Agents`; not deployed by `apply`. |
| 8 | Repo kept local-only after reset | User chose to preserve GitHub as backup for the wipe. Publishing fresh history needs a separate force-push/history-replacement confirmation. |

## Open questions

1. **Publishing the fresh history.** GitHub `aaxyat/my-dsh` still holds the old 0.2.2-era snapshot at `71cda5e`. The new local `main` has no remote. Decide whether to replace the remote with this fresh history (force-push/history rewrite requires explicit confirmation) or keep the old snapshot published and use a different branch/repo.
2. **Legacy global rules.** Decide whether to modernize and deploy `harness/instructions/AGENTS.md` + `RULES.md` again, or leave them as archived reference only.
3. **Shared OMP skills.** 136 symlinks + other shared entries in `~/.agents/skills` point into `~/.local/share/agent-tools/skill-packs/omp` and predate this repo. Decide whether to capture their provenance in a separate managed pack later; this repo leaves them untouched.
4. **Nonstandard router-key helper.** Archived at `agents/extras/dsh-set-9router-key.py`; if still needed, update it to the current inline credential format and add a shebang before using.
5. **Workspace README issues.** `agents/README.md` is captured verbatim from live. It recommends `export PATH="~/Documents/Agents/bin:$PATH"` (tilde inside double quotes does not expand in POSIX shells) and refers to this directory as the source of truth; live PATH was already wired by another mechanism. Consider cleaning up both repo and live via `provision_agents.py --force`.

## Next actions

1. Review the initial commit (`git show --stat`) and decide on Open question 1 (publishing fresh history).
2. After any later settings/plugin change in the DSH app, run `./bin/dsh capture`, inspect `git diff`, run `./bin/dsh check`, commit.
3. Restart DSH once if desired to confirm the three linked personal skills still load from their new symlink paths; `skills status` and live skill catalog already resolve them.
4. If modernizing, fix the workspace README wording/link issues and the archived router-key helper, then re-provision/test.

## Known gaps

- Repository `main` has no remote; GitHub still has old snapshot until owner approves publishing.
- Live `~/Documents/Agents/bin` contains 11 files but `state/provision.json` records only the 10 standard helpers (created before the extra script was added). `provision_agents.py --dry-run` reports no conflict because it only tracks `agents/bin`.
- `agents/README.md` captured from live has the tilde-quoting PATH caveat and stale wording noted above.
- `docs/host-readiness.md` lists 5 host-level `preflight` warnings (SSH multiplexing for newton, gitleaks absent, global hooks unset, retention LaunchAgent missing, unlocked `~/.omp/agent/AGENTS.md`); these are outside DSH repo management.
- `doctor` exits 0 even when it reports warnings; read its output.
- `pnpm install` was exercised in the temp-HOME smoke test using the host's existing pnpm store; a completely off-network fresh install was not tested (network is required for npm and pack clones on first apply).
- Old legacy instructions contain stale references to the old 0.2.2 setup in details beyond the path replacement; they are reference-only for that reason.
- The running DSH app may rewrite `cordis.patch.yml` (for example when switching models during a session). Recapture immediately before committing if the app was used after the last capture.

## Session log

| Date | Session | Outcome |
|---|---|---|
| 2026-12-16 | Reset (earlier turn) | Removed all 156 tracked files and local history, initialized empty `main`, left GitHub snapshot `71cda5e` and live setup intact. |
| 2026-12-16 | Fresh bootstrap | Inventoried live DSH 0.3.0-rc.2, captured desktop + web profiles, 3 npm plugin pins + lockfile, 3 personal skills, 3 pinned skill packs, 10-helper workspace + archived extra utility, refreshed docs/manifest/inventory. Linked personal skills live after backup. Tested clean apply in temp HOME. Committed locally; remote untouched. |
