# Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `apply` reports `CONFLICT ... differs` | The live profile changed outside this repo. Inspect with `./bin/dsh capture --dry-run` and a manual diff. If the live change is wanted, run `capture`, review and commit. Only use `apply --force` when the repo version should win; it backs up the old file under `~/.dsh/backups/`. |
| `apply --with-plugins` says pnpm not found | Install Node.js and pnpm, or set `DSHCTL_PNPM` to the pnpm executable/command. Tested here with Node `v26.15.0` and pnpm `12.25.1`; DSH-bundled Node/pnpm under `~/.dsh/dsh-runtimes` is also detected if present. |
| `pnpm install --frozen-lockfile` fails | `harness/profile/desktop/pnpm-lock.yaml` must match `package.json`. Capture the live lockfile if a plugin was installed upstream, or regenerate deliberately with pnpm and re-run `check`. Do not hand-edit the lockfile. |
| Plugin appears installed but tools/settings do not load | Restart DSH completely after installing/enabling a bundle. Check that the package name is in `dsh.profile.bundles` and that `./bin/dsh doctor` reports the exact pinned version. |
| `check` reports `profile files changed since the last capture` | Run `./bin/dsh capture`, review the diff and commit the refreshed `machine/inventory.json`. |
| `skills sync` fails fetching a pack | Ensure network access to GitHub. Use `./bin/dsh skills status` to see whether a clone is missing or at the wrong commit. `--offline` never touches the network and requires existing clones at the pinned SHAs. |
| `skills sync` reports a conflict | `~/.agents/skills/<name>` exists and is not a symlink owned by this sync (or is owned by another source). Nothing was overwritten. Review and move/retire the other copy manually if appropriate; do not delete another tool's skill blindly. |
| A personal skill is a real directory rather than a link | `./bin/dsh link --force` backs up the live directory under `~/.dsh/backups/` and creates the symlink. Without `--force` it refuses and reports a conflict. |
| `doctor` reports missing credential store | Launch DSH once to create `~/.dsh`, then add `OPENCODE_API_KEY` through DSH settings or the launching environment. Never put the value in this repo. |
| `doctor` warns that agent helpers differ | Local edits exist under `~/Documents/Agents/bin`. Compare with `agents/bin`, update the repo copy if the change is wanted, then `python3 tools/provision_agents.py --force` (unlocks, replaces, relocks on macOS). |
| `provision_agents.py` refuses to overwrite | Installed helpers/README differ from `agents/`. Review the diff; pass `--force` only when the repo version should win. |
| `preflight` reports PATH or SSH warnings | These are host integration items outside this repo (shell PATH wire-up, SSH multiplexing, gitleaks/hooks, retention LaunchAgent). See [host-readiness.md](host-readiness.md). |
| `check` fails on Markdown links | Fix the relative path or remove the stale link. `check` scans tracked and untracked non-ignored Markdown files and skips fenced code blocks. |
| Python/pnpm commands report an unexpected `rm`/wrapper behavior | This machine has a soft-delete `rm` shim earlier on `PATH`. `dshctl.py` uses Python file APIs for its own writes and never shells out to `rm` for rollback; for manual destructive shell work use the workspace rules and explicit binaries. |
