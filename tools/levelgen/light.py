"""Ước lượng ánh sáng của khu nhà, không cần Godot. Chạy: python3 -m tools.levelgen.light

Dùng đúng công thức suy giảm của Godot 4.8 (scene_forward_lights_inc.glsl, lm_compute.glsl)
trên các khối hộp của khung nhà. In độ sáng trước và sau khi bake ở vài chỗ đứng, và cỡ
lightmap. Đây là ước lượng để chỉnh đèn, không phải kết quả bake thật.
"""
import math
import random
import re
from dataclasses import dataclass
from functools import lru_cache

from . import batch, changes, flatten, glb_info, layout
from ..propgen.build import UNBAKED as UNBAKED_MODELS

# Màu trung bình (tuyến tính) của các bề mặt lớn, lấy gần đúng từ assets/textures.
ALBEDO = {"tuong_voi": (0.47, 0.37, 0.18), "gach_bong": (0.30, 0.24, 0.17),
          "xi_mang": (0.13, 0.12, 0.12), "xi_mang_uot": (0.05, 0.05, 0.06),
          "sat_son": (0.07, 0.14, 0.10), "go_cua": (0.10, 0.045, 0.03),
          "nhua_duong": (0.02, 0.02, 0.024), "vua_vang": (0.40, 0.22, 0.06), "vua_xanh": (0.16, 0.22, 0.11),
          "vua_hong": (0.42, 0.18, 0.06)}
# Tấm sáng ở miệng giếng trời, chỉ có lúc bake. Nhận ra bằng chính đối tượng này, không bằng giá trị.
SKY_PANEL = (0.0, 0.0, 0.0)


@dataclass
class Light:
    name: str
    at: tuple
    color: tuple                    # tuyến tính, đã nhân độ sáng
    reach: float
    fade: float
    aim: tuple = None
    rim: float = 0.0                # cos của góc chóp
    soft: float = 1.0
    baked: bool = True

    def reaches(self, p, n):
        """Ánh sáng tới điểm p có pháp tuyến n nếu không bị che: (hệ số, hướng về đèn, xa)."""
        d = tuple(a - b for a, b in zip(self.at, p))
        far = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]) or 1e-4
        if far >= self.reach:
            return 0.0, None, far
        way = (d[0] / far, d[1] / far, d[2] / far)
        facing = way[0] * n[0] + way[1] * n[1] + way[2] * n[2]
        if facing <= 0:
            return 0.0, way, far
        window = 1 - (far / self.reach) ** 4
        power = facing * window * window * far ** -self.fade
        if self.aim:
            cone = max(-sum(a * b for a, b in zip(way, self.aim)), self.rim)
            power *= 1 - max(1e-4, (1 - cone) / (1 - self.rim)) ** self.soft
        return power, way, far


def linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lights(items):
    found = []
    for item in items.values():
        if item.kind not in ("OmniLight3D", "SpotLight3D"):
            continue
        spot = item.kind == "SpotLight3D"
        word = "spot" if spot else "omni"
        energy = item.number("light_energy", 1)
        found.append(Light(
            item.path, item.frame[9:],
            tuple(linear(c) * energy for c in item.numbers("light_color", (1, 1, 1, 1))[:3]),
            item.number(f"{word}_range", 5), item.number(f"{word}_attenuation", 1),
            tuple(-item.frame[3 * k + 2] for k in range(3)) if spot else None,
            math.cos(math.radians(item.number("spot_angle", 45))) if spot else 0.0,
            item.number("spot_angle_attenuation", 1), item.props.get("light_bake_mode") == "1"))
    return found


def material_name(resource):
    """Tên file material của một BoxMesh, "" nếu là material viết trong cảnh."""
    target = flatten.link(resource.props.get("material"), resource.items)
    return target.path.rpartition("/")[2].removesuffix(".tres") if target else ""


def colour(name):
    return SKY_PANEL if name == "anh_troi" else ALBEDO.get(name, (0.3, 0.3, 0.3))


def panel():
    """Độ sáng (tuyến tính) của tấm sáng miệng giếng, đọc từ anh_troi.tres."""
    props = flatten.read(flatten.ROOT / "assets" / "materials" / "anh_troi.tres")[2][""].props
    return tuple(linear(float(v)) * float(props["emission_energy_multiplier"])
                 for v in props["emission"].partition("(")[2].rstrip(")").split(",")[:3])


