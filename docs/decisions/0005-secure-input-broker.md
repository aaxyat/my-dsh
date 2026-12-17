# 0005 — Secure input is a Host-side broker, not a durable vault

- Status: Accepted
- Date: 2026-12-17

## Context

DSH's own credential store is explicitly not isolation from the agent: the agent's tools run as the same OS user and can read owner-only files. An OS-keychain provider is deferred in DSH. The user asked for OpenChamber-style secure input for API keys, passwords and private keys. The first version always remembered values for 10 minutes and required a separate request step. The owner then asked for a less intrusive flow with **send once + delete after send** as the default and **Remember for 10 minutes** as an opt-in checkbox, using a compact modal with details collapsed.

## Decision

Ship a personal bundle at [`harness/plugins/secure-input/`](../../harness/plugins/secure-input/README.md) with two halves:

- a compact Client overlay in `shell.overlay` that collects sensitive values into local component state and posts `{ requestId, value, remember }` directly to an authenticated exact Fetch route (`ctx.connection.fetch.register`). The remember checkbox defaults to off; technical details are behind a Details disclosure;
- a Host broker that performs the requested action immediately on submit. Without the checkbox the submitted `Buffer` is used for that single action and overwritten with zeros in a `finally` path; nothing is stored. With the checkbox the value is kept as a zeroable `Buffer` in a Session-scoped in-memory map with a fixed 10-minute TTL. The plugin has no persistence. Transient copies exist in renderer state, request JSON strings, and child env/stdin/temp files created for approved actions.

The agent sees only a `secure_input` tool. It can:

- call `http` to enter-if-needed and send the value once as a header, only to origins shown to and approved by the user at entry time, without following redirects;
- call `run` to enter-if-needed and execute one direct executable with the value in env, temporary owner-only files or stdin. The entry dialog doubles as approval when a new secret is entered and shows the command details behind Details; an already-remembered secret still opens a compact per-run approval dialog showing the exact command, exposures and requesting session label. Approval grants that process access to the value, so it can save or transmit it;
- forget values or list metadata.

There is no plugin persistence. Tool results, HTTP bodies and command output are exact-value redacted and bounded as a safety net, not as an isolation claim. Remembered HTTP reuse needs no new dialog only for origins approved at entry; remembered command use still requires approval every run. Approval deadlines are capped at the earliest referenced lease expiry; cancelling a pending dialog never clears an existing lease.

## Consequences

- Accidental model exposure is blocked by construction: values do not enter prompts, tool arguments/results, session events, browser storage or config.
- Default use is single-shot: typing a value, sending it and deleting the in-memory buffer happen from one dialog; remembering requires an explicit unchecked-by-default choice each time.
- Command use remains user-gated on every run even during the 10-minute lease; HTTP use is automatically available only within the origin-binding the user accepted. The human can forget leases through the agent tool, but there is no separate persistent settings panel or inbox yet.
- A prompt-injected or hostile same-UID agent is outside the hard boundary. It can still ask for approval, tamper with plugin source in the workspace, or attempt to read process/filesystem state. Output redaction is not robust against encoding.
- The link dependency in the captured desktop profile is machine-local because DSH's plugin manager records an absolute path. Other machines must re-point or reinstall the local bundle.
