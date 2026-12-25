"""Vẽ xem trước các file .glb, để nhìn bằng mắt khi không có Godot.

python3 -m tools.propgen.preview             -> docs/xem-truoc/do-vat.png
python3 -m tools.propgen.preview dep thu.png -> một món, ảnh lớn

Đọc lại đúng các byte trong .glb. Mặt sau của tam giác một mặt được tô hồng tím:
thấy màu đó là lưới bị lộn trái hoặc hở. Ánh sáng ở đây chỉ gần giống trong game.
"""
import json
import math
import struct
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..assetgen.textures import png
from ..workers import workers
from .mesh import add, cross, dot, mul, sub, unit

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets" / "models"
SHEET = ROOT / "docs" / "xem-truoc" / "do-vat.png"
CELL, COLUMNS = (440, 400), 5
BACK = (0.035, 0.042, 0.05)
WRONG = (1.0, 0.0, 1.0)

# góc quay ngang, độ cao nhìn (độ); món không ghi thì dùng mặc định
VIEWS = {"dau_tay_bon": (-42, 6), "dep": (28, 50), "mam_com": (20, 42), "tham_chan": (15, 48), "quat_tran": (20, -22),
         "den_ong": (24, 8), "di_anh_thang": (0, 0), "di_anh_liec": (0, 0), "ban_tho": (22, 10),
         "chuong_cop": (32, 8), "cua_go": (26, 6), "khung_cua": (30, 6), "canh_cua": (26, 6),
         "ghe_phu_khan": (35, 16), "ghe_go": (32, 20), "ban_truc": (28, 24)}
DEFAULT_VIEW = (30, 18)


def load(path):
    """[(điểm, normal, uv, màu, chỉ số, vật liệu)], [ảnh] từ một file .glb."""
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    doc, body = json.loads(data[20:20 + size]), data[28 + size:]

    def blob(i):
        view = doc["bufferViews"][i]
        return body[view["byteOffset"]:view["byteOffset"] + view["byteLength"]]

    def rows(i):
        a = doc["accessors"][i]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        letter = {5126: "f", 5123: "H", 5125: "I"}[a["componentType"]]
        flat = struct.unpack(f"<{a['count'] * width}{letter}", blob(a["bufferView"]))
        return [flat[k:k + width] for k in range(0, len(flat), width)]
    surfaces = []
    for node in doc["nodes"]:
        move = node.get("translation", (0, 0, 0))
        for p in doc["meshes"][node["mesh"]]["primitives"]:
            a = p["attributes"]
            colours = rows(a["COLOR_0"]) if "COLOR_0" in a else None
            surfaces.append(([add(v, move) for v in rows(a["POSITION"])], rows(a["NORMAL"]),
                             rows(a["TEXCOORD_0"]),
                             [mul(c, 1 / 65535) for c in colours] if colours else None,
                             [i for i, in rows(p["indices"])], doc["materials"][p["material"]]))
    return surfaces, [unpack(blob(i["bufferView"])) for i in doc.get("images", ())]


