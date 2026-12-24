"""Đọc tên node, khung bao và số tam giác của một món trong assets/models/*.glb, hoặc của
lưới khung nhà gộp trong assets/khung/khung_*.glb."""
import json
import struct
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[2] / "assets"
MODELS, SHELLS = ASSETS / "models", ASSETS / "khung"


@dataclass(frozen=True)
class Part:
    low: tuple
    high: tuple
    triangles: int
    surfaces: int                   # mỗi vật liệu một lệnh vẽ
    glowing: tuple                  # số thứ tự các mặt có vật liệu tự sáng

    @property
    def glows(self):
        return len(self.glowing)


def is_shell(model):
    return model.startswith("khung_") and (SHELLS / f"{model}.glb").is_file()


def path_of(model):
    return (SHELLS if is_shell(model) else MODELS) / f"{model}.glb"


@lru_cache(maxsize=None)
def boxes(model):
    """{tên node: [(góc nhỏ, góc lớn)]} của từng khối trong một lưới khung gộp (24 đỉnh mỗi khối)."""
    data = path_of(model).read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    doc, body = json.loads(data[20:20 + size]), data[28 + size:]
    found = {}
    for node in doc["nodes"]:
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        spots = doc["accessors"][primitive["attributes"]["POSITION"]]
        flat = struct.unpack_from(f"<{spots['count'] * 3}f", body,
                                  doc["bufferViews"][spots["bufferView"]]["byteOffset"])
        points = [tuple(round(v, 5) for v in flat[i:i + 3]) for i in range(0, len(flat), 3)]
        found[node["name"]] = [
            tuple(tuple(f(p[k] for p in points[i:i + 24]) for k in range(3)) for f in (min, max))
            for i in range(0, len(points), 24)]
    return found


@lru_cache(maxsize=None)
def parts(model):
    """{tên node con: Part}, toạ độ tính từ gốc của món."""
    data = path_of(model).read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + size])
    found = {}
    for node in doc["nodes"]:
        move = node.get("translation", (0, 0, 0))
        primitives = doc["meshes"][node["mesh"]]["primitives"]
        spots = [doc["accessors"][p["attributes"]["POSITION"]] for p in primitives]
        found[node["name"]] = Part(
            tuple(min(s["min"][k] for s in spots) + move[k] for k in range(3)),
            tuple(max(s["max"][k] for s in spots) + move[k] for k in range(3)),
            sum(doc["accessors"][p["indices"]]["count"] for p in primitives) // 3,
            len(primitives),
            tuple(i for i, p in enumerate(primitives)
                  if any(doc["materials"][p["material"]].get("emissiveFactor", ()))))
    return found


def bounds(model):
    pieces = parts(model).values()
    return (tuple(min(p.low[k] for p in pieces) for k in range(3)),
            tuple(max(p.high[k] for p in pieces) for k in range(3)))
