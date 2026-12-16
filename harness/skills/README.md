# Skills

This directory holds two kinds of user skills managed by this repository, plus metadata that is not itself a skill.

## Personal skills

Each directory containing a `SKILL.md` is a personal skill and is linked individually into `~/.agents/skills/<name>` by `./bin/dsh link` or `./bin/dsh apply`:

| Skill | Files | Notes |
|---|---|---|
| `affinity-design` | `SKILL.md`, `references/tool-reference.md`, `references/workflows.md` | Affinity creative-suite workflows |
| `orca-cli` | `SKILL.md` | Discovery stub for Orca CLI; resolves the version-matched guide from the Orca executable at runtime |
| `orca-computer-use` | `SKILL.md` | Discovery stub for Orca background computer-use tooling |

Conflicting paths in `~/.agents/skills` are never silently overwritten: `link`/`apply` refuse unless `--force` is supplied, which first backs up the existing path under `~/.dsh/backups/`.

## Pinned third-party packs

[`packs.json`](packs.json) declares three upstream packs at reviewed full commit SHAs and lists exactly which skill directories to expose:

| Pack | Upstream | Commit | License | Selected |
|---|---|---|---|---:|
| `mattpocock` | `github.com/mattpocock/skills` | `5863806dd4e15c63174bee4e7515a4256792ecfa` | MIT | 20 |
| `anthropic` | `github.com/anthropics/skills` | `2c5958ecac7cee2b583967a2c4981d0f4a75c579` | Apache-2.0 | 7 |
| `cursor` | `github.com/cursor/plugins` | `24621dbcc59e205a7faadb0e06d540f91712b5cc` | MIT | 16 |

Sources are never vendored. `./bin/dsh skills sync` clones/checks out each pack at the pinned commit under `~/Documents/Agents/tools/skill-packs/<id>`, then symlinks the selected skill directories into `~/.agents/skills`. Sync prunes only links pointing into that managed stage directory. It refuses to overwrite real files or symlinks owned by another source. `./bin/dsh skills status` reports drift and missing links offline; `sync --offline` uses existing clones only.

`obra/superpowers` is intentionally skipped because a pre-existing shared OMP pack already supplies overlapping names in `~/.agents/skills`; see `skipped` in `packs.json`.

This directory also contains `README.md` and `packs.json`, which are not skills and are skipped when linking.