def solid_boxes(items, thin=0.09):
    """[(góc nhỏ, góc lớn, màu)] của các hộp lớn được bake, để chặn và dội ánh sáng."""
    found = []
    for item in items.values():
        mesh = item.props.get("@mesh")
        shell = flatten.shell_boxes(item)
        if shell:
            name, boxes = shell
            found += [(low, high, colour(name)) for low, high in boxes
                      if sorted(b - a for a, b in zip(low, high))[1] > thin]
        if item.kind == "MeshInstance3D" and item.shown and mesh and mesh.kind == "BoxMesh" \
                and item.props.get("gi_mode", "1") == "1" and sorted(flatten.size_of(mesh))[1] > thin:
            found.append((*flatten.bounds(item), colour(material_name(mesh))))
    return found


def hit(boxes, p, way, limit=1e9):
    """(khoảng cách, hộp, pháp tuyến) của mặt trước đầu tiên, hoặc None."""
    best, found = limit, None
    ox, oy, oz = p
    ix, iy, iz = (1 / v if v else 1e30 for v in way)
    for box in boxes:
        (lx, ly, lz), (hx, hy, hz) = box[0], box[1]
        a, b = (lx - ox) * ix, (hx - ox) * ix
        if a > b:
            a, b = b, a
        c, d = (ly - oy) * iy, (hy - oy) * iy
        if c > d:
            c, d = d, c
        near, far, axis = (a, b, 0) if a > c else (c, b, 1)
        if d < far:
            far = d
        if near > far:
            continue
        c, d = (lz - oz) * iz, (hz - oz) * iz
        if c > d:
            c, d = d, c
        if c > near:
            near, axis = c, 2
        if d < far:
            far = d
        if near <= far and 1e-4 < near < best:
            best, found = near, (box, axis)
    if not found:
        return None
    box, axis = found
    normal = [0, 0, 0]
    normal[axis] = -1 if way[axis] > 0 else 1
    return best, box, tuple(normal)


def blocked(boxes, p, way, limit):
    ox, oy, oz = p
    ix, iy, iz = (1 / v if v else 1e30 for v in way)
    for (lx, ly, lz), (hx, hy, hz), _ in boxes:
        a, b = (lx - ox) * ix, (hx - ox) * ix
        if a > b:
            a, b = b, a
        if b < 0 or a > limit:
            continue
        c, d = (ly - oy) * iy, (hy - oy) * iy
        if c > d:
            c, d = d, c
        if c > a:
            a = c
        if d < b:
            b = d
        if a > b:
            continue
        c, d = (lz - oz) * iz, (hz - oz) * iz
        if c > d:
            c, d = d, c
        if c > a:
            a = c
        if d < b:
            b = d
        if a <= b and b > 1e-4 and a < limit:
            return True
    return False


class Bake:
    """Dò tia trên các hộp, như LightmapGI: trực tiếp, vài lần dội, và màu trời."""

    def __init__(self, items, sky, bounces=3):
        self.boxes = solid_boxes(items)
        self.lights = [light for light in lights(items) if light.baked]
        self.sky, self.bounces, self.panel = sky, bounces, panel()
        self.near = [[b for b in self.boxes if all(
            b[0][k] - light.reach < light.at[k] < b[1][k] + light.reach for k in range(3))]
            for light in self.lights]

    def direct(self, p, n):
        total = [0.0, 0.0, 0.0]
        start = tuple(a + 0.004 * b for a, b in zip(p, n))
        for light, near in zip(self.lights, self.near):
            power, way, far = light.reaches(p, n)
            if power > 1e-3 and not blocked(near, start, way, far - 0.004):
                for k in range(3):
                    total[k] += power * light.color[k]
        return total

    def indirect(self, p, n, rays, rng):
        total = [0.0, 0.0, 0.0]
        for _ in range(rays):
            at, normal, weight = p, n, (1.0, 1.0, 1.0)
            for _ in range(self.bounces):
                way = cosine(normal, rng)
                start = tuple(a + 0.002 * b for a, b in zip(at, normal))
                found = hit(self.boxes, start, way)
                if not found:
                    for k in range(3):
                        total[k] += weight[k] * self.sky[k]
                    break
                far, box, normal = found
                if box[2] is SKY_PANEL:
                    for k in range(3):
                        total[k] += weight[k] * self.panel[k]
                    break
                at = tuple(a + far * b for a, b in zip(start, way))
                weight = tuple(a * b for a, b in zip(weight, box[2]))
                light = self.direct(at, normal)
                for k in range(3):
                    total[k] += weight[k] * light[k]
        return [v / rays for v in total]


