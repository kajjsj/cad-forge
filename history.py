"""Model history: a registry of every build, like chat history but for 3D
models. One JSON file (output/registry/builds.json); each entry records the
design, its parameters, the glb and manifest paths, an optional note and an
optional parent entry id, so an edited model keeps its edit story.
"""
from __future__ import annotations

import datetime
import json
import uuid

import config


def _registry_path():
    return config.OUTPUT_DIR / "registry" / "builds.json"


def load() -> list:
    path = _registry_path()
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return []


def save(entries: list) -> None:
    path = _registry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, indent=2))


def record(preset: str, params: dict, glb_path: str,
           manifest_path: str | None = None, note: str | None = None,
           parent: str | None = None, verdict: dict | None = None) -> dict:
    entries = load()
    entry = {
        "id": datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S-")
              + uuid.uuid4().hex[:6],
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "preset": preset,
        "params": dict(params or {}),
        "glb": str(glb_path),
        "manifest": str(manifest_path) if manifest_path else None,
        "note": note,
        "parent": parent,
        "verdict": verdict,
    }
    entries.append(entry)
    save(entries)
    return entry


def find(entry_id: str) -> dict | None:
    for entry in load():
        if entry.get("id") == entry_id:
            return entry
    return None
