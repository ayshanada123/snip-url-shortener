#!/usr/bin/env python3
"""One command: install, build, seed and serve. Usage: python run.py"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*cmd, cwd=ROOT):
    subprocess.run([str(c) for c in cmd], cwd=cwd, check=True)


def main():
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 or newer is required.")
    npm = shutil.which("npm")
    if not npm:
        sys.exit("Node.js 20.19+ or 22.12+ is required (https://nodejs.org).")
    if not PY.exists():
        run(sys.executable, "-m", "venv", VENV)
    run(PY, "-m", "pip", "install", "-q", "-r", "backend/requirements.txt")
    run(npm, "ci", "--silent", cwd=ROOT / "frontend")
    run(npm, "run", "build", cwd=ROOT / "frontend")
    run(PY, "seed.py", cwd=ROOT / "backend")
    port = os.getenv("PORT", "8000")
    print(f"\nOpen http://localhost:{port}\n")
    run(PY, "-m", "uvicorn", "app.main:create_app", "--factory",
        "--host", os.getenv("HOST", "127.0.0.1"), "--port", port, cwd=ROOT / "backend")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
