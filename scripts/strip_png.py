"""Keep only the chunks a PNG needs to render; drop EXIF, text, time and anything else.

Usage: python scripts/strip_png.py FILE.png [...]          rewrite in place
       python scripts/strip_png.py --check FILE.png [...]  exit 1 if any file has extra chunks

Standard library only.
"""
import struct
import sys
import zlib

SIG = b"\x89PNG\r\n\x1a\n"
KEEP = {b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND", b"gAMA", b"sRGB"}


def chunks(data):
    if data[:8] != SIG:
        raise ValueError("not a PNG")
    pos = 8
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        crc = data[pos + 8 + length:pos + 12 + length]
        if struct.pack(">I", zlib.crc32(ctype + body) & 0xFFFFFFFF) != crc:
            raise ValueError(f"bad CRC in {ctype!r}")
        yield ctype, data[pos:pos + 12 + length]
        pos += 12 + length


def main(argv):
    check = "--check" in argv
    files = [a for a in argv if a != "--check"]
    bad = 0
    for f in files:
        data = open(f, "rb").read()
        parts = list(chunks(data))
        extra = sorted({c.decode() for c, _ in parts if c not in KEEP})
        if check:
            if extra:
                bad += 1
                print(f"{f}: extra chunks {extra}")
            continue
        out = SIG + b"".join(raw for c, raw in parts if c in KEEP)
        open(f, "wb").write(out)
        print(f"{f}: removed {extra or 'nothing'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
