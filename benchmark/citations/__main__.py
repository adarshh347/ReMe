"""Evaluate pending session evidence and live citations in disposable workspaces."""

import argparse
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from reme import ReMe
from reme.plugins.context.schema import ExpiredSession

CASES = ("unchanged", "replace", "delete")
BACKENDS = ("local", "sqlite")


async def evaluate(root: Path, backend: str, case: str) -> dict:
    """Use the real watcher, inbox and shell without calling a model."""
    if backend not in BACKENDS or case not in CASES:
        raise ValueError("Unknown backend or case")
    source = root / "codex/2026/01/02/rollout-abc.jsonl"
    source.parent.mkdir(parents=True)
    events = [
        {"type": "session_meta", "payload": {"id": "abc"}},
        {"type": "event_msg", "payload": {"type": "user_message", "turn_id": "a", "message": "original"}},
        {"type": "event_msg", "payload": {"type": "task_complete", "turn_id": "a", "last_agent_message": "done"}},
    ]
    source.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
    components = {"connector": {"local_codex": {"settings": {"root": str(root / "codex"), "start_at": "beginning"}}}}
    if backend == "sqlite":
        components.update(
            storage={"sqlite": {"backend": "sqlite"}},
            file_system={"default": {"refs": {"storage": "sqlite"}}},
        )

    async with ReMe(config="default", workspace={"root": str(root / "workspace")}, components=components) as app:
        watched = await app.call("watch_codex")
        if not watched.success:
            raise RuntimeError(f"Watcher failed: {watched.metadata}")
        agent = await app.component("context_agent", "auto_memory")
        (refs,) = (await agent.snapshot()).values()
        (item,) = await agent.inbox.read(refs)
        citation = item["reme_shell"]
        before = await app.call("shell", **citation)
        if not before.success or "original" not in before.answer:
            raise RuntimeError("Initial citation did not resolve")

        if case != "unchanged":
            path = item["resource_path"]
            cmd = f"sed -i 's/original/modified/' {path}" if case == "replace" else f"rm {path}"
            change = await app.call("shell", cmd=cmd)
            if not change.success or change.metadata["reme_shell"]["exit_code"] != 0:
                raise RuntimeError(f"Fixture mutation failed: {change.metadata}")

        try:
            await agent.inbox.read(refs)
            pending = "accepted"
        except ExpiredSession:
            pending = "expired"

        after = await app.call("shell", **citation)
        shell = after.metadata.get("reme_shell", {})
        output = shell.get("stdout", "")
        resolved = (
            "unavailable"
            if not after.success or shell.get("exit_code") != 0
            else "modified" if "modified" in output else "original" if "original" in output else "other"
        )
        expected = {
            "unchanged": ("accepted", "original"),
            "replace": ("expired", "modified"),
            "delete": ("expired", "unavailable"),
        }[case]
        return {
            "backend": backend,
            "case": case,
            "pending": pending,
            "live_citation": resolved,
            "passed": (pending, resolved) == expected,
        }


async def run():
    rows = []
    with TemporaryDirectory(prefix="reme-citations-") as folder:
        for backend in BACKENDS:
            for case in CASES:
                rows.append(await evaluate(Path(folder) / backend / case, backend, case))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    rows = asyncio.run(run())
    print(json.dumps({"cases": rows, "passed": sum(row["passed"] for row in rows), "total": len(rows)}, indent=2))
    if not all(row["passed"] for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
