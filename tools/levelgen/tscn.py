"""Ghi danh sách Box thành nội dung file cảnh .tscn của Godot 4."""
import math

from . import batch, occlude
from .geometry import GATE_BAR, GATE_FOLDED, GATE_THICK

MATERIAL_PATH = "res://assets/materials/{}.tres"


def number(value):
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def vector(values):
    return f"Vector3({', '.join(map(number, values))})"


def transform(box):
    """Các hàng của basis (xoay quanh Z), rồi tới gốc."""
    angle = math.radians(box.rot_z)
    c, s = math.cos(angle), math.sin(angle)
    values = (c, -s, 0, s, c, 0, 0, 0, 1, *box.center)
    return f"Transform3D({', '.join(map(number, values))})"


def node(name, kind, parent=None, *lines):
    head = f'[node name="{name}" type="{kind}"'
    if parent is not None:
        head += f' parent="{parent}"'
    return "\n".join([head + "]", *lines])


def gate_nodes(gate, ext, sub):
    """Một cổng của khu: cảnh area_gate.tscn, lưới sắt đúng bề ngang, và cỡ hai khối chắn."""
    c, s = round(math.cos(math.radians(gate.turn)), 9), round(math.sin(math.radians(gate.turn)), 9)
    ext[f'[ext_resource type="PackedScene" path="res://src/world/area_gate.tscn" id="cong"]'] = None
    model = f"cong_xep_{round(gate.width * 100)}"
    ext[f'[ext_resource type="PackedScene" path="res://assets/models/{model}.glb" id="{model}"]'] = None
    shapes = {"Chan": gate.width, "Gap": gate.width * GATE_FOLDED}
    for name, wide in shapes.items():
        sub.append(f'[sub_resource type="BoxShape3D" id="shape_{gate.name}_{name}"]\n'
                   f"size = {vector((wide, GATE_BAR, GATE_THICK))}")
    place = ", ".join(map(number, (c, 0, s, 0, 1, 0, -s, 0, c, *gate.at)))
    made = [f'[node name="{gate.name}" parent="." instance=ExtResource("cong")]\n'
            f'transform = Transform3D({place})\narea = &"{gate.area}"',
            f'[node name="Cong" parent="{gate.name}" instance=ExtResource("{model}")]']
    for name, wide in shapes.items():
        spot = vector(((wide - gate.width) / 2, GATE_BAR / 2, 0))[8:-1]
        made.append(f'[node name="{name}" parent="{gate.name}/Than"]\n'
                    f"transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {spot})\n"
                    f'shape = SubResource("shape_{gate.name}_{name}")')
    # không bake: mở ra thì nó đổi chỗ
    made += [f'[node name="{part}" parent="{gate.name}/Cong"]\ngi_mode = 2' for part in ("khung", "la")]
    return made


def render(root_name, boxes, area="", gates=(), hides=True):
    """Mỗi cảnh: các mesh, rồi tối đa một thân `than` (lớp 1) và một `chan` (lớp 2).

    Khối có `batch` nằm trong khung_<khu>.glb, đặt ở node `Gop`; ở đây chỉ gắn vật liệu cho nó.

    Vật che khuất nằm dưới `CheKhuat` (occlude.py); cảnh có lúc bị ẩn thì `hides=False`, không có.

    Mỗi khối va chạm là một shape con mang tên khối; metadata `vat_lieu` để sau
    này biết người chơi đang giẫm lên mặt gì.
    """
    materials = sorted({b.material for b in boxes if b.visible or b.bake_only})
    ext = [f'[ext_resource type="Material" path="{MATERIAL_PATH.format(m)}" id="mat_{m}"]'
           for m in materials]
    sub = []
    nodes = [node(root_name, "Node3D")]
    merged = batch.groups(boxes)
    if merged:
        ext.append(f'[ext_resource type="PackedScene" '
                   f'path="res://{batch.FOLDER}/{batch.model_name(area)}.glb" id="gop"]')
        nodes.append('[node name="Gop" parent="." instance=ExtResource("gop")]')
        nodes += [f'[node name="{name}" parent="Gop"]\n'
                  f'surface_material_override/0 = ExtResource("mat_{group[0].material}")'
                  for name, group in merged.items()]
    bodies = {"than": [], "chan": []}
    for box in boxes:
        place = f"transform = {transform(box)}"
        plug = box.name.startswith("chan_bit_")
        if box.bake_only or box.visible and not box.batch:
            mesh = f"mesh_{box.name}"
            sub.append("\n".join([
                f'[sub_resource type="BoxMesh" id="{mesh}"]',
                f'material = ExtResource("mat_{box.material}")',
                "add_uv2 = false" if plug else "add_uv2 = true",
                f"size = {vector(box.size)}",
            ]))
            nodes.append(node(box.name, "MeshInstance3D", ".", place,
                              f'mesh = SubResource("{mesh}")',
                              *(["layers = 2", "gi_mode = 0"] if plug else []),
                              *(["layers = 0", "cast_shadow = 0"] if box.bake_only else [])))
        if box.collide:
            shape = f"shape_{box.name}"
            sub.append("\n".join([
                f'[sub_resource type="BoxShape3D" id="{shape}"]',
                f"size = {vector(box.size)}",
            ]))
            # chắn ẩn chan_* ở riêng lớp 2 "barrier" để tia chụp ảnh đi xuyên qua
            body = "chan" if box.name.startswith("chan_") else "than"
            bodies[body].append(node(box.name, "CollisionShape3D", body, place,
                                     f'shape = SubResource("{shape}")',
                                     f'metadata/vat_lieu = "{box.material}"'))
    for name, shapes in bodies.items():
        if shapes:
            layer = ["collision_layer = 2"] if name == "chan" else []
            nodes += [node(name, "StaticBody3D", ".", *layer), *shapes]
    shades, hiding = occlude.nodes(boxes) if hides else ([], [])
    sub += shades
    nodes += hiding
    used = {}
    for gate in gates:
        nodes += gate_nodes(gate, used, sub)
    ext += used
    blocks = ["[gd_scene format=3]"]
    if ext:
        blocks.append("\n".join(ext))
    tail = ['[editable path="Gop"]'] if merged else []
    if gates:
        tail = ["\n".join(tail + [f'[editable path="{gate.name}{part}"]' for gate in gates
                                  for part in ("", "/Cong")])]
    return "\n\n".join(blocks + sub + nodes + tail) + "\n"
