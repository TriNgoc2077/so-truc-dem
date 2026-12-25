"""Vẽ gần đúng khu nhà đã bày đồ, để xem bố cục khi không có Godot.

python3 -m tools.levelgen.preview                 -> các ảnh trong docs/xem-truoc/ (SHOWN)
python3 -m tools.levelgen.preview --anh hem        -> chỉ vài ảnh trong số đó
python3 -m tools.levelgen.preview /tmp hanh_lang   -> bản nhỏ của vài góc, bỏ tên là vẽ hết
python3 -m tools.levelgen.preview /tmp hanh_lang --chua-bake
python3 -m tools.levelgen.preview /tmp hanh_lang --nho   -> ảnh 320 x 180, vẽ nhanh hơn
python3 -m tools.levelgen.preview /tmp mieu --lech=mieu_lua_xanh   -> /tmp/mieu_lech.png, các sai lệch đó đang bật
python3 -m tools.levelgen.preview /tmp t4_noi_dai --muc=3 --nho    -> /tmp/t4_noi_dai_muc3.png, tòa nhà ở mức lấn đó
python3 -m tools.levelgen.preview /tmp hop_thu --muc=2 --sang --nho -> /tmp/hop_thu_muc2_sang.png, trời đã sáng và có ô thư mới

Đọc các cảnh trong scenes/areas, dùng công thức đèn của Godot và bóng đổ của các khối
hộp. KHÔNG phải hình của Godot: thiếu bóng của chi tiết nhỏ, phản chiếu, vết loang.
"""
import math
import re
import multiprocessing
import random
import sys
from functools import lru_cache
from pathlib import Path

from ..assetgen.textures import png
from ..propgen import preview as models
from ..workers import workers
from . import changes, flatten, layout, light

