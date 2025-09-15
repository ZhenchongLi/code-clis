#!/usr/bin/env bash
set -euo pipefail

# Simple Ollama helper script
# Usage examples:
#   ./run.sh start                 # start ollama server (background)
#   ./run.sh run                   # choose model interactively and run
#   ./run.sh run llama3:latest     # run specific model (interactive)
#   ./run.sh run llama3:latest --prompt "Hello"  # one-shot prompt
#   ./run.sh stop model llama3:latest    # stop a running model
#   ./run.sh stop server           # stop server started by this script
#   ./run.sh status                # show server + models status
#   ./run.sh pull llama3:latest    # pull a model if missing

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="$SCRIPT_DIR/.ollama_server.pid"
LOG_FILE="$SCRIPT_DIR/ollama_server.log"
PORT=11434

log() { printf "[ollama] %s\n" "$*"; }
err() { printf "[ollama][error] %s\n" "$*" 1>&2; }

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    err "Missing command: $1. Please install it first."
    exit 1
  fi
}

server_listening() {
  # Prefer curl to check the HTTP endpoint
  if command -v curl >/dev/null 2>&1; then
    curl -sSf "http://127.0.0.1:${PORT}/api/tags" >/dev/null 2>&1 && return 0 || return 1
  fi
  # Fallback to ss or nc
  if command -v ss >/dev/null 2>&1; then
    ss -ltn "sport = :${PORT}" | awk 'NR>1{exit 0} END{exit 1}' && return 0 || return 1
  fi
  if command -v nc >/dev/null 2>&1; then
    nc -z 127.0.0.1 "${PORT}" >/dev/null 2>&1 && return 0 || return 1
  fi
  # Last resort: assume not listening
  return 1
}

start_server() {
  if server_listening; then
    log "Server already listening on :${PORT}."
    return 0
  fi

  # If a previous PID file exists, ensure process is not alive
  if [[ -f "$PID_FILE" ]]; then
    if ps -p "$(cat "$PID_FILE" 2>/dev/null || echo 0)" >/dev/null 2>&1; then
      log "Found existing server process (PID $(cat "$PID_FILE")), but port not detected."
      log "Proceeding to start another; old PID file will be overwritten."
    fi
  fi

  log "Starting ollama server in background..."
  # Run in background and capture PID
  nohup ollama serve >>"$LOG_FILE" 2>&1 &
  echo $! >"$PID_FILE"

  # Wait for readiness (up to ~10s)
  for i in {1..20}; do
    if server_listening; then
      log "Server is up on :${PORT}. Logs: $LOG_FILE"
      return 0
    fi
    sleep 0.5
  done

  err "Server did not become ready. Check logs: $LOG_FILE"
  exit 1
}

