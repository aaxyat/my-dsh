# Architecture decision records

Short numbered records of decisions that shape this repository. A later ADR can supersede an earlier one.

| # | Title | Status |
|---|---|---|
| [0001](0001-repo-as-source-of-truth.md) | Repository is the source of truth, with explicit capture/apply | Accepted |
| [0002](0002-symlink-read-only-copy-app-written.md) | Symlink read-only artifacts, copy app-written files | Accepted |
| [0003](0003-secrets-never-committed.md) | Secrets never enter the repository | Accepted |
| [0004](0004-json-manifest-stdlib-tooling.md) | JSON manifest and stdlib-only tooling | Accepted |
| [0005](0005-secure-input-broker.md) | Secure input is a Host-side broker, not a durable vault | Accepted |

Use [`../templates/ADR.md`](../templates/ADR.md) for new decisions.
