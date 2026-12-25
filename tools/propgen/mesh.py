"""Dựng lưới tam giác: hộp vát cạnh, tròn xoay, ống, tấm cong, khối đùn, vải rủ.

Đơn vị mét, Y hướng lên, mặt trước nhìn về +Z, tam giác ngược chiều kim đồng hồ khi
nhìn từ ngoài. Mỗi hàm trả một Shape; xoay, dời, tô màu xong thì `Mesh.add` vào một
phần có tên. Normal tính lúc add: cạnh gãy hơn `crease` độ thì giữ sắc.
"""
import math
from collections import defaultdict
from dataclasses import dataclass, field

WHITE = (1.0, 1.0, 1.0)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a):
    return math.sqrt(dot(a, a))


def unit(a):
    size = length(a)
    return (a[0] / size, a[1] / size, a[2] / size)


def mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


@dataclass(frozen=True)
class Material:
    """Màu viết kiểu sRGB như trong phần mềm vẽ; glb.py đổi sang tuyến tính."""
    name: str
    colour: str = "ffffff"
    rough: float = 0.8
    metal: float = 0.0
    glow: str = ""                          # màu tự sáng; có `image` thì ảnh cũng tự sáng theo màu này
    power: float = 1.0
    image: str = ""                         # tên hàm vẽ trong pictures.py
    two_sided: bool = False


class Shape:
    """Mớ tam giác; mỗi đỉnh là (điểm, uv, màu nhân thêm)."""

    def __init__(self, corners=(), crease=40):
        self.corners = list(corners)
        self.crease = crease

    def __add__(self, other):
        return Shape(self.corners + other.corners, self.crease)

    def tri(self, a, b, c, ua=(0, 0), ub=(0, 0), uc=(0, 0)):
        self.corners += ((a, ua, WHITE), (b, ub, WHITE), (c, uc, WHITE))

    def quad(self, a, b, c, d, ua=(0, 0), ub=(0, 0), uc=(0, 0), ud=(0, 0)):
        """Bốn đỉnh ngược chiều kim đồng hồ; bỏ nửa bị bẹp thành đường."""
        for p, q, r, up, uq, ur in ((a, b, c, ua, ub, uc), (a, c, d, ua, uc, ud)):
            if length(cross(sub(q, p), sub(r, p))) > 1e-9:
                self.tri(p, q, r, up, uq, ur)

    def triangles(self):
        points = [corner[0] for corner in self.corners]
        return list(zip(points[::3], points[1::3], points[2::3]))

    def warp(self, change):
        self.corners = [(change(p), uv, colour) for p, uv, colour in self.corners]
        return self

    def move(self, x=0, y=0, z=0):
        return self.warp(lambda p: (p[0] + x, p[1] + y, p[2] + z))

    def turn(self, axis, degrees):
        """Quay quanh một trục đi qua gốc, theo quy tắc bàn tay phải."""
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        return self.warp({
            "x": lambda p: (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c),
            "y": lambda p: (p[0] * c + p[2] * s, p[1], p[2] * c - p[0] * s),
            "z": lambda p: (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]),
        }[axis])

    def scale(self, x, y=None, z=None):
        y, z = x if y is None else y, x if z is None else z
        self.warp(lambda p: (p[0] * x, p[1] * y, p[2] * z))
        return self.flip() if x * y * z < 0 else self

    def flip(self):
        c = self.corners
        self.corners = [c[i + k] for i in range(0, len(c), 3) for k in (0, 2, 1)]
        return self

    def copy(self):
        return Shape(self.corners, self.crease)

    def paint(self, tint):
        """`tint(điểm)` trả độ sáng hoặc (r, g, b) tuyến tính, nhân vào màu vật liệu."""
        def colour(p):
            value = tint(p)
            value = (value,) * 3 if isinstance(value, (int, float)) else value
            return tuple(min(1.0, max(0.0, v)) for v in value)
        self.corners = [(p, uv, colour(p)) for p, uv, _ in self.corners]
        return self

    def map_uv(self, change):
        """`change(điểm)` trả uv mới."""
        self.corners = [(p, change(p), colour) for p, _, colour in self.corners]
        return self

    def soft(self, crease):
        self.crease = crease
        return self


