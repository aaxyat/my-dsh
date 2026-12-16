# Captured DSH profiles

Each subdirectory holds the exact files captured from `~/.dsh/profiles/<name>/` and deployed back by `./bin/dsh apply`.

| Profile | Contents | Notes |
|---|---|---|
| [`desktop/`](desktop/) | `cordis.patch.yml`, `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml` | Active composition for DSH Desktop. Three npm plugins installed: `dsh-compaction-manager@0.4.0`, `dsh-free-search@1.2.2`, `dsh-opencode-go@0.6.3`. |
| [`web/`](web/) | `cordis.patch.yml`, `package.json`, `pnpm-workspace.yaml` | Shipped default web profile; no extra dependencies and an empty patch. |

Not tracked here:

- `cordis.yml`: generated empty skeleton owned by DSH. `apply` writes it only when missing.
- `node_modules/`: recreated by `./bin/dsh apply --with-plugins` via `pnpm install --frozen-lockfile`.
- `.plugin-manager/`: plugin-manager logs and transient state.
- Credential values or anything under `~/.dsh` outside these profile files.

## Editing workflow

Edit a captured file in the repo, then:

```sh
./bin/dsh apply --dry-run
./bin/dsh apply             # add --with-plugins when dependencies changed
./bin/dsh doctor
```

If the live profile changed first (for example you edited a setting in the DSH app), run `./bin/dsh capture` instead, review the diff and commit. Never hand-edit `cordis.yml`.