stop_server() {
  if [[ -f "$PID_FILE" ]]; then
    local pid
    pid="$(cat "$PID_FILE" 2>/dev/null || echo)"
    if [[ -n "${pid}" ]] && ps -p "$pid" >/dev/null 2>&1; then
      log "Stopping server PID $pid ..."
      kill "$pid" || true
      # Give it a moment to exit
      for i in {1..10}; do
        if ! ps -p "$pid" >/dev/null 2>&1; then break; fi
        sleep 0.3
      done
      if ps -p "$pid" >/dev/null 2>&1; then
        log "Sending SIGKILL to server PID $pid ..."
        kill -9 "$pid" || true
      fi
    else
      log "No running server found for PID file. Cleaning stale PID."
    fi
    rm -f "$PID_FILE"
  else
    # Try graceful stop by port if PID file is missing
    if server_listening; then
      log "Server appears to be running but PID file missing."
      # Try to detect server PID and offer to kill
      local spid=""
      if command -v lsof >/dev/null 2>&1; then
        spid=$(lsof -t -iTCP:"${PORT}" -sTCP:LISTEN 2>/dev/null | head -n1 || true)
      fi
      if [[ -z "$spid" ]] && command -v ss >/dev/null 2>&1; then
        spid=$(ss -ltnp "sport = :${PORT}" 2>/dev/null | awk -F',' 'NR>1{ for (i=1;i<=NF;i++){ if ($i ~ /pid=/){ sub(/pid=/, "", $i); gsub(/\"/,"",$i); print $i; exit } } }' || true)
      fi
      if [[ -z "$spid" ]] && command -v pgrep >/dev/null 2>&1; then
        spid=$(pgrep -f "ollama serve" | head -n1 || true)
      fi
      if [[ -n "$spid" ]] && ps -p "$spid" >/dev/null 2>&1; then
        log "Detected server PID $spid on :${PORT}."
        read -r -p "Kill it now? [y/N] " ans
        if [[ "${ans:-}" =~ ^[Yy]$ ]]; then
          kill "$spid" || true
          for i in {1..10}; do
            if ! ps -p "$spid" >/dev/null 2>&1; then break; fi
            sleep 0.3
          done
          if ps -p "$spid" >/dev/null 2>&1; then
            log "Sending SIGKILL to $spid ..."
            kill -9 "$spid" || true
          fi
        else
          log "Leaving existing server running."
        fi
      else
        log "Could not determine server PID. Please stop it manually."
      fi
    else
      log "Server not running."
    fi
  fi
}

