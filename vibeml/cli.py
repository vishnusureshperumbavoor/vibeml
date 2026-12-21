"""``vibeml`` CLI entry point.

Engine commands (``dataset``, ``train``, ``gpu``, ``publish``, ``doctor``)
are delegated unchanged to ``vsptrainagents``; ``vibeml`` adds its own
``--version`` and the ``studio`` launcher.
"""

from __future__ import annotations

import sys

from vibeml import __version__


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in {"--version", "-V"}:
        print(f"vibeml {__version__}")
        return 0
    if args and args[0] == "studio":
        from vibeml.studio import cmd_studio

        return cmd_studio(args[1:])
    from vsptrainagents.cli import main as engine_main

    return int(engine_main(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
