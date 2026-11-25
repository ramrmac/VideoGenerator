from __future__ import annotations

from pathlib import Path


def validate_html(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el archivo HTML: {path}")
    if not path.is_file():
        raise ValueError(f"La ruta no es un archivo: {path}")
    if path.suffix.lower() not in (".html", ".htm"):
        raise ValueError(f"El archivo debe tener extensión .html o .htm: {path}")
    try:
        content = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"El HTML no está codificado en UTF-8: {path}") from exc
    if not content.strip():
        raise ValueError(f"El archivo HTML está vacío: {path}")