def cosine(n, rng):
    while True:
        x, y, z = (rng.uniform(-1, 1) for _ in range(3))
        size = x * x + y * y + z * z
        if 1e-3 < size <= 1:
            size = math.sqrt(size)
            x, y, z = x / size + n[0] * 1.0001, y / size + n[1] * 1.0001, z / size + n[2] * 1.0001
            size = math.sqrt(x * x + y * y + z * z)
            if size > 1e-6:
                return (x / size, y / size, z / size)


def block_items(items, block):
    """Các node mà LightmapGI của khối này thấy."""
    return {path: item for path, item in items.items() if path.partition("/")[0] in layout.BLOCKS[block]}


def block_at(p):
    """Khối bake của mặt nhìn thấy ở điểm p: nhà xe ở sau tường tây, hẻm ở trước tường nam trừ phòng bảo vệ."""
    x, y, z = p
    front, out = layout.HALL_Z + layout.WALL, layout.WALL + 1e-6
    if z > front + 1e-6:
        room = layout.GUARD_X[0] - layout.WALL < x < layout.GUARD_X[1] + out \
            and z < layout.GUARD_Z[1] + out and y < layout.GUARD_HIGH + layout.SLAB
        return "KhuNha" if room else "Hem"
    low = y < layout.GARAGE_HIGH + layout.SLAB
    return "NhaXe" if x < -layout.HALL_X - out and low else "KhuNha"


def in_extension(p):
    """Mặt nhìn thấy ở p thuộc đoạn hành lang nối thêm (mức lấn 3), khối bake riêng Tang4Dai."""
    x, y, z = p
    base = layout.base_of(changes.STOREY)
    return x > layout.HALL_X + 1e-6 and base - 0.1 < y < base + layout.STOREY \
        and -layout.HALL_Z - 0.01 < z < -layout.WELL_Z + 0.01


def sky_of(gi):
    """Màu trời của một LightmapGI. Chế độ Custom Color không đổi sRGB sang tuyến tính (lightmap_gi.cpp)."""
    assert gi.get("environment_mode") in ("0", "3"), "chế độ trời chưa mô phỏng được"
    return (0.0, 0.0, 0.0) if gi["environment_mode"] == "0" else tuple(
        float(c) * float(gi["environment_custom_energy"])
        for c in gi["environment_custom_color"].partition("(")[2].rstrip(")").split(",")[:3])


def extension_sky():
    return sky_of(flatten.extension()[f"{flatten.EXTENSION}/LightmapGI"].props)


def extension_bake():
    """LightmapGI của đoạn nối thêm chỉ thấy cảnh của nó."""
    return Bake(flatten.extension(), extension_sky())


def lightmaps():
    """{khối: thuộc tính LightmapGI của nó}. KhuNha ở main.tscn, khối khác ở trong cảnh của chính nó."""
    made = {}
    for block, areas in layout.BLOCKS.items():
        if block == "KhuNha":
            path, node = "src/main/main.tscn", "KhuNha/LightmapGI"
        else:
            path, node = f"scenes/areas/{areas[0]}.tscn", "LightmapGI"
        made[block] = flatten.scene(flatten.ROOT / path)[node].props
    return made


def skies():
    """{khối: màu trời khi bake}."""
    return {block: sky_of(gi) for block, gi in lightmaps().items()}


def bakes(items):
    sky = skies()
    return {block: Bake(block_items(items, block), sky[block]) for block in layout.BLOCKS}


def settings():
    """(màu nền trước bake, {thuộc tính LightmapGI của KhuNha}) đọc từ main.tscn."""
    items = flatten.scene(flatten.ROOT / "src" / "main" / "main.tscn")
    world = items["MoiTruong"].props["@environment"].props
    numbers = lambda text: [float(v) for v in text.partition("(")[2].rstrip(")").split(",")][:3]
    ambient = tuple(linear(c) * float(world["ambient_light_energy"])
                    for c in numbers(world["ambient_light_color"]))
    return ambient, items["KhuNha/LightmapGI"].props


