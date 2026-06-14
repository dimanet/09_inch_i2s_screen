#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/dimanet/09_inch_i2s_screen.git}"
APP_DIR="${APP_DIR:-$HOME/cpu-oled}"
SERVICE_NAME="${SERVICE_NAME:-cpu-oled}"
SERVICE_USER="${SERVICE_USER:-${SUDO_USER:-$(id -un)}}"
PYTHON_BIN="${PYTHON_BIN:-/usr/bin/python3}"

need_sudo() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  else
    sudo "$@"
  fi
}

if ! command -v sudo >/dev/null 2>&1 && [ "$(id -u)" -ne 0 ]; then
  echo "sudo is required when not running as root" >&2
  exit 1
fi

if command -v apt-get >/dev/null 2>&1; then
  need_sudo apt-get update
  need_sudo apt-get install -y git python3 python3-rpi.gpio
else
  echo "apt-get was not found. Install git, python3, and the RPi.GPIO Python package, then rerun this script." >&2
  exit 1
fi

if [ -d "$APP_DIR/.git" ]; then
  git -C "$APP_DIR" fetch --all --prune
  git -C "$APP_DIR" reset --hard origin/main
else
  rm -rf "$APP_DIR"
  git clone "$REPO_URL" "$APP_DIR"
fi

chmod +x "$APP_DIR/cpu_oled.py"

if getent group gpio >/dev/null 2>&1; then
  need_sudo usermod -aG gpio "$SERVICE_USER" || true
fi

SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
need_sudo tee "$SERVICE_FILE" >/dev/null <<SERVICE
[Unit]
Description=CPU OLED monitor
After=multi-user.target

[Service]
Type=simple
User=${SERVICE_USER}
WorkingDirectory=${APP_DIR}
ExecStart=${PYTHON_BIN} ${APP_DIR}/cpu_oled.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
SERVICE

need_sudo systemctl daemon-reload
need_sudo systemctl enable --now "$SERVICE_NAME.service"

echo "Installed ${SERVICE_NAME}."
echo "Check status with: sudo systemctl status ${SERVICE_NAME} --no-pager"
echo "Status text is written to: ${HOME}/cpu-oled/status.txt"
