"""Ghi một Dressing thành nội dung scenes/generated/do_<khu>.tscn."""
import math
from dataclasses import replace

from . import glb_info
from .pieces import (DYNAMIC, NO_GI, OPEN_ROOMS, PAINTS, SEE_MARGIN, SIGN_ASIDE, SIGN_HIGH, SIGN_SEE, STATIC, block_bounds, gi_mode,
                     prop_bounds, solids)
from .tscn import MATERIAL_PATH, node, number, vector


def place_line(at, turn=0.0, size=(1, 1, 1)):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    values = (c * size[0], 0, s * size[2], 0, size[1], 0, -s * size[0], 0, c * size[2], *at)
    return f"transform = Transform3D({', '.join(map(number, values))})"


def aim_line(at, aim):
    """-Z của node chỉ theo `aim`."""
    length = math.sqrt(sum(v * v for v in aim))
    back = tuple(-v / length for v in aim)
    flat = math.hypot(back[0], back[2])
    right = (back[2] / flat, 0.0, -back[0] / flat) if flat > 1e-6 else (1.0, 0.0, 0.0)
    up = (back[1] * right[2] - back[2] * right[1], back[2] * right[0] - back[0] * right[2],
          back[0] * right[1] - back[1] * right[0])
    rows = [v for k in range(3) for v in (right[k], up[k], back[k])]
    return f"transform = Transform3D({', '.join(map(number, (*rows, *at)))})"


def rgb(text):
    return ", ".join(number(int(text[i:i + 2], 16) / 255) for i in (0, 2, 4))


def shadow_size(model):
    low, high = glb_info.bounds(model)
    return tuple(1.3 * (high[k] - low[k]) + 0.05 for k in (0, 2))


def see_lines(see):
    return [f"visibility_range_end = {number(see)}", f"visibility_range_end_margin = {SEE_MARGIN}"] if see else []


SHADOW_LIFT = 0.004                 # cao hơn sàn chừng này để không nhấp nháy


def material_text(ident, paint):
    colour, rough, metal, glow, power = paint
    lines = [f'[sub_resource type="StandardMaterial3D" id="{ident}"]',
             f"albedo_color = Color({rgb(colour)}, 1)", f"metallic = {number(metal)}",
             f"roughness = {number(rough)}"]
    if ident == "son_chao_den":
        lines.append("cull_mode = 2")
    if glow:
        lines += ["emission_enabled = true", f"emission = Color({rgb(glow)}, 1)",
                  f"emission_energy_multiplier = {number(power)}"]
    return "\n".join(lines)


def mesh_lines(block, material):
    x, y, z = block.size
    kind, lines = {
        "box": ("BoxMesh", [f"size = {vector(block.size)}"]),
        "ball": ("SphereMesh", [f"radius = {number(x / 2)}", f"height = {number(y)}",
                                "radial_segments = 12", "rings = 6"]),
        "rod": ("CylinderMesh", [f"top_radius = {number(x / 2)}", f"bottom_radius = {number(x / 2)}",
                                 f"height = {number(y)}", "radial_segments = 6", "rings = 1"]),
        "shade": ("CylinderMesh", [f"top_radius = {number(x * 0.12)}",
                                   f"bottom_radius = {number(x / 2)}", f"height = {number(y)}",
                                   "radial_segments = 32", "rings = 1", "cap_top = false",
                                   "cap_bottom = false"]),
    }[block.shape]
    return kind, [f"material = {material}", *lines]


def sign_nodes(sign, parent, at, turn, plate):
    """Tấm biển và chữ, giống hệt các biển viết tay trong tang2.tscn."""
    name = f"bien_{sign.text}"
    own = f"{parent}/{name}"
    return [node(name, "Node3D", parent, place_line(at, turn)),
            node("Tam", "MeshInstance3D", own, place_line((0, 0, 0.01)), *see_lines(SIGN_SEE), "gi_mode = 2",
                 f"mesh = {plate}"),
            node("So", "Label3D", own, place_line((0, 0, 0.025)), *see_lines(SIGN_SEE), "gi_mode = 2",
                 "pixel_size = 0.0012", "shaded = true", "double_sided = false",
                 f'text = "{sign.text}"', "font_size = 96", "outline_size = 0")]