def lightmap_texels(items):
    """{node: số điểm lightmap}. BoxMesh theo primitive_meshes.cpp; .glb theo diện tích."""
    text = (flatten.ROOT / "project.godot").read_text(encoding="utf-8")
    size = float(re.search(r"primitive_meshes/texel_size=([\d.]+)", text).group(1))
    made = {}
    for item in items.values():
        if not item.shown or item.props.get("gi_mode", "1") != "1":
            continue
        scale = item.number("gi_lightmap_texel_scale", 1)
        if item.kind == "MeshInstance3D" and item.props["@mesh"].props.get("add_uv2") == "true":
            x, y, z = flatten.size_of(item.props["@mesh"])
            wide = int(max(1, (x + z) / size) + 4) * scale
            tall = int(max(1, (2 * y + max(x, z)) / size) + 6) * scale
            made[item.path] = (int(wide), int(tall))
        elif item.kind == "glb" and item.source not in UNBAKED_MODELS:
            # xatlas còn chừa lề quanh từng mảnh: các món nhiều thanh mảnh tốn hơn diện tích thật
            area = glb_area(item.source, item.path.rpartition("/")[2])
            texel = batch.TEXEL if glb_info.is_shell(item.source) else 0.05   # như trong các .glb.import
            side = max(16, math.sqrt(area / texel ** 2 * 2.5)) * scale
            made[item.path] = (math.ceil(side), math.ceil(side))
    return made


def glb_area(model, child):
    from ..propgen import preview
    if model not in glb_area.cache:
        surfaces, _ = preview.load(glb_info.path_of(model))
        # load() trả các mặt theo thứ tự node, mỗi node đúng số vật liệu của nó
        spread, at = {}, 0
        for name, part in glb_info.parts(model).items():
            total = 0.0
            for points, _, _, _, corners, _ in surfaces[at:at + part.surfaces]:
                for t in range(0, len(corners), 3):
                    a, b, c = (points[i] for i in corners[t:t + 3])
                    u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
                    total += 0.5 * math.sqrt((u[1] * v[2] - u[2] * v[1]) ** 2
                                             + (u[2] * v[0] - u[0] * v[2]) ** 2
                                             + (u[0] * v[1] - u[1] * v[0]) ** 2)
            spread[name] = total
            at += part.surfaces
        glb_area.cache[model] = spread
    return glb_area.cache[model][child]


glb_area.cache = {}

UP, NORTH_FACE = (0, 1, 0), (0, 0, 1)
SPOTS = [
    ("sàn dưới đèn bắc phải", (2.9, 3.4, -5.0), UP), ("sàn dưới đèn bắc trái", (-4.2, 3.4, -5.0), UP),
    ("sàn chỗ xuất phát", (0, 3.4, -5), UP), ("sàn đông bắc", (6, 3.4, -3), UP),
    ("sàn đầu cầu thang", (6, 3.4, 0.5), UP), ("sàn tây, cạnh chuồng cọp", (-5.6, 3.4, 0), UP),
    ("sàn trước cửa 206", (0, 3.4, 5.5), UP), ("sàn góc tây nam", (-5.7, 3.4, 5), UP),
    ("sàn góc đông nam", (6.3, 3.4, 5), UP), ("tường bắc cạnh biển 204", (5.6, 5.0, -6), NORTH_FACE),
    ("trần hành lang bắc", (0, 6.6, -5), (0, -1, 0)), ("sàn 203 giữa phòng", (-1, 3.4, -9), UP),
    ("mặt bàn ăn", (1.2, 4.15, -9.4), UP), ("di ảnh", (-2.96, 4.94, -10), (1, 0, 0)),
    ("sàn 203 góc sau", (0.3, 3.4, -12.4), UP), ("chiếu nghỉ", (10.5, 1.7, 0.5), UP),
    ("chân cầu thang", (6.4, 0, 0.8), UP), ("giữa sân", (0, 0, 0), UP),
    ("sân tây nam", (-3.4, 0, 3.9), UP), ("trệt bắc", (0, 0, -5), UP),
    ("trệt tây, trước nhà xe", (-6, 0, 0), UP), ("trệt nam", (0, 0, 5), UP), ("trệt đông bắc", (5.5, 0, -5), UP),
    ("phòng bảo vệ, chỗ xuất phát", (3.3, 0, 8.5), UP), ("tường đông phòng bảo vệ", (6.7, 1.5, 7), (-1, 0, 0)),
    ("nhà xe, lối vào", (-8.2, 0, 0), UP), ("nhà xe, giữa", (-12, 0, 0), UP), ("nhà xe, cuối", (-16, 0, 0), UP),
    ("nhà xe, trước ô 7", (-14, 0, -3.6), UP),
    ("sàn dưới ống chập chờn", (-5.75, 3.4, 5.5), UP), ("tường tầng 5 bắc", (1.8, 15.2, -6), NORTH_FACE),
    ("tường tầng 4 bắc", (-1.2, 11.5, -6), NORTH_FACE),
    *((f"tầng {k}: {name}", (x, (k - 1) * 3.4, z), UP) for k in (3, 4, 5) for name, x, z in (
        ("sàn bắc", 0, -4.8), ("sàn tây", -5.6, 0.4), ("sàn nam", 1.0, 4.7), ("sàn đông", 6, 3),
        ("giữa căn", -0.4, -9.0), ("góc sau căn", 0.4, -12.4), ("đầu thang", 6.4, -0.8))),
    ("mái trước buồng thang", (6, 17, -0.8), UP), ("mái góc tây nam", (-6.4, 17, 5.4), UP),
    ("mái giữa phía bắc", (0, 17, -5), UP), ("mái 503, chỗ phơi đồ", (-0.5, 17, -9.5), UP),
    ("hẻm trước cổng", (0, 0, 7.5), UP), ("hẻm khúc tối", (0, 0, 15), UP), ("hẻm dưới đèn đường", (0.6, 0, 22), UP),
    ("hẻm trước xe hủ tiếu", (0, 0, 30.5), UP), ("hẻm cuối, trước rào", (0, 0, 44), UP),
    ("mặt trước toà nhà", (-1.8, 5, 6.25), NORTH_FACE),
    *((f"chiếu nghỉ lên tầng {k}", (10.5, (k - 1.5) * 3.4, 0.5), UP) for k in (3, 4, 5, 6)),
]