FORK = multiprocessing.get_context("fork")
OUT = flatten.ROOT / "docs" / "xem-truoc"
# (mắt, điểm nhìn, góc dọc). Mắt người chơi cao 1,6 m trên sàn; fov của game là 75.
VIEWS = {
    "xuat_phat": ((0.0, 5.0, -4.9), (-1.6, 4.4, 4.0), 75),
    "hanh_lang": ((6.3, 5.0, -5.0), (-6.0, 4.4, -5.0), 65),
    "bien_so": ((3.2, 5.3, -2.2), (3.2, 4.6, -6.0), 60),          # ảnh đối chiếu
    "dep_206": ((1.8, 5.0, 4.3), (-0.1, 4.15, 5.8), 65),          # ảnh đối chiếu
    "chuong_cop": ((-5.35, 5.0, 4.6), (-6.3, 4.5, -2.0), 72),
    "goc_do": ((5.4, 5.0, -1.4), (6.2, 4.3, 6.0), 70),
    "can_203": ((0.0, 5.0, -6.6), (0.0, 4.25, -10.8), 75),
    "di_anh": ((-0.1, 5.0, -8.9), (-3.0, 4.6, -10.0), 60),
    "ban_an": ((-0.4, 5.0, -8.2), (1.1, 4.05, -10.0), 62),
    "gieng_troi": ((4.5, 6.2, 3.6), (-2.0, 1.5, -2.0), 75),       # ảnh đối chiếu
    "phong_truc": ((3.0, 1.6, 8.9), (5.6, 0.95, 6.6), 78),
    "phong_truc_ngoai": ((4.9, 1.6, 2.6), (5.0, 1.2, 7.5), 62),
    "ban_truc_gan": ((4.2, 1.6, 7.9), (6.3, 0.95, 6.6), 60),
    "hop_thu": ((-3.9, 1.6, -4.4), (-4.6, 1.15, -6.0), 60),
    "tret_bac": ((4.2, 1.6, -3.4), (-3.0, 1.35, -6.0), 74),
    "tret_nam": ((4.6, 1.6, 0.4), (-2.6, 1.3, 6.0), 74),
    "nha_xe": ((-9.0, 1.6, 1.5), (-14.6, 0.75, -4.0), 74),
    "o_so_7": ((-12.4, 1.6, -1.2), (-14.2, 0.8, -5.0), 72),
    "san": ((2.9, 1.6, -2.6), (-2.6, 1.3, 4.6), 75),
    "nhin_len": ((-1.5, 1.6, 2.6), (1.0, 9.0, -5.0), 80),
    "cau_thang": ((5.3, 5.0, -0.6), (10.0, 3.6, -0.3), 70),
    "t3_nam": ((6.3, 8.4, 4.9), (-5.0, 7.8, 5.2), 68),
    "t3_bac": ((-6.2, 8.4, -4.9), (6.0, 7.8, -5.2), 68),
    "t3_tay": ((-5.4, 8.4, 5.0), (-6.3, 7.7, -3.0), 72),
    "t3_can": ((0.0, 8.4, -6.5), (-0.3, 7.7, -11.0), 75),
    "t4_nam": ((-6.2, 11.8, 4.8), (5.0, 11.0, 5.2), 70),
    "t4_bac": ((-6.0, 11.8, -4.8), (5.0, 11.2, -5.3), 68),
    "t4_can": ((0.0, 11.8, -6.5), (-0.5, 11.0, -11.0), 75),
    "t5_bac": ((6.2, 15.2, -4.9), (-6.0, 14.6, -5.0), 68),
    "t5_nam": ((-5.6, 15.2, 4.6), (4.0, 14.5, 5.4), 70),
    "t5_can": ((-0.6, 15.2, -6.7), (0.9, 14.7, -11.0), 75),
    "thang_len": ((6.0, 5.0, 0.8), (10.0, 6.4, 0.4), 75),
    "thang_giua": ((10.5, 10.1, 0.8), (7.2, 11.6, -0.6), 78),
    "thang_mai": ((10.6, 16.9, -0.6), (6.0, 18.2, 0.2), 78),
    "gieng_len": ((-3.4, 1.6, 2.9), (1.4, 10.0, -3.0), 84),
    # sân thượng: từ cửa buồng thang; góc ngắm đẹp nhất; mái căn 503; nhìn xuống hẻm
    "mai_cua": ((6.6, 18.6, -0.8), (-6.0, 18.3, 0.6), 75),
    "mai_tay": ((-6.4, 18.6, 0.2), (-40.0, 20.5, 5.0), 75),
    "mai_ngam": ((-5.2, 18.6, 4.3), (-22.0, 18.5, -6.5), 75),
    "mai_bac": ((-1.0, 18.6, -6.0), (0.4, 18.1, -13.0), 75),
    "mai_nam": ((1.5, 18.6, 5.6), (-3.0, 11.0, 40.0), 75),
    "mai_dong": ((5.6, 18.6, 4.6), (40.0, 20.0, 14.0), 75),
    "mai_goc": ((-5.6, 18.6, -5.2), (5.0, 17.8, 4.0), 75),
    "t5_troi": ((6.0, 15.2, 2.6), (-6.0, 18.6, 1.0), 75),
    "t4_troi": ((6.0, 11.8, 1.0), (-6.0, 18.4, -0.6), 75),
    "hem_vao": ((0.3, 1.6, 7.6), (0.0, 2.1, 30.0), 75),
    "hem_giua": ((-0.6, 1.6, 25.0), (0.4, 1.7, 40.0), 75),
    "hem_ve": ((0.4, 1.6, 27.0), (0.0, 5.6, 6.0), 75),
    "hem_cuoi": ((0.2, 1.6, 36.0), (0.0, 1.9, 48.0), 75),
    # sai lệch đêm 2 và 3, xem bằng --lech <id>
    "mieu": ((-2.2, 1.6, -1.2), (-2.55, 1.2, -3.3), 50),
    "xe_7": ((-14.5, 1.6, -0.6), (-13.9, 1.5, -4.9), 60),
    "bang_tin": ((-2.2, 1.6, 4.75), (-2.35, 1.5, 6.0), 50),
    "nut_thang": ((2.2, 1.6, -4.6), (2.45, 1.35, -6.0), 50),
    "cua_304": ((3.0, 8.4, -4.4), (4.9, 7.8, -6.0), 60),
    "chau_306": ((3.7, 8.4, 4.4), (0.6, 8.25, 5.8), 62),
    "tran_4": ((-0.4, 11.8, -4.7), (-4.0, 13.0, -5.0), 60),
    "ghe_403": ((0.3, 11.8, -6.9), (-1.7, 10.6, -9.6), 60),
    "tivi_403": ((0.9, 11.8, -8.5), (2.7, 10.95, -9.0), 55),
    # sai lệch đêm 4 và 5
    "bien_503": ((0.0, 15.2, -4.2), (0.62, 15.2, -6.0), 45),
    "mam_503": ((-0.3, 15.2, -8.3), (-1.55, 14.4, -9.4), 50),
    "ao_dai": ((-2.95, 18.6, -9.2), (0.4, 18.0, -8.9), 60),
    "bon_nuoc": ((0.1, 18.6, -10.0), (1.75, 19.0, -11.8), 55),
    "xe_mi": ((1.3, 1.6, 27.2), (-1.4, 0.6, 30.4), 60),
    "ao_mua": ((0.2, 1.6, 11.4), (1.7, 0.8, 14.0), 50),
    "cay_doi_cho": ((-0.6, 1.6, -1.2), (4.2, 2.0, 3.4), 75),
    "nguoi_truc": ((4.6, 1.6, 2.4), (5.1, 1.2, 7.8), 45),
    "nguoi_truc_gan": ((4.7, 1.6, 5.4), (5.12, 1.1, 7.8), 60),
    "cay_bang": ((3.4, 1.6, 2.4), (-3.4, 2.4, -2.6), 75),
    # mức lấn, xem bằng --muc=N
    "t4_noi_dai": ((3.2, 11.8, -4.9), (12.0, 11.3, -5.1), 70),
    "t4_noi_trong": ((11.0, 11.8, -4.8), (4.0, 11.4, -5.2), 75),
    "cua_he_404": ((4.0, 11.8, -4.4), (5.0, 11.2, -6.4), 65),
    "cua_he_504": ((6.4, 15.2, -4.3), (5.1, 14.5, -6.4), 65),
    "mai_nhin_dong": ((2.65, 18.6, -9.0), (9.5, 12.8, -5.2), 75),
    "mat_truoc": ((-0.8, 1.6, 17.5), (0.6, 7.2, 6.2), 80),
}
# {tên file trong docs/xem-truoc: góc nhìn}
SHOWN = {"tang2_hanh_lang": "hanh_lang", "tang2_can_203": "can_203",
         "tret_nam": "tret_nam", "phong_bao_ve": "phong_truc", "nha_xe": "nha_xe",
         "tang3_hanh_lang": "t3_nam", "tang4_hanh_lang": "t4_nam", "tang5_can_503": "t5_can",
         "gieng_troi_nhin_len": "gieng_len",
         "san_thuong_nhin_ra": "mai_ngam", "san_thuong": "mai_goc", "hem": "hem_giua", "mat_truoc": "hem_ve"}
