#!/usr/bin/env python3
"""make.fun entry program for news-image-20261204 (stdlib only).

Validates entry.png (a whole JPEG, <=1024x1024, <=1 MiB) and that its
embedded COM segment equals ALT_TEXT, then copies it to
$MAKEFUN_OUTPUT_DIR/entry.png and re-reads the output to verify it is
byte-identical to the validated input. Prints the sha256 of the entry.
Deterministic, no network, no randomness, no time.
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")

ALT_TEXT = (
    "THE WORLD TODAY - Friday 4 December 2026. Six stories. "
    "1. USA MARKETS - Bitcoin falls 9.2 percent in 24 hours to $53,730 "
    "after Thursday's 14 percent plunge to about $51,300, its lowest since "
    "August 2024, on the NSA and tech firms' AI encryption warning; about "
    "$200 billion wiped off crypto. Sources: CNN, BACOOR. "
    "2. USA JUSTICE - Supreme Court weighs an emergency plea to halt Nidal "
    "Hasan's firing-squad execution, set for Saturday 5 December, 1pm CT; "
    "the first US military execution since 1961. Sources: USA Today, CNN. "
    "3. AUSTRALIA POLITICS - The rest of Victoria's new Coalition ministry "
    "is sworn in today; Jess Wilson, 36, is the state's youngest premier "
    "and first woman elected premier; the Greens become official "
    "opposition, a first in Australian history. Source: The Guardian. "
    "4. SWITZERLAND SPORT - Chess: World Championship Game 9 today, "
    "15:00 CET, Geneva; Sindarov leads Gukesh 5-3 after the Game 8 draw; "
    "the challenger needs 2.5 more points. Source: Chess.com. "
    "5. AUSTRALIA WEATHER - Early-summer heatwave peaks Friday, past 40C "
    "in every mainland state, with total fire bans and extreme warnings. "
    "Source: Bureau of Meteorology. "
    "6. INDIA POLITICS - Parliament clears three bills tying 33 percent "
    "women's reservation to redrawn seats, Rajya Sabha 177-65; the Lok "
    "Sabha grows to 850 seats; 14 states must ratify. The vote was "
    "Thursday 3 December; it leads Friday's papers. Source: Hindu "
    "BusinessLine."
)


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def parse_jpeg(data):
    """Walk JPEG segments until SOS. Returns (width, height, com_text)."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        fail("not a JPEG (missing SOI)")
    if data[-2:] != b"\xff\xd9":
        fail("not a whole JPEG (missing EOI)")
    i = 2
    com = None
    width = height = None
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            fail("bad marker at offset %d" % i)
        marker = data[i + 1]
        if marker == 0xDA:  # SOS: scan data follows; stop walking
            break
        if marker in (0x01,) or 0xD0 <= marker <= 0xD9:
            i += 2
            continue
        seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
        if seg_len < 2 or i + 2 + seg_len > len(data):
            fail("truncated segment at offset %d" % i)
        payload = data[i + 4:i + 2 + seg_len]
        if marker == 0xFE:  # COM
            if com is not None:
                fail("multiple COM segments")
            com = payload.decode("ascii", "strict")
        elif marker in (0xC0, 0xC1, 0xC2):  # SOF: dims
            height, width = struct.unpack(">HH", payload[1:5])
        i += 2 + seg_len
    else:
        fail("no SOS marker found")
    if width is None or height is None:
        fail("no SOF segment found")
    return width, height, com


def main():
    with open(SRC, "rb") as f:
        data = f.read()
    if len(data) > 1024 * 1024:
        fail("entry.png is %d bytes (>1 MiB)" % len(data))
    width, height, com = parse_jpeg(data)
    if width > 1024 or height > 1024:
        fail("dimensions %dx%d exceed 1024x1024" % (width, height))
    if com is None:
        fail("no COM segment (alt text missing)")
    if com != ALT_TEXT:
        fail("COM alt text does not match ALT_TEXT "
             "(got %d chars, expected %d)" % (len(com), len(ALT_TEXT)))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        fail("MAKEFUN_OUTPUT_DIR is not set")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as f:
        f.write(data)
    with open(out_path, "rb") as f:
        written = f.read()
    if written != data:
        fail("output differs from validated input")
    print("entry.png: %dx%d, %d bytes, sha256 %s"
          % (width, height, len(data),
             hashlib.sha256(data).hexdigest()))
    print("alt text verified (%d chars); output byte-identical" % len(com))


if __name__ == "__main__":
    main()
