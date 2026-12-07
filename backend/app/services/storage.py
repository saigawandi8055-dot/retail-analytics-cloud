import hashlib
import os
import zipfile
from pathlib import Path
from typing import Tuple
from fastapi import HTTPException, status
from app.core.config import settings

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_magic_bytes(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in ("csv", "xlsx", "xls"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Only CSV, XLSX, and XLS are supported.",
        )

    if len(data) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if ext == "xlsx":
        # XLSX is a ZIP archive starting with PK\x03\x04
        if not data.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid XLSX file signature.",
            )
        # Check for macros (vbaProject.bin) or zip-bomb / excessive uncompressed size
        try:
            import io
            with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
                total_uncompressed = sum(info.file_size for info in zf.infolist())
                if total_uncompressed > 200 * 1024 * 1024:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="XLSX archive exceeds safe uncompressed size limit.",
                    )
                for name in zf.namelist():
                    lower_name = name.lower()
                    if "vbaproject.bin" in lower_name or lower_name.endswith(".bin"):
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Macro-enabled spreadsheets are blocked for security.",
                        )
                    if "externallinks" in lower_name:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Spreadsheets with external links are blocked for security.",
                        )
        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Corrupted XLSX file.",
            )
    elif ext == "xls":
        # OLE2 Compound Document signature
        if not data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid XLS file signature.",
            )
    elif ext == "csv":
        # Reject obvious binary files disguised as CSV
        if b"\x00" in data[:4096]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File appears to be binary, not a valid CSV.",
            )

    return ext


def sanitize_csv_cell(value):
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return "'" + value
    return value


def save_workspace_file(workspace_id: str, relative_name: str, data: bytes) -> str:
    ws_dir = settings.storage_dir / workspace_id
    ws_dir.mkdir(parents=True, exist_ok=True)
    safe_name = os.path.basename(relative_name)
    target = ws_dir / safe_name
    target.write_bytes(data)
    return str(target)


def delete_workspace_file(path_str: str) -> None:
    if not path_str:
        return
    try:
        p = Path(path_str)
        if p.exists() and p.is_file():
            p.unlink()
    except OSError:
        pass