FOG = (0.0045, 0.0070, 0.0152)
WET = ("xi_mang_uot", "nhua_duong")
ROUGH = {"nhua_duong": 0.3, "gach_bong": 0.42, "xi_mang_uot": 0.24, "sat_son": 0.55, "go_cua": 0.6}


# --- Lưới -------------------------------------------------------------------------------

def tube(shape):
    """Lưới thô cho hình cầu và hình trụ: (điểm, các tam giác)."""
    x, y, _ = flatten.size_of(shape)
    ball = shape.kind == "SphereMesh"
    if ball:
        rings = [(math.sin(math.pi * j / 6) * x / 2, -math.cos(math.pi * j / 6) * y / 2) for j in range(7)]
    else:
        rings = [(float(shape.props["bottom_radius"]), -y / 2), (float(shape.props["top_radius"]), y / 2)]
    count = 14
    spots = [(r * math.cos(math.tau * i / count), h, r * math.sin(math.tau * i / count))
             for r, h in rings for i in range(count)]
    faces = []
    for j in range(len(rings) - 1):
        for i in range(count):
            a, b = j * count + i, j * count + (i + 1) % count
            faces += [(a, b, a + count), (b, b + count, a + count)]
    return spots, faces


def blown(point, spot, way):
    """Đỉnh vải lúc gió mạnh nhất, theo vai_phoi.gdshader; bỏ phần gợn nhỏ."""
    cloth = flatten.read(flatten.local("res://assets/materials/vai_phoi.tres"))[2][""].props
    wind = [float(v) for v in re.search(r"\((.*)\)", cloth["shader_parameter/huong_gio"]).group(1).split(",")]
    far = min(1.0, max(0.0, (float(cloth["shader_parameter/cao_day"]) - point[1]) / float(cloth["shader_parameter/dai"])))
    lean = sum(float(cloth[f"shader_parameter/{k}"]) for k in ("nghieng", "lac")) * far * far * way
    return tuple(a + lean * b for a, b in zip(spot, wind))