def surfaces_of(item):
    """Số lượt vẽ của một node đang hiện: mỗi mặt một lượt, bỏ thứ chỉ bộ bake thấy."""
    if not item.shown or item.props.get("layers") == "0":
        return 0
    if item.kind == "glb":
        return glb_info.parts(item.source)[item.path.rpartition("/")[2]].surfaces
    return int(item.kind in ("MeshInstance3D", "Label3D", "MultiMeshInstance3D", "GPUParticles3D", "CPUParticles3D"))


@lru_cache(maxsize=None)
def draws_beside():
    """Số lượt vẽ của những gì main.tscn đặt cạnh các khu: thành phố xa, mưa theo người, hiệu ứng nhỏ."""
    areas = ("KhuNha/", *(f"{name}/" for name in flatten.AREAS.values()))
    return sum(surfaces_of(item) for path, item in flatten.scene(flatten.ROOT / "src/main/main.tscn").items()
               if not path.startswith(areas))


def cull_levels():
    """{tên: số} của các ngưỡng trong src/world/area_cull.gd."""
    script = (flatten.ROOT / "src/world/area_cull.gd").read_text(encoding="utf-8")
    return {name: float(value) for name, value in re.findall(r"^const (\w+) := ([\d.]+)$", script, re.M)}


def area_shown(area, eye, level):
    """AreaCull.can_see()."""
    if area == "nha_xe":
        return eye[1] < level["ROOF_EYE"]
    if area == "hem":
        return eye[1] < level["ABOVE_GATE"] or eye[1] > level["ROOF_EYE"]
    if area in ("tang3", "tang4"):
        return eye[2] < level["ALLEY_FAR"] or eye[1] > level["ALLEY_HIGH"]
    return True


def seen_from(items, eye):
    """(lượt vẽ sau khi AreaCull ẩn khu, sau khi tính thêm tầm nhìn) lúc mắt ở `eye`, nhìn đủ mọi hướng.

    Chưa bỏ thứ ngoài khung nhìn và thứ bị vật che khuất che. Tầm nhìn tính tới tâm khung bao, như Godot.
    """
    level, shown, near = cull_levels(), 0, 0
    for path, item in items.items():
        count = surfaces_of(item)
        area, _, rest = path.partition("/")
        if not count or not area_shown(area, eye, level) and rest.startswith(("Khung/", "Do/")):
            continue
        shown += count
        end = item.number("visibility_range_end")
        own = flatten.bounds(item) if end and item.kind != "Label3D" else None
        box = own or (item.frame[9:],) * 2              # chữ và hạt: lấy ngay gốc của node
        if not end or math.dist(eye, [(a + b) / 2 for a, b in zip(*box)]) <= end:
            near += count
    return shown, near


