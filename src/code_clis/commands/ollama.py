"""Ollama management CLI commands"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import click
import httpx
from rich.console import Console
from rich.table import Table

from ..shared.utils import CLIContext, print_error, print_info, print_success

console = Console()


class OllamaManager:
    """Manages Ollama server and models"""

    def __init__(self, port: int = 11434):
        self.port = port
        self.script_dir = Path.cwd()
        self.pid_file = self.script_dir / ".ollama_server.pid"
        self.log_file = self.script_dir / "ollama_server.log"

    def is_server_listening(self) -> bool:
        """Check if Ollama server is listening"""
        try:
            with httpx.Client(timeout=2.0) as client:
                response = client.get(f"http://127.0.0.1:{self.port}/api/tags")
                return response.status_code == 200
        except (httpx.RequestError, httpx.TimeoutException):
            return False

    def start_server(self) -> bool:
        """Start Ollama server in background"""
        if self.is_server_listening():
            print_info(f"Server already listening on :{self.port}")
            return True

        # Clean up stale PID file
        if self.pid_file.exists():
            try:
                pid = int(self.pid_file.read_text().strip())
                try:
                    os.kill(pid, 0)  # Check if process exists
                    print_info(
                        f"Found existing server process (PID {pid}), but port not detected"
                    )
                    print_info(
                        "Proceeding to start another; old PID file will be overwritten"
                    )
                except OSError:
                    pass
            except (ValueError, OSError):
                pass

        print_info("Starting ollama server in background...")

        try:
            # Start server in background
            with open(self.log_file, "a") as log_f:
                process = subprocess.Popen(
                    ["ollama", "serve"],
                    stdout=log_f,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )

            # Save PID
            self.pid_file.write_text(str(process.pid))

            # Wait for server to be ready (up to 10 seconds)
            for _ in range(20):
                if self.is_server_listening():
                    print_success(
                        f"Server is up on :{self.port}. Logs: {self.log_file}"
                    )
                    return True
                time.sleep(0.5)

            print_error(f"Server did not become ready. Check logs: {self.log_file}")
            return False

        except FileNotFoundError:
            print_error("Ollama command not found. Please install Ollama first.")
            return False
        except Exception as e:
            print_error(f"Failed to start server: {e}")
            return False

    def stop_server(self) -> bool:
        """Stop Ollama server"""
        if self.pid_file.exists():
            try:
                pid = int(self.pid_file.read_text().strip())
                try:
                    print_info(f"Stopping server PID {pid}...")
                    os.kill(pid, signal.SIGTERM)

                    # Wait for graceful shutdown
                    for _ in range(10):
                        try:
                            os.kill(pid, 0)
                            time.sleep(0.3)
                        except OSError:
                            break

                    # Force kill if still running
                    try:
                        os.kill(pid, 0)
                        print_info(f"Sending SIGKILL to server PID {pid}...")
                        os.kill(pid, signal.SIGKILL)
                    except OSError:
                        pass

                except OSError:
                    print_info(
                        "No running server found for PID file. Cleaning stale PID."
                    )

                self.pid_file.unlink()
                print_success("Server stopped")
                return True

            except (ValueError, OSError):
                print_error("Invalid PID file")
                self.pid_file.unlink()
                return False
        else:
            if self.is_server_listening():
                print_info("Server appears to be running but PID file missing")
                print_info("Please stop it manually or use system tools")
                return False
            else:
                print_info("Server not running")
                return True

    def get_models(self) -> list[str]:
        """Get list of available models"""
        try:
            result = subprocess.run(
                ["ollama", "list"], capture_output=True, text=True, check=True
            )

            lines = result.stdout.strip().split("\n")[1:]  # Skip header
            models = []
            for line in lines:
                if line.strip():
                    model_name = line.split()[0]
                    models.append(model_name)
            return models

        except (subprocess.CalledProcessError, FileNotFoundError):
            return []

    def ensure_model(self, model: str) -> bool:
        """Ensure model exists, prompt to pull if not"""
        try:
            subprocess.run(["ollama", "show", model], capture_output=True, check=True)
            return True
        except subprocess.CalledProcessError:
            print_info(f"Model '{model}' not found locally")
            if click.confirm("Pull it now?"):
                return self.pull_model(model)
            else:
                print_error(f"Model '{model}' not available. Aborting.")
                return False

    def pull_model(self, model: str) -> bool:
        """Pull a model"""
        try:
            print_info(f"Pulling model '{model}'...")
            subprocess.run(["ollama", "pull", model], check=True)
            print_success(f"Model '{model}' pulled successfully")
            return True
        except subprocess.CalledProcessError:
            print_error(f"Failed to pull model '{model}'")
            return False

    def run_model(self, model: str, prompt: str | None = None) -> bool:
        """Run a model interactively or with a prompt"""
        if not self.ensure_model(model):
            return False

        try:
            if prompt:
                print_info(f"Running one-shot prompt on '{model}'...")
                subprocess.run(["ollama", "run", model, "-p", prompt], check=True)
            else:
                print_info(
                    f"Starting interactive session with '{model}' (Ctrl+C to exit)..."
                )
                subprocess.run(["ollama", "run", model], check=True)
            return True
        except subprocess.CalledProcessError:
            print_error(f"Failed to run model '{model}'")
            return False
        except KeyboardInterrupt:
            print_info("\nSession ended")
            return True


@click.group(name="ollama")
@click.pass_obj
def ollama(cli_ctx: CLIContext) -> None:
    """🦙 Ollama management commands

    Manage Ollama server and models with convenient CLI commands.
    Based on the functionality from run_ollama.sh script.

    **Examples:**
    ```bash
    # Start Ollama server
    code-clis ollama start

    # Check status
    code-clis ollama status

    # Run a model interactively
    code-clis ollama run llama3.2

    # Run with a prompt
    code-clis ollama run llama3.2 --prompt "Hello, how are you?"

    # Pull a model
    code-clis ollama pull llama3.2:latest
    ```
    """
    pass


@ollama.command()
@click.option("--port", default=11434, help="Port to run Ollama server on")
@click.pass_obj
def start(cli_ctx: CLIContext, port: int) -> None:
    """🚀 Start Ollama server in background"""
    manager = OllamaManager(port)
    if not manager.start_server():
        sys.exit(1)


@ollama.command()
@click.option("--port", default=11434, help="Port where Ollama server is running")
@click.pass_obj
def stop(cli_ctx: CLIContext, port: int) -> None:
    """🛑 Stop Ollama server"""
    manager = OllamaManager(port)
    if not manager.stop_server():
        sys.exit(1)


@ollama.command()
@click.option("--port", default=11434, help="Port where Ollama server is running")
@click.pass_obj
def status(cli_ctx: CLIContext, port: int) -> None:
    """📊 Show server and models status"""
    manager = OllamaManager(port)

    # Gather all status information
    server_status = manager.is_server_listening()
    models = manager.get_models()

    # Get running sessions
    running_sessions = []
    try:
        result = subprocess.run(
            ["ollama", "ps"], capture_output=True, text=True, check=True
        )
        if result.stdout.strip():
            # Parse ollama ps output
            lines = result.stdout.strip().split("\n")[1:]  # Skip header
            for line in lines:
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 1:
                        running_sessions.append(
                            {
                                "name": parts[0],
                                "id": parts[1] if len(parts) > 1 else "",
                                "size": parts[2] if len(parts) > 2 else "",
                                "status": "running",
                            }
                        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    # Prepare JSON output
    status_data = {
        "status": "success",
        "message": "Ollama status retrieved",
        "data": {
            "server": {
                "running": server_status,
                "port": port,
                "url": f"http://127.0.0.1:{port}",
            },
            "models": [{"name": model} for model in models],
            "running_sessions": running_sessions,
        },
    }

    # Output based on format preference
    if cli_ctx.json_output:
        cli_ctx.output_json(status_data)
    else:
        # Human-readable output
        if server_status:
            print_success(f"Server: listening on :{port}")
        else:
            print_info(f"Server: not running on :{port}")

        if models:
            print_info("\nLocal models:")
            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("Model Name", style="cyan")
            for model in models:
                table.add_row(model)
            console.print(table)
        else:
            print_info("No local models found")

        if running_sessions:
            print_info("\nRunning sessions:")
            table = Table(show_header=True, header_style="bold green")
            table.add_column("Name", style="cyan")
            table.add_column("ID", style="dim")
            table.add_column("Size", style="yellow")
            for session in running_sessions:
                table.add_row(session["name"], session["id"], session["size"])
            console.print(table)


@ollama.command()
@click.argument("model")
@click.option("--port", default=11434, help="Port where Ollama server is running")
@click.pass_obj
def pull(cli_ctx: CLIContext, model: str, port: int) -> None:
    """📥 Pull a model

    **MODEL**: Model name to pull (e.g., llama3.2, codellama:7b)
    """
    manager = OllamaManager(port)

    # Ensure server is running
    if not manager.is_server_listening():
        if not manager.start_server():
            sys.exit(1)

    if not manager.pull_model(model):
        sys.exit(1)


@ollama.command()
@click.argument("model", required=False)
@click.option("--prompt", "-p", help="One-shot prompt instead of interactive mode")
@click.option("--port", default=11434, help="Port where Ollama server is running")
@click.pass_obj
def run(
    cli_ctx: CLIContext, model: str | None, prompt: str | None, port: int
) -> None:
    """🏃 Run a model interactively or with a prompt

    **MODEL**: Model name to run (optional - will prompt to choose if not provided)
    """
    manager = OllamaManager(port)

    # Ensure server is running
    if not manager.is_server_listening():
        if not manager.start_server():
            sys.exit(1)

    # Choose model if not provided
    if not model:
        models = manager.get_models()
        if not models:
            print_error(
                "No local models found. Use 'code-clis ollama pull <model>' to download one."
            )
            sys.exit(1)

        if len(models) == 1:
            model = models[0]
            print_info(f"Only one local model found; selecting '{model}'")
        else:
            print_info("Available models:")
            for i, m in enumerate(models, 1):
                print(f"  {i}) {m}")

            try:
                choice = click.prompt("Select model number", type=int, default=1)
                if 1 <= choice <= len(models):
                    model = models[choice - 1]
                else:
                    print_error("Invalid selection")
                    sys.exit(1)
            except (ValueError, click.Abort):
                print_error("Selection canceled")
                sys.exit(1)

    if not manager.run_model(model, prompt):
        sys.exit(1)


@ollama.command()
@click.pass_obj
def models(cli_ctx: CLIContext) -> None:
    """📋 List available local models"""
    manager = OllamaManager()
    models = manager.get_models()

    if models:
        print_info("Local models:")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Model Name", style="cyan")
        for model in models:
            table.add_row(model)
        console.print(table)
    else:
        print_info("No local models found")
        print_info("Use 'code-clis ollama pull <model>' to download a model")
