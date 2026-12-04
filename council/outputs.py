"""Download what the team wrote to /mnt/session/outputs/."""
from __future__ import annotations

import time
from pathlib import Path, PurePosixPath

MANAGED_AGENTS_BETA = "managed-agents-2026-04-01"


def safe_relpath(filename: str) -> Path | None:
    """Keep sub-folders (rounds/research/...) but never escape the destination folder."""
    name = filename.replace("\\", "/")
    if name.startswith("/mnt/session/outputs/"):
        name = name[len("/mnt/session/outputs/"):]
    parts = [p for p in PurePosixPath(name).parts if p not in ("", "/", ".", "..")]
    return Path(*parts) if parts else None


def download_outputs(client, session_id: str, dest: Path, *, attempts: int = 4, delay: float = 2.0,
                     sleep=time.sleep) -> list[Path]:
    files = []
    for attempt in range(attempts):
        files = list(client.beta.files.list(scope_id=session_id, betas=[MANAGED_AGENTS_BETA]))
        if files:
            break
        if attempt < attempts - 1:
            sleep(delay)  # outputs are indexed a second or two after the session goes idle
    # A file written several times can be captured more than once: keep the newest copy.
    latest: dict[str, object] = {}
    for f in files:
        name = getattr(f, "filename", None) or getattr(f, "id")
        prev = latest.get(name)
        if prev is None or str(getattr(f, "created_at", "")) >= str(getattr(prev, "created_at", "")):
            latest[name] = f
    saved: list[Path] = []
    dest.mkdir(parents=True, exist_ok=True)
    for name, f in sorted(latest.items()):
        rel = safe_relpath(name)
        if rel is None:
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        client.beta.files.download(f.id).write_to_file(target)
        saved.append(target)
    return saved
