# HANDOFF

Living handoff for this repository. Read this first; update it last when the repository changes.

## Snapshot

| Field | Value |
|---|---|
| Status | Bootstrapped setup plus personal `secure-input@2.0.0` built, installed, live-verified, documented, published to GitHub + npm, and committed locally on `main` (not pushed) |
| As of | 2026-12-17 (Asia/Katmandu) |
| Repository | local `main` tracking `origin/main` at `github.com/aaxyat/my-dsh` (public) |
| DSH desktop | `0.3.0-rc.2` (darwin / arm64) |
| Profiles captured | `desktop` (primary), `web` (shipped default, no extra deps) |
| Third-party npm plugins | `dsh-compaction-manager@0.4.0`, `dsh-free-search@1.2.2`, `dsh-opencode-go@0.6.3`, `dsh-theme@1.0.1` (desktop) |
| Personal plugins / MCP servers | `@local/secure-input@2.0.0` linked from `harness/plugins/secure-input/` in desktop; no MCP servers |
| Published personal plugin repo | `https://github.com/aaxyat/dsh_secret_Input` (public, `main` at `646e662`), standalone source matching `@local/secure-input@2.0.0` |
| Published npm package | `dsh-secret-input@2.0.0` (latest) at `https://www.npmjs.com/package/dsh-secret-input`; MIT license; shasum `605196a5f8b3bdbc3b90978c9eb4d8522d5c561c`; 13 tarball files |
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
- `node --test --test-timeout=15000 harness/plugins/secure-input/test/*.test.mjs` — 10/10 tests pass on v2, covering one-time HTTP send + deletion, opt-in remembered HTTP reuse/origin binding/redirect refusal/redaction, one-time env/file/stdin runs, temp-file cleanup reporting, timeout, remembered command approval + cancel/expiry + lease-capped deadlines, session isolation, buffer zeroing, cancel/abort/expiry, reserved env rejection, invalid/secrets-free receipts, requester label/queue count and DSH route/tool wiring.
- `plugin_manager install_bundle` installed `@local/secure-input@1.0.0` with zero warnings; v2 files reloaded via `plugin_manager set_plugin include:secure-input enabled true` (`application: applied`). Live Host tool inspection exposed `secure_input`; live Client slot inspection showed the active `secure-input` occupant in `shell.overlay`.
- Live desktop UX exercise v1 (before redesign): a subagent requested a dummy API key via `secure_input`; masked dialog accepted and hid it, tool returned only a stored receipt, command approval produced `redacted=[secret:live_demo_key]` with exit 0, and `forget` cleared it. Read-only UX review drove copy/expiry/requester/label/focus fixes.
- Live desktop UX exercise v2 (2026-12-17):
  - One-time default: compact dialog showed label, requester, action preview, masked input, unchecked **Remember for 10 minutes**, collapsed **Details**; clicking **Run once** returned `remembered:false`, `stdout:"once=[secret:live_once_key]"`, exit 0, and the following `status` returned `{"secrets":[]}` (value deleted).
  - Remember opt-in: second compact dialog accepted a dummy password; keyboard toggled the checkbox (button changed to **Run & remember**), submit returned `remembered:true` with a 10-minute `rememberedLeaseExpiresAt` and redacted stdout. A second `run` with the same name opened only a compact **Approve command** dialog (no input/checkbox); **Run once** returned `remembered:true`, `stdout:"reuse=[secret:live_remembered_key]"`, exit 0. `forget` returned `{"removed":["live_remembered_key"],"remaining":0}` and `status` returned `{"secrets":[]}`.
- `./bin/dsh capture` refreshed desktop profile files after install. It also captured the already-live `dsh-theme@1.0.1` bundle and the live `web` search provider patch (`fetchProvider: fs-quality-fetch`, `searchProvider: ddg`); both are now recorded in manifest/registry/inventory.

## Decisions made

