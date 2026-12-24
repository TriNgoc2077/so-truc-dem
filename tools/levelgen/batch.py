"""Gộp các khối tĩnh cùng nhóm, cùng vật liệu thành một lưới trong assets/khung/khung_<khu>.glb.

Chọn .glb vì bộ nhập của Godot tự trải UV2 cho lightmap (light_baking = 2), thứ mà ArrayMesh viết
tay trong .tscn không có. Vật liệu thật được gắn đè trong cảnh, nên file chỉ mang hình.
Mỗi khối đúng 24 đỉnh liền nhau, để glb_info.boxes() đọc ngược lại được từng khối.
"""
from collections import defaultdict

from ..propgen import build as models, glb
from ..propgen.mesh import Material, Part, Surface

FOLDER = "assets/khung"
TEXEL = 0.1                         # m mỗi điểm lightmap, bằng primitive_meshes/texel_size
# Mỗi mặt: trục, phía, rồi bốn góc ngược chiều kim đồng hồ nhìn từ ngoài, theo hai trục kế tiếp.
CORNERS = ((-1, -1), (1, -1), (1, 1), (-1, 1))


def groups(boxes):
    """{tên node: [khối]} của những khối được gộp; mỗi node một vật liệu."""
    found = defaultdict(list)
    for box in boxes:
        if box.visible and box.batch:
            assert not box.rot_z, f"{box.name}: khối xoay không gộp được"
            found[f"{box.batch}__{box.material}"].append(box)
    return dict(found)


def surface(boxes):
    made = Surface()
    for box in boxes:
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            for side in (1, -1):
                start = len(made.points)
                for a, b in CORNERS if side > 0 else CORNERS[::-1]:
                    point = list(box.center)
                    for k, sign in ((axis, side), (u, a), (v, b)):
                        point[k] = round(point[k] + sign * box.size[k] / 2, 6)
                    made.points.append(tuple(point))
                    made.normals.append(tuple(float(side * (k == axis)) for k in range(3)))
                    made.uvs.append((point[u], point[v]))
                    made.colours.append((1, 1, 1))
                made.indices += [start + i for i in (0, 1, 2, 0, 2, 3)]
    return made


class Merged:
    def __init__(self, found):
        self.parts = {name: Part(surfaces={Material(boxes[0].material): surface(boxes)})
                      for name, boxes in found.items()}


def model_name(area):
    return f"khung_{area}"


def files(boxes, area):
    """{tên file: bytes} của lưới gộp và cài đặt nhập; rỗng nếu khu không có gì để gộp."""
    found = groups(boxes)
    if not found:
        return {}
    name = model_name(area)
    return {f"{name}.glb": glb.write(name, Merged(found)),
            f"{name}.glb.import": models.scene_import(
                name, FOLDER, texel=TEXEL, whole=True).encode()}
