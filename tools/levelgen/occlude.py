"""Vật che khuất (OccluderInstance3D) sinh từ tường và sàn đặc của khung nhà.

Mỗi vật che nằm lọt trong khối đặc của chính khu nó, lùi vào GAP mỗi phía: vật che to hơn tường thật
thì đồ đang nhìn thấy sẽ biến mất. Không gộp qua hai khu, vì AreaCull ẩn từng khu một và vật che
nằm trong `Khung` phải ẩn cùng tường của nó. Đồ đạc, cổng, cửa, kính, lan can không bao giờ là vật che.

Bộ xử lý phải vẽ các hộp này mỗi khung hình, nên gộp thành ít hộp lớn và bỏ hộp nhỏ.
"""
GAP = 0.02                          # lùi vào mỗi phía
THIN = 0.1                          # mỏng hơn mức này (sau khi lùi) thì bỏ: lớp gạch, lớp vữa
SHORT = 1.2                         # cạnh thứ hai ngắn hơn mức này thì bỏ
FRESH = 4.0                         # m2: phần chưa hộp nào che phải lớn chừng này mới đáng thêm một hộp
SKIP = ("lc_", "bac_", "nap_", "chan_", "tuong_mo_")    # lan can, bậc thang, nắp tường, chắn ẩn, tường mở được


def solid(box):
    """Khối đứng yên, đặc, đục, nhìn thấy. `bake_only` như tấm sáng miệng giếng thì không vẽ."""
    return box.visible and not box.bake_only and not box.rot_z and not box.name.startswith(SKIP)


def ends(box):
    return tuple((round(c - s / 2, 6), round(c + s / 2, 6)) for c, s in zip(box.center, box.size))


class Grid:
    """Phần đặc của một khu, chia ô theo mọi mép khối."""

    def __init__(self, spans):
        self.lines = [sorted({v for span in spans for v in span[k]}) for k in range(3)]
        index = [{v: i for i, v in enumerate(line)} for line in self.lines]
        self.seeds = sorted({tuple((index[k][a], index[k][b]) for k, (a, b) in enumerate(span)) for span in spans})
        self.full = {cell for seed in self.seeds for cell in self.cells(seed)}

    @staticmethod
    def cells(block):
        (a, b), (c, d), (e, f) = block
        return ((x, y, z) for x in range(a, b) for y in range(c, d) for z in range(e, f))

    def grow(self, block, order):
        """Nới từng phía tới khi chạm chỗ trống."""
        block = list(block)
        for axis in order:
            for side in (0, 1):
                while True:
                    low, high = block[axis]
                    new = (low - 1, low) if side == 0 else (high, high + 1)
                    if new[0] < 0 or new[1] >= len(self.lines[axis]):
                        break
                    layer = [*block[:axis], new, *block[axis + 1:]]
                    if not all(cell in self.full for cell in self.cells(layer)):
                        break
                    block[axis] = (min(low, new[0]), max(high, new[1]))
        return tuple(block)

    def size(self, cells):
        """Thể tích của các ô."""
        return sum((self.lines[0][x + 1] - self.lines[0][x]) * (self.lines[1][y + 1] - self.lines[1][y])
                   * (self.lines[2][z + 1] - self.lines[2][z]) for x, y, z in cells)

    def span(self, block):
        return tuple((line[a], line[b]) for line, (a, b) in zip(self.lines, block))


def occluders(boxes):
    """[((x0, x1), (y0, y1), (z0, z1))] của một khu, hộp che được nhiều nhất trước."""
    spans = [ends(b) for b in boxes if solid(b)]
    if not spans:
        return []
    grid = Grid(spans)
    found = {}
    for seed in grid.seeds:
        for order in ((0, 2, 1), (2, 0, 1), (1, 0, 2), (1, 2, 0)):
            block = grid.grow(seed, order)
            span = tuple((round(a + GAP, 6), round(b - GAP, 6)) for a, b in grid.span(block))
            thin, short, long = sorted(b - a for a, b in span)
            if thin > THIN and short >= SHORT and span[1][1] > 0:       # nền đất thì không có gì ở dưới để che
                found[block] = (span, thin, short * long)
    kept, covered = [], set()
    for block, (span, thin, face) in sorted(found.items(), key=lambda f: (-f[1][2], f[0])):
        cells = set(grid.cells(block)) - covered
        if grid.size(cells) / (thin + 2 * GAP) >= FRESH:
            kept.append(span)
            covered |= cells
    return kept


def nodes(boxes):
    """(các sub_resource, các node) cho scenes/generated/<khu>.tscn."""
    from .tscn import node, vector
    sub, made = [], []
    for k, span in enumerate(occluders(boxes)):
        name = f"che_{k + 1:02d}"
        sub.append(f'[sub_resource type="BoxOccluder3D" id="{name}"]\n'
                   f"size = {vector(tuple(b - a for a, b in span))}")
        middle = vector(tuple((a + b) / 2 for a, b in span))[8:-1]
        made.append(node(name, "OccluderInstance3D", "CheKhuat",
                         f"transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {middle})",
                         f'occluder = SubResource("{name}")'))
    return sub, [node("CheKhuat", "Node3D", "."), *made] if made else []