choose_model() {
  # Lists local models and lets user pick one
  local models
  # `ollama list` output columns: NAME  ID  SIZE  MODIFIED
  # We only want the NAME (which already includes tag like name:tag)
  if ! models=$(ollama list 2>/dev/null | awk 'NR>1{print $1}'); then
    err "Failed to list models. Is ollama installed and running?"
    return 1
  fi

  if [[ -z "$models" ]]; then
    err "No local models found. Use './run.sh pull <model>' to download."
    return 1
  fi

  local arr=()
  while IFS= read -r line; do [[ -n "$line" ]] && arr+=("$line"); done <<<"$models"

  # If only one model, auto-select it
  if (( ${#arr[@]} == 1 )); then
    printf "[ollama] Only one local model found; selecting '%s'\n" "${arr[0]}" 1>&2
    printf "%s" "${arr[0]}"
    return 0
  fi

  # If fzf exists, use it for nicer selection
  if command -v fzf >/dev/null 2>&1; then
    local picked
    picked=$(printf '%s\n' "${arr[@]}" | fzf --prompt='Select model > ' --height=15 --reverse || true)
    if [[ -z "$picked" ]]; then
      err "Selection canceled"
      return 1
    fi
    printf "%s" "$picked"
    return 0
  fi

  # Fallback to numeric menu
  printf "[ollama] Select a model:\n" 1>&2
  local i=1
  for m in "${arr[@]}"; do
    printf " %2d) %s\n" "$i" "$m" 1>&2
    i=$((i+1))
  done
  printf "Enter number [1-%d] (default 1): " "${#arr[@]}" 1>&2
  local sel
  read -r sel || true
  [[ -z "${sel:-}" ]] && sel=1
  if ! [[ "$sel" =~ ^[0-9]+$ ]] || (( sel < 1 || sel > ${#arr[@]} )); then
    err "Invalid selection"
    return 1
  fi
  printf "%s" "${arr[$((sel-1))]}"
}

ensure_model() {
  local model="$1"
  if ollama show "$model" >/dev/null 2>&1; then
    return 0
  fi
  log "Model '$model' not found locally."
  read -r -p "Pull it now? [y/N] " ans
  if [[ "${ans:-}" =~ ^[Yy]$ ]]; then
    ollama pull "$model"
  else
    err "Model '$model' not available. Aborting."
    exit 1
  fi
}

cmd_start() {
  require_cmd ollama
  start_server
}

cmd_status() {
  require_cmd ollama
  if server_listening; then
    log "Server: listening on :${PORT}"
  else
    log "Server: not running"
  fi
  if ollama list >/dev/null 2>&1; then
    echo
    log "Local models:"
    ollama list || true
  fi
  if ollama ps >/dev/null 2>&1; then
    echo
    log "Running sessions:"
    ollama ps || true
  fi
}

cmd_pull() {
  require_cmd ollama
  local model=${1:-}
  if [[ -z "$model" ]]; then
    err "Usage: $0 pull <model>"
    exit 1
  fi
  start_server || true
  ollama pull "$model"
}

cmd_run() {
  require_cmd ollama
  local model=""
  local prompt=""

  # Parse args: run [model] [--prompt "..."]
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --prompt)
        shift; prompt="${1:-}"
        [[ -z "$prompt" ]] && { err "--prompt requires a value"; exit 1; }
        ;;
      --prompt=*)
        prompt="${1#*=}"
        ;;
      --)
        shift; break ;;
      -h|--help)
        cat <<EOF
Usage: $0 run [model] [--prompt "..."]
 - If no model is provided, you will be prompted to select one.
 - With --prompt, performs a one-shot completion; otherwise starts interactive REPL.
EOF
        exit 0
        ;;
      *)
        if [[ -z "$model" ]]; then model="$1"; else err "Unexpected argument: $1"; exit 1; fi
        ;;
    esac
    shift || true
  done

  start_server || true

  if [[ -z "$model" ]]; then
    # Capture only the final line from chooser stdout; drop any UI on stderr
    model="$(choose_model 2>/dev/null | tail -n 1 | tr -d '\r')" || exit 1
    # Trim surrounding whitespace just in case
    model="$(printf '%s' "$model" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
  fi

  ensure_model "$model"

  if [[ -n "$prompt" ]]; then
    log "Running one-shot prompt on '$model'..."
    ollama run "$model" -p "$prompt"
  else
    log "Starting interactive session with '$model' (Ctrl+C to exit) ..."
    ollama run "$model"
  fi
}

cmd_stop() {
  require_cmd ollama
  local target=${1:-}
  case "$target" in
    server)
      stop_server
      ;;
    model)
      local model=${2:-}
      if [[ -z "$model" ]]; then
        err "Usage: $0 stop model <name[:tag]>"
        exit 1
      fi
      log "Stopping model '$model' ..."
      ollama stop "$model" || true
      ;;
    *)
      if [[ -z "$target" ]]; then
        # No args: stop all running models
        if ollama ps >/dev/null 2>&1; then
          local names
          names=$(ollama ps | awk 'NR>1{print $1}') || true
          if [[ -z "$names" ]]; then
            log "No running models to stop."
          else
            log "Stopping all running models..."
            while IFS= read -r n; do
              [[ -z "$n" ]] && continue
              ollama stop "$n" || true
            done <<<"$names"
          fi
        fi
      else
        err "Usage: $0 stop [server | model <name>]"
        exit 1
      fi
      ;;
  esac
}

usage() {
  cat <<EOF
Ollama helper

Usage:
  $0 start                      Start ollama server in background
  $0 run [model] [--prompt "..."]  Run a model (interactive or one-shot)
  $0 stop [server | model <name>]  Stop server or a running model (default: stop all models)
  $0 status                     Show server + models status
  $0 pull <model>               Pull a model

Examples:
  $0 start
  $0 run                        # choose model interactively
  $0 run llama3:latest --prompt "Hello"
  $0 stop server
  $0 stop model llama3
  $0 status
  $0 pull llama3:8b
EOF
}

main() {
  local cmd=${1:-}
  shift || true
  case "$cmd" in
    start)  cmd_start "$@" ;;
    run)    cmd_run   "$@" ;;
    stop)   cmd_stop  "$@" ;;
    status) cmd_status "$@" ;;
    pull)   cmd_pull  "$@" ;;
    -h|--help|help|"") usage ;;
    *) err "Unknown command: $cmd"; echo; usage; exit 1 ;;
  esac
}

main "$@"
