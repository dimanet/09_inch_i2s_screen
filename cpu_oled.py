#!/usr/bin/env python3
import datetime as dt
import fcntl
import os
import socket
import sys
import time
from pathlib import Path

import RPi.GPIO as GPIO

SDA = 2
SCL = 3
I2C_ADDR = 0x3C
WIDTH = 128
HEIGHT = 64
PAGES = HEIGHT // 8

SCALE = 2
CHAR_W = 5
CHAR_H = 7
CHAR_SPACING = 1
BIG_CHAR_W = (CHAR_W + CHAR_SPACING) * SCALE
MAX_BIG_CHARS = WIDTH // BIG_CHAR_W

BASE = Path.home() / 'cpu-oled'
LOCK_PATH = BASE / 'cpu_oled.lock'
STATUS_PATH = BASE / 'status.txt'

FONT = {
    ' ': [0, 0, 0, 0, 0],
    '.': [0, 0x60, 0x60, 0, 0],
    ':': [0, 0x36, 0x36, 0, 0],
    '%': [0x62, 0x64, 0x08, 0x13, 0x23],
    '-': [0x08, 0x08, 0x08, 0x08, 0x08],
    '/': [0x02, 0x04, 0x08, 0x10, 0x20],

    '0': [0x3E, 0x51, 0x49, 0x45, 0x3E],
    '1': [0x00, 0x42, 0x7F, 0x40, 0x00],
    '2': [0x62, 0x51, 0x49, 0x49, 0x46],
    '3': [0x22, 0x41, 0x49, 0x49, 0x36],
    '4': [0x18, 0x14, 0x12, 0x7F, 0x10],
    '5': [0x2F, 0x49, 0x49, 0x49, 0x31],
    '6': [0x3E, 0x49, 0x49, 0x49, 0x32],
    '7': [0x01, 0x71, 0x09, 0x05, 0x03],
    '8': [0x36, 0x49, 0x49, 0x49, 0x36],
    '9': [0x26, 0x49, 0x49, 0x49, 0x3E],

    'A': [0x7E, 0x11, 0x11, 0x11, 0x7E],
    'B': [0x7F, 0x49, 0x49, 0x49, 0x36],
    'C': [0x3E, 0x41, 0x41, 0x41, 0x22],
    'D': [0x7F, 0x41, 0x41, 0x22, 0x1C],
    'E': [0x7F, 0x49, 0x49, 0x49, 0x41],
    'F': [0x7F, 0x09, 0x09, 0x09, 0x01],
    'G': [0x3E, 0x41, 0x49, 0x49, 0x7A],
    'H': [0x7F, 0x08, 0x08, 0x08, 0x7F],
    'I': [0x00, 0x41, 0x7F, 0x41, 0x00],
    'J': [0x20, 0x40, 0x41, 0x3F, 0x01],
    'K': [0x7F, 0x08, 0x14, 0x22, 0x41],
    'L': [0x7F, 0x40, 0x40, 0x40, 0x40],
    'M': [0x7F, 0x02, 0x0C, 0x02, 0x7F],
    'N': [0x7F, 0x04, 0x08, 0x10, 0x7F],
    'O': [0x3E, 0x41, 0x41, 0x41, 0x3E],
    'P': [0x7F, 0x09, 0x09, 0x09, 0x06],
    'Q': [0x3E, 0x41, 0x51, 0x21, 0x5E],
    'R': [0x7F, 0x09, 0x19, 0x29, 0x46],
    'S': [0x46, 0x49, 0x49, 0x49, 0x31],
    'T': [0x01, 0x01, 0x7F, 0x01, 0x01],
    'U': [0x3F, 0x40, 0x40, 0x40, 0x3F],
    'V': [0x1F, 0x20, 0x40, 0x20, 0x1F],
    'W': [0x7F, 0x20, 0x18, 0x20, 0x7F],
    'X': [0x63, 0x14, 0x08, 0x14, 0x63],
    'Y': [0x07, 0x08, 0x70, 0x08, 0x07],
    'Z': [0x61, 0x51, 0x49, 0x45, 0x43],
}

GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)
GPIO.setup(SDA, GPIO.OUT, initial=GPIO.HIGH)
GPIO.setup(SCL, GPIO.OUT, initial=GPIO.HIGH)


