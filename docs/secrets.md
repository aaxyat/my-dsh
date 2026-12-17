# Secrets and credentials

This repository is public and must never contain secret values.

## What is secret

- Values in `~/.dsh/.credentials.yaml` (mode `0600`), including `OPENCODE_API_KEY` and any other stored references.
- API keys or tokens supplied through the environment or OS keychain for search providers, model providers or MCP servers.
- OAuth caches, browser/session secrets, conversation content under `~/.dsh/sessions`, workspace indexes under `~/.dsh/storages`, and workspace caches.
- Any value passed to the archived utility `agents/extras/dsh-set-9router-key.py` as `NINEROUTER_API_KEY`.

## Rules

1. Config files reference credentials by **name only**, for example `apiKeyEnv: OPENCODE_API_KEY`. They never carry the value.
2. Never put a real value in `.env`, a Markdown example, a commit message, an inventory file or a shell command that is captured to logs. `.env` and `.env.*` are ignored except `.env.example`, which contains empty keys.
3. `./bin/dsh capture` copies only declared profile files (`cordis.patch.yml`, `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`) and generates `machine/inventory.json`. The inventory records credential **names only** from the `refs:` block; it never reads or writes secret values.
4. The live `~/.dsh/.credentials.yaml`, sessions, storages and caches are excluded by [`.gitignore`](../.gitignore) and by the manifest.
5. Run `./bin/dsh check` before committing. It scans tracked and untracked text files for common key formats and assigned-secret patterns. A clean scan is a safety net, not a licence to handle secrets loosely.

## Restoring credentials on a new machine

1. Install and launch DSH once so it creates `~/.dsh`.
2. Add `OPENCODE_API_KEY` in DSH's provider/account settings (or export it in the environment that launches DSH). The desktop patch expects the account named `Main` with `apiKeyEnv: OPENCODE_API_KEY`.
3. Optionally verify the store contains the reference without printing the value:

```sh
./bin/dsh doctor   # prints only credential reference names and counts
```

4. `dsh-free-search` works without API keys by default. If optional search keys are added later, keep them in DSH's credential UI or environment and update `.env.example` with names only.

## Interactive secrets (`secure_input`)

For API keys, passwords and private keys requested by an agent during a session, use the [`secure_input`](secure-input.md) tool's compact masked dialog. The default is one-time: the Host performs the requested HTTP header send or command once and overwrites the in-memory buffer. An unchecked-by-default **Remember for 10 minutes** checkbox opts into keeping the value in Host memory, scoped to the requesting Session; the agent gets only receipts/status and redacted output. Do not paste a real secret into chat, a tool argument, a command argument or a file in the repository. Remembered HTTP use is limited to origins approved at entry; each command using a remembered value still requires approval. This is ephemeral and is not a replacement for DSH's own credential store or an OS keychain.

## If a secret is exposed

Treat it as compromised: revoke/rotate it at the provider first, then remove it from the working tree and history (history rewrite/`git push --force` is a separate destructive decision for the owner). Never commit a replacement secret into this repository.
