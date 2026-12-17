# Layout and placement

Where each kind of file belongs in `my-dsh`:

| Artifact | Location |
|---|---|
| Repo working rules | [`AGENTS.md`](../AGENTS.md) |
| Living state and next actions | [`HANDOFF.md`](../HANDOFF.md) |
| Fresh-machine runbook | [`SETUP.md`](../SETUP.md) |
| Captured profile files | `harness/profile/<profile>/` (`cordis.patch.yml`, `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`) |
| Third-party plugin registry | [`harness/plugins/registry.yaml`](../harness/plugins/registry.yaml) and pins in [`harness/manifest.json`](../harness/manifest.json) |
| Personal bundle source | `harness/plugins/<name>/` with `package.json`, bundle patch, Host/Client code, locales, icon and docs; currently `harness/plugins/secure-input/` |
| Personal skills | `harness/skills/<kebab-name>/SKILL.md` plus optional `references/` or `scripts/` |
| Pinned third-party skill packs | [`harness/skills/packs.json`](../harness/skills/packs.json) |
| MCP inventory | [`harness/mcp/servers.yaml`](../harness/mcp/servers.yaml) |
| Helper workspace source | `agents/` (`README.md`, `bin/*`) |
| Tooling | [`bin/dsh`](../bin/dsh), [`tools/dshctl.py`](../tools/dshctl.py), [`tools/provision_agents.py`](../tools/provision_agents.py) |
| Generated machine snapshot | [`machine/inventory.json`](../machine/inventory.json) |
| Reference docs and ADRs | `docs/`, `docs/decisions/`, `docs/templates/` |
| Templates | `docs/templates/` |

Generated or machine-local paths (`~/.dsh/sessions`, `storages`, `cache`, `node_modules`, `.plugin-manager` logs, `~/Documents/Agents/data|logs|state|tmp|tools`, `machine/local/`) must not be added to Git. If a new artifact does not fit this layout, propose its location in `HANDOFF.md` first.