def bench_eyes():
    """{khu: chỗ đứng đo} trong src/debug/bench.gd."""
    script = (flatten.ROOT / "src/debug/bench.gd").read_text(encoding="utf-8")
    return {area: tuple(float(v) for v in at.split(",")) for area, at in
            re.findall(r'area = &"(\w+)", at = Vector3\(([^)]*)\)', script)}


# Godot 4.8 (lightmap_gi.cpp, đọc theo trí nhớ, chưa đo): mỗi bản bake một Texture2DArray, các lát cùng cỡ luỹ thừa
# của 2; có hướng thì mỗi lát thành 4 lớp SH. Lấy mức xấu nhất: RGBA nửa chính xác không nén (8 byte), và
# mỗi lưới chừa 2 điểm lề mỗi phía. Bộ nhập nén BC6H (1 byte) thì chỉ còn chừng một phần tám.
LAYERS, BYTES, PAD = 4, 8, 2


def lightmap_memory(sizes, largest=4096):
    """(cạnh x, cạnh y, số lát, byte trên card) của một bản bake; `sizes` từ lightmap_texels()."""
    need = sum((a + 2 * PAD) * (b + 2 * PAD) for a, b in sizes.values()) * 1.35     # xếp không khít
    wide = max(64, 2 ** math.ceil(math.log2(max(a for a, _ in sizes.values()) + 2 * PAD)))
    tall = max(64, 2 ** math.ceil(math.log2(max(b for _, b in sizes.values()) + 2 * PAD)))
    while wide * tall < need and min(wide, tall) < largest:
        if wide <= tall:
            wide *= 2
        else:
            tall *= 2
    slices = math.ceil(need / (wide * tall))
    return wide, tall, slices, wide * tall * slices * LAYERS * BYTES


def budget(items):
    """{khu: (tam giác, mặt phải vẽ, đèn)} nếu nhìn thấy hết; Godot còn bỏ thứ ngoài khung nhìn."""
    from . import preview
    made = {}
    for area in flatten.AREAS:
        own = {p: i for p, i in items.items() if p.startswith(area + "/")}
        drawn = [i for i in own.values() if i.kind in ("glb", "MeshInstance3D") and surfaces_of(i)]
        surfaces = sum(map(surfaces_of, own.values()))
        made[area] = (sum(preview.face_count(i) for i in drawn), surfaces, len(lights(own)))
    return made


def main():
    items = flatten.building()
    ambient, _ = settings()
    baked = bakes(items)
    every = lights(items)
    rng = random.Random(1)
    show = lambda rgb: " ".join(f"{v:5.2f}" for v in rgb)
    print(f"{'chỗ':28}{'trước bake (R G B)':22}{'sau bake: trực tiếp':22}{'dội và trời':22}")
    for name, p, n in SPOTS:
        bake = baked[block_at(p)]
        before = list(ambient)
        for light in every:
            power, _, _ = light.reaches(p, n)
            before = [a + power * c for a, c in zip(before, light.color)]
        print(f"{name:28}{show(before):22}{show(bake.direct(p, n)):22}"
              f"{show(bake.indirect(p, n, 400, rng)):22}")
    for block in layout.BLOCKS:
        sizes = lightmap_texels(block_items(items, block))
        total = sum(a * b for a, b in sizes.values())
        x, y, slices, memory = lightmap_memory(sizes)
        print(f"lightmap {block}: {len(sizes)} lưới, {total / 1e6:.2f} triệu điểm, "
              f"cạnh lớn nhất {max(max(s) for s in sizes.values())}, {slices} lát {x} x {y}, "
              f"tối đa {memory / 2 ** 20:.0f} MB")
    sizes = lightmap_texels(items)
    for name, size in sorted(sizes.items(), key=lambda s: -s[1][0] * s[1][1])[:8]:
        print(f"  {size[0]:5} x {size[1]:<5} {name}")
    for area, (faces, surfaces, lamps) in budget(items).items():
        print(f"{area}: {faces} tam giác, {surfaces} lượt vẽ, {lamps} đèn (mức trần, chưa bỏ gì)")
    print(f"ngoài các khu: {draws_beside()} lượt vẽ")
    whole = sum(map(surfaces_of, items.values()))
    for area, eye in bench_eyes().items():
        print("đứng ở {}: {} lượt vẽ, ẩn khu còn {}, thêm tầm nhìn còn {}".format(area, whole, *seen_from(items, eye)))


if __name__ == "__main__":
    main()
