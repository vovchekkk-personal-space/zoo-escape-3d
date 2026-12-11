import functools
import http.server
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()


def make_icon_png(path: str, size: int) -> None:
    w, h = size, size
    scale = size / 128.0
    rows = []
    for y in range(h):
        row = bytearray([0])
        sy = y / scale
        for x in range(w):
            sx = x / scale
            r, g, b, a = 12, 16, 36, 255
            if (sx - 92) ** 2 + (sy - 34) ** 2 <= 18 ** 2:
                r, g, b = 249, 115, 22
                if (sx - 92) ** 2 + (sy - 34) ** 2 <= 11 ** 2:
                    r, g, b = 250, 204, 21
            elif sx > 52 and sy < 56 and abs((sy - 34) + (sx - 92) * 0.55) < 6 and sx > 62:
                r, g, b = 251, 146, 60
            if 18 <= sx <= 110 and 92 <= sy <= 114:
                r, g, b = 34, 197, 94
            if 36 <= sx <= 60 and 54 <= sy <= 92:
                r, g, b = 56, 189, 248
            if (sx - 48) ** 2 + (sy - 40) ** 2 <= 12 ** 2:
                r, g, b = 253, 224, 171
            if (sx - 84) ** 2 + (sy - 76) ** 2 <= 17 ** 2:
                r, g, b = 217, 119, 6
                if (sx - 80) ** 2 + (sy - 72) ** 2 <= 10 ** 2:
                    r, g, b = 245, 158, 11
            row.extend((r, g, b, a))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw, 9)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def ensure_icons() -> None:
    make_icon_png(os.path.join(ROOT, "icon.png"), 128)
    make_icon_png(os.path.join(ROOT, "icon-192.png"), 192)
    make_icon_png(os.path.join(ROOT, "icon-512.png"), 512)


def main() -> None:
    ensure_icons()
    handler = functools.partial(NoCacheHandler, directory=ROOT)
    server = http.server.ThreadingHTTPServer(("0.0.0.0", 8791), handler)
    print("Zoo Escape server listening on http://0.0.0.0:8791/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
