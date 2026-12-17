# Secure input

`@local/secure-input` is a personal DSH bundle in [`harness/plugins/secure-input/`](../harness/plugins/secure-input/README.md). It gives the agent a `secure_input` tool for using passwords, API keys, private keys and other sensitive text without receiving the value. It is MIT licensed and published standalone as [aaxyat/dsh_secret_Input](https://github.com/aaxyat/dsh_secret_Input) and npm [`dsh-secret-input@2.0.0`](https://www.npmjs.com/package/dsh-secret-input).

## User flow

1. The agent calls `secure_input` with `action: "http"` or `action: "run"`, a secret `name`, the intended action, a human `reason`, and (when asking for a new secret) a `kind`. For HTTP, `allowedOrigins` defaults to the target URL origin.
2. If the secret is not already remembered for this Session, a compact masked DSH overlay appears. It shows the requester, a two-line reason preview, a short action preview, the masked input, and an unchecked **Remember for 10 minutes** checkbox. Full details — URL/method/header/origins or command/cwd/timeout/secret exposures plus the warning text — are collapsed behind **Details**.
3. The user types the value and submits. The dialog posts `{ requestId, value, remember }` directly to an authenticated Host route under `/api/secure-input/submit`. DSH Connection admits only owner Peers to exact Fetch routes and applies its normal source and credential checks.
4. **Default (`remember: false`) — send once.** The Host converts the value to a `Buffer`, performs the requested HTTP header send or command once, and overwrites the buffer with zeros in a `finally` path. No lease is stored. The button reads **Send once** or **Run once**; a second use opens a new dialog.
5. **Opt-in (`remember: true`) — remember for 10 minutes.** The Host stores the value in a zeroable `Buffer` in memory, bound to the requesting Session, for 10 minutes from submission. A later `http` call in that Session reuses it automatically only for origins shown in the entry dialog. A later `run` call reuses the value without re-entering it, but still opens a compact **Approve command** dialog showing the exact command, cwd, timeout and secret exposures. Each approval is for one run only.
6. `action: "forget"` drops one named remembered secret or all remembered secrets for the Session. `action: "status"` lists names, kinds, allowed origins and expiry only.

## Remembering and lifecycle

- Duration: 10 minutes from submission. Using a value does not extend its lease.
- Scope: the requesting DSH Session only. Another Session or subagent cannot use it.
- Storage: active remembered leases live only in DSH Host memory as `Buffer`s. The plugin does not persist them to files, credential records, browser storage or the session log; a restart or plugin reload clears leases.
- Replacement: entering a new value under the same remembered name replaces the old lease and overwrites the old buffer with zeros. Cancelling a pending dialog does not clear an existing lease.
- Approval lifetime: an approval dialog's deadline is capped at the earliest expiry among the referenced leases; approving revalidates all referenced leases. An expired lease cannot run a stored command.
- Cleanup: expiry, replacement, `forget`, plugin unload and shutdown zero remembered buffers and cancel pending dialogs.

## Transient copies and approved processes

"Deleted from Host memory" describes the stored lease and in-flight buffer; it cannot erase every copy:

- the renderer holds the typed value in component state until submission and clears state on close/error;
- the submitted value passes through request JSON strings and Host parsing;
- an approved process receives the value through env, stdin or a temporary file and can encode, copy or transmit it. Output redaction only replaces exact literal values in returned stdout, stderr and HTTP bodies; encoded or transformed output is not detected.

Temporary files for `files` mappings are created in a private `0700` directory with mode `0600`. The Host attempts to delete the directory after the command settles and reports `tempFileCleanup` (`removed` or `failed`). A command can copy the file first, and a Host crash can leave it behind. The dialog and docs say deletion is attempted, not guaranteed.

Command children start from a small sanitized environment (`PATH`, `HOME`, locale and temporary-directory basics) plus only the requested secret variables or file paths.

## Security boundary

The plugin protects against accidental exposure to the model:

- the value is never a tool argument, tool result, chat prompt, session event, config value or repository file;
- memory is opt-in per dialog and off by default;
- the dialog masks standard inputs and uses `-webkit-text-security: disc` for multiline private-key input;
- HTTP injection is limited to origins shown to the user and approved for a remembered lease; plain HTTP is allowed only for loopback; redirects are not followed;
- command output and HTTP response bodies are redacted for exact literal values and size-capped;
- request bodies, response bodies and secrets are not logged by the plugin.

It is not an OS-level boundary against a malicious same-user process:

- DSH shell tools run as the same OS user as the Host. A hostile or prompt-injected agent could attempt to read files, tamper with plugin source in this repository, or ask the user to approve an exfiltrating command.
- Redaction catches only exact literal values in returned output. An approved command can deliberately encode, save or transmit the value. Treat returned output as potentially sensitive.
- JavaScript strings created while parsing input, holding renderer state, building an HTTP header or passing env/stdin to a child cannot be guaranteed to be erased from process memory. Stored leases are held in `Buffer`s overwritten on release.
- The Host process and its memory are trusted. There is no Touch ID/user-presence gate or OS keychain isolation. A true hard boundary would need an out-of-process helper or separate OS account/VM.
- There is no human-facing settings panel for browsing or revoking remembered leases; the agent can call `forget`, or disabling the plugin clears them.

See [ADR 0005](decisions/0005-secure-input-broker.md) for the design decision.

## Verification

Host-side tests use Node's built-in test runner:

```sh
node --test --test-timeout=15000 harness/plugins/secure-input/test/*.test.mjs
```

Coverage includes the 10-minute default, one-time HTTP send + deletion, opt-in remembered HTTP reuse and origin binding, redirect refusal, redaction, one-time env/file/stdin command runs, owner-only temp files and cleanup reporting, remembered command approval + cancel/expiry + lease-capped approval deadlines, session isolation, reserved env rejection, invalid submissions, spoofed/oversized requests, requester label/queue count and fake-DSH route/tool wiring.

Live verification on 2026-12-17 against DSH `0.3.0-rc.2` desktop:

- v1 flow: masked dialog accepted a dummy API key, stored a delivered receipt, command approval produced `redacted=[secret:live_demo_key]` with exit 0, `forget` cleared it.
- v2 flow (after the requested one-dialog redesign): installed plugin reloaded via `plugin_manager`; compact dialog showed label, requester and masked input; Cancel closed it and returned `{"status":"cancelled"}`. See [HANDOFF](../HANDOFF.md) for the final live check results of the one-time and remember-checkbox paths.