def unpack(data):
    """PNG do textures.png ghi (bộ lọc Up) -> (rộng, cao, các hàng màu tuyến tính)."""
    width, height, _, kind = struct.unpack(">IIBB", data[16:26])
    channels = {0: 1, 2: 3}[kind]
    at, packed = 8, b""
    while at < len(data):
        size, name = struct.unpack(">I4s", data[at:at + 8])
        if name == b"IDAT":
            packed += data[at + 8:at + 8 + size]
        at += 12 + size
    raw, before, out = zlib.decompress(packed), bytes(width * channels), []
    light = [((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in range(256)]
    for y in range(height):
        start = y * (width * channels + 1)
        before = bytes([(a + b) & 255 for a, b in
                        zip(raw[start + 1:start + 1 + width * channels], before)])
        row = [light[v] for v in before]
        out.append([tuple(row[x * channels:x * channels + 3]) if channels == 3
                    else (row[x],) * 3 for x in range(width)])
    return width, height, out


def render(path, width, height, turn, tilt, zoom=1.0, camera=None, fov=26, fine=2):
    """Ảnh RGB dạng bytes. `camera` = (mắt, điểm nhìn), mặc định tự lùi cho vừa khung."""
    surfaces, images = load(path)
    points = [p for s in surfaces for p in s[0]]
    if camera:
        eye, target = camera
    else:
        a, b = math.radians(turn), math.radians(tilt)
        way = (math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b))
        low, high = ([f(p[k] for p in points) for k in range(3)] for f in (min, max))
        target = mul(add(low, high), 0.5)
        eye = add(target, way)
    back = unit(sub(eye, target))
    right = unit(cross((0, 1, 0), back))
    up = cross(back, right)
    w, h = width * fine, height * fine
    focal = h / 2 / math.tan(math.radians(fov) / 2)
    if not camera:                                      # lùi tới khi mọi điểm nằm trong khung
        away = max(dot(q, back) + max(abs(dot(q, right)) * focal / (w * 0.46),
                                      abs(dot(q, up)) * focal / (h * 0.46))
                   for q in (sub(p, target) for p in points)) / zoom
        eye = add(target, mul(back, away))
    key = unit(add(add(mul(right, -0.55), mul(up, 0.75)), mul(back, 0.65)))
    half = unit(add(key, back))
    fill = unit(add(mul(right, 0.9), mul(back, 0.35)))

    depth = [1e9] * (w * h)
    image = []
    for y in range(h):
        shade = 1.35 - 0.7 * y / h
        image += [tuple(c * shade for c in BACK)] * w
    for spots, normals, uvs, colours, corners, material in surfaces:
        pbr = material["pbrMetallicRoughness"]
        base, metal, rough = pbr["baseColorFactor"], pbr["metallicFactor"], pbr["roughnessFactor"]
        glow = material.get("emissiveFactor", (0, 0, 0))
        power = max(4, 2 / max(0.05, rough) ** 4)
        shine = (0.04 + 0.6 * metal) * (1 - rough) * (power + 8) / 12
        picture = images[pbr["baseColorTexture"]["index"]] if "baseColorTexture" in pbr else None
        seen = []
        for p in spots:
            q = sub(p, eye)
            z = -dot(q, back)
            seen.append((w / 2 + dot(q, right) * focal / z, h / 2 - dot(q, up) * focal / z, z)
                        if z > 0.01 else None)
        for t in range(0, len(corners), 3):
            ids = corners[t:t + 3]
            if None in (seen[ids[0]], seen[ids[1]], seen[ids[2]]):
                continue
            (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = (seen[i] for i in ids)
            area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
            if abs(area) < 1e-9:
                continue
            behind = area > 0                           # y đi xuống nên chiều bị đảo
            left, right_x = max(0, math.ceil(min(x0, x1, x2) - 0.5)), \
                min(w - 1, math.floor(max(x0, x1, x2) - 0.5))
            top, bottom = max(0, math.ceil(min(y0, y1, y2) - 0.5)), \
                min(h - 1, math.floor(max(y0, y1, y2) - 0.5))
            n0, n1, n2 = (normals[i] for i in ids)
            u0, u1, u2 = (uvs[i] for i in ids)
            c0, c1, c2 = (colours[i] for i in ids) if colours else (None,) * 3
            for y in range(top, bottom + 1):
                py = y + 0.5
                for x in range(left, right_x + 1):
                    px = x + 0.5
                    a = ((x1 - px) * (y2 - py) - (y1 - py) * (x2 - px)) / area
                    if a < 0:
                        continue
                    b = ((x2 - px) * (y0 - py) - (y2 - py) * (x0 - px)) / area
                    c = 1 - a - b
                    if b < 0 or c < 0:
                        continue
                    a, b, c = a / z0, b / z1, c / z2
                    z = 1 / (a + b + c)
                    at = y * w + x
                    if z >= depth[at]:
                        continue
                    depth[at] = z
                    if behind and not material.get("doubleSided"):
                        image[at] = WRONG
                        continue
                    a, b, c = a * z, b * z, c * z
                    n = (n0[0] * a + n1[0] * b + n2[0] * c, n0[1] * a + n1[1] * b + n2[1] * c,
                         n0[2] * a + n1[2] * b + n2[2] * c)
                    k = (-1 if behind else 1) / (math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1)
                    n = (n[0] * k, n[1] * k, n[2] * k)
                    light = (0.95 * max(0, dot(n, key)) + 0.16 * max(0, dot(n, fill))
                             + 0.17 + 0.09 * n[1])
                    spark = shine * max(0, dot(n, half)) ** power
                    colour = base[:3]
                    shining = glow
                    if picture:
                        pw, ph, texels = picture
                        u = u0[0] * a + u1[0] * b + u2[0] * c
                        v = u0[1] * a + u1[1] * b + u2[1] * c
                        texel = texels[int(v % 1 * ph) % ph][int(u % 1 * pw) % pw]
                        colour = (colour[0] * texel[0], colour[1] * texel[1], colour[2] * texel[2])
                        shining = tuple(g * v for g, v in zip(glow, texel)) if "emissiveTexture" in material else glow
                    if colours:
                        colour = tuple(q * (c0[i] * a + c1[i] * b + c2[i] * c)
                                       for i, q in enumerate(colour))
                    image[at] = tuple(q * light + spark * (q if metal > 0.5 else 1) + g
                                      for q, g in zip(colour, shining))
    out = bytearray()
    curve = [round(255 * (i / 4096 * 12.92 if i < 13 else 1.055 * (i / 4096) ** (1 / 2.4) - 0.055))
             for i in range(4097)]
    share = 4096 * 1.25 / fine ** 2
    for y in range(0, h, fine):
        lines = [image[(y + j) * w:(y + j + 1) * w] for j in range(fine)]
        for x in range(0, w, fine):
            cells = [pixel for line in lines for pixel in line[x:x + fine]]
            for channel in zip(*cells):
                out.append(curve[min(4096, int(sum(min(v, 1.2) for v in channel) * share))])
    return bytes(out)


# Chữ 5x7 cho nhãn, mỗi hàng một chữ số cơ số 32
LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz0123456789_-. ", (
    "00e1fhf", "gguhhhu", "00ehghe", "11fhhhf", "00ehvge", "698s888", "00fhf1e", "gguhhhh",
    "40c444e", "20622ic", "ggikoki", "c44444e", "00qlllh", "00uhhhh", "00ehhhe", "00uhugg",
    "00fhf11", "00mpggg", "00fge1u", "88s8896", "00hhhjd", "00hhha4", "00hhlla", "00ha4ah",
    "00hhf1e", "00v248v", "ehjlphe", "4c4444e", "eh1248v", "v2421he", "26aiv22", "vgu11he",
    "68guhhe", "v124888", "ehhehhe", "ehhf12c", "000000v", "000v000", "00000cc", "0000000")))


