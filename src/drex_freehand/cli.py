"""drex-freehand: copy the drex-decide skill into Freehand's skills folder. Standard library only.

Usage: drex-freehand install [--freehand-home PATH] [--force]
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

SKILL_NAME = "drex-decide"
SKILL_FILES = ("SKILL.md", "drex_decide.py")
SOURCE = Path(__file__).resolve().parent / "skill"


def _home(arg):
    return Path(arg or os.environ.get("FREEHAND_HOME") or Path.home() / ".freehand").expanduser()


def _files(root):
    return {name: (root / name).read_bytes() for name in SKILL_FILES if (root / name).is_file()}


def install(args, out=print, err=lambda m: print(m, file=sys.stderr)):
    source = _files(SOURCE)
    if set(source) != set(SKILL_FILES):
        err(f"The package is incomplete, missing: {', '.join(sorted(set(SKILL_FILES) - set(source)))}")
        return 1
    dest = _home(args.freehand_home) / "skills" / SKILL_NAME
    if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
        err(f"{dest} exists and is not a plain directory; remove it by hand and run again.")
        return 1
    if dest.is_dir() and _files(dest) == source and set(os.listdir(dest)) <= set(SKILL_FILES):
        out(f"{dest} is already up to date.")
    else:
        if dest.is_dir():
            if not args.force:
                err(f"{dest} already exists and differs from this version. Run again with --force to replace it.")
                return 1
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        for name, data in source.items():
            (dest / name).write_bytes(data)
        out(f"Installed the {SKILL_NAME} skill to {dest}")
    out("")
    out("Export your Drex key in the shell that starts Freehand (create one at https://console.nace.ai/dashboard,")
    out("under API Keys):")
    out("  export DREX_API_KEY=<your key>")
    out(f"Then check that Freehand sees the skill: freehand skills   (or /{SKILL_NAME} in a session)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="drex-freehand", description="Install the drex-decide skill into Freehand.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("install", help=f"copy the skill to <freehand home>/skills/{SKILL_NAME}")
    p.add_argument("--freehand-home", metavar="PATH", help="Freehand home (default: $FREEHAND_HOME or ~/.freehand)")
    p.add_argument("--force", action="store_true", help="replace an existing, different skill directory")
    return install(parser.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
