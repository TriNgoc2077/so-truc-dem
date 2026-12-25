"""Mở phẳng một cảnh .tscn: mọi node, kể cả trong cảnh con và .glb, với chỗ đứng thật.

Bộ xem trước, ước lượng ánh sáng và các test đều đọc từ đây, nên chúng nhìn đúng
các file cảnh mà Godot sẽ mở, không phải dữ liệu của bộ sinh.
"""
import posixpath
import re
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

from ..check import project_check
from . import glb_info
from .geometry import AREAS

ROOT = Path(__file__).resolve().parents[2]
IDENTITY = (1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0)     # ba hàng của basis, rồi tới gốc


def join(a, b):
    """Phép biến đổi a rồi tới con b, cùng thứ tự số như Transform3D trong .tscn."""
    basis = [sum(a[3 * i + k] * b[3 * k + j] for k in range(3)) for i in range(3) for j in range(3)]
    return (*basis, *move(a, b[9:]))


def move(a, point):
    x, y, z = point
    return tuple(a[3 * i] * x + a[3 * i + 1] * y + a[3 * i + 2] * z + a[9 + i] for i in range(3))


@dataclass
class Item:
    path: str
    kind: str                       # tên lớp Godot, hoặc "glb" cho lưới nằm trong .glb
    frame: tuple
    props: dict                     # giá trị viết nguyên văn, chuỗi đã trả lại chỗ cũ
    source: str = ""                # tên món nếu là .glb
    shown: bool = True
    groups: tuple = ()

    def number(self, key, default=0.0):
        return float(self.props.get(key, default))

    def numbers(self, key, default=()):
        text = self.props.get(key)
        return tuple(map(float, re.search(r"\((.*)\)", text, re.S).group(1).split(","))) \
            if text else tuple(default)


@dataclass
class Resource:
    kind: str
    props: dict
    path: str = ""
    items: dict = None              # các resource cùng file, để lần theo material


def body(section, strings, resources):
    made = {}
    for match in re.finditer(r"^([\w/]+) = (.+?)(?=^[\w/]+ = |\Z)", section.body, re.M | re.S):
        text = match.group(2).strip()
        made[match.group(1)] = re.sub(r'"(\d+)"', lambda m: f'"{strings[int(m.group(1))]}"', text)
    return made


def link(text, resources):
    found = re.match(r'(?:Ext|Sub)Resource\("(.+)"\)', text or "")
    return resources[found.group(1)] if found else None


def read(path):
    """(các mục, chuỗi, {id: Resource}) của một .tscn hoặc .tres."""
    masked, strings = project_check.mask(path.read_text(encoding="utf-8"), project_check.CFG_TOKEN)
    parts = project_check.sections(masked, strings)
    resources = {}
    for part in parts:
        if part.kind == "ext_resource":
            resources[part.attrs["id"]] = Resource(part.attrs["type"], {}, part.attrs["path"], resources)
        elif part.kind in ("sub_resource", "resource"):
            resources[part.attrs.get("id", "")] = Resource(
                part.attrs.get("type", ""), body(part, strings, resources), "", resources)
    return parts, strings, resources


def local(path):
    return ROOT / path.removeprefix("res://")


def scene(path, base="", frame=IDENTITY, shown=True):
    """{đường dẫn node: Item}. Resource trong props được thay bằng đối tượng ở khoá "@tên"."""
    parts, strings, resources = read(Path(path))
    items = {}
    for part in parts:
        if part.kind != "node":
            continue
        name, parent = part.attrs["name"], part.attrs.get("parent")
        at = "" if parent is None else name if parent == "." else f"{parent}/{name}"
        above = items.get("" if parent in (None, ".") else parent)
        props = body(part, strings, resources)
        for key, text in list(props.items()):
            target = link(text, resources)
            if target:
                props["@" + key] = target
        own = Item(at, part.attrs.get("type", ""), IDENTITY, props)
        own.groups = tuple(strings[int(k)] for k in re.findall(r"\d+", part.attrs.get("groups", "")))
        mine = own.numbers("transform", IDENTITY)
        if at in items:                                 # sửa đè một node trong cảnh con
            items[at].props |= props
            if "transform" in props:                    # node lá: con của nó, nếu có, không dời theo
                items[at].frame = join(above.frame if above else frame, mine)
            continue
        start = above.frame if above else frame
        own.frame = join(start, mine)
        own.shown = (above.shown if above else shown) and props.get("visible") != "false"
        instance = re.search(r'ExtResource\("?(\w+)"?\)', part.attrs.get("instance", ""))
        if instance:
            index = instance.group(1)
            target = resources[strings[int(index)] if index.isdigit() and int(index) < len(strings)
                               and strings[int(index)] in resources else index]
            if target.path.endswith(".tscn"):
                for sub, item in scene(local(target.path), "", own.frame, own.shown).items():
                    item.path = f"{at}/{sub}" if sub else at
                    items[item.path] = item
                items[at].props |= props
                items[at].shown = own.shown
                continue
            model = Path(target.path).stem
            own.kind, own.source = "Node3D", model
            items[at] = own
            for child in glb_info.parts(model):         # node con chỉ có tịnh tiến, đã tính vào khung bao
                items[f"{at}/{child}"] = Item(f"{at}/{child}", "glb", own.frame, {}, model, own.shown)
            continue
        items[at] = own
    return items


