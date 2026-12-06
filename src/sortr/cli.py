"""Command-line interface for sortr."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import config, matcher, mover


def _short(p: Path) -> str:
    try:
        return "~/" + str(p.relative_to(Path.home()))
    except ValueError:
        return str(p)


def cmd_add(args) -> int:
    cfg = config.load()
    dest = Path(args.to) if args.to else None
    code = 0
    for kw in args.keywords:
        try:
            key, target = config.add_keyword(cfg, kw, dest)
            print(f"added {key} -> {_short(target)}")
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            code = 1
    config.save(cfg)
    return code


def cmd_remove(args) -> int:
    cfg = config.load()
    code = 0
    for kw in args.keywords:
        try:
            print(f"removed {config.remove_keyword(cfg, kw)}")
        except (KeyError, ValueError) as e:
            print(f"error: {e.args[0]}", file=sys.stderr)
            code = 1
    config.save(cfg)
    return code


def cmd_list(args) -> int:
    cfg = config.load()
    if not cfg["keywords"]:
        print("No keywords yet. Add one with: sortr add DSC190")
        return 0
    width = max(len(k) for k in cfg["keywords"])
    for k, v in sorted(cfg["keywords"].items()):
        print(f"{k:<{width}}  ->  {_short(v)}")
    return 0


def cmd_root(args) -> int:
    cfg = config.load()
    if args.path is None:
        print(_short(cfg["root"]))
        return 0
    cfg["root"] = Path(args.path).expanduser().resolve()
    config.save(cfg)
    print(f"default folder set to {_short(cfg['root'])} (applies to new keywords)")
    return 0


def cmd_run(args) -> int:
    cfg = config.load()
    if not cfg["keywords"]:
        print("No keywords yet. Add one with: sortr add DSC190")
        return 1
    folder = Path(args.folder).expanduser()
    if not folder.is_dir():
        print(f"error: {folder} is not a folder", file=sys.stderr)
        return 1

    p = matcher.plan(folder, cfg, recursive=args.recursive)

    for path, hits in p.conflicts:
        print(f"CONFLICT  {path.name}: two conflicting keys in one file name "
              f"({', '.join(hits)}), skipped")

    if not p.moves:
        print("Nothing to move.")
        return 0

    if args.dry_run:
        for src, dest in p.moves:
            print(f"would move  {src.name}  ->  {_short(dest.parent)}/")
        print(f"\n{len(p.moves)} file(s) would move. Run without --dry-run to do it.")
        return 0

    for src, dest in mover.apply(p):
        print(f"moved  {src.name}  ->  {_short(dest.parent)}/")
    print("\nUndo with: sortr undo")
    return 0


def cmd_undo(args) -> int:
    restored = mover.undo()
    if not restored:
        print("Nothing to undo.")
        return 0
    for _, back in restored:
        print(f"restored  {back.name}  ->  {_short(back.parent)}/")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sortr",
        description="Sort files into folders by course keywords like DSC190.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="track one or more keywords")
    p.add_argument("keywords", nargs="+")
    p.add_argument("--to", help="custom destination folder")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("remove", help="stop tracking keywords")
    p.add_argument("keywords", nargs="+")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("list", help="show keywords and their folders")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("root", help="show or set the default parent folder")
    p.add_argument("path", nargs="?")
    p.set_defaults(func=cmd_root)

    p = sub.add_parser("run", help="sort the files in a folder")
    p.add_argument("folder", nargs="?", default="~/Downloads")
    p.add_argument("-n", "--dry-run", action="store_true",
                   help="preview without moving anything")
    p.add_argument("-r", "--recursive", action="store_true",
                   help="include files in subfolders")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("undo", help="reverse the last run")
    p.set_defaults(func=cmd_undo)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)
