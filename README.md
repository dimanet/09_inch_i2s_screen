# CPU OLED monitor

Raspberry Pi CPU/IP/time OLED status script for a 128x64 SSD1306-compatible OLED connected to GPIO2 (SDA) and GPIO3 (SCL). The script bit-bangs I2C, so the Linux I2C interface does not need to be enabled.

## One-line install

Run this on the Raspberry Pi:

    curl -fsSL https://raw.githubusercontent.com/dimanet/09_inch_i2s_screen/main/install.sh | bash

The installer will:

- install `git`, `python3`, and `python3-rpi.gpio` with apt
- clone or update this repo into `$HOME/cpu-oled`
- install a systemd service named `cpu-oled`
- enable and start the service immediately

## Wiring

Default pins in `cpu_oled.py`:

- SDA: GPIO2, physical pin 3
- SCL: GPIO3, physical pin 5
- VCC: 3.3V
- GND: GND
- OLED I2C address: `0x3C`

## Useful commands

Check service status:

    sudo systemctl status cpu-oled --no-pager

View logs:

    sudo journalctl -u cpu-oled -f

Restart after editing:

    sudo systemctl restart cpu-oled

Stop and disable:

    sudo systemctl disable --now cpu-oled

Run manually:

    python3 cpu_oled.py

Install into a different directory:

    curl -fsSL https://raw.githubusercontent.com/dimanet/09_inch_i2s_screen/main/install.sh | APP_DIR=/opt/cpu-oled bash

Use a different service name:

    curl -fsSL https://raw.githubusercontent.com/dimanet/09_inch_i2s_screen/main/install.sh | SERVICE_NAME=my-oled bash

## Notes

If the display does not start after the first install, log out and back in or reboot so the `gpio` group membership takes effect, then restart the service.

The script writes the currently displayed lines to:

    $HOME/cpu-oled/status.txt
