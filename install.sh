#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://github.com/dimanet/09_inch_i2s_screen.git"
APP_DIR="${APP_DIR:-$HOME/09_inch_i2s_screen}"
FQBN="${FQBN:-esp32:esp32:esp32}"
PORT="${PORT:-}"

need_cmd() { command -v "$1" >/dev/null 2>&1; }

if ! need_cmd arduino-cli; then
  echo "Installing arduino-cli..."
  tmpdir="$(mktemp -d)"
  trap 'rm -rf "$tmpdir"' EXIT
  curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh -o "$tmpdir/install-arduino-cli.sh"
  BINDIR="$tmpdir" sh "$tmpdir/install-arduino-cli.sh"
  mkdir -p "$HOME/.local/bin"
  install -m 0755 "$tmpdir/arduino-cli" "$HOME/.local/bin/arduino-cli"
  export PATH="$HOME/.local/bin:$PATH"
fi

if ! need_cmd git; then
  echo "git is required. Install it with: sudo apt install -y git"
  exit 1
fi

if [ -d "$APP_DIR/.git" ]; then
  git -C "$APP_DIR" pull --ff-only
else
  rm -rf "$APP_DIR"
  git clone "$REPO_URL" "$APP_DIR"
fi

arduino-cli config init --overwrite >/dev/null 2>&1 || true
arduino-cli config set board_manager.additional_urls https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json >/dev/null
arduino-cli core update-index
arduino-cli core install esp32:esp32@2.0.17

arduino-cli lib install \
  "ArduinoJson" \
  "OneButton" \
  "Adafruit GFX Library" \
  "Adafruit ST7735 and ST7789 Library" \
  "Adafruit BusIO" \
  "RTClib" \
  "SdFat"

arduino-cli compile --fqbn "$FQBN" "$APP_DIR/yoRadio"

if [ -n "$PORT" ]; then
  arduino-cli upload -p "$PORT" --fqbn "$FQBN" "$APP_DIR/yoRadio"
else
  echo "Build OK. To flash, run: PORT=/dev/ttyUSB0 bash $APP_DIR/install.sh"
fi
