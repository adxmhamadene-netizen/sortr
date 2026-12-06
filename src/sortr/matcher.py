"""Decide which files go where, using strict keyword matching."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .config import KEYWORD_RE


def keyword_pattern(keyword: str) -> re.Pattern:
    """Build the search pattern for a canonical keyword like DSC190.

    - letters, optional ONE of space/-/_, digits, suffix  (order fixed)
    - case-insensitive
    - can't touch another letter or digit on either side
    """
    letters, digits, suffix = KEYWORD_RE.match(keyword).groups()
    return re.compile(
        rf"(?<![A-Za-z0-9]){letters}[ _-]?{digits}{suffix}(?![A-Za-z0-9])",
        re.IGNORECASE,
    )


def match_keywords(filename: str, keywords: list[str]) -> list[str]:
    """Return every keyword that appears in the file name."""
    return [k for k in keywords if keyword_pattern(k).search(filename)]


@dataclass
class Plan:
    moves: list[tuple[Path, Path]] = field(default_factory=list)
    conflicts: list[tuple[Path, list[str]]] = field(default_factory=list)
    unmatched: list[Path] = field(default_factory=list)


def plan(folder: Path, cfg: dict, recursive: bool = False) -> Plan:
    """Look at files in folder (name only) and decide what to do with each."""
    result = Plan()
    keywords = cfg["keywords"]
    dest_dirs = {p.resolve() for p in keywords.values()}
    files = folder.rglob("*") if recursive else folder.iterdir()

    for path in sorted(files):
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.parent.resolve() in dest_dirs:
            continue  # already in a keyword folder
        hits = match_keywords(path.name, list(keywords))
        if len(hits) == 1:
            result.moves.append((path, keywords[hits[0]] / path.name))
        elif len(hits) > 1:
            result.conflicts.append((path, hits))
        else:
            result.unmatched.append(path)
    return result
