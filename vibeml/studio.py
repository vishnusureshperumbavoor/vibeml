"""``vibeml studio`` launcher for the Vibe-ML-Studio web app.

The Studio (FastAPI server + MCP bridge + Vite frontend) lives in its own
repository; this module only locates it and manages its three processes.
No shell strings are built: every command is an argument list.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

STUDIO_URL = "http://localhost:5173"
SERVER_COMMANDS = (
    ("server", ["npm", "run", "start:server"]),
    ("mcp", ["npm", "run", "start:mcp"]),
    ("client", ["npm", "run", "start"]),
)


def _is_studio_dir(path: Path) -> bool:
    return (path / "package.json").is_file()


def resolve_studio_dir(explicit: str | Path | None = None) -> Path | None:
    """Find the Vibe-ML-Studio checkout.

    An explicit ``--dir`` is authoritative: a bad explicit path is an
    error, never a silent fall-through to some other checkout.  Otherwise
    the order is ``$VIBEML_STUDIO_DIR``, a sibling ``Vibe-ML-Studio`` next
    to this package's repo, then the current directory (or a
    ``Vibe-ML-Studio`` under it).
    """
    if explicit:
        candidate = Path(explicit).expanduser()
        return candidate if _is_studio_dir(candidate) else None
    candidates: list[Path] = []
    env_dir = os.getenv("VIBEML_STUDIO_DIR", "").strip()
    if env_dir:
        candidates.append(Path(env_dir).expanduser())
    package_repo = Path(__file__).resolve().parent.parent
    candidates.append(package_repo.parent / "Vibe-ML-Studio")
    candidates.append(Path.cwd() / "Vibe-ML-Studio")
    candidates.append(Path.cwd())
    for candidate in candidates:
        if _is_studio_dir(candidate):
            return candidate
    return None


def launch_studio(studio_dir: Path, *, open_browser: bool = True) -> int:
    """Start server+MCP+frontend, wait, and stop them together on exit."""
    if shutil.which("npm") is None:
        print("error: npm not found on PATH; install Node.js to run the Studio", file=sys.stderr)
        return 1
    processes = []
    try:
        for label, command in SERVER_COMMANDS:
            print(f"starting {label}: {' '.join(command)}", flush=True)
            processes.append(subprocess.Popen(command, cwd=studio_dir))
        print(f"VibeML Studio: {STUDIO_URL}  (Ctrl+C to stop)", flush=True)
        if open_browser:
            webbrowser.open(STUDIO_URL)
        while True:
            for process in processes:
                code = process.poll()
                if code is not None:
                    print(f"a Studio process exited ({code}); stopping the rest", flush=True)
                    return 1 if code else 0
    except KeyboardInterrupt:
        print("\nstopping Studio...")
        return 0
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()


def cmd_studio(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="vibeml studio", description="Launch Vibe-ML-Studio")
    parser.add_argument("--dir", help="Path to a Vibe-ML-Studio checkout")
    parser.add_argument("--no-open", action="store_true", help="Do not open a browser")
    args = parser.parse_args(argv)

    studio_dir = resolve_studio_dir(args.dir)
    if studio_dir is None:
        print(
            "error: Vibe-ML-Studio checkout not found; clone it next to this repo "
            "or set VIBEML_STUDIO_DIR / pass --dir",
            file=sys.stderr,
        )
        return 1
    return launch_studio(studio_dir, open_browser=not args.no_open)