def write_text(image, width, x, y, text, size=2, colour=(225, 215, 190)):
    for letter in text:
        for j, row in enumerate(LETTERS[letter]):
            for i in range(5):
                if int(row, 32) >> (4 - i) & 1:
                    for sy in range(size):
                        at = ((y + j * size + sy) * width + x + i * size) * 3
                        image[at:at + 3 * size] = bytes(colour) * size
        x += 6 * size


def cell(name):
    return render(MODELS / f"{name}.glb", *CELL, *VIEWS.get(name, DEFAULT_VIEW))


def sheet(names):
    rows = math.ceil(len(names) / COLUMNS)
    label = 26
    width, height = CELL[0] * COLUMNS, (CELL[1] + label) * rows
    image = bytearray(bytes((14, 15, 17)) * (width * height))
    with ProcessPoolExecutor(workers()) as pool:
        for k, made in enumerate(pool.map(cell, names)):
            x, y = k % COLUMNS * CELL[0], k // COLUMNS * (CELL[1] + label)
            for j in range(CELL[1]):
                at = ((y + j) * width + x) * 3
                image[at:at + CELL[0] * 3] = made[j * CELL[0] * 3:(j + 1) * CELL[0] * 3]
            write_text(image, width, x + 10, y + CELL[1] + 6, names[k])
    return png(width, height, 3, bytes(image))


def main(arguments):
    if arguments:
        name, target, *view = arguments
        turn, tilt = map(float, view[:2]) if view else VIEWS.get(name, DEFAULT_VIEW)
        zoom = float(view[2]) if len(view) > 2 else 1.0
        data = png(900, 800, 3, render(MODELS / f"{name}.glb", 900, 800, turn, tilt, zoom))
        Path(target).write_bytes(data)
        return
    from . import props
    SHEET.write_bytes(sheet(list(props.ALL)))
    print(f"{SHEET.relative_to(ROOT)}: {SHEET.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main(sys.argv[1:])
