# Offline citation lifecycle

Run `python -m benchmark.citations` from the checkout with the development environment installed. The command creates and removes temporary workspaces and prints JSON. It exits nonzero when an observed lifecycle differs from the expected contract.

The experiment sends a synthetic Codex session through the real watcher and pending inbox on Local and SQLite storage. It checks an unchanged transcript, a same-length replacement and a deletion. Each case first resolves its citation, then checks pending evidence and the live shell citation after the change.

| Workspace transcript | Pending inbox | Live shell citation |
| --- | --- | --- |
| Unchanged | Accepted | Original content |
| Replaced | Expired | Current content |
| Deleted | Expired | Unavailable |

Pending evidence is validated against the recorded session generation. The shell command points at the current file and can therefore return changed content. This distinction matters when an agent needs evidence from the original observation.

This is a deterministic provenance workflow gate. It does not measure model answer quality, real Codex behavior, or whether an agent correctly uses a changed citation. No provider calls or user data are required.