def render(area, movable=False):
    # Phòng và buồng rời: lớp 2 ở cả hình (ngoài probe) và thân (ngoài tia ảnh).
    layers = ["layers = 2"] if movable else []
    ext, sub, nodes, editable, shapes = {}, {}, [], [], []

    def outside(kind, path):
        return f'ExtResource("{ext.setdefault((kind, path), f"r{len(ext) + 1}")}")'

    def inside(ident, text):
        sub.setdefault(ident, text)
        return f'SubResource("{ident}")'

    def solid(name, low, high, feel, body="than", into=shapes, label=""):
        shape = inside(f"khoi_{name}", "\n".join([
            f'[sub_resource type="BoxShape3D" id="khoi_{name}"]',
            f"size = {vector(tuple(b - a for a, b in zip(low, high)))}"]))
        middle = tuple((a + b) / 2 for a, b in zip(low, high))
        into.append(node(label or name, "CollisionShape3D", body,
                         place_line(middle), f"shape = {shape}", f'metadata/vat_lieu = "{feel}"'))

    def interaction(parent, kind, low, high, *extra):
        script = outside("Script", "res://src/world/interactable.gd")
        links = {"fan": ("../../../QuatBan",), "board": ("../../../bang_tin_ngay_mai",),
                 "invite": ("../../chu_thiep", "../../chu_bao_thu"), "journal": ("../than",)}
        paths = [f'{key} = NodePath("{path}")'
                 for key, path in zip(("source", "envelope"), links.get(kind, ()))]
        nodes.append(node("Vung", "Area3D", parent, "collision_layer = 8", "collision_mask = 0",
                          "monitoring = false", f"script = {script}", f'kind = &"{kind}"', *paths, *extra))
        # Nhô ra khỏi khối chặn người để tia gặp vùng trước.
        solid("tam_" + kind, tuple(v - 0.012 for v in low), tuple(v + 0.012 for v in high),
              "go_cua", parent + "/Vung", nodes, "Khoi")

    def plate():
        return inside("mat_bien", "\n".join([
            '[sub_resource type="BoxMesh" id="mat_bien"]',
            "material = " + inside("son_bien_so", material_text("son_bien_so", PAINTS["bien_so"])),
            "size = Vector3(0.28, 0.16, 0.02)"]))
    lonely = {str(p.name[4:]) for p in area.props if p.apart}

    for prop in area.props:
        model = outside("PackedScene", f"res://assets/models/{prop.model}.glb")
        mesh_at = prop.name
        if prop.apart:                  # mọi thứ của món nằm dưới một node, toạ độ theo node đó
            mesh_at = f"{prop.name}/Canh"
            group = '"."' if prop.model != "cua_go" else '"." groups=["cua"]'
            nodes += [f'[node name="{prop.name}" type="Node3D" parent={group}]\n' + place_line(prop.at, prop.turn),
                      f'[node name="Canh" parent="{prop.name}" instance={model}]']
        else:
            group = ' groups=["cua"]' if prop.model == "cua_go" else ""
            nodes.append(f'[node name="{prop.name}" parent="."{group} instance={model}]\n'
                         + place_line(prop.at, prop.turn))
        for child, part in glb_info.parts(prop.model).items():
            mode = gi_mode(part, prop.dynamic, prop.paint.get(child, ()))
            if movable or prop.model == "cua_thang_may" and child != "than":
                mode = DYNAMIC
            lines = [f"gi_mode = {mode}", *layers]
            if mode == NO_GI:
                lines.append("cast_shadow = 0")
            elif prop.detail != 1 and mode == STATIC:
                lines.append(f"gi_lightmap_texel_scale = {number(prop.detail)}")
            lines += see_lines(prop.see)
            for surface, colour in prop.paint.get(child, {}).items():
                ident = f"son_{colour}"
                lines.append(f"surface_material_override/{surface} = " + inside(
                    ident, material_text(ident, (colour, 0.65, 0.0, None, 0))))
            if prop.skin:
                skin = outside("Material", MATERIAL_PATH.format(prop.skin))
                lines += [f"surface_material_override/{k} = {skin}" for k in range(part.surfaces)]
                if prop.skin == "vai_phoi":             # vải bay ra ngoài hộp bao của lưới
                    lines.append("extra_cull_margin = 0.35")
            nodes.append("\n".join([f'[node name="{child}" parent="{mesh_at}"]', *lines]))
        editable.append(f'[editable path="{mesh_at}"]')
        if prop.dynamic and prop.shadow:
            wide, deep = shadow_size(prop.model)
            quad = inside("mat_phang", '[sub_resource type="PlaneMesh" id="mat_phang"]\nmaterial = '
                          + outside("Material", MATERIAL_PATH.format("bong_gia"))
                          + "\nsize = Vector2(1, 1)")
            # có món gốc không nằm giữa
            low, high = prop_bounds(replace(prop, at=(0, 0, 0), turn=0) if prop.apart else prop)
            floor, turn = (0, 0) if prop.apart else (prop.at[1], prop.turn)
            middle = ((low[0] + high[0]) / 2, floor + SHADOW_LIFT, (low[2] + high[2]) / 2)
            nodes.append(node(f"bong_{prop.name}", "MeshInstance3D", prop.name if prop.apart else ".",
                              place_line(middle, turn, (wide, 1, deep)),
                              "cast_shadow = 0", "gi_mode = 0", f"mesh = {quad}",
                              *see_lines(prop.see)))
        if prop.apart:
            nodes.append(node("Than", "StaticBody3D", prop.name, "collision_mask = 0"))
            for k, box in enumerate(prop.solid):
                solid(prop.name + (f"_{k + 1}" if k else ""), *zip(*box), prop.feel, f"{prop.name}/Than", nodes,
                      "Khoi" + (f"_{k + 1}" if k else ""))
            for sign in area.signs:
                if sign.text == prop.name[4:]:
                    nodes += sign_nodes(sign, prop.name, (SIGN_ASIDE, SIGN_HIGH, 0), 0, plate())
            continue
        for k, (low, high) in enumerate(solids(prop)):
            solid(prop.name + (f"_{k + 1}" if k else ""), low, high, prop.feel)

    shared = [sign for sign in area.signs if sign.text not in lonely]
    if shared:
        nodes.append(node("BienSo", "Node3D", "."))
        for sign in shared:
            nodes += sign_nodes(sign, "BienSo", sign.at, sign.turn, plate())

    for note in area.notes:
        # chữ hoa của phông mặc định cao chừng 0,72 cỡ chữ
        nodes.append(node(note.name, "Label3D", note.owner or ".", place_line(note.at, note.turn), "gi_mode = 2", *layers,
                          f"pixel_size = {number(note.high / 0.72 / 64)}", "shaded = true",
                          "double_sided = false", f"modulate = Color({rgb(note.colour)}, 1)",
                          f'text = "{note.text}"', "font_size = 64", "outline_size = 0",
                          *see_lines(note.see)))

    for block in area.blocks:
        glow = block.material in PAINTS and PAINTS[block.material][3]
        if block.material in PAINTS:
            ident = f"son_{block.material}"
            material = inside(ident, material_text(ident, PAINTS[block.material]))
        else:
            material = outside("Material", MATERIAL_PATH.format(block.material))
        unbaked = movable or block.dynamic or glow or block.shape != "box"
        kind, lines = mesh_lines(block, material)
        size = [number(v).replace(".", "p") for v in block.size]    # id không được có "."
        ident = "luoi_" + "_".join([block.material, block.shape, *size])
        mesh = inside(ident, "\n".join([f'[sub_resource type="{kind}" id="{ident}"]',
                                        *([] if unbaked else ["add_uv2 = true"]), *lines]))
        extra = [f"gi_mode = {NO_GI if glow else DYNAMIC if unbaked else STATIC}"]
        if glow or block.shape == "shade":
            extra.append("cast_shadow = 0")
        extra += see_lines(block.see)
        nodes.append(node(block.name, "MeshInstance3D", ".", place_line(block.at, block.turn),
                          *layers, *extra, f"mesh = {mesh}"))
        if block.solid:
            solid(block.name, *block_bounds(block), "go_cua")

    for lamp in area.lamps:
        kind = "SpotLight3D" if lamp.aim else "OmniLight3D"
        word = "spot" if lamp.aim else "omni"
        nodes.append(node(lamp.name, kind, ".",
                          aim_line(lamp.at, lamp.aim) if lamp.aim else place_line(lamp.at),
                          f"light_color = Color({', '.join(map(number, lamp.color))}, 1)",
                          f"light_energy = {number(lamp.energy)}", f"light_size = {number(lamp.size)}",
                          *([f"light_cull_mask = {0xfffff & ~lamp.exclude_layers}"] if lamp.exclude_layers else []),
                          *layers, "light_bake_mode = 0" if movable else "light_bake_mode = 1", f"{word}_range = {number(lamp.reach)}",
                          f"{word}_attenuation = {number(lamp.fade)}",
                          *([f"spot_angle = {number(lamp.angle)}"] if lamp.aim else [])))
        if lamp.hum is not None:
            nodes.append(node("U", "AudioStreamPlayer3D", lamp.name,
                              "stream = " + outside("AudioStream", "res://assets/audio/den_u_lap.wav"),
                              f"volume_db = {number(lamp.hum)}", "unit_size = 2.0",
                              "autoplay = true", "max_distance = 9.0"))
    # Trong các cửa gỗ chỉ cửa căn vào được mới có vùng.
    kinds = {"cua_go": "door", "bang_tin": "board", "thiep_cuoi": "invite",
             "so_ca_bay": "journal", "ghe_xep": "chair"}
    for prop in area.props:
        if prop.model not in kinds or prop.model == "cua_go" and int(prop.name[4:]) not in OPEN_ROOMS:
            continue
        kind = kinds[prop.model]
        low, high = glb_info.bounds(prop.model)
        if kind == "journal":                    # bỏ hàng pin phía sau
            low = (-0.234, 0, -0.015)
            high = (0.175, 0.04, 0.278)
        if kind == "door":
            low = (*low[:2], -0.32)  # với được cả từ trong phòng
        extra = [f"room = {prop.name[4:]}"] if kind == "door" else []
        interaction(prop.name, kind, low, high, *extra)
    if any(b.name == "tu_quat" for b in area.blocks):
        interaction("tu_quat", "fan", (-0.15, 0.375, -0.18), (0.21, 0.81, 0.14))
    if area.paper:
        kind, at, w, d = area.paper
        nodes.append(node("GiayCu", "Node3D", ".", place_line(at), "visible = false"))

        def sheet(name, size, offset, colour):
            paint = inside(name, material_text(name, (colour, 0.9, 0, None, 0)))
            mesh = inside("mesh_" + name, "\n".join([
                f'[sub_resource type="BoxMesh" id="mesh_{name}"]',
                f"material = {paint}", f"size = {vector(size)}"]))
            nodes.append(node(name, "MeshInstance3D", "GiayCu", place_line(offset),
                              "cast_shadow = 0", "gi_mode = 2", f"mesh = {mesh}"))

        if kind == "hop_thu":
            sheet("Moi", (w, 0.004, d), (0, 0, 0), "fffefa")
            # Chừa cột bên phải cho ô thư ở kết thúc.
            interaction("GiayCu", kind, (-0.89, -0.60, -0.04), (0.63, 0.19, 0.04))
        else:
            sheet("Trang", (w, 0.003, d), (0, 0, 0), "e3c996")
            if kind == "ban_truc":
                sheet("Moi", (0.064, 0.002, 0.055), (0.04, 0.003, 0.087), "fffcf0")
            interaction("GiayCu", kind, (-w / 2, 0, -d / 2), (w / 2, 0.01, d / 2))
    if shapes:
        nodes += [node("than", "StaticBody3D", ".", "collision_mask = 0",
                       *(["collision_layer = 2"] if movable else [])), *shapes]
    head = [f'[ext_resource type="{kind}" path="{path}" id="{ident}"]'
            for (kind, path), ident in ext.items()]
    return "\n\n".join(["[gd_scene format=3]", "\n".join(head), *sub.values(),
                        node(area.root, "Node3D", None, *(["visible = false"] if movable else [])), *nodes, "\n".join(editable)]) + "\n"
