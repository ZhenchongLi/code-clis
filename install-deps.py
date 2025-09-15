#!/usr/bin/env python3
"""
Dependency installer script for Code CLI Tools

This script ensures all dependencies are installed before first run.
"""

import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str], description: str) -> bool:
    """Run a command and return success status"""
    try:
        print(f"🔧 {description}...")
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        if e.stdout:
            print("STDOUT:", e.stdout)
        if e.stderr:
            print("STDERR:", e.stderr)
        return False
    except FileNotFoundError:
        print(f"❌ Command not found: {cmd[0]}")
        return False


def check_python_version():
    """Check if Python version is adequate"""
    if sys.version_info < (3, 11):
        print(f"❌ Python 3.11+ required, current: {sys.version}")
        return False
    print(f"✅ Python version OK: {sys.version.split()[0]}")
    return True


def install_with_uv():
    """Try to install dependencies with uv"""
    return run_command(["uv", "pip", "install", "-e", "."], "Installing with uv")


def install_with_pip():
    """Try to install dependencies with pip"""
    return run_command([sys.executable, "-m", "pip", "install", "-e", "."], "Installing with pip")


def main():
    """Main installation process"""
    print("📦 Code CLI Tools - Dependency Installation")
    print("=" * 50)

    # Check Python version
    if not check_python_version():
        sys.exit(1)

    # Try uv first, fallback to pip
    if install_with_uv() or install_with_pip():
        print("\n✅ Installation completed successfully!")
        print("\nYou can now use:")
        print("  ./code-clis --help")
        print("  ./code-clis ollama status")
        print("  ./code-clis doc2md convert file.pdf")
    else:
        print("\n❌ Installation failed!")
        print("\nPlease install dependencies manually:")
        print("  uv pip install -e .")
        print("  or: pip install -e .")
        sys.exit(1)


if __name__ == "__main__":
    main()