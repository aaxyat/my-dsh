# Plugins

Third-party DSH plugins are never vendored. The live desktop profile installs three npm packages:

| Package | Version | License | Upstream | Role |
|---|---|---|---|---|
| `dsh-compaction-manager` | `0.4.0` | MIT | https://github.com/RickT34/dsh-compaction-manager | Model-free compaction pipeline and `restore_context` |
| `dsh-free-search` | `1.2.2` | MIT | https://github.com/DDDMUC/dsh-free-search | Keyless search engines, research, fetch and search tools |
| `dsh-opencode-go` | `0.6.3` | MIT | https://github.com/Duskriver/dsh-opencode-go | OpenCode Go/Free provider, accounts, quota and settings UI |

[`registry.yaml`](registry.yaml) is the human-readable inventory. Exact versions live in [`../profile/desktop/package.json`](../profile/desktop/package.json), the transitive tree in `../profile/desktop/pnpm-lock.yaml`, and plugin pins in [`../manifest.json`](../manifest.json). `./bin/dsh apply --with-plugins` runs `pnpm install --frozen-lockfile` in each profile with dependencies to reinstall them from npm.

There are currently no personal (`link:`) bundles and no MCP configuration bundles on this machine. The old 0.2.2-era personal bundles are not present in the live profiles and are deliberately not carried forward in this fresh snapshot.

To add a plugin:

1. Install it in the DSH app (or with the DSH plugin manager), then restart DSH and verify it loads.
2. Run `./bin/dsh capture` to record the exact dependency version, lockfile and bundle selection.
3. Update `harness/manifest.json` (`plugins`) and [`registry.yaml`](registry.yaml) with package, version, license, upstream and purpose.
4. Run `./bin/dsh check` and `./bin/dsh doctor`, review the diff and commit.
