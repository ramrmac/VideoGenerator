from pathlib import Path

from core.validator import validate_html


def find_html_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        raise NotADirectoryError(f"No existe la carpeta de entrada: {directory}")
    return sorted(
        path
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in (".html", ".htm")
    )


__all__ = ["find_html_files", "validate_html"]
