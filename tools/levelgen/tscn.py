"""Ghi danh sách Box thành nội dung file cảnh .tscn của Godot 4."""
import math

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


def render(root_name, boxes):
    materials = sorted({b.material for b in boxes if b.visible})
    ext = [f'[ext_resource type="Material" path="{MATERIAL_PATH.format(m)}" id="mat_{m}"]'
           for m in materials]
    sub = []
    nodes = [node(root_name, "Node3D")]
    for box in boxes:
        place = f"transform = {transform(box)}"
        if box.visible:
            mesh = f"mesh_{box.name}"
            sub.append("\n".join([
                f'[sub_resource type="BoxMesh" id="{mesh}"]',
                f'material = ExtResource("mat_{box.material}")',
                "add_uv2 = true",
                f"size = {vector(box.size)}",
            ]))
            nodes.append(node(box.name, "MeshInstance3D", ".", place,
                              f'mesh = SubResource("{mesh}")'))
        if box.collide:
            shape = f"shape_{box.name}"
            sub.append("\n".join([
                f'[sub_resource type="BoxShape3D" id="{shape}"]',
                f"size = {vector(box.size)}",
            ]))
            if box.visible:     # thân va chạm nằm dưới mesh, dùng chung vị trí
                nodes.append(node("than", "StaticBody3D", box.name))
                body = f"{box.name}/than"
            else:
                # chắn ẩn chan_* ở riêng lớp 2 "barrier" để tia chụp ảnh đi xuyên qua
                layer = ["collision_layer = 2"] if box.name.startswith("chan_") else []
                nodes.append(node(box.name, "StaticBody3D", ".", place, *layer))
                body = box.name
            nodes.append(node("hinh", "CollisionShape3D", body,
                              f'shape = SubResource("{shape}")'))
    blocks = ["[gd_scene format=3]"]
    if ext:
        blocks.append("\n".join(ext))
    return "\n\n".join(blocks + sub + nodes) + "\n"
