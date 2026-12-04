"""Secondary Adapter: Streaming Local/Shared File Storage."""
from __future__ import annotations

from pathlib import Path
import shutil
import tempfile
from typing import BinaryIO
import uuid


class LocalTempFileStorageAdapter:
    """Streams uploaded binary streams to a shared staging directory."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self._base_dir = base_dir or (Path(tempfile.gettempdir()) / "new_mapeo_ingestion_staging")
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def save_stream(self, filename: str, stream: BinaryIO) -> Path:
        safe_name = Path(filename or "upload.bin").name
        job_dir = self._base_dir / uuid.uuid4().hex
        job_dir.mkdir(parents=True, exist_ok=True)
        target = job_dir / safe_name
        with open(target, "wb") as out_f:
            shutil.copyfileobj(stream, out_f, length=1024 * 256)
        return target

    def delete(self, path: str | Path) -> None:
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            pass
