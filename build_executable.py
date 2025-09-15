#!/usr/bin/env python3
"""Build executable distributions for multiple platforms"""

import os
import shutil
import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str]) -> None:
    """Run a command and handle errors"""
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error running command {' '.join(cmd)}: {e}")
        sys.exit(1)


def build_executable():
    """Build executable using PyInstaller"""
    # Clean previous builds
    if Path("dist").exists():
        shutil.rmtree("dist")
    if Path("build").exists():
        shutil.rmtree("build")

    # Build executable
    cmd = [
        "uv", "run", "pyinstaller",
        "--onefile",
        "--name", "code-clis",
        "--console",
        "src/code_clis/main.py"
    ]

    print("Building executable...")
    run_command(cmd)

    print("✅ Executable built successfully!")
    print(f"📦 Location: {Path('dist/code-clis').absolute()}")


if __name__ == "__main__":
    build_executable()