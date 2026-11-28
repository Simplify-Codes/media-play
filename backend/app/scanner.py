import os
import re
from pathlib import Path

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v"}


def _natural_key(text: str):
    parts = re.split(r"(\d+)", text)
    return [int(p) if p.isdigit() else p.lower() for p in parts]


def _is_hidden(name: str) -> bool:
    return name.startswith(".") or name.startswith("$")


def find_videos(folder: Path, on_progress=None) -> list[tuple[Path, str]]:
    """Procura vídeos na pasta e em todas as subpastas.

    Retorna (caminho, módulo) em ordem natural. O módulo é o caminho relativo
    da subpasta (ex.: "02 Hooks" ou "02 Hooks / Extras"); vídeos soltos na
    raiz ficam com módulo vazio e aparecem primeiro.
    """
    found: list[tuple[list, Path, str]] = []
    dirs_scanned = 0
    for dirpath, dirnames, filenames in os.walk(folder):
        dirs_scanned += 1
        dirnames[:] = [d for d in dirnames if not _is_hidden(d)]
        rel_parts = Path(dirpath).relative_to(folder).parts
        section = " / ".join(clean_name(part) for part in rel_parts)
        dir_key = [_natural_key(part) for part in rel_parts]
        for name in filenames:
            path = Path(dirpath) / name
            if path.suffix.lower() in VIDEO_EXTENSIONS and not _is_hidden(name):
                found.append((dir_key, path, section))
        if on_progress:
            on_progress(dirs_scanned, len(found))
    found.sort(key=lambda item: (item[0], _natural_key(item[1].stem)))
    return [(path, section) for _, path, section in found]


def is_video(path: Path) -> bool:
    return path.suffix.lower() in VIDEO_EXTENSIONS


def clean_name(name: str) -> str:
    return name.replace("_", " ").replace("-", " ").strip()


def title_from_filename(path: Path) -> str:
    return clean_name(path.stem)
