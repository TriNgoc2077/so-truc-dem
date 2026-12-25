"""Sinh biểu tượng của game: assets/icon.png. Chạy: python3 -m tools.assetgen.icon

Hình: trang sổ trực dưới trăng khuyết. Tách khỏi build.py để không phải sinh lại
mọi bề mặt và âm thanh.
"""
import sys
from pathlib import Path

from . import build, textures

ROOT = Path(__file__).resolve().parents[2]
PATH = "assets/icon.png"
SIZE = 256

NIGHT = (16, 22, 38)
PAPER = (222, 212, 184)
INK = (96, 92, 104)
RED = (168, 48, 40)
MOON = (244, 190, 92)


def box(x, y, left, top, right, bottom, radius=0.0):
    """Khoảng cách có dấu tới hình chữ nhật bo góc, âm là ở trong."""
    dx = abs(x - (left + right) / 2) - (right - left) / 2 + radius
    dy = abs(y - (top + bottom) / 2) - (bottom - top) / 2 + radius
    return (max(dx, 0) ** 2 + max(dy, 0) ** 2) ** 0.5 + min(max(dx, dy), 0) - radius


def circle(x, y, centre_x, centre_y, radius):
    return ((x - centre_x) ** 2 + (y - centre_y) ** 2) ** 0.5 - radius


def pixel(x, y):
    """RGBA tại điểm (x, y) của hình 256 x 256. Mép được làm mịn một điểm ảnh."""
    colour = NIGHT

    def paint(distance, paint_colour):
        nonlocal colour
        cover = min(max(0.5 - distance, 0.0), 1.0)
        colour = tuple(a + (b - a) * cover for a, b in zip(colour, paint_colour))

    paint(box(x, y, 48, 60, 178, 228, 8), PAPER)
    paint(box(x, y, 72, 60, 76, 228), RED)
    for line in range(100, 208, 26):
        paint(box(x, y, 88, line, 160 if line < 200 else 128, line + 7, 3), INK)
    paint(max(circle(x, y, 196, 62, 34), -circle(x, y, 180, 50, 32)), MOON)
    alpha = min(max(0.5 - box(x, y, 4, 4, 252, 252, 48), 0.0), 1.0)
    return (*(round(c) for c in colour), round(alpha * 255))


def generate():
    """{đường dẫn: nội dung}."""
    data = bytes(v for j in range(SIZE) for i in range(SIZE) for v in pixel(i + 0.5, j + 0.5))
    return {PATH: textures.png(SIZE, SIZE, 4, data)}


def icon_import(path):
    """Ảnh 2D thường: không nén mất dữ liệu, không mipmap."""
    params = {
        "compress/mode": 0,
        "compress/normal_map": 2,
        "mipmaps/generate": False,
        "roughness/mode": 1,
        "process/fix_alpha_border": True,
        "detect_3d/compress_to": 0,
    }
    meta = ('metadata={', '"vram_texture": false', '}')
    return build.import_file(path, "texture", "CompressedTexture2D", "ctex", params, meta=meta)


def main():
    for path, data in generate().items():
        (ROOT / path).write_bytes(data)
        (ROOT / f"{path}.import").write_text(icon_import(path), encoding="utf-8", newline="\n")
        print(f"{len(data) / 1024:7.0f} KB  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