| # | Decision | Rationale |
|---|---|---|
| 1 | Capture live state, not stale 0.2.2-era docs | Live machine is DSH 0.3.0-rc.2 with only three npm plugins; old personal bundles/MCP servers are absent and were not resurrected. |
| 2 | Two profiles captured: `desktop` + `web` | Keeps backup of both live profiles; desktop is primary for app. |
| 3 | Third-party plugins pinned by exact npm version + lockfile, reinstalled with `pnpm install --frozen-lockfile` | Reproducible, small repo, no vendoring; requires Node/pnpm on target. |
| 4 | Personal skills copied into `harness/skills/` and symlinked live | Makes repo source of truth; identical content was verified before backup/replace. |
| 5 | Third-party skill packs never vendored; clones live under `~/Documents/Agents/tools/skill-packs` and only selected links managed | Preserves upstream licenses/history, avoids touching OMP-owned skills. |
| 6 | Extra utility `dsh-set-9router-key.py` archived, not provisioned | Not part of the 10-helper workspace contract, lacks shebang, is unreferenced by captured profile, and writes an older block-style `refs:` shape while live store uses inline `refs: {OPENCODE_API_KEY: ...}`. |
| 7 | Archived old global rules as reference only | Live has no symlinks; banner added and paths updated to `~/Documents/Agents`; not deployed by `apply`. |
| 8 | Fresh history replaces the old GitHub `main` | The reset was local-only at first to preserve the GitHub backup. The owner then approved creating docs and pushing to GitHub; the fresh root history replaced the old 0.2.2-era `main` after a final clean check. |
| 9 | `@local/secure-input` is an ephemeral Host-memory broker, not a persistent vault | The user asked for masked input for API keys, passwords and private keys, then asked for a less intrusive one-dialog flow with one-time send + delete as default and 10 minutes as an opt-in checkbox. The Host performs the requested HTTP/command once and overwrites the submitted buffer; an unchecked-by-default checkbox remembers a zeroable Host buffer for 10 minutes, scoped to the Session. Remembered HTTP use is origin-bound; remembered command use still needs approval per run; output is exact-value redacted and capped. No disk/config/browser-storage persistence. Full rationale and limits: [ADR 0005](docs/decisions/0005-secure-input-broker.md). |
| 10 | `secure-input` is a personal `link:` bundle under `harness/plugins/secure-input/` | Follows the repo's placement rule for personal bundles and DSH's `install_bundle` path for local packages. The desktop profile link is machine-local because the plugin manager records an absolute path. |
| 11 | Capture the live drift alongside the new plugin | Live already had `dsh-theme@1.0.1` and a `web` search-provider patch before this task. `capture` refreshed them with the new plugin so repo and live profile files are in sync; they are now recorded in manifest/registry/inventory. |

## Open questions

1. **Legacy global rules.** Decide whether to modernize and deploy `harness/instructions/AGENTS.md` + `RULES.md` again, or leave them as archived reference only.
2. **Shared OMP skills.** 136 symlinks + other shared entries in `~/.agents/skills` point into `~/.local/share/agent-tools/skill-packs/omp` and predate this repo. Decide whether to capture their provenance in a separate managed pack later; this repo leaves them untouched.
3. **Nonstandard router-key helper.** Archived at `agents/extras/dsh-set-9router-key.py`; if still needed, update it to the current inline credential format and add a shebang before using.
4. **Workspace README issues.** `agents/README.md` is captured verbatim from live. It recommends `export PATH="~/Documents/Agents/bin:$PATH"` (tilde inside double quotes does not expand in POSIX shells) and refers to this directory as the source of truth; live PATH was already wired by another mechanism. Consider cleaning up both repo and live via `provision_agents.py --force`.
5. **Live skill-link ownership drift.** During the 2026-12-17 verification, `doctor` reported `3 third-party: 4 linked, 0 stale, 39 missing` and `apply --dry-run` stopped on 39 existing `~/.agents/skills/*` links now owned by another source. This predates the secure-input work and was left untouched. Decide whether to capture that source as a separate managed pack or restore the pinned pack links.

## Next actions

1. Review and commit the `secure-input` plugin, manifest/registry/docs changes and captured live drift (not pushed unless requested).
2. Resolve the live skill-link ownership drift noted above before relying on `apply --dry-run` or `doctor` as clean on this machine.
3. After any later settings/plugin change in the DSH app, run `./bin/dsh capture`, inspect `git diff`, run `./bin/dsh check`, commit and push.
4. If modernizing, fix the workspace README wording/link issues and the archived router-key helper, then re-provision/test.

## Known gaps

