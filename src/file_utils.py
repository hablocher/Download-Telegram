"""Utilitários de sistema de arquivos: sanitização de nomes, espaço em disco e formatação."""

from __future__ import annotations

import os
import re
import shutil

_INVALID_WIN_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_WINDOWS_RESERVED_NAMES = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)
DISK_SAFETY_MARGIN_BYTES = 50 * 1024 * 1024  # 50 MB


def sanitize_filename(filename: str, fallback: str = "arquivo") -> str:
    """Remove path traversal, caracteres inválidos e nomes reservados do Windows."""
    base = os.path.basename(filename or "").strip()
    cleaned = _INVALID_WIN_CHARS_RE.sub("_", base).rstrip(" .")
    if not cleaned:
        return fallback
    stem, ext = os.path.splitext(cleaned)
    if stem.upper() in _WINDOWS_RESERVED_NAMES:
        cleaned = f"_{stem}{ext}"
    return cleaned


def format_bytes(num_bytes: float) -> str:
    """Formata bytes em unidade legível (B, KB, MB, GB)."""
    size = max(0.0, float(num_bytes))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} GB"


def has_enough_disk_space(
    target_dir: str,
    required_bytes: int,
    safety_margin_bytes: int = DISK_SAFETY_MARGIN_BYTES,
) -> tuple[bool, int]:
    """Verifica se há espaço livre suficiente antes de iniciar um download."""
    if required_bytes <= 0:
        return True, 0
    check_dir = (
        target_dir if os.path.isdir(target_dir) else os.path.dirname(target_dir) or "."
    )
    try:
        free_bytes = shutil.disk_usage(check_dir).free
        return free_bytes >= (required_bytes + safety_margin_bytes), int(free_bytes)
    except OSError:
        return True, 0
