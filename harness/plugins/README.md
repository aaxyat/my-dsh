# Plugins

Third-party DSH plugins are never vendored. The live desktop profile installs four npm packages:

| Package | Version | License | Upstream | Role |
|---|---|---|---|---|
| `dsh-compaction-manager` | `0.4.0` | MIT | https://github.com/RickT34/dsh-compaction-manager | Model-free compaction pipeline and `restore_context` |
| `dsh-free-search` | `1.2.2` | MIT | https://github.com/DDDMUC/dsh-free-search | Keyless search engines, research, fetch and search tools |
| `dsh-opencode-go` | `0.6.3` | MIT | https://github.com/Duskriver/dsh-opencode-go | OpenCode Go/Free provider, accounts, quota and settings UI |
| `dsh-theme` | `1.0.1` | Apache-2.0 | https://github.com/mux9056-bot/dsh-theme | 30-theme pack delivered as a zero-dependency DSH client plugin |

[`registry.yaml`](registry.yaml) is the human-readable inventory. Exact versions live in [`../profile/desktop/package.json`](../profile/desktop/package.json), the transitive tree in `../profile/desktop/pnpm-lock.yaml`, and plugin pins in [`../manifest.json`](../manifest.json). `./bin/dsh apply --with-plugins` runs `pnpm install --frozen-lockfile` in each profile with dependencies to reinstall them from npm.

## Personal bundles

Personal bundles are vendored under `harness/plugins/<kebab-name>/` and installed into the live desktop profile as `link:` dependencies.

### [`secure-input`](secure-input/README.md) (`@local/secure-input@2.0.0`)

A compact masked Host dialog and host-side secret broker for API keys, passwords and private keys. It registers the `secure_input` tool and a `shell.overlay` Client component. The default is one-time: submit once, perform the requested HTTP header send or command, then overwrite the in-memory value. An unchecked-by-default **Remember for 10 minutes** checkbox opts into a session-scoped Host-memory lease; remembered HTTP reuse is bound to origins approved at entry, and remembered command use still requires approval per run. See the [plugin documentation](secure-input/README.md) for actions, env/file/stdin injection, redaction and the security boundary.

Published standalone as [aaxyat/dsh_secret_Input](https://github.com/aaxyat/dsh_secret_Input) and npm [`dsh-secret-input@2.0.0`](https://www.npmjs.com/package/dsh-secret-input), MIT licensed.

The desktop profile's `link:` dependency is machine-local because DSH's plugin manager writes an absolute path. On another machine, reinstall the local bundle from the checkout path with the DSH plugin manager (or re-point the link) instead of relying on the captured absolute path. There are no MCP configuration bundles on this machine. The old 0.2.2-era personal bundles remain deliberately excluded.

To add a plugin:

1. Install it in the DSH app (or with the DSH plugin manager), then restart DSH and verify it loads.
2. Run `./bin/dsh capture` to record the exact dependency version, lockfile and bundle selection.
3. Update `harness/manifest.json` (`plugins`) and [`registry.yaml`](registry.yaml) with package, version, license, upstream and purpose.
4. Run `./bin/dsh check` and `./bin/dsh doctor`, review the diff and commit.
