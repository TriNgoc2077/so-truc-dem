"""Ghi danh sách Box thành nội dung file cảnh .tscn của Godot 4."""
import math

# Từ tầng 3 lên chỉ là mặt ngoài nhìn từ xa: bake thưa bằng nửa các chỗ khác.
FAR_FROM, FAR_TEXELS = 6.8 - 1e-6, 0.5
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
    """Mỗi cảnh: các mesh, rồi tối đa một thân `than` (lớp 1) và một `chan` (lớp 2).

    Mỗi khối va chạm là một shape con mang tên khối; metadata `vat_lieu` để sau
    này biết người chơi đang giẫm lên mặt gì.
    """
    materials = sorted({b.material for b in boxes if b.visible})
    ext = [f'[ext_resource type="Material" path="{MATERIAL_PATH.format(m)}" id="mat_{m}"]'
           for m in materials]
    sub = []
    nodes = [node(root_name, "Node3D")]
    bodies = {"than": [], "chan": []}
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
            far = box.center[1] - box.size[1] / 2 >= FAR_FROM
            nodes.append(node(box.name, "MeshInstance3D", ".", place,
                              *([f"gi_lightmap_texel_scale = {FAR_TEXELS}"] if far else []),
                              f'mesh = SubResource("{mesh}")'))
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
    blocks = ["[gd_scene format=3]"]
    if ext:
        blocks.append("\n".join(ext))
    return "\n\n".join(blocks + sub + nodes) + "\n"
