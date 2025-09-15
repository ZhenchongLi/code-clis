#!/usr/bin/env python3
"""
Development Environment Setup Script

This script helps AI tools and developers quickly set up the development
environment for code-clis project.
"""

import os
import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str], description: str, check: bool = True) -> bool:
    """Run a command with error handling"""
    print(f"🔧 {description}...")
    try:
        result = subprocess.run(cmd, check=check, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} completed")
            if result.stdout.strip():
                print(f"   Output: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ {description} failed: {result.stderr}")
            return False
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        return False
    except FileNotFoundError:
        print(f"❌ Command not found: {cmd[0]}")
        return False


def check_python_version():
    """Check Python version"""
    if sys.version_info < (3, 11):
        print("❌ Python 3.11+ required")
        return False
    print(f"✅ Python {sys.version.split()[0]} OK")
    return True


def check_uv_installed():
    """Check if uv is installed"""
    try:
        result = subprocess.run(["uv", "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ uv installed: {result.stdout.strip()}")
            return True
    except FileNotFoundError:
        pass

    print("❌ uv not found. Installing...")
    return install_uv()


def install_uv():
    """Install uv package manager"""
    try:
        # Install uv using the official installer
        result = subprocess.run([
            "curl", "-LsSf", "https://astral.sh/uv/install.sh"
        ], capture_output=True, text=True, check=True)

        if result.returncode == 0:
            installer_script = result.stdout
            subprocess.run(["sh"], input=installer_script, text=True, check=True)
            print("✅ uv installed successfully")
            return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    # Fallback to pip
    return run_command([sys.executable, "-m", "pip", "install", "uv"], "Installing uv with pip")


def setup_development_environment():
    """Set up the development environment"""
    print("🚀 Setting up code-clis development environment")
    print("=" * 50)

    # Check prerequisites
    if not check_python_version():
        sys.exit(1)

    if not check_uv_installed():
        print("❌ Failed to install uv")
        sys.exit(1)

    # Install dependencies
    if not run_command(["uv", "pip", "install", "-e", "."], "Installing code-clis in development mode"):
        sys.exit(1)

    # Install development dependencies
    if not run_command(["uv", "pip", "install", "-e", ".[dev]"], "Installing development dependencies"):
        # Try alternative approach
        dev_deps = ["pytest>=8.0", "mypy>=1.11", "black>=24.0", "ruff>=0.6.0", "pytest-cov>=5.0"]
        for dep in dev_deps:
            run_command(["uv", "pip", "install", dep], f"Installing {dep}", check=False)

    # Make scripts executable
    scripts = ["./code-clis", "./install-deps.py", "./setup-dev.py"]
    for script in scripts:
        if Path(script).exists():
            os.chmod(script, 0o755)
            print(f"✅ Made {script} executable")

    # Run initial tests
    print("\n🧪 Running initial tests...")
    if run_command(["uv", "run", "python", "-m", "pytest", "--version"], "Checking pytest", check=False):
        run_command(["uv", "run", "python", "-m", "pytest", "-v"], "Running tests", check=False)

    # Verify installation
    print("\n🔍 Verifying installation...")
    if run_command(["uv", "run", "./code-clis", "--help"], "Testing code-clis CLI"):
        print("✅ code-clis CLI working")

    if run_command(["uv", "run", "./code-clis", "list"], "Testing code-clis tools"):
        print("✅ All tools loaded successfully")

    # Show next steps
    print("\n🎉 Development environment setup complete!")
    print("\n📋 Next steps:")
    print("   1. Read AI_SELF_DEVELOPMENT.md for development guidelines")
    print("   2. Try: ./code-clis --help")
    print("   3. Try: ./code-clis ollama status")
    print("   4. Run tests: uv run pytest")
    print("   5. Format code: uv run black src/ tests/")
    print("   6. Lint code: uv run ruff check src/ tests/")
    print("\n🤖 AI Development:")
    print("   - Claude Code: Open this project in Claude Code")
    print("   - MCP Integration: See MCP_SETUP.md")
    print("   - Self-development: See AI_SELF_DEVELOPMENT.md")


def main():
    """Main setup function"""
    try:
        setup_development_environment()
    except KeyboardInterrupt:
        print("\n❌ Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()