@dataclass
class Surface:
    points: list = field(default_factory=list)
    normals: list = field(default_factory=list)
    uvs: list = field(default_factory=list)
    colours: list = field(default_factory=list)
    indices: list = field(default_factory=list)
    seen: dict = field(default_factory=dict)


@dataclass
class Part:
    pivot: tuple = (0, 0, 0)
    surfaces: dict = field(default_factory=dict)        # Material -> Surface


class Mesh:
    """Một món đồ: các phần có tên, mỗi phần thành một node riêng trong Godot."""

    def __init__(self):
        self.parts = {}

    def part(self, name, pivot=(0, 0, 0)):
        """Khai báo trước khi cần phần có tâm quay riêng."""
        return self.parts.setdefault(name, Part(pivot))

    def add(self, name, material, *shapes):
        part = self.part(name)
        surface = part.surfaces.setdefault(material, Surface())
        for shape in shapes:
            normals = smooth(shape)
            for (point, uv, colour), normal in zip(shape.corners, normals):
                key = tuple(round(v, 6) + 0.0
                            for v in (*sub(point, part.pivot), *normal, *uv, *colour))
                index = surface.seen.setdefault(key, len(surface.points))
                if index == len(surface.points):
                    surface.points.append(key[:3])
                    surface.normals.append(key[3:6])
                    surface.uvs.append(key[6:8])
                    surface.colours.append(key[8:])
                surface.indices.append(index)
        return self

    def triangles(self):
        return sum(len(s.indices) // 3 for p in self.parts.values() for s in p.surfaces.values())


def smooth(shape):
    """Normal của từng đỉnh: trung bình theo diện tích các mặt chung điểm và gần cùng hướng.

    Nhân theo diện tích nên cạnh vát nhỏ thành góc bo mà mặt lớn vẫn phẳng.
    """
    faces, flats, around = [], [], defaultdict(list)
    for t, (a, b, c) in enumerate(shape.triangles()):
        face = cross(sub(b, a), sub(c, a))
        faces.append(face)
        flats.append(unit(face))
        for p in (a, b, c):
            around[round(p[0], 5), round(p[1], 5), round(p[2], 5)].append(t)
    limit = math.cos(math.radians(shape.crease)) - 1e-9
    out = []
    for i, (p, _, _) in enumerate(shape.corners):
        flat, total = flats[i // 3], (0, 0, 0)
        for t in around[round(p[0], 5), round(p[1], 5), round(p[2], 5)]:
            if dot(flat, flats[t]) >= limit:
                total = add(total, faces[t])
        out.append(unit(total))
    return out


# --- Khối cơ bản ------------------------------------------------------------------------

def box(x, y, z, bevel=0.0):
    """Hộp cho bằng hai đầu trên mỗi trục, vát cạnh nếu cần. UV tính bằng mét theo từng mặt."""
    low, high = (x[0], y[0], z[0]), (x[1], y[1], z[1])
    shape = Shape(crease=50)

    def corner(sign, axis):
        """Đỉnh ở góc `sign`, nằm trên mặt vuông góc với `axis`."""
        return tuple((high[k] if sign[k] > 0 else low[k])
                     - (0 if k == axis else sign[k] * bevel) for k in range(3))

    def face(points, axis):
        # chiều dọc ảnh chạy theo cạnh dài nhất của hộp, để vân gỗ chạy dọc
        u, v = [k for k in range(3) if k != axis]
        if high[u] - low[u] > high[v] - low[v]:
            u, v = v, u
        shape.quad(*points, *((p[u], p[v]) for p in points))

    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (1, -1):
            ring = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                sign = [0, 0, 0]
                sign[axis], sign[u], sign[v] = side, a, b
                ring.append(corner(sign, axis))
            face(ring if side > 0 else ring[::-1], axis)
            if not bevel:
                continue
            for other in (1, -1):           # cạnh giữa mặt `axis` và mặt `u`
                ends = []
                for end in (-1, 1):
                    sign = [0, 0, 0]
                    sign[axis], sign[u], sign[v] = side, other, end
                    ends.append((corner(sign, axis), corner(sign, u)))
                ring = [ends[0][0], ends[0][1], ends[1][1], ends[1][0]]
                face(ring if side * other > 0 else ring[::-1], axis)
    if bevel:
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    ring = [corner((sx, sy, sz), axis) for axis in range(3)]
                    shape.tri(*(ring if sx * sy * sz > 0 else ring[::-1]),
                              *((p[0], p[1]) for p in ring))
    return shape


def grid(at, columns, rows, wrap=False, uv=None):
    """Mặt cong `at(u, v)`; nhìn từ mặt trước thì u sang phải, v đi lên."""
    points = [[at(i / columns, j / rows) for i in range(columns + 1)] for j in range(rows + 1)]
    if wrap:
        for row in points:
            row[-1] = row[0]
    uv = uv or (lambda u, v: (u, 1 - v))
    shape = Shape()
    for j in range(rows):
        for i in range(columns):
            spots = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            shape.quad(*(points[b][a] for a, b in spots),
                       *(uv(a / columns, b / rows) for a, b in spots))
    return shape


def lathe(profile, segments=24, crease=40, uv=None):
    """Xoay đường (bán kính, y) quanh trục Y. Đi từ dưới lên thì mặt ngoài hướng ra ngoài."""
    lengths = [0.0]
    for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
        lengths.append(lengths[-1] + math.hypot(r1 - r0, y1 - y0))

    def spot(i, j):
        angle = -math.tau * (i % segments) / segments
        r, y = profile[j]
        return (r * math.sin(angle) * -1, y, r * math.cos(angle)) if r else (0.0, y, 0.0)
    uv = uv or (lambda u, v: (u, 1 - v))
    shape = Shape(crease=crease)
    for j in range(len(profile) - 1):
        for i in range(segments):
            spots = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            shape.quad(*(spot(a, b) for a, b in spots),
                       *(uv(a / segments, lengths[b] / lengths[-1]) for a, b in spots))
    return shape


def ball(radius, segments=12, rings=8, squash=1.0):
    return lathe([(radius * math.cos(a) if abs(a) < 1.57 else 0, radius * squash * math.sin(a))
                  for a in (math.pi * (j / rings - 0.5) for j in range(rings + 1))], segments)


def tube(path, radius, sides=8, loop=False, caps=True):
    """Ống theo đường gấp khúc. `radius` là số, hoặc danh sách theo từng điểm."""
    count = len(path)
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * count
    ways = []
    for i in range(count):
        before = path[i - 1] if i or loop else path[i]
        after = path[(i + 1) % count] if i < count - 1 or loop else path[i]
        ways.append(unit(sub(after, before)))
    first = ways[0]
    side = cross((0, 1, 0) if abs(first[1]) < 0.9 else (0, 0, 1), first)
    sides_of = []
    for way in ways:                                    # mang khung theo ống, không bị xoắn
        side = unit(sub(side, mul(way, dot(side, way))))
        sides_of.append((side, cross(way, side)))
    twist = 0.0
    if loop:                                            # góc lệch khi về lại điểm đầu
        back = unit(sub(side, mul(ways[0], dot(side, ways[0]))))
        a, b = sides_of[0]
        twist = math.atan2(dot(back, b), dot(back, a))

    def spot(i, j):
        k = i % count
        angle = math.tau * (j % sides) / sides - twist * i / count
        a, b = sides_of[k]
        return add(path[k], add(mul(a, radii[k] * math.cos(angle)),
                                mul(b, radii[k] * math.sin(angle))))
    along = [0.0]
    for i in range(count if loop else count - 1):
        along.append(along[-1] + length(sub(path[(i + 1) % count], path[i])))
    shape = Shape(crease=50)
    for i in range(len(along) - 1):
        for j in range(sides):
            if loop and i == count - 1:                 # khép vào đúng các đỉnh đầu
                ends = [spot(i, j), spot(i, j + 1), spot(0, j + 1), spot(0, j)]
            else:
                ends = [spot(i, j), spot(i, j + 1), spot(i + 1, j + 1), spot(i + 1, j)]
            shape.quad(*ends, (j / sides, along[i]), ((j + 1) / sides, along[i]),
                       ((j + 1) / sides, along[i + 1]), (j / sides, along[i + 1]))
    if caps and not loop:
        for i, order in ((0, -1), (count - 1, 1)):
            ring = [spot(i, j) for j in range(sides)][::order]
            for j in range(1, sides - 1):
                shape.tri(ring[0], ring[j], ring[j + 1])
    return shape


def rod(a, b, radius, sides=8, caps=True):
    return tube([a, b], radius, sides, caps=caps)


def curve(points, steps=6, loop=False):
    """Đường cong Catmull-Rom đi qua các điểm."""
    count = len(points)
    out = []
    for i in range(count if loop else count - 1):
        if loop:
            a, b, c, d = (points[(i + k) % count] for k in (-1, 0, 1, 2))
        else:
            a, b, c, d = (points[min(max(i + k, 0), count - 1)] for k in (-1, 0, 1, 2))
        for s in range(steps):
            t = s / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - w) * t * t
                                    + (3 * q - p - 3 * r + w) * t ** 3)
                             for p, q, r, w in zip(a, b, c, d)))
    return out if loop else out + [tuple(points[-1])]


