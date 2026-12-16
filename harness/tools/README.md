# Tools in DSH

Tools are not a separate top-level config file in this DSH setup. They come from:

1. **Bundled tool plugins** selected by the profile's base/app bundles (`@deepseek-ai/dsh-base`, `@deepseek-ai/dsh-web-app`, `@deepseek-ai/dsh-desktop-host` and related shipped experimental bundles listed in `harness/profile/desktop/package.json`).
2. **Installed bundles** declared in `dsh.profile.bundles`: here `dsh-free-search`, `dsh-opencode-go` and `dsh-compaction-manager`.
3. **MCP servers**, if any were configured as `dsh-mcp-client` rows. None are configured on this machine; see [`../mcp/servers.yaml`](../mcp/servers.yaml).

Enablement and behaviour for installed bundles live in the profile patch (`harness/profile/desktop/cordis.patch.yml`), for example permission presets, `ui-cua`, `web-search-free`, the OpenCode Go accounts/UI settings and the `compaction-manager` pipeline. MCP rows or new bundle installs require a DSH restart to load (unless the app's plugin manager applies a bundle live).

The separate helper workspace at `~/Documents/Agents` is not part of DSH's tool composition; it is provisioned from [`../../agents`](../../agents/README.md) by [`../../tools/provision_agents.py`](../../tools/provision_agents.py).
