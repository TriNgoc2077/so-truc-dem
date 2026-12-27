"""Sinh scenes/generated/*.tscn và lưới gộp assets/khung/*.glb. Chạy: python3 -m tools.levelgen.build"""
from pathlib import Path

from . import batch, changes, dressing, interiors, layout, tscn, zones
from .pieces import OPEN_ROOMS

ROOT = Path(__file__).resolve().parents[2]
SCENES = layout.AREAS               # khu (cũng là tên file) -> node gốc
FOLDERS = ("scenes/generated", batch.FOLDER)        # chỉ chứa file do script này sinh


def generate():
    """{đường dẫn từ gốc dự án: bytes}"""
    boxes, dressed = layout.build(), dressing.build()
    unknown = ({b.area for b in boxes} | set(dressed)) - set(SCENES)
    if unknown:
        raise ValueError(f"khu chưa khai báo trong layout.AREAS: {sorted(unknown)}")
    made = {}
    for area, root in SCENES.items():
        mine = [b for b in boxes if b.area == area]
        made[f"scenes/generated/{area}.tscn"] = tscn.render(
            root, mine, area, [g for g in layout.GATES if g.scene == area]).encode()
        for name, data in batch.files(mine, area).items():
            made[f"{batch.FOLDER}/{name}"] = data
    for area, content in dressed.items():
        made[f"scenes/generated/do_{area}.tscn"] = dressing.render(content).encode()
    made[f"scenes/generated/{changes.EXTENSION}.tscn"] = tscn.render(
        changes.ROOT, changes.extension(), hides=False).encode()
    for name, branch in (("buong", interiors.cabin()), *((f"phong_{n}", interiors.room(n)) for n in OPEN_ROOMS)):
        made[f"scenes/generated/{name}.tscn"] = dressing.render(branch, movable=True).encode()
    made[zones.SCENE] = zones.render().encode()
    made["scenes/generated/thang_may.tscn"] = zones.elevators().encode()
    return made


def main(output=ROOT):
    for name, data in generate().items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(name)


if __name__ == "__main__":
    main()