def release(pin):
    GPIO.output(pin, GPIO.HIGH)


def low(pin):
    GPIO.output(pin, GPIO.LOW)


def read_level(pin):
    GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_OFF)
    time.sleep(0.00001)
    level = GPIO.input(pin)
    GPIO.setup(pin, GPIO.OUT, initial=GPIO.HIGH)
    return level


def delay():
    time.sleep(0.00001)


def i2c_start():
    release(SDA)
    release(SCL)
    delay()
    low(SDA)
    delay()
    low(SCL)


def i2c_stop():
    low(SDA)
    delay()
    release(SCL)
    delay()
    release(SDA)
    delay()


def i2c_write_byte(value):
    for _ in range(8):
        if value & 0x80:
            release(SDA)
        else:
            low(SDA)

        delay()
        release(SCL)
        delay()
        low(SCL)
        delay()

        value <<= 1

    release(SDA)
    delay()
    release(SCL)
    delay()

    ack = read_level(SDA) == 0

    low(SCL)
    delay()

    return ack


def i2c_write(control, payload):
    if isinstance(payload, int):
        payload = [payload]

    i2c_start()

    if not i2c_write_byte((I2C_ADDR << 1) | 0):
        i2c_stop()
        raise RuntimeError('display address did not ACK')

    if not i2c_write_byte(control):
        i2c_stop()
        raise RuntimeError('control byte did not ACK')

    for item in payload:
        if not i2c_write_byte(item & 0xFF):
            i2c_stop()
            raise RuntimeError('data byte did not ACK')

    i2c_stop()


def cmd(*values):
    i2c_write(0x00, list(values))


def data_chunk(values):
    i2c_write(0x40, list(values))


def init_display():
    GPIO.setup(SDA, GPIO.OUT, initial=GPIO.HIGH)
    GPIO.setup(SCL, GPIO.OUT, initial=GPIO.HIGH)
    time.sleep(0.005)

    cmd(
        0xAE,
        0xD5, 0x80,
        0xA8, 0x3F,
        0xD3, 0x00,
        0x40,
        0x8D, 0x14,
        0x20, 0x00,
        0xA1,
        0xC8,
        0xDA, 0x12,
        0x81, 0xCF,
        0xD9, 0xF1,
        0xDB, 0x40,
        0xA4,
        0xA6,
        0x2E,
        0xAF,
    )

    clear()


def clear():
    for page in range(PAGES):
        cmd(0xB0 + page, 0x00, 0x10)
        for offset in range(0, WIDTH, 16):
            data_chunk([0x00] * 16)


def set_pixel(buffer, x, y):
    if 0 <= x < WIDTH and 0 <= y < 16:
        page = y // 8
        bit = y % 8
        buffer[page][x] |= 1 << bit


def make_big_line_buffer(text):
    buffer = [[0] * WIDTH for _ in range(2)]

    text = text.upper()[:MAX_BIG_CHARS]
    x = 0

    for ch in text:
        glyph = FONT.get(ch, FONT[' '])

        for col, byte in enumerate(glyph):
            for bit in range(CHAR_H):
                if byte & (1 << bit):
                    px = x + col * SCALE
                    py = bit * SCALE + 1

                    for sx in range(SCALE):
                        for sy in range(SCALE):
                            set_pixel(buffer, px + sx, py + sy)

        x += BIG_CHAR_W

    return buffer


def draw_big_line(row, text):
    """
    Big row numbers:
    row 0 = pages 0-1
    row 1 = pages 2-3
    row 2 = pages 4-5
    row 3 = pages 6-7
    """
    if row < 0 or row > 3:
        return

    buffer = make_big_line_buffer(text)
    start_page = row * 2

    for page_offset in range(2):
        page = start_page + page_offset
        cmd(0xB0 + page, 0x00, 0x10)

        for offset in range(0, WIDTH, 16):
            data_chunk(buffer[page_offset][offset:offset + 16])


def make_small_line_buffer(text):
    line = [0] * WIDTH
    col = 0

    for ch in text.upper()[:21]:
        glyph = FONT.get(ch, FONT[' '])

        if col + 6 > WIDTH:
            break

        for i, byte in enumerate(glyph):
            line[col + i] = byte

        col += 6

    return line