def bounds(item):
    """Khung bao của một lưới hay khối va chạm hộp, hoặc None."""
    if item.kind == "glb":
        part = glb_info.parts(item.source)[item.path.rpartition("/")[2]]
        low, high = part.low, part.high
    else:
        shape = item.props.get("@mesh") or item.props.get("@shape") or item.props.get("@occluder")
        if not shape:
            return None
        size = size_of(shape)
        low, high = tuple(-s / 2 for s in size), tuple(s / 2 for s in size)
    spots = [move(item.frame, (x, y, z)) for x in (low[0], high[0]) for y in (low[1], high[1])
             for z in (low[2], high[2])]
    return (tuple(min(p[k] for p in spots) for k in range(3)),
            tuple(max(p[k] for p in spots) for k in range(3)))


def shell_boxes(item):
    """(tên vật liệu, [(góc nhỏ, góc lớn)]) của một node trong lưới khung gộp, None nếu là món khác."""
    if item.kind != "glb" or not glb_info.is_shell(item.source):
        return None
    material = item.props["@surface_material_override/0"].path.rpartition("/")[2]
    return material.removesuffix(".tres"), glb_info.boxes(item.source)[item.path.rpartition("/")[2]]


def size_of(shape):
    get = lambda key, default: float(shape.props.get(key, default))
    if shape.kind in ("BoxMesh", "BoxShape3D", "BoxOccluder3D"):
        return tuple(map(float, re.findall(r"-?[\d.e]+", shape.props["size"].partition("(")[2])))
    if shape.kind == "SphereMesh":
        wide = 2 * get("radius", 0.5)
        return (wide, get("height", 1), wide)
    if shape.kind == "CylinderMesh":
        wide = 2 * max(get("bottom_radius", 0.5), get("top_radius", 0.5))
        return (wide, get("height", 2), wide)
    if shape.kind == "PlaneMesh":
        x, z = map(float, re.findall(r"[\d.]+", shape.props["size"].partition("(")[2]))
        return (x, 0.0, z)
    if shape.kind == "QuadMesh":
        x, y = map(float, re.findall(r"[\d.]+", shape.props["size"].partition("(")[2]))
        return (x, y, 0.0)
    raise ValueError(shape.kind)


def backdrop():
    """Thành phố xa: chỉ để nhìn, không thuộc khu hay khối bake nào."""
    made = {}
    for path, item in scene(ROOT / "scenes" / "thanh_pho.tscn").items():
        item.path = f"thanh_pho/{path}"
        made[item.path] = item
    return made


def building():
    """Cả khu nhà: mọi cảnh khu, đúng chỗ như trong main.tscn (không dời, không xoay)."""
    made = {}
    for area in AREAS:
        for path, item in scene(ROOT / "scenes" / "areas" / f"{area}.tscn").items():
            item.path = f"{area}/{path}"
            made[item.path] = item
    return made


# --- Sai lệch ---------------------------------------------------------------------------

@dataclass
class Anomaly:
    """Một node gắn anomaly.gd: đường dẫn tới hai trạng thái và điểm ngắm, "" nếu không có.

    `targets` là mọi điểm ngắm, `target` đứng đầu, như aim_points() trong anomaly.gd."""
    path: str
    area: str
    normal: str
    odd: str
    target: str
    targets: tuple = ()


def anomalies(items):
    """{id: Anomaly} trong các node của building(). Trạng thái được phép nằm ở cảnh con (../Do/cua_304)."""
    made = {}
    for path, item in items.items():
        script = item.props.get("@script")
        if not script or not script.path.endswith("/anomaly.gd"):
            continue

        def spot(key):
            text = item.props.get(key)
            return posixpath.normpath(f"{path}/{text[len('NodePath(') + 1:-2]}") if text else ""
        ident = item.props["id"][2:-1]
        assert ident not in made, f"trùng id {ident}"
        target = spot("target")
        more = [p for p, i in items.items() if i.kind == "Marker3D" and p.rpartition("/")[0] == path and p != target]
        made[ident] = Anomaly(path, path.partition("/")[0], spot("normal_node"), spot("odd_node"), target,
                              (*([target] if target else []), *more))
    return made


def under(items, root):
    """Node `root` và mọi node dưới nó."""
    return {path: item for path, item in items.items() if path == root or path.startswith(root + "/")} if root else {}


