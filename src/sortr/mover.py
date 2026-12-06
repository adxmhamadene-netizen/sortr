"""Apply a plan, log the moves, and undo them."""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

from . import config
from .matcher import Plan


def _free_path(dest: Path) -> Path:
    """Never overwrite: file.pdf -> file (1).pdf -> file (2).pdf ..."""
    if not dest.exists():
        return dest
    i = 1
    while True:
        candidate = dest.with_name(f"{dest.stem} ({i}){dest.suffix}")
        if not candidate.exists():
            return candidate
        i += 1


def history_path() -> Path:
    return config.config_dir() / "history.json"


def _load_history() -> list:
    p = history_path()
    return json.loads(p.read_text()) if p.exists() else []


def _save_history(history: list) -> None:
    p = history_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(history, indent=2))


def apply(plan: Plan) -> list[tuple[Path, Path]]:
    """Move every file in the plan. Returns (original, new_location) pairs."""
    done = []
    for src, dest in plan.moves:
        dest.parent.mkdir(parents=True, exist_ok=True)
        final = _free_path(dest)
        shutil.move(str(src), str(final))
        done.append((src, final))
    if done:
        history = _load_history()
        history.append({
            "time": datetime.now().isoformat(timespec="seconds"),
            "moves": [[str(s), str(d)] for s, d in done],
        })
        _save_history(history)
    return done


def undo() -> list[tuple[Path, Path]]:
    """Reverse the most recent run. Returns (moved_from, restored_to) pairs."""
    history = _load_history()
    if not history:
        return []
    last = history.pop()
    restored = []
    for src, dest in reversed(last["moves"]):
        src, dest = Path(src), Path(dest)
        if not dest.exists():
            continue  # user already moved/deleted it
        src.parent.mkdir(parents=True, exist_ok=True)
        back = _free_path(src)
        shutil.move(str(dest), str(back))
        restored.append((dest, back))
    _save_history(history)
    return restored