# --- Hình phẳng rồi đùn ra --------------------------------------------------------------

def triangulate(outline):
    """Cắt tai một đa giác đơn ngược chiều kim đồng hồ, trả các bộ ba chỉ số."""
    def turn(a, b, c):
        (ax, ay), (bx, by), (cx, cy) = outline[a], outline[b], outline[c]
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    left, out = list(range(len(outline))), []
    while len(left) > 3:
        best = None
        for k, b in enumerate(left):
            a, c = left[k - 1], left[(k + 1) % len(left)]
            size = turn(a, b, c)
            if size <= 1e-12 or any(turn(a, b, p) >= 0 and turn(b, c, p) >= 0
                                    and turn(c, a, p) >= 0 for p in left if p not in (a, b, c)):
                continue
            longest = max(math.dist(outline[p], outline[q]) for p, q in ((a, b), (b, c), (c, a)))
            quality = size / longest ** 2               # tránh tam giác mảnh như kim
            if best is None or quality > best[0]:
                best = quality, k, (a, b, c)
        if best is None:
            raise ValueError("đa giác tự cắt hoặc sai chiều")
        out.append(best[2])
        del left[best[1]]
    return out + [tuple(left)]


def inset(outline, by):
    """Thu đa giác vào trong một khoảng, từng đỉnh theo phân giác."""
    out, count = [], len(outline)
    for i, (x, y) in enumerate(outline):
        px, py = outline[i - 1]
        nx, ny = outline[(i + 1) % count]
        a, b = math.hypot(x - px, y - py), math.hypot(nx - x, ny - y)
        n1, n2 = (-(y - py) / a, (x - px) / a), (-(ny - y) / b, (nx - x) / b)
        k = by / max(0.3, 1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((x + (n1[0] + n2[0]) * k, y + (n1[1] + n2[1]) * k))
    return out


def extrude(outline, z0, z1, bevel=0.0, crease=50):
    """Đùn đa giác (x, y) ngược chiều kim đồng hồ dọc trục Z. UV là (x, y) tính bằng mét."""
    small = inset(outline, bevel) if bevel else outline
    levels = [(small, z0), (outline, z0 + bevel), (outline, z1 - bevel), (small, z1)] \
        if bevel else [(outline, z0), (outline, z1)]
    shape = Shape(crease=crease)
    count = len(outline)
    for (low, a), (high, b) in zip(levels, levels[1:]):
        for i in range(count):
            k = (i + 1) % count
            ring = ((*low[i], a), (*low[k], a), (*high[k], b), (*high[i], b))
            shape.quad(*ring, *((p[0] + p[2], p[1]) for p in ring))
    for a, b, c in triangulate(small):
        shape.tri(*((*small[i], z1) for i in (a, b, c)), *(small[i] for i in (a, b, c)))
        shape.tri(*((*small[i], z0) for i in (a, c, b)), *(small[i] for i in (a, c, b)))
    return shape


def rounded(half_x, half_y, corner, steps=4):
    """Chữ nhật bo góc quanh gốc, ngược chiều kim đồng hồ."""
    out = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for s in range(steps + 1):
            angle = math.pi / 2 * (k + s / steps)
            out.append((sx * (half_x - corner) + corner * math.cos(angle),
                        sy * (half_y - corner) + corner * math.sin(angle)))
    return out


# --- Vải rủ -----------------------------------------------------------------------------

def drape(start, wide, tall, columns, rows, blocks, held, steps=160, gap=0.010, grip=0.7):
    """Thả tấm vải `wide` x `tall` lên các khối hộp. Trả lưới điểm [hàng][cột].

    `held(u, v)`: điểm bị giữ yên.
    `start(u, v)` là chỗ mỗi điểm lúc đầu, có thể còn giãn; vải tự co về đúng cỡ.
    Mô phỏng theo vị trí (PBD): rơi, kéo các sợi về đúng độ dài, đẩy ra khỏi khối.
    """
    points = [list(start(i / columns, j / rows)) for j in range(rows + 1)
              for i in range(columns + 1)]
    old = [p[:] for p in points]
    pins = [(j * (columns + 1) + i, tuple(points[j * (columns + 1) + i])) for j in range(rows + 1)
            for i in range(columns + 1) if held(i / columns, j / rows)]
    dx, dy = wide / columns, tall / rows
    links = []
    for j in range(rows + 1):
        for i in range(columns + 1):
            k = j * (columns + 1) + i
            for di, dj, stiff in ((1, 0, 1.0), (0, 1, 1.0), (1, 1, 0.35), (-1, 1, 0.35),
                                  (2, 0, 0.12), (0, 2, 0.12)):
                if 0 <= i + di <= columns and j + dj <= rows:
                    links.append((k, k + dj * (columns + 1) + di,
                                  math.hypot(di * dx, dj * dy), stiff * 0.5))
    def push_out():
        for p, o in zip(points, old):
            for low, high in blocks:
                deep = [min(p[k] - low[k] + gap, high[k] + gap - p[k]) for k in range(3)]
                if min(deep) <= 0:
                    continue
                k = deep.index(min(deep))
                p[k] = low[k] - gap if p[k] - low[k] < high[k] - p[k] else high[k] + gap
                for n in range(3):                      # ma sát: gần như đứng yên trên khối
                    o[n] = p[n] if n == k else o[n] + (p[n] - o[n]) * grip
            p[1] = max(p[1], gap)

    for _ in range(steps):
        for p, o in zip(points, old):
            for k, pull in ((0, 0.0), (1, -0.0006), (2, 0.0)):
                now = p[k]
                p[k] += (now - o[k]) * 0.94 + pull
                o[k] = now
        for turn in range(6):
            for a, b, rest, stiff in links:
                p, q = points[a], points[b]
                x, y, z = q[0] - p[0], q[1] - p[1], q[2] - p[2]
                far = math.sqrt(x * x + y * y + z * z) or 1e-9
                k = (far - rest) / far * stiff
                p[0] += x * k
                p[1] += y * k
                p[2] += z * k
                q[0] -= x * k
                q[1] -= y * k
                q[2] -= z * k
            if turn % 2:
                push_out()
        for k, spot in pins:
            points[k][:] = old[k][:] = spot
    return relax([[tuple(points[j * (columns + 1) + i]) for i in range(columns + 1)]
                  for j in range(rows + 1)])


def relax(rows):
    """Làm mượt nhẹ một lượt cho hết gợn lăn tăn do va chạm; giữ nguyên mép."""
    out = [row[:] for row in rows]
    for j in range(1, len(rows) - 1):
        for i in range(1, len(rows[0]) - 1):
            near = (rows[j - 1][i], rows[j + 1][i], rows[j][i - 1], rows[j][i + 1])
            out[j][i] = mix(rows[j][i], tuple(sum(c) / 4 for c in zip(*near)), 0.5)
    return out
