"""Small file helpers shared by the pipeline modules."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def sha256_of_file(path: Path, chunk_size: int = 1 << 20) -> str:
    """Return the lowercase hexadecimal SHA-256 digest of a file.

    Args:
        path: File to hash.
        chunk_size: Number of bytes read per iteration.

    Returns:
        The 64-character SHA-256 digest.
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, payload: Any) -> Path:
    """Write a JSON document with stable key order and UTF-8 encoding.

    Args:
        path: Destination file. Parent folders are created when missing.
        payload: JSON-serialisable object.

    Returns:
        The path that was written.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False, default=str)
        handle.write("\n")
    return path


def read_json(path: Path) -> Any:
    """Read a UTF-8 JSON document.

    Args:
        path: File to read.

    Returns:
        The decoded JSON object.
    """
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