@lru_cache(maxsize=None)
def faces_of(source):
    """{tên phần: số tam giác} của một .glb."""
    surfaces, _ = models.load(flatten.glb_info.path_of(source))
    at, made = 0, {}
    for name, part in flatten.glb_info.parts(source).items():
        made[name] = sum(len(s[4]) // 3 for s in surfaces[at:at + part.surfaces])
        at += part.surfaces
    return made


def face_count(item):
    """Số tam giác của một node nhìn thấy được."""
    if item.kind == "glb":
        return faces_of(item.source)[item.path.rpartition("/")[2]]
    kind = item.props["@mesh"].kind
    return {"BoxMesh": 12, "PlaneMesh": 2}.get(kind) or len(tube(item.props["@mesh"])[1])


def triangles(items):
    """[(ba điểm, ba normal, ba uv, ba màu, vật liệu)] của mọi thứ nhìn thấy được."""
    found, cache = [], {}
    for item in items.values():
        if not item.shown or (item.kind != "glb" and item.kind != "MeshInstance3D") \
                or item.props.get("layers") == "0":
            continue
        frame = item.frame
        turn = lambda n: models.unit(tuple(sum(frame[3 * i + k] * n[k] for k in range(3)) for i in range(3)))
        owner = item.path.rpartition("/")[0]
        if item.kind == "glb":
            if item.source not in cache:
                cache[item.source] = models.load(flatten.glb_info.path_of(item.source))
            surfaces, images = cache[item.source]
            at = 0
            for name, part in flatten.glb_info.parts(item.source).items():
                if name == item.path.rpartition("/")[2]:
                    break
                at += part.surfaces
            for k, (points, normals, uvs, colours, corners, raw) in enumerate(
                    surfaces[at:at + part.surfaces]):
                pbr = raw["pbrMetallicRoughness"]
                strength = raw.get("extensions", {}).get(
                    "KHR_materials_emissive_strength", {}).get("emissiveStrength", 1)
                made = {"base": pbr["baseColorFactor"][:3], "rough": pbr["roughnessFactor"],
                        "metal": pbr["metallicFactor"], "owner": owner,
                        "glow": tuple(v * strength for v in raw.get("emissiveFactor", (0, 0, 0))),
                        "image": images[pbr["baseColorTexture"]["index"]]
                        if "baseColorTexture" in pbr else None}
                painted = item.props.get(f"@surface_material_override/{k}")
                if painted:
                    made["glow"] = (0, 0, 0)
                    flat = unlit(painted.path) if painted.path else None
                    if flat:
                        made |= flat
                    elif painted.path.endswith("vai_phoi.tres"):    # shader: màu ở đỉnh
                        made |= {"base": (1, 1, 1), "rough": 0.92}
                    elif painted.path:                  # khung gộp: vật liệu là file .tres
                        name = painted.path.rpartition("/")[2].removesuffix(".tres")
                        made |= {"tile": name, "rough": ROUGH.get(name, 0.85)}
                    else:
                        made |= {"base": colour_of(painted, "albedo_color"), "image": None}
                spots, ways = [flatten.move(frame, p) for p in points], [turn(n) for n in normals]
                if painted and painted.path.endswith("vai_phoi.tres"):
                    spots = [blown(p, spot, item.number("instance_shader_parameters/chieu_gio", 1)) for p, spot in zip(points, spots)]
                for t in range(0, len(corners), 3):
                    ids = corners[t:t + 3]
                    found.append(([spots[i] for i in ids], [ways[i] for i in ids], [uvs[i] for i in ids],
                                  [colours[i] for i in ids] if colours else None, made))
            continue
        mesh = item.props["@mesh"]
        name = light.material_name(mesh)
        if name == "kinh":                              # trong suốt, gần như không thấy
            continue
        made = {"base": (0.4, 0.4, 0.4), "rough": 0.8, "metal": 0.0, "owner": item.path,
                "glow": (0, 0, 0), "image": None}
        if name == "bong_gia":
            made["shadow"] = 0.62
        elif name:
            made |= {"tile": name, "rough": ROUGH.get(name, 0.85)}
        else:
            paint = flatten.link(mesh.props["material"], mesh.items)
            made |= {"base": colour_of(paint, "albedo_color"),
                     "rough": float(paint.props.get("roughness", 1)),
                     "metal": float(paint.props.get("metallic", 0))}
            if paint.props.get("transparency") == "1":      # vết ố mềm mép: vẽ gần đúng như một lớp tối
                made["shadow"] = 0.6 * float(paint.props["albedo_color"].rpartition(",")[2].rstrip(") "))
            if paint.props.get("emission_enabled") == "true":
                power = float(paint.props["emission_energy_multiplier"])
                made["glow"] = tuple(v * power for v in colour_of(paint, "emission"))
        if mesh.kind in ("SphereMesh", "CylinderMesh"):
            spots, faces = tube(mesh)
            for ids in faces:
                corners = [flatten.move(frame, spots[i]) for i in ids]
                ways = [turn((spots[i][0], spots[i][1] if mesh.kind == "SphereMesh" else 0, spots[i][2]))
                        for i in ids]
                found.append((corners, ways, [(0, 0)] * 3, None, made))
            continue
        x, y, z = (v / 2 for v in flatten.size_of(mesh))
        for axis in range(3):
            for side in (-1, 1):
                if mesh.kind == "PlaneMesh" and (axis, side) != (1, 1):
                    continue
                n = [0, 0, 0]
                n[axis] = side
                a, b = [k for k in range(3) if k != axis]
                half = (x, y, z)
                square = []
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = [0, 0, 0]
                    p[axis], p[a], p[b] = side * half[axis], u * half[a], v * half[b]
                    square.append(flatten.move(frame, p))
                uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
                way = turn(n)
                for ids in ((0, 1, 2), (0, 2, 3)):
                    found.append(([square[i] for i in ids], [way] * 3, [uv[i] for i in ids], None, made))
    return found


@lru_cache(maxsize=None)
def unlit(path):
    """Vật liệu không ánh sáng và không sương (thành phố xa), None nếu là loại khác."""
    _, _, parts = flatten.read(flatten.local(path))
    props = parts[""].props
    if props.get("shading_mode") != "0":
        return None
    assert props["disable_fog"] == props["vertex_color_use_as_albedo"] == "true", path
    image = flatten.local(flatten.link(props["albedo_texture"], parts).path)
    return {"unlit": True, "base": (1, 1, 1), "image": models.unpack(image.read_bytes())}


def night_sky():
    """(ảnh toàn cảnh, độ sáng nhân thêm, phần trời bị sương lấp) theo main.tscn."""
    world = flatten.scene(flatten.ROOT / "src" / "main" / "main.tscn")["MoiTruong"].props["@environment"]
    paint = flatten.link(flatten.link(world.props["sky"], world.items).props["sky_material"], world.items)
    image = flatten.local(flatten.link(paint.props["panorama"], paint.items).path)
    return (models.unpack(image.read_bytes()), float(paint.props["energy_multiplier"]),
            float(world.props["fog_sky_affect"]))


def heaven(ray):
    """Màu trời theo hướng nhìn, đọc ảnh như SKY_COORDS của Godot."""
    (width, height, rows), power, haze = STATE["sky"]
    x = math.atan2(ray[0], -ray[2]) / math.tau % 1 * width - 0.5
    y = math.acos(max(-1.0, min(1.0, ray[1]))) / math.pi * height - 0.5
    i, j = math.floor(x), math.floor(y)
    a, b = x - i, y - j
    top, low = rows[max(0, j)], rows[min(height - 1, j + 1)]
    out = []
    for k in range(3):
        v = (top[i % width][k] * (1 - a) + top[(i + 1) % width][k] * a) * (1 - b) \
            + (low[i % width][k] * (1 - a) + low[(i + 1) % width][k] * a) * b
        out.append(v * power * (1 - haze) + STATE["fog"][k] * haze)
    return tuple(out)


def colour_of(resource, key):
    return tuple(light.linear(float(v)) for v in
                 resource.props[key].partition("(")[2].rstrip(")").split(",")[:3])


# --- Ánh sáng gián tiếp trên lưới điểm ----------------------------------------------------

SIDES = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def rooms():
    """Các khoảng trống không có tường bên trong: (góc nhỏ, góc lớn)."""
    from .layout import STOREY as h
    return [*(((-3, k * h, -13), (3, (k + 1) * h - 0.2, -6.2)) for k in range(1, 5)),
            ((7, 0, -1.5), (11.2, 19.6, 1.5)),
            ((-7, 17, -6), (7, 20, 6)), ((-3, 17, -13), (3, 20, -6)),
            ((-2.45, 0, 6.25), (2.45, 9, 46)),
            ((2.7, 0, 6.2), (6.7, 2.8, 9.2)), ((-17, 0, -6), (-7.25, 2.8, 6)),
            *((( -7, k * h, -6), (7, (k + 1) * h - 0.2, 6)) for k in range(5))]


class Volume:
    def __init__(self, room, step=1.05):
        self.low, self.high = room
        self.count = [max(2, round((b - a) / step) + 1) for a, b in zip(self.low, self.high)]

    def points(self):
        for k in range(self.count[2]):
            for j in range(self.count[1]):
                for i in range(self.count[0]):
                    yield tuple(a + (b - a) * (0.03 + 0.94 * n / (c - 1)) for a, b, n, c in
                                zip(self.low, self.high, (i, j, k), self.count))

    def holds(self, p):
        return all(a - 0.03 <= v <= b + 0.03 for a, v, b in zip(self.low, p, self.high))

    def look(self, p, n):
        cell, part = [], []
        for k in range(3):
            at = (p[k] - self.low[k]) / (self.high[k] - self.low[k]) * (self.count[k] - 1)
            i = min(self.count[k] - 2, max(0, int(at)))
            cell.append(i)
            part.append(min(1.0, max(0.0, at - i)))
        out = [0.0, 0.0, 0.0]
        faces = [(2 * k + (n[k] < 0), n[k] * n[k]) for k in range(3) if n[k]]
        for corner in range(8):
            i, j, l = (cell[k] + (corner >> k & 1) for k in range(3))
            w = 1.0
            for k in range(3):
                w *= part[k] if corner >> k & 1 else 1 - part[k]
            if w:
                cube = self.data[(l * self.count[1] + j) * self.count[0] + i]
                for side, share in faces:
                    for c in range(3):
                        out[c] += w * share * cube[side][c]
        return out


def gather(job):
    seed, p = job
    rng = random.Random(seed)
    bake = STATE["bakes"][home_of(p)]
    return [bake.indirect(p, n, 40, rng) for n in SIDES]


# --- Vẽ ---------------------------------------------------------------------------------

STATE = {}


def home_of(p):
    """Khối bake của mặt nhìn thấy ở p, kể cả đoạn hành lang chỉ có ở mức lấn 3."""
    return changes.ROOT if changes.ROOT in STATE["bakes"] and light.in_extension(p) else light.block_at(p)


def noise(a, b):
    v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return v - math.floor(v)


def project(height, step):
    """Chiếu mọi tam giác một lần: {hàng đầu của dải: [(số thứ tự, các đỉnh trên ảnh)]}."""
    w, h, eye, right, up, back, focal = STATE["camera"]
    found = {y: [] for y in range(0, height, step)}
    for index, (points, _, _, _, _) in enumerate(STATE["triangles"]):
        flat = []
        for p in points:
            q = (p[0] - eye[0], p[1] - eye[1], p[2] - eye[2])
            flat.append((q[0] * right[0] + q[1] * right[1] + q[2] * right[2],
                         q[0] * up[0] + q[1] * up[1] + q[2] * up[2],
                         -(q[0] * back[0] + q[1] * back[1] + q[2] * back[2])))
        if max(v[2] for v in flat) < 0.05:
            continue
        # cắt ở mặt gần, giữ toạ độ trọng tâm của từng đỉnh
        poly = [(flat[k], tuple(float(k == m) for m in range(3))) for k in range(3)]
        if min(v[2] for v in flat) < 0.05:
            cut = []
            for (a, wa), (b, wb) in zip(poly, poly[1:] + poly[:1]):
                if a[2] >= 0.05:
                    cut.append((a, wa))
                if (a[2] >= 0.05) != (b[2] >= 0.05):
                    t = (0.05 - a[2]) / (b[2] - a[2])
                    cut.append((tuple(u + t * (v - u) for u, v in zip(a, b)),
                                tuple(u + t * (v - u) for u, v in zip(wa, wb))))
            poly = cut
        spots = [(w / 2 + v[0] * focal / v[2], h / 2 - v[1] * focal / v[2], v[2], share)
                 for v, share in poly]
        low, high = min(s[1] for s in spots), max(s[1] for s in spots)
        if high < 0 or low > h or max(s[0] for s in spots) < 0 or min(s[0] for s in spots) > w:
            continue
        for y in range(max(0, int(low) // step * step), min(height, int(high) + 1), step):
            found[y].append((index, spots))
    return found


def band(rows):
    """Các hàng [y0, y1): (màu) từng điểm ảnh, sau khi tô đèn."""
    y0, y1 = rows
    w, h, eye, right, up, back, focal = STATE["camera"]
    size = w * (y1 - y0)
    depth, seen, shade = [1e9] * size, [None] * size, [1.0] * size
    for index, spots in STATE["rows"][y0]:
        _, _, uvs, _, made = STATE["triangles"][index]
        shadow = made.get("shadow")
        for k in range(1, len(spots) - 1):
            (ax, ay, az, wa), (bx, by, bz, wb), (cx, cy, cz, wc) = spots[0], spots[k], spots[k + 1]
            area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if abs(area) < 1e-9:
                continue
            for y in range(max(y0, math.ceil(min(ay, by, cy) - 0.5)),
                           min(y1 - 1, math.floor(max(ay, by, cy) - 0.5)) + 1):
                py = y + 0.5
                # khoảng x trong tam giác ở hàng này
                left, end = 1e9, -1e9
                for (ux, uy), (vx, vy) in (((ax, ay), (bx, by)), ((bx, by), (cx, cy)), ((cx, cy), (ax, ay))):
                    if (uy <= py) != (vy <= py):
                        x = ux + (py - uy) / (vy - uy) * (vx - ux)
                        left, end = min(left, x), max(end, x)
                for x in range(max(0, math.ceil(left - 0.5)), min(w - 1, math.floor(end - 0.5)) + 1):
                    px = x + 0.5
                    a = ((bx - px) * (cy - py) - (by - py) * (cx - px)) / area
                    b = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) / area
                    a, b, c = a / az, b / bz, (1 - a - b) / cz
                    z = 1 / (a + b + c)
                    at = (y - y0) * w + x
                    if z >= depth[at]:
                        continue
                    a, b, c = a * z, b * z, c * z
                    mix = [a * wa[m] + b * wb[m] + c * wc[m] for m in range(3)]
                    if shadow:
                        u = abs(2 * sum(s * q[0] for s, q in zip(mix, uvs)) - 1)
                        v = abs(2 * sum(s * q[1] for s, q in zip(mix, uvs)) - 1)
                        t = min(1.0, max(0.0, (0.97 - (u ** 2.6 + v ** 2.6) ** (1 / 2.6)) / 0.62))
                        shade[at] = min(shade[at], 1 - shadow * t * t * (3 - 2 * t))
                        continue
                    depth[at], seen[at] = z, (index, mix)
    out = []
    for at in range(size):
        x, y = at % w, y0 + at // w
        ray = models.unit(tuple(right[k] * (x + 0.5 - w / 2) / focal + up[k] * (h / 2 - y - 0.5) / focal
                                - back[k] for k in range(3)))
        out.append(paint(ray, depth[at], seen[at], shade[at]))
    return out


def surface(p, n, made, mix, uvs, colours):
    if "tile" in made:
        width, height, rows, scale = STATE["tiles"][made["tile"]]
        axis = max(range(3), key=lambda k: abs(n[k]))
        u, v = {0: (p[2], -p[1]), 1: (p[0], p[2]), 2: (p[0], -p[1])}[axis]
        colour = rows[int(v * scale[1] % 1 * height) % height][int(u * scale[0] % 1 * width) % width]
        return tuple(a * b for a, b in zip(colour, scale[2]))
    colour = made["base"]
    if made["image"]:
        width, height, rows = made["image"]
        u, v = (sum(s * q[k] for s, q in zip(mix, uvs)) for k in range(2))
        texel = rows[int(v % 1 * height) % height][int(u % 1 * width) % width]
        colour = tuple(a * b for a, b in zip(colour, texel))
    if colours:
        colour = tuple(q * sum(s * c[k] for s, c in zip(mix, colours)) for k, q in enumerate(colour))
    return colour


def lit(p, n, made):
    """Ánh sáng khuếch tán tới một điểm."""
    total = [0.0, 0.0, 0.0]
    spark = []
    block = home_of(tuple(a + 0.03 * b for a, b in zip(p, n)))
    for lamp, near, home in STATE["lamps"]:
        if STATE["baked"] and lamp.baked and home != block:
            continue                        # đèn đã bake của khối kia không còn chiếu lúc chơi
        power, way, far = lamp.reaches(p, n)
        if power < 2e-3:
            continue
        if STATE["baked"] and light.blocked([b for b in near if b[2] != made["owner"]],
                                            tuple(a + 0.01 * b for a, b in zip(p, n)), way, far - 0.01):
            continue
        spark.append((power, way, lamp.color))
        for k in range(3):
            total[k] += power * lamp.color[k]
    if STATE["baked"]:
        away = tuple(a + 0.06 * b for a, b in zip(p, n))
        for room in STATE["rooms"]:
            if room.holds(away):
                total = [a + b for a, b in zip(total, room.look(away, n))]
                break
        else:                               # tường ngoài, mái nhà bên hẻm: giữa trời
            total = [a + b * (0.55 + 0.45 * n[1]) for a, b in zip(total, STATE["skies"][block])]
    else:
        total = [a + b for a, b in zip(total, STATE["ambient"])]
    return total, spark


def paint(ray, z, found, shade):
    if not found:
        return heaven(ray)
    index, mix = found
    points, ways, uvs, colours, made = STATE["triangles"][index]
    p = tuple(sum(s * q[k] for s, q in zip(mix, points)) for k in range(3))
    if made.get("unlit"):
        return surface(p, None, made, mix, uvs, colours)
    n = models.unit(tuple(sum(s * q[k] for s, q in zip(mix, ways)) for k in range(3)))
    if sum(a * b for a, b in zip(n, ray)) > 0:
        n = tuple(-v for v in n)
    if any(made["glow"]):
        colour = made["glow"]
        if made["image"]:                               # màn hình tivi: ảnh tự sáng
            colour = [g * v for g, v in zip(colour, surface(p, n, made | {"base": (1, 1, 1)}, mix, uvs, None))]
    else:
        base = surface(p, n, made, mix, uvs, colours)
        total, spark = lit(p, n, made)
        metal, rough = made["metal"], made["rough"]
        colour = [b * t * (1 - 0.7 * metal) for b, t in zip(base, total)]
        power = 2 / max(0.06, rough) ** 4
        for amount, way, tone in spark:
            half = models.unit(tuple(a - b for a, b in zip(way, ray)))
            gleam = (0.04 + 0.5 * metal) * (power + 8) / 25 * max(0, sum(
                a * b for a, b in zip(n, half))) ** power
            for k in range(3):
                colour[k] += min(1.5, gleam) * amount * tone[k] * (base[k] * 2 if metal > 0.5 else 1)
        if (made.get("tile") in WET or rough < 0.1) and n[1] > 0.9:        # sân ướt soi tường và đèn
            bounce = models.unit((ray[0] + 0.07 * (noise(p[0], p[2]) - 0.5), -ray[1],
                                  ray[2] + 0.07 * (noise(p[2], p[0]) - 0.5)))
            mirror = 0.05 + 0.75 * (1 + ray[1]) ** 4
            other = light.hit(STATE["walls"], p, bounce)
            if other:
                spot = tuple(a + other[0] * b for a, b in zip(p, bounce))
                shine = [a * b for a, b in zip(other[1][2], lit(spot, other[2], {"owner": None})[0])]
            else:
                shine = heaven(bounce)
            colour = [a + mirror * b for a, b in zip(colour, shine)]
        colour = [v * shade for v in colour]
    haze = 1 - math.exp(-z * STATE["air"][2])
    return tuple(a + (b - a) * haze for a, b in zip(colour, STATE["fog"]))


def filmic(x):
    x *= 2.0
    f = lambda v: (v * (0.22 * v + 0.03) + 0.002) / (v * (0.22 * v + 0.30) + 0.06) - 0.01 / 0.30
    return max(0.0, f(x) / f(8.0))


def blur(field, w, h, r):
    """Trung bình trượt hai chiều cho một kênh."""
    for along, step, lines, jump in ((w, 1, h, w), (h, w, w, 1)):
        out = [0.0] * len(field)
        for i in range(lines):
            at = i * jump
            line = field[at:at + along * step:step]
            pad = [0.0] * r + line + [0.0] * (r + 1)
            total = sum(pad[:2 * r])
            for k in range(along):
                total += pad[k + 2 * r]
                out[at + k * step] = total / (2 * r + 1)
                total -= pad[k]
        field = out
    return field


def prepare(baked=True, odd=(), level=0, eyes=(), dawn=False):
    """Đọc cảnh và dò ánh sáng gián tiếp một lần, dùng chung cho mọi góc nhìn."""
    still = flatten.building()                          # khu nhà lúc bake: mức 0
    items = flatten.at_level(flatten.with_odd(still, *odd), level)
    known = flatten.encroachment()
    ambient, _ = light.settings()
    air, fog, sky = [known[k][level] for k in ("EXPOSURE", "SATURATION", "FOG")], FOG, night_sky()
    if dawn:                                            # như Encroachment.set_dawn(1); ánh sáng đã bake giữ nguyên
        to, items = flatten.dawn(), flatten.with_mailbox(items)
        air = [air[0] * to["EXPOSURE"], air[1] * to["SATURATION"], air[2] * to["FOG"]]
        fog = tuple(((v + 0.055) / 1.055) ** 2.4 for v in to["FOG_COLOR"])
        sky = (sky[0], sky[1] * to["SKY_ENERGY"], to["FOG_ON_SKY"])
    STATE.update(baked=baked, ambient=ambient, sky=sky, fog=fog,
                 skies=light.skies() | {changes.ROOT: light.extension_sky()}, bakes={},
                 air=air,
                 triangles=triangles(items | flatten.backdrop()))
    STATE["tiles"] = {}
    for tile in light.ALBEDO:
        text = (flatten.ROOT / "assets" / "materials" / f"{tile}.tres").read_text(encoding="utf-8")
        _, _, parts = flatten.read(flatten.ROOT / "assets" / "materials" / f"{tile}.tres")
        props = parts[""].props
        scale = [float(v) for v in props["uv1_scale"][8:-1].split(",")]
        tint = colour_of(parts[""], "albedo_color") if "albedo_color" in text else (1, 1, 1)
        image = models.unpack(flatten.local(props["@albedo_texture"].path if "@albedo_texture" in props else
                                            flatten.link(props["albedo_texture"], parts).path).read_bytes())
        STATE["tiles"][tile] = (*image, (scale[0], scale[1], tint))
    bakes = light.bakes(items)
    if level >= known["LONGER"]:
        bakes[changes.ROOT] = light.extension_bake()
    STATE.update(bakes=bakes, walls=[box for bake in bakes.values() for box in bake.boxes])
    # bóng: mọi hộp của khung nhà kể cả lan can, và hộp chắn của đồ vật
    casters = []
    for item in items.values():
        mesh = item.props.get("@mesh")
        shell = flatten.shell_boxes(item)
        if shell:
            casters += [(low, high, item.path) for low, high in shell[1]]
        elif item.kind == "MeshInstance3D" and item.shown and mesh.kind == "BoxMesh" \
                and item.props.get("layers") != "0" \
                and item.props.get("gi_mode", "1") == "1":
            casters.append((*flatten.bounds(item), item.path))
        elif item.kind == "CollisionShape3D" and "/Do/than/" in item.path \
                and not item.path.rpartition("/")[2].startswith(("chuong_cop", "ban_tho")):
            owner = item.path.replace("/than/", "/")
            casters.append((*flatten.bounds(item), owner.rstrip("_123") if owner[-2:] in ("_2", "_3") else owner))
    STATE["lamps"] = [(lamp, [c for c in casters if all(
        c[0][k] - lamp.reach < lamp.at[k] < c[1][k] + lamp.reach for k in range(3))],
        changes.ROOT if lamp.name.startswith(flatten.EXTENSION) else layout.block_of(lamp.name.partition("/")[0]))
        for lamp in light.lights(items)]
    more = [((7.05, 10.2, -6), (12.2, 13.4, -4))] if level >= known["LONGER"] else []
    gap = lambda room, eye: math.dist(eye, [min(max(a, v), b) for a, v, b in zip(room[0], eye, room[1])])
    volumes = [Volume(room) for room in more + rooms() if not eyes or min(gap(room, eye) for eye in eyes) < 3]
    with FORK.Pool(workers()) as pool:
        if baked:
            jobs = [(n, p) for n, p in enumerate(p for v in volumes for p in v.points())]
            data = pool.map(gather, jobs, chunksize=40)
            at = 0
            for v in volumes:
                count = v.count[0] * v.count[1] * v.count[2]
                v.data = data[at:at + count]
                at += count
    STATE["rooms"] = volumes


def draw(name, width, height, fine=1):
    eye, target, fov = VIEWS[name]
    back = models.unit(models.sub(eye, target))
    right = models.unit(models.cross((0, 1, 0), back))
    w, h = width * fine, height * fine
    STATE["camera"] = (w, h, eye, right, models.cross(back, right), back,
                       h / 2 / math.tan(math.radians(fov) / 2))
    step = 6
    STATE["rows"] = project(h, step)
    with FORK.Pool(workers()) as pool:
        rows = pool.map(band, [(y, min(h, y + step)) for y in range(0, h, step)], chunksize=1)
    image = [pixel for part in rows for pixel in part]
    if fine > 1:
        image = [tuple(sum(min(4.0, image[(y * fine + j) * w + x * fine + i][k]) for j in range(fine)
                           for i in range(fine)) / fine ** 2 for k in range(3))
                 for y in range(height) for x in range(width)]
    halo = []
    for k in range(3):
        bright = [max(0.0, min(6.0, p[k]) - 1.0) for p in image]
        soft = blur(blur(bright, width, height, max(1, width // 160)), width, height, max(1, width // 160))
        wide = blur(blur(bright, width, height, width // 45), width, height, width // 45)
        halo.append([0.35 * a + 0.35 * b for a, b in zip(soft, wide)])
    out = bytearray()
    for i, pixel in enumerate(image):
        exposure, saturation, _ = STATE["air"]
        tone = [min(1.0, filmic((pixel[k] + halo[k][i]) * exposure)) for k in range(3)]
        grey = sum(tone) / 3
        for v in tone:
            v = grey + (v - grey) * saturation
            out.append(round(255 * (v * 12.92 if v < 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)))
    return png(width, height, 3, bytes(out))


def main(arguments):
    odd = [ident for a in arguments if a.startswith("--lech=") for ident in a[7:].split(",")]
    if odd and all(a.startswith("--") for a in arguments):
        raise SystemExit("--lech chỉ vẽ vào thư mục riêng, không vào docs/xem-truoc")
    level = next((int(a[6:]) for a in arguments if a.startswith("--muc=")), 0)
    if level and all(a.startswith("--") for a in arguments):
        raise SystemExit("--muc chỉ vẽ vào thư mục riêng, không vào docs/xem-truoc")
    dawn = "--sang" in arguments
    if dawn and all(a.startswith("--") for a in arguments):
        raise SystemExit("--sang chỉ vẽ vào thư mục riêng, không vào docs/xem-truoc")
    names = [a for a in arguments if not a.startswith("--")]
    # bản nhỏ của vài góc: chỉ dò ánh sáng ở các phòng quanh mắt; phòng xa hơn vẽ như giữa trời
    eyes = [VIEWS[name][0] for name in names[1:]] if "--nho" in arguments and "--anh" not in arguments else ()
    prepare("--chua-bake" not in arguments, odd, level, eyes, dawn)
    shown = {file: name for file, name in SHOWN.items() if "--anh" not in arguments or file in names}
    if "--anh" in arguments:
        names = []
    if names:
        folder = Path(names.pop(0))
        for name in names or VIEWS:
            size = (320, 180) if "--nho" in arguments else (640, 360)
            (folder / f"{name}{'_lech' if odd else ''}{f'_muc{level}' if level else ''}{'_sang' if dawn else ''}.png").write_bytes(draw(name, *size))
        return
    for file, name in shown.items():
        path = OUT / f"{file}.png"
        path.write_bytes(draw(name, 960, 540, fine=2))
        print(f"{path.relative_to(flatten.ROOT)}: {path.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main(sys.argv[1:])