def draw_small_page(page, text):
    if page < 0 or page >= PAGES:
        return

    line = make_small_line_buffer(text)

    cmd(0xB0 + page, 0x00, 0x10)

    for offset in range(0, WIDTH, 16):
        data_chunk(line[offset:offset + 16])


def cpu_sample():
    with open('/proc/stat', 'r', encoding='utf-8') as f:
        parts = f.readline().split()[1:]

    values = [int(x) for x in parts[:8]]
    idle = values[3] + values[4]
    total = sum(values)

    return idle, total


def cpu_usage(prev, cur):
    prev_idle, prev_total = prev
    cur_idle, cur_total = cur

    total_delta = cur_total - prev_total
    idle_delta = cur_idle - prev_idle

    if total_delta <= 0:
        return 0.0

    return max(
        0.0,
        min(100.0, 100.0 * (total_delta - idle_delta) / total_delta)
    )


def preferred_ip():
    candidates = []

    try:
        infos = socket.getaddrinfo(
            socket.gethostname(),
            None,
            socket.AF_INET,
            0,
            socket.IPPROTO_TCP
        )

        for info in infos:
            ip = info[4][0]
            if ip and not ip.startswith('127.'):
                candidates.append(ip)

    except Exception:
        pass

    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.settimeout(0.2)
        probe.connect(('8.8.8.8', 80))
        ip = probe.getsockname()[0]
        probe.close()

        if ip and not ip.startswith('127.'):
            candidates.insert(0, ip)

    except Exception:
        pass

    seen = []

    for ip in candidates:
        if ip not in seen:
            seen.append(ip)

    for ip in seen:
        if (
            ip.startswith('172.16.')
            or ip.startswith('192.168.')
            or ip.startswith('10.')
        ):
            return ip

    return seen[0] if seen else 'NO IP'


def lock_or_exit():
    BASE.mkdir(exist_ok=True)

    fh = open(LOCK_PATH, 'w', encoding='utf-8')

    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)

    except BlockingIOError:
        print('another instance is already running')
        sys.exit(0)

    fh.write(str(os.getpid()))
    fh.flush()

    return fh


def main():
    lock_or_exit()

    host = socket.gethostname().upper()[:21]

    init_display()

    prev = cpu_sample()
    time.sleep(0.05)

    ip = preferred_ip()
    usage = 0.0

    last_host_text = None
    last_cpu_text = None
    last_ip_text = None
    last_time_text = None
    last_status_text = None

    last_cpu_update = 0.0
    last_ip_update = 0.0

    while True:
        now_ts = time.time()

        # Use the same compact 5x7 font for every visible line, with one blank OLED page between lines.
        host_text = host[:21]
        if host_text != last_host_text:
            draw_small_page(0, host_text)
            last_host_text = host_text

        if now_ts - last_cpu_update >= 5.0:
            cur = cpu_sample()
            usage = cpu_usage(prev, cur)
            prev = cur
            last_cpu_update = now_ts

            cpu_text = f'CPU {usage:4.1f}%'

            if cpu_text != last_cpu_text:
                draw_small_page(2, cpu_text)
                last_cpu_text = cpu_text

        if now_ts - last_ip_update >= 15.0:
            ip = preferred_ip()
            last_ip_update = now_ts

            ip_text = f'IP {ip}'[:21]

            if ip_text != last_ip_text:
                draw_small_page(4, ip_text)
                last_ip_text = ip_text

        time_text = dt.datetime.now().strftime("TIME %H:%M:%S")

        if time_text != last_time_text:
            draw_small_page(6, time_text)
            last_time_text = time_text

        status_text = '\n'.join([
            host_text,
            last_cpu_text or f'CPU {usage:4.1f}%',
            last_ip_text or f'IP {ip}'[:21],
            last_time_text or time_text,
        ]) + '\n'

        if status_text != last_status_text:
            STATUS_PATH.write_text(status_text, encoding='utf-8')
            last_status_text = status_text

        time.sleep(0.20)


if __name__ == '__main__':
    try:
        main()

    except KeyboardInterrupt:
        pass

    finally:
        GPIO.cleanup()
