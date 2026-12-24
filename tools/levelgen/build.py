"""Sinh scenes/generated/*.tscn. Chạy: python3 -m tools.levelgen.build"""
from pathlib import Path

from . import layout, tscn

OUTPUT = Path(__file__).resolve().parents[2] / "scenes" / "generated"
SCENES = {"tang2": "Tang2", "san": "San"}       # khu (cũng là tên file) -> node gốc


def main(output=OUTPUT):
    boxes = layout.build()
    output.mkdir(parents=True, exist_ok=True)
    for area, root in SCENES.items():
        path = output / f"{area}.tscn"
        text = tscn.render(root, [b for b in boxes if b.area == area])
        path.write_text(text, encoding="utf-8", newline="\n")
        print(path)


if __name__ == "__main__":
    main()
