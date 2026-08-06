import re
from pathlib import Path

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v"}


def _natural_key(path: Path):
    parts = re.split(r"(\d+)", path.stem)
    return [int(p) if p.isdigit() else p.lower() for p in parts]


def find_videos(folder: Path) -> list[Path]:
    videos = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS]
    videos.sort(key=_natural_key)
    return videos


def title_from_filename(path: Path) -> str:
    return path.stem.replace("_", " ").replace("-", " ").strip()
