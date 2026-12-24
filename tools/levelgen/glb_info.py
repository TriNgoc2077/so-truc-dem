"""Đọc tên node, khung bao và số tam giác của một món trong assets/models/*.glb."""
import json
import struct
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

MODELS = Path(__file__).resolve().parents[2] / "assets" / "models"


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


@lru_cache(maxsize=None)
def parts(model):
    """{tên node con: Part}, toạ độ tính từ gốc của món."""
    data = (MODELS / f"{model}.glb").read_bytes()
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
