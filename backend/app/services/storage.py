import hashlib
import os
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import HTTPException, status

from app.core.config import settings

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
REMOTE_PREFIX = "supabase://"


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_magic_bytes(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in ("csv", "xlsx", "xls"):
        raise HTTPException(status_code=400, detail="Unsupported file format. Only CSV, XLSX, and XLS are supported.")
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if ext == "xlsx":
        if not data.startswith(b"PK\x03\x04"):
            raise HTTPException(status_code=400, detail="Invalid XLSX file signature.")
        try:
            import io
            with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
                if sum(info.file_size for info in zf.infolist()) > 200 * 1024 * 1024:
                    raise HTTPException(status_code=400, detail="XLSX archive exceeds safe uncompressed size limit.")
                for name in zf.namelist():
                    lower_name = name.lower()
                    if "vbaproject.bin" in lower_name or lower_name.endswith(".bin"):
                        raise HTTPException(status_code=400, detail="Macro-enabled spreadsheets are blocked for security.")
                    if "externallinks" in lower_name:
                        raise HTTPException(status_code=400, detail="Spreadsheets with external links are blocked for security.")
        except zipfile.BadZipFile:
            raise HTTPException(status_code=400, detail="Corrupted XLSX file.")
    elif ext == "xls" and not data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        raise HTTPException(status_code=400, detail="Invalid XLS file signature.")
    elif ext == "csv" and b"\x00" in data[:4096]:
        raise HTTPException(status_code=400, detail="File appears to be binary, not a valid CSV.")
    return ext


def sanitize_csv_cell(value):
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return "'" + value
    return value


def _supabase_config() -> tuple[str, str, str]:
    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        raise HTTPException(status_code=503, detail="Cloud storage is not configured on the backend.")
    base = settings.SUPABASE_URL.rstrip("/")
    bucket = settings.SUPABASE_STORAGE_BUCKET
    headers = {
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
    }
    return base, bucket, headers


def _storage_request(method: str, endpoint: str, **kwargs: Any) -> httpx.Response:
    base, _, headers = _supabase_config()
    try:
        response = httpx.request(
            method, f"{base}/storage/v1{endpoint}",
            headers={**headers, **kwargs.pop("headers", {})},
            timeout=30.0, **kwargs,
        )
        response.raise_for_status()
        return response
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:300]
        raise HTTPException(status_code=502, detail=f"Cloud storage request failed: {detail}") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Could not connect to cloud storage.") from exc


def _remote_key(path_str: str) -> str:
    if not path_str.startswith(REMOTE_PREFIX):
        raise ValueError("Not a Supabase storage path")
    return path_str[len(REMOTE_PREFIX):]


def _remote_usage_bytes() -> int:
    _, bucket, _ = _supabase_config()
    total = 0
    pending = [""]
    while pending:
        prefix = pending.pop()
        offset = 0
        while True:
            response = _storage_request(
                "POST", f"/object/list/{quote(bucket, safe='')}",
                json={"prefix": prefix, "limit": 1000, "offset": offset},
            )
            entries = response.json()
            if not isinstance(entries, list) or not entries:
                break
            for entry in entries:
                name = entry.get("name", "")
                metadata = entry.get("metadata") or {}
                if metadata.get("size") is not None:
                    total += int(metadata["size"])
                elif name:
                    pending.append(f"{prefix}{name}/")
            if len(entries) < 1000:
                break
            offset += len(entries)
    return total


def _remote_object_size(key: str) -> int:
    _, bucket, _ = _supabase_config()
    parent, _, filename = key.rpartition("/")
    response = _storage_request(
        "POST", f"/object/list/{quote(bucket, safe='')}",
        json={"prefix": parent, "limit": 1000, "offset": 0},
    )
    for entry in response.json():
        if entry.get("name") == filename:
            return int((entry.get("metadata") or {}).get("size") or 0)
    return 0


def storage_usage_bytes() -> int:
    if settings.STORAGE_MODE.lower() == "supabase":
        return _remote_usage_bytes()
    root = settings.storage_dir
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file())


def save_workspace_file(workspace_id: str, relative_name: str, data: bytes) -> str:
    safe_name = os.path.basename(relative_name)
    if settings.STORAGE_MODE.lower() == "supabase":
        _, bucket, _ = _supabase_config()
        key = f"{workspace_id}/{safe_name}"
        # Serialize quota check + upload across backend workers on PostgreSQL.
        # The transaction-scoped advisory lock is released automatically on exit.
        from sqlalchemy import text
        from app.core.database import engine

        with engine.begin() as connection:
            if connection.dialect.name == "postgresql":
                connection.execute(text("SELECT pg_advisory_xact_lock(:lock_id)"), {"lock_id": 726184205})
            previous_size = _remote_object_size(key)
            used_bytes = storage_usage_bytes()
            if used_bytes - previous_size + len(data) > settings.SUPABASE_STORAGE_MAX_BYTES:
                limit_mb = settings.SUPABASE_STORAGE_MAX_BYTES / (1024 * 1024)
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Cloud storage quota reached ({limit_mb:.0f} MiB). Delete unused datasets or reports before uploading more files.",
                )
            _storage_request(
                "POST", f"/object/{quote(bucket, safe='')}/{quote(key, safe='/')}",
                content=data,
                headers={"Content-Type": "application/octet-stream", "x-upsert": "true"},
            )
        return REMOTE_PREFIX + key

    ws_dir = settings.storage_dir / workspace_id
    ws_dir.mkdir(parents=True, exist_ok=True)
    target = ws_dir / safe_name
    target.write_bytes(data)
    return str(target)


def read_workspace_file(path_str: str) -> bytes:
    if not path_str:
        raise HTTPException(status_code=404, detail="Stored file path is missing.")
    if path_str.startswith(REMOTE_PREFIX):
        _, bucket, _ = _supabase_config()
        key = _remote_key(path_str)
        response = _storage_request(
            "GET", f"/object/{quote(bucket, safe='')}/{quote(key, safe='/')}"
        )
        return response.content
    path = Path(path_str)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Stored file not found.")
    return path.read_bytes()


def delete_workspace_file(path_str: str) -> None:
    if not path_str:
        return
    if path_str.startswith(REMOTE_PREFIX):
        _, bucket, _ = _supabase_config()
        key = _remote_key(path_str)
        _storage_request(
            "DELETE", f"/object/{quote(bucket, safe='')}",
            json={"prefixes": [key]},
        )
        return
    try:
        path = Path(path_str)
        if path.is_file():
            path.unlink()
    except OSError:
        pass
