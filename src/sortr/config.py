"""Load, save, and validate the keyword -> folder config."""

from __future__ import annotations

import os
import re
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib
from pathlib import Path

DEFAULT_ROOT = Path.home() / "School"

# letters, optional single separator, digits, optional one-letter suffix
KEYWORD_RE = re.compile(r"^([A-Za-z]+)[ _-]?([0-9]+)([A-Za-z]?)$")


def canonical(keyword: str) -> str:
    """Turn 'dsc 190' / 'Dsc-190' / 'DSC190' into 'DSC190'.

    Raises ValueError if it isn't letters + numbers + optional letter.
    """
    m = KEYWORD_RE.match(keyword.strip())
    if not m:
        raise ValueError(
            f"'{keyword}' is not a valid keyword "
            "(use letters then numbers, like DSC190 or CSE151A)"
        )
    letters, digits, suffix = m.groups()
    return (letters + digits + suffix).upper()


def config_dir() -> Path:
    base = os.environ.get("SORTR_HOME")
    return Path(base).expanduser() if base else Path.home() / ".config" / "sortr"


def config_path() -> Path:
    return config_dir() / "config.toml"


def load() -> dict:
    """Return {"root": Path, "keywords": {KEYWORD: Path}}."""
    path = config_path()
    if not path.exists():
        return {"root": DEFAULT_ROOT, "keywords": {}}
    data = tomllib.loads(path.read_text())
    root = Path(data.get("root", str(DEFAULT_ROOT))).expanduser()
    keywords = {k: Path(v).expanduser() for k, v in data.get("keywords", {}).items()}
    return {"root": root, "keywords": keywords}


def _quote(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def save(cfg: dict) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"root = {_quote(str(cfg['root']))}", "", "[keywords]"]
    for k, v in sorted(cfg["keywords"].items()):
        lines.append(f"{_quote(k)} = {_quote(str(v))}")
    path.write_text("\n".join(lines) + "\n")


def add_keyword(cfg: dict, keyword: str, dest: Path | None = None) -> tuple[str, Path]:
    key = canonical(keyword)
    if key in cfg["keywords"]:
        raise ValueError(f"{key} is already a keyword")
    target = dest.expanduser() if dest else cfg["root"] / key
    cfg["keywords"][key] = target
    return key, target


def remove_keyword(cfg: dict, keyword: str) -> str:
    key = canonical(keyword)
    if key not in cfg["keywords"]:
        raise KeyError(f"{key} is not a keyword")
    del cfg["keywords"][key]
    return key