def with_odd(items, *ids):
    """Bản sao của building() sau khi anomaly.gd bật các sai lệch này: ẩn hiện và khối va chạm."""
    made, known = dict(items), anomalies(items)
    for ident in ids:
        for root, on in ((known[ident].normal, False), (known[ident].odd, True)):
            for path, item in under(items, root).items():
                inside = path
                shown = on
                while shown and inside != root:         # con tự ẩn thì vẫn ẩn
                    shown = items[inside].props.get("visible") != "false"
                    inside = inside.rpartition("/")[0]
                props = item.props
                if item.kind == "CollisionShape3D":
                    props = props | {"disabled": "false" if on else "true"}
                made[path] = replace(item, shown=shown, props=props)
    return made


# --- Mức lấn ------------------------------------------------------------------------------

MAILBOX = "tret/HopThuBaoVe"
EXTENSION = "tang4_dai"             # không thuộc AREAS: building() là khu nhà ở mức 0


@lru_cache(maxsize=None)
def encroachment():
    """Các bảng và đường dẫn trong src/world/encroachment.gd."""
    text = (ROOT / "src/world/encroachment.gd").read_text(encoding="utf-8")
    made = {name: [float(v) for v in row.split(",")]
            for name, row in re.findall(r"^const (\w+): Array\[float\] = \[(.*)\]$", text, re.M)}
    made |= {name: int(value) for name, value in re.findall(r"^const (\w+) := (\d+)$", text, re.M)}
    areas = {f"KhuNha/{node}" if area not in ("nha_xe", "hem") else node: area for area, node in AREAS.items()}

    def place(path):
        """../KhuNha/Tang4/x -> tang4/x"""
        path = path.removeprefix("../")
        node = next(n for n in areas if path.startswith(n + "/"))
        return areas[node] + path[len(node):]
    made["doors"] = {place(a): place(b) for a, b in re.findall(r'^\t\^"(.+?)": \^"(.+?)",$', text, re.M)}
    for key in ("DOOR_SHADOWS", "PROBES", "OTHER_PROBES"):
        rows = re.search(rf"^const {key}: Array\[NodePath\] = \[(.*?)^\]$", text, re.M | re.S).group(1)
        made[key] = [place(path) for path in re.findall(r'\^"(.+?)"', rows)]
    for key in ("WALL_MESH", "WALL_SHAPE"):
        made[key] = place(re.search(rf'^const {key} := \^"(.+)"$', text, re.M).group(1))
    made["lamps"] = {place(path): made[table] for path, table in (
        (re.search(rf'^@onready var {var}: Flicker = \$"(.+)"$', text, re.M).group(1), table)
        for var, table in (("_lamp_floor_2", "LAMP_FLOOR_2"), ("_lamp_garage", "LAMP_GARAGE")))}
    return made


def dawn():
    """Các số DAWN_* của Encroachment.set_dawn(1): số thực, hoặc màu sRGB."""
    text = (ROOT / "src/world/encroachment.gd").read_text(encoding="utf-8")
    made = {name: float(value) for name, value in re.findall(r"^const DAWN_(\w+) := ([\d.]+)$", text, re.M)}
    return made | {name: tuple(float(v) for v in row.split(","))
                   for name, row in re.findall(r"^const DAWN_(\w+) := Color\((.*)\)$", text, re.M)}


def with_mailbox(items):
    """Bản sao của building() khi ô thư "Bảo vệ ca đêm" hiện ra ở kết thúc Ở lại."""
    return items | {path: replace(item, shown=True) for path, item in under(items, MAILBOX).items()}


def extension():
    """Đoạn hành lang nối thêm, đứng ngay ở toạ độ của khu nhà."""
    made = {}
    for path, item in scene(ROOT / "scenes" / "areas" / f"{EXTENSION}.tscn").items():
        item.path = f"{EXTENSION}/{path}"
        made[item.path] = item
    return made


def at_level(items, level):
    """Bản sao của building() sau Encroachment.set_level(level)."""
    known, made = encroachment(), dict(items)

    def show(root, on):
        found = under(made, root)
        assert found, root
        for path, item in found.items():
            made[path] = replace(item, shown=on)
    for closed, ajar in known["doors"].items():
        show(closed, level < known["AJAR"])
        show(ajar, level >= known["AJAR"])
    for shadow in known["DOOR_SHADOWS"]:
        show(shadow, level < known["AJAR"])
    for root, strength in known["lamps"].items():
        lamp = made[f"{root}/Sang"]
        energy = lamp.number("light_energy", 1) * strength[level]
        made[lamp.path] = replace(lamp, props=lamp.props | {"light_energy": str(energy)}, shown=energy > 0)
    if level >= known["LONGER"]:
        show(known["WALL_MESH"], False)
        wall = made[known["WALL_SHAPE"]]
        made[wall.path] = replace(wall, props=wall.props | {"disabled": "true"})
        made |= extension()
    return made