- Live `~/Documents/Agents/bin` contains 11 files but `state/provision.json` records only the 10 standard helpers (created before the extra script was added). `provision_agents.py --dry-run` reports no conflict because it only tracks `agents/bin`.
- `agents/README.md` captured from live has the tilde-quoting PATH caveat and stale wording noted above.
- `docs/host-readiness.md` lists 5 host-level `preflight` warnings (SSH multiplexing for newton, gitleaks absent, global hooks unset, retention LaunchAgent missing, unlocked `~/.omp/agent/AGENTS.md`); these are outside DSH repo management.
- `doctor` exits 0 even when it reports warnings; read its output.
- `pnpm install` was exercised in the temp-HOME smoke test using the host's existing pnpm store; a completely off-network fresh install was not tested (network is required for npm and pack clones on first apply).
- Old legacy instructions contain stale references to the old 0.2.2 setup in details beyond the path replacement; they are reference-only for that reason.
- The running DSH app may rewrite `cordis.patch.yml` (for example when switching models during a session). Recapture immediately before committing if the app was used after the last capture.
- The captured `@local/secure-input` dependency is an absolute machine-local link (`link:/Users/aaxyat/Documents/Projects/my-dsh/harness/plugins/secure-input`). Another Mac with a different checkout path must reinstall or re-point the local bundle.
- `secure-input` keeps secrets out of the model conversation and ordinary tool output, but it is not an OS-level boundary: an adversarial same-UID agent can attempt file reads, source tampering or approval phishing, and exact-value redaction can be bypassed by encoding. No persistence, Touch ID gate or OS keychain isolation is implemented.
- The earlier temp-HOME clean-machine smoke test predates the personal link bundle and live drift; current secure-input tests plus live installation/UX verification passed, but a new clean-machine replication was not run.

## Session log

| Date | Session | Outcome |
|---|---|---|
| 2026-12-16 | Reset (earlier turn) | Removed all 156 tracked files and local history, initialized empty `main`, left GitHub snapshot `71cda5e` and live setup intact. |
| 2026-12-16 | Fresh bootstrap | Inventoried live DSH 0.3.0-rc.2, captured desktop + web profiles, 3 npm plugin pins + lockfile, 3 personal skills, 3 pinned skill packs, 10-helper workspace + archived extra utility, refreshed docs/manifest/inventory. Linked personal skills live after backup. Tested clean apply in temp HOME. Committed locally; remote untouched. |
| 2026-12-16 | Publish fresh history | Updated docs for the published state after owner approval, re-ran validation, added `origin`, and replaced GitHub `main` with the fresh history using an explicit force-with-lease. |
| 2026-12-17 | Secure input plugin v1 | Built `harness/plugins/secure-input/` (Host broker + tool + authenticated routes + React overlay + en/zh metadata/icon + tests), installed `@local/secure-input@1.0.0` into desktop with `plugin_manager`, verified live masked entry, 10-minute lease receipt, per-run command approval, redaction and forget. Read-only UX review found misleading confidentiality copy, transient-copy and cleanup imprecision, stale approval expiry, missing requester/label, revocation gap and minor a11y gaps; fixed the High/Medium code and documentation issues, reloaded the plugin, and live-verified updated label/requester display plus Cancel. Captured live profile drift (`dsh-theme`, web search patch) and refreshed inventory; fixed doctor's local-link reporting. Docs updated; changes left uncommitted. |
| 2026-12-17 | Secure input plugin v2 | Redesigned per owner request: compact modal (details collapsed), one dialog collects the secret and executes the requested action once, default deletes the value after the action, unchecked-by-default **Remember for 10 minutes** checkbox opts into the Session-scoped Host-memory lease. Removed the separate `request` action; `forget`/`status` remain. Rewrote broker/client/tests (10/10 pass), bumped to `@local/secure-input@2.0.0`, reloaded live plugin, and exercised one-time run + redacted output + empty status, remember-checked run + redacted output + remembered expiry, compact approval-only reuse + redacted output, and forget cleanup. Docs/manifest/registry updated; changes uncommitted. |
| 2026-12-17 | Publish standalone plugin repo | Created public GitHub repo `aaxyat/dsh_secret_Input` containing only the 14 standalone plugin files (no personal profile/config files), pushed initial commit `646e662` on `main`, and verified remote visibility, tree and package version `2.0.0`. Recorded upstream URL in manifest/registry/HANDOFF. |
| 2026-12-17 | Publish to npm | Added MIT LICENSE and public registry metadata to the plugin source; staged a public `dsh-secret-input@2.0.0` tarball (13 files, 27.6 kB, no tests included). Owner authenticated with npm passkey in their terminal; registry showed the temporary `0.0.0-stage` placeholder while ingesting, then `2.0.0` went live at 09:05:09Z with `latest=2.0.0`. Verified `npm view` metadata, tarball shasum/integrity, license MIT and GitHub repository field. Learned npm 11 staged/ingestion behavior and browser 2FA flow for future releases. |
| 2026-12-17 | Keep my-dsh updated | Corrected secure-input license metadata to MIT in manifest/registry and added publication links to README/plugin docs. Verified `./bin/dsh check` passes, live profile files are in sync, and `doctor` reports all five desktop plugins ok (only pre-existing skill-pack link drift warning). Committed the complete plugin, profile drift capture, docs, and tooling changes locally on `main`; not pushed to `origin`. |
