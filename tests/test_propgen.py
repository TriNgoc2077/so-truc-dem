"""Kiểm tra đồ vật tự sinh. So toàn bộ file với script sinh (khoảng một phút):
python3 -m tools.propgen.build --check
"""
import ast
import json
import math
import re
import struct
import unittest
import zlib
from collections import Counter
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from tools.levelgen import layout
from tools.propgen import build, glb, mesh, preview, props, yard

ROOT = Path(__file__).resolve().parents[1]
FORMATS = {5123: "H", 5125: "I", 5126: "f"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

# Rộng, cao, sâu (m): khoảng hợp lý của đồ thật.
FACADES = {"day_nha_tay_1", "day_nha_tay_2", "day_nha_dong_1", "day_nha_dong_2", "mat_tien"}   # nhiều căn gộp lại
SIZES = {
    "bong_gay": ((0.45, 0.54), (1.7, 1.8), (0.22, 0.29)),
    "bong_nam": ((0.54, 0.66), (1.74, 1.86), (0.2, 0.32)),
    "day_nha_tay_1": ((18.19, 18.21), (9.9, 10.5), (0.9, 1.0)), "day_nha_tay_2": ((19.79, 19.81), (9.9, 10.5), (0.9, 1.0)),
    "day_nha_dong_1": ((18.39, 18.41), (9.9, 10.5), (0.9, 1.0)), "day_nha_dong_2": ((20.19, 20.21), (9.9, 10.5), (0.9, 1.0)),
    "mat_tien": ((14.39, 14.41), (17.0, 17.1), (0.7, 0.9)), "cua_so": ((1.2, 1.5), (1.4, 1.7), (0.1, 0.25)),
    "cot_den": ((0.4, 0.6), (7.0, 7.8), (1.1, 1.4)), "day_dien": ((4.6, 4.9), (4.0, 5.2), (37.5, 38.5)),
    "xe_hu_tieu": ((1.5, 1.9), (1.9, 2.2), (0.8, 1.1)), "ghe_ao_mua": ((0.6, 0.95), (0.55, 0.8), (0.6, 0.95)),
    "rao_cong_truong": ((4.80, 4.84), (2.1, 2.5), (0.7, 1.0)), "ong_cong": ((1.0, 1.2), (0.9, 1.1), (1.0, 1.2)),
    "bon_nuoc": ((1.4, 1.7), (2.9, 3.3), (1.4, 1.8)), "gian_phoi": ((4.4, 4.8), (1.9, 2.1), (1.3, 1.6)),
    "do_phoi": ((3.6, 4.2), (1.4, 1.7), (1.2, 1.4)), "ao_dai": ((0.5, 0.7), (1.4, 1.7), (0.05, 0.2)),
    "ang_ten": ((1.1, 1.4), (2.7, 3.1), (1.4, 1.8)), "ghe_xep": ((0.5, 0.65), (0.8, 1.0), (0.75, 0.95)),
    "vung_nuoc": ((2.0, 2.4), (0, 0), (3.0, 3.6)),
    "mieu": ((0.85, 1.0), (1.6, 1.8), (0.6, 0.75)), "cay_bang": ((2.9, 3.2), (4.9, 5.4), (2.7, 3.1)),
    "lua_mieu": ((0.33, 0.36), (0.08, 0.10), (0.03, 0.04)), "lua_mieu_xanh": ((0.33, 0.36), (0.10, 0.13), (0.03, 0.05)),
    "ghe_be": ((0.28, 0.36), (0.5, 0.6), (0.3, 0.42)), "dau_chan_uot": ((3.8, 4.2), (0, 0), (0.25, 0.4)),
    "cua_go": ((0.88, 0.9), (2.08, 2.1), (0.05, 0.11)),
    "khung_cua": ((0.88, 0.9), (2.08, 2.1), (0.2, 0.26)),
    "canh_cua": ((0.76, 0.81), (1.7, 1.8), (0.03, 0.12)),
    "chuong_cop": ((2.0, 2.8), (1.7, 2.6), (0.6, 1.1)),
    "ban_tho": ((0.8, 1.2), (0.8, 1.3), (0.35, 0.55)),
    "di_anh_thang": ((0.45, 0.65), (0.6, 0.8), (0.02, 0.06)),
    "di_anh_liec": ((0.45, 0.65), (0.6, 0.8), (0.02, 0.06)),
    "dep": ((0.2, 0.3), (0.04, 0.1), (0.25, 0.31)),
    "chau_cay": ((0.3, 0.6), (0.6, 1.1), (0.3, 0.6)),
    "ban_tron": ((0.7, 0.95), (0.7, 0.78), (0.7, 0.95)),
    "ghe_nhua": ((0.28, 0.42), (0.42, 0.48), (0.28, 0.42)),
    "ghe_go": ((0.36, 0.48), (0.8, 1.0), (0.38, 0.55)),
    "ghe_phu_khan": ((0.4, 0.9), (0.8, 1.05), (0.4, 0.95)),
    **{name: ((0.4, 0.56), (0.08, 0.2), (0.4, 0.56)) for name in ("mam_com", "mam_mot_bat")},
    "dau_tay_bon": ((0.5, 0.65), (0.6, 0.8), (0.45, 0.6)), "ao_mua_ngoi": ((0.55, 0.7), (1.2, 1.4), (0.5, 0.65)),
    "bong_nguoi": ((0.5, 0.65), (1.25, 1.4), (0.6, 0.75)),
    **{name: ((0.45, 0.65), (0.4, 0.95), (0.38, 0.55)) for name in ("tivi", "tivi_nhieu", "tivi_hanh_lang")},
    "quat_tran": ((1.0, 1.5), (0.3, 0.55), (1.0, 1.5)),
    "den_ong": ((1.2, 1.3), (0.05, 0.2), (0.05, 0.13)),
    "tham_chan": ((0.5, 0.75), (0.008, 0.03), (0.35, 0.5)),
    **{name: ((1.18, 1.22), (1.0, 1.35), (0.58, 0.64)) for name in ("ban_truc", "ban_truc_bay")},
    "ma_no_canh": ((0.5, 0.8), (1.45, 1.6), (0.5, 0.8)),
    "may_khau": ((0.95, 1.05), (1.0, 1.15), (0.42, 0.52)),
    "tuong_anh": ((1.6, 2.0), (1.2, 1.5), (0.003, 0.02)),
    "van_cua": ((1.0, 1.06), (1.9, 2.0), (0.1, 0.12)),
    "gach_vo": ((1.0, 1.15), (0.01, 0.035), (0.8, 0.95)),
    "cap_di_hoc": ((0.6, 0.72), (0.36, 0.42), (0.2, 0.26)), "thau_thuyen": ((0.43, 0.45), (0.11, 0.15), (0.43, 0.45)),
    "tranh_be_na": ((1.1, 1.25), (0.3, 0.38), (0.002, 0.006)), "day_tivi": ((0.5, 0.56), (0.3, 0.35), (0.03, 0.05)),
    "dong_ho_dien_t4": ((1.6, 1.64), (0.85, 0.9), (0.08, 0.11)), "vua_rot": ((0.9, 1.1), (1.3, 1.6), (0.2, 0.34)),
    "hoa_sat": ((0.9, 0.94), (1.15, 1.25), (0.2, 0.3)), "goc_ao_bay": ((1.2, 1.26), (0.75, 0.85), (0.18, 0.25)),
    "so_ca_bay": ((0.4, 0.52), (0.015, 0.025), (0.5, 0.6)), "dau_giuong_bay": ((0.48, 0.58), (0.3, 0.36), (0.003, 0.006)),
    "choi_xo_t5": ((0.5, 0.56), (1.25, 1.3), (0.25, 0.3)),
    "cong_xep_140": ((1.39, 1.41), (3.1, 3.19), (0.05, 0.1)),
    "cong_xep_200": ((1.99, 2.01), (2.19, 2.21), (0.05, 0.1)),
    "cong_xep_240": ((2.39, 2.41), (2.59, 2.61), (0.05, 0.1)),
    "xe_may": ((0.62, 0.75), (1.0, 1.2), (1.8, 1.95)),
    "xe_may_phu_bat": ((0.8, 0.95), (0.95, 1.15), (1.9, 2.15)),
    "lop_xe": ((0.55, 0.62), (0.24, 0.28), (0.55, 0.62)),
    "do_tap_hoa": ((1.34, 1.49), (0.71, 0.8), (0.31, 0.36)), "bang_gia": ((0.45, 0.51), (0.68, 0.76), (0.17, 0.2)),
    "ke_truc": ((0.76, 0.86), (1.03, 1.15), (0.3, 0.34)), "ban_giu_xe": ((0.57, 0.64), (0.82, 0.92), (0.39, 0.44)),
    "ke_do_nghe": ((1.04, 1.16), (1.47, 1.63), (0.32, 0.36)), "cho_giat": ((1.26, 1.4), (0.67, 0.75), (0.9, 1.0)),
    "chau_hoa_giay": ((1.16, 1.3), (0.82, 0.92), (0.55, 0.62)), "cong_thoat_nuoc": ((1.46, 1.62), (0.0, 0.03), (0.98, 1.09)),
    "goc_thu": ((0.73, 0.82), (0.8, 0.9), (0.4, 0.46)), "dong_ho_dien": ((0.87, 0.97), (1.8, 1.99), (0.11, 0.13)),
    "choi_xo": ((0.82, 0.92), (1.17, 1.31), (0.32, 0.36)), "xe_dap": ((0.57, 0.64), (0.95, 1.06), (1.67, 1.85)),
    "vet_dau": ((0.54, 0.61), (0.0, 0.03), (1.07, 1.19)),
    "vach_xe": ((8.9, 9.2), (0.0, 0.01), (11.0, 12.0)),
    "hop_thu": ((1.8, 1.9), (0.8, 0.95), (0.15, 0.3)),
    "hop_thu_bao_ve": ((0.25, 0.27), (0.17, 0.19), (0.15, 0.2)),
    "cua_cuon": ((2.55, 2.65), (2.7, 3.0), (0.2, 0.3)),
    "cua_thang_may": ((1.3, 1.4), (2.3, 2.6), (0.08, 0.15)),
    **{name: ((0.12, 0.14), (0.45, 0.47), (0.01, 0.03)) for name in ("bang_nut", "bang_nut_sau")},
    "bang_tin": ((1.25, 1.35), (0.8, 0.9), (0.02, 0.05)),
    "lich_treo": ((0.28, 0.32), (0.44, 0.48), (0.02, 0.04)),
    "bang_chia_khoa": ((0.58, 0.62), (0.43, 0.47), (0.03, 0.05)),
    "quat_ban": ((0.28, 0.34), (0.38, 0.46), (0.14, 0.2)),
    # tầng 2 và 3 (dep_t23.py)
    "gia_rua_mat": ((0.44, 0.48), (0.85, 0.95), (0.10, 0.14)), "lich_ngay_17": ((0.22, 0.26), (0.34, 0.38), (0.03, 0.07)),
    "nua_giuong_trong": ((0.34, 0.38), (0.04, 0.07), (0.6, 0.7)), "ao_cat_do": ((0.9, 1.0), (0.04, 0.06), (0.6, 0.7)),
    "thiep_cuoi": ((0.55, 0.62), (0.2, 0.23), (0.2, 0.26)), "gau_ghim": ((0.65, 0.75), (0.17, 0.2), (0.5, 0.56)),
    "dong_ho_dien_tang": ((0.82, 0.86), (1.6, 1.7), (0.09, 0.13)), "xe_dap_dung": ((1.4, 1.5), (0.9, 1.05), (0.25, 0.3)),
    "ke_giay": ((0.65, 0.7), (0.5, 0.56), (0.25, 0.3)),
    "tranh_tre_con": ((0.9, 1.05), (0.5, 0.6), (0.002, 0.004)), "co_tuong": ((0.5, 0.6), (0.07, 0.09), (0.38, 0.42)),
    # dep_ngoai
    "vuon_thung_xop": ((2.5, 2.8), (1.3, 1.5), (0.45, 0.6)), "chuong_bo_cau": ((1.2, 1.35), (1.4, 1.6), (0.9, 1.1)),
    "ton_gach": ((1.0, 1.3), (0.9, 1.0), (0.8, 1.05)), "mai_nha_ang_ten": ((4.0, 4.3), (3.4, 3.5), (3.3, 3.6)),
    "mai_nha_ton": ((3.7, 3.9), (2.8, 3.0), (3.0, 3.3)), "tuong_quang_cao": ((1.7, 1.9), (0.8, 1.0), (0.2, 0.25)),
    "hoa_giay": ((2.3, 2.6), (2.1, 2.4), (0.35, 0.45)), "chong_ghe": ((0.36, 0.42), (0.8, 0.9), (0.36, 0.42)),
    "la_rung": ((3.2, 3.5), (0.005, 0.012), (0.35, 0.5)),
}
WALL_MOUNTED = {"gia_rua_mat", "lich_ngay_17", "dong_ho_dien_tang", "tranh_tre_con",
                "cua_go", "khung_cua", "chuong_cop", "ban_tho", "di_anh_thang",
                "di_anh_liec", "den_ong", "tuong_anh", "van_cua",
                "tranh_be_na", "day_tivi", "dong_ho_dien_t4", "vua_rot", "hoa_sat", "goc_ao_bay", "dau_giuong_bay", "choi_xo_t5",
                *FACADES, "cua_so",
                "hop_thu", "hop_thu_bao_ve", "cua_cuon", "cua_thang_may", "bang_nut", "bang_nut_sau", "bang_tin", "lich_treo", "bang_chia_khoa",
                # cụm của mặt trệt: lưng cụm ở z = 0 dù món đứng trên sàn
                "do_tap_hoa", "bang_gia", "ke_truc", "ban_giu_xe", "ke_do_nghe", "cho_giat", "chau_hoa_giay", "goc_thu",
                "dong_ho_dien", "choi_xo",
                "tuong_quang_cao", "hoa_giay"}
PARTS = {"quat_tran": {"canh"}, **{name: {"man_hinh"} for name in ("tivi", "tivi_nhieu", "tivi_hanh_lang")}, "bang_nut_sau": {"nut", "nut_sang"}, "ban_tho": {"den_do"},
         "mam_com": {"bat_1", "bat_2"}, "mam_mot_bat": {"bat_1"}, "den_ong": {"ong_sang"},
         "ghe_phu_khan": {"khan"}, "ban_truc": {"so_truc", "den_ban", "bong_den"}, "ban_truc_bay": {"den_ban", "bong_den"},
         "ma_no_canh": {"ao_cuoi"}, "may_khau": {"dau_may"},
         **{f"cong_xep_{wide}": {"khung", "la"} for wide in (140, 200, 240)}, "cua_cuon": {"bien"},
         "bang_nut": {"nut"}, "quat_ban": {"canh"}, "xe_hu_tieu": {"bong"}, "cot_den": {"bong"},
         "rao_cong_truong": {"den"}, **{name: {"sang"} for name in FACADES}}


class Model:
    """Đọc .glb theo đặc tả glTF 2.0, không dùng lại dòng nào của bộ ghi."""

    def __init__(self, data):
        magic, version, length = struct.unpack_from("<4sII", data)
        assert (magic, version, length) == (b"glTF", 2, len(data)), "đầu file"
        size, kind = struct.unpack_from("<I4s", data, 12)
        assert kind == b"JSON" and size % 4 == 0
        self.json = json.loads(data[20:20 + size])
        at = 20 + size
        assert at % 4 == 0
        binary, kind = struct.unpack_from("<I4s", data, at)
        assert kind == b"BIN\0" and binary % 4 == 0 and at + 8 + binary == len(data)
        self.bin = data[at + 8:]
        assert 0 <= len(self.bin) - self.json["buffers"][0]["byteLength"] < 4

    def view(self, index):
        view = self.json["bufferViews"][index]
        start = view.get("byteOffset", 0)
        return self.bin[start:start + view["byteLength"]]

    def read(self, index):
        accessor = self.json["accessors"][index]
        letter, width = FORMATS[accessor["componentType"]], WIDTHS[accessor["type"]]
        flat = struct.unpack_from(f"<{accessor['count'] * width}{letter}",
                                  self.view(accessor["bufferView"]), accessor.get("byteOffset", 0))
        return [flat[i:i + width] for i in range(0, len(flat), width)]

    def surfaces(self):
        """(tên node, dời chỗ, primitive) của mọi mảnh."""
        for index in self.json["scenes"][self.json["scene"]]["nodes"]:
            node = self.json["nodes"][index]
            for primitive in self.json["meshes"][node["mesh"]]["primitives"]:
                yield node["name"], node.get("translation", (0, 0, 0)), primitive

    def points(self, *only):
        return [tuple(a + b for a, b in zip(p, move))
                for name, move, primitive in self.surfaces() if not only or name in only
                for p in self.read(primitive["attributes"]["POSITION"])]

    def triangles(self):
        return sum(self.json["accessors"][p["indices"]]["count"] // 3
                   for _, _, p in self.surfaces())


@lru_cache(maxsize=None)
def model(name):
    return Model((build.MODELS / f"{name}.glb").read_bytes())


def bounds(points):
    return [(min(axis), max(axis)) for axis in zip(*points)]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def triangles(m, *only):
    """(node, vật liệu, ba đỉnh đã dời chỗ) của mọi tam giác."""
    for node, move, primitive in m.surfaces():
        if only and node not in only:
            continue
        points = [tuple(a + b for a, b in zip(p, move))
                  for p in m.read(primitive["attributes"]["POSITION"])]
        corners = [i for i, in m.read(primitive["indices"])]
        material = m.json["materials"][primitive["material"]]
        for t in range(0, len(corners), 3):
            yield node, material, [points[i] for i in corners[t:t + 3]]


def components(m):
    """Các khối rời của từng node, chỉ kể vật liệu một mặt. Khối nối qua cạnh chung chứ không
    qua đỉnh; cạnh có hơn hai mặt (ván ghép sát nhau) thì ghép từng đôi gần cùng hướng nhất."""
    nodes = {}
    for node, material, corners in triangles(m):
        if not material.get("doubleSided"):
            nodes.setdefault(node, []).append([tuple(round(v, 5) for v in p) for p in corners])
    for node, faces in nodes.items():
        parent = list(range(len(faces)))

        def root(i):
            while parent[i] != i:
                parent[i] = i = parent[parent[i]]
            return i

        def normal(i):
            a, b, c = faces[i]
            return mesh.unit(cross(sub(b, a), sub(c, a)))
        shared = {}
        for i, (a, b, c) in enumerate(faces):
            for edge in ((a, b), (b, c), (c, a)):
                shared.setdefault(frozenset(edge), []).append(i)
        for touching in shared.values():
            pairs = [touching] if len(touching) == 2 else sorted(
                combinations(touching, 2), key=lambda two: -dot(normal(two[0]), normal(two[1])))
            free = set(touching)
            for i, j in pairs if len(touching) > 1 else ():
                if i in free and j in free:
                    free -= {i, j}
                    parent[root(j)] = root(i)
        pieces = {}
        for i, face in enumerate(faces):
            pieces.setdefault(root(i), []).append(face)
        for piece in pieces.values():
            yield node, piece


def edges_of(piece):
    return Counter(edge for a, b, c in piece for edge in ((a, b), (b, c), (c, a)))


def is_closed(edges):
    return all(edges[q, p] == n for (p, q), n in edges.items())


def volume_of(piece):
    """Thể tích có dấu, tính quanh trọng tâm các đỉnh; âm là khối bị lộn trái."""
    corners = [p for face in piece for p in face]
    middle = tuple(sum(axis) / len(corners) for axis in zip(*corners))
    return sum(dot(sub(a, middle), cross(sub(b, middle), sub(c, middle)))
               for a, b, c in piece) / 6


class MeshTest(unittest.TestCase):
    """Các khối cơ bản: kín, hướng ra ngoài, normal đúng."""

    def solids(self):
        circle = [(0.3 * math.cos(a * math.pi / 8), 0.3 * math.sin(a * math.pi / 8))
                  for a in range(16)]
        return {
            "hop": mesh.box((0, 1), (0, 2), (0, 3)),
            "hop_vat": mesh.box((0, 1), (0, 2), (0, 3), 0.1),
            "tron_xoay": mesh.lathe([(0, 0), (1, 0), (1, 1), (0, 2)], 16),
            "ong": mesh.tube([(0, 0, 0), (0, 1, 0), (1, 2, 0), (1, 2, 1)], 0.1, 8),
            "ong_kin": mesh.tube([(math.cos(a), 0, math.sin(a)) for a in
                                  (i * math.pi / 8 for i in range(16))], 0.1, 8, loop=True),
            "dun": mesh.extrude(circle, 0, 0.5, 0.05),
        }

    def test_solids_are_closed_and_face_outward(self):
        for name, shape in self.solids().items():
            with self.subTest(name):
                key = lambda p: tuple(round(c, 6) for c in p)
                edges, volume = Counter(), 0
                for a, b, c in shape.triangles():
                    volume += dot(a, cross(b, c)) / 6
                    for p, q in ((a, b), (b, c), (c, a)):
                        edges[key(p), key(q)] += 1
                self.assertGreater(volume, 0)
                self.assertTrue(all(edges[q, p] == n == 1 for (p, q), n in edges.items()))

    def test_box_volume(self):
        volume = sum(dot(a, cross(b, c)) / 6
                     for a, b, c in mesh.box((0, 1), (0, 2), (0, 3)).triangles())
        self.assertAlmostEqual(volume, 6)

    def test_hard_edges_stay_hard_and_round_sides_are_smooth(self):
        out = mesh.Mesh()
        out.add("hop", props.THEP, mesh.box((0, 1), (0, 1), (0, 1)))
        out.add("tru", props.THEP, mesh.lathe([(1, 0), (1, 1)], 24))
        for normal in out.parts["hop"].surfaces[props.THEP].normals:
            self.assertAlmostEqual(max(map(abs, normal)), 1)
        tru = out.parts["tru"].surfaces[props.THEP]
        for point, normal in zip(tru.points, tru.normals):
            self.assertGreater(dot((point[0], 0, point[2]), normal), 0.999)

    def test_ear_clipping_handles_a_hollow_outline(self):
        shape = [(0, 0), (4, 0), (4, 3), (2, 1), (0, 3)]
        area = 0
        for a, b, c in mesh.triangulate(shape):
            (ax, ay), (bx, by), (cx, cy) = shape[a], shape[b], shape[c]
            piece = ((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) / 2
            self.assertGreater(piece, 0)
            area += piece
        self.assertAlmostEqual(area, 8)

    def test_glb_writer_is_repeatable(self):
        self.assertEqual(glb.write("ghe_go", props.ghe_go()), glb.write("ghe_go", props.ghe_go()))
        self.assertEqual(glb.write("ghe_go", props.ghe_go()),
                         (build.MODELS / "ghe_go.glb").read_bytes())


class ModelTest(unittest.TestCase):
    """Soát các file .glb đã commit."""

    def test_every_prop_has_a_file_and_a_size(self):
        self.assertEqual(set(props.ALL), set(SIZES))
        self.assertEqual({p.stem for p in build.MODELS.glob("*.glb")} - build.OTHERS, set(props.ALL))

    def test_containers_follow_gltf(self):
        for name in props.ALL:
            with self.subTest(name):
                m = model(name)
                views, accessors = m.json["bufferViews"], m.json["accessors"]
                self.assertEqual(m.json["asset"]["version"], "2.0")
                self.assertLessEqual(set(m.json.get("extensionsUsed", ())),
                                     {"KHR_materials_emissive_strength"})
                end = 0
                for view in views:
                    self.assertEqual(view["byteOffset"] % 4, 0)
                    self.assertGreaterEqual(view["byteOffset"], end)
                    end = view["byteOffset"] + view["byteLength"]
                self.assertLessEqual(end, m.json["buffers"][0]["byteLength"])
                for image in m.json.get("images", ()):
                    self.assertEqual(image["mimeType"], "image/png")
                    self.assertNotIn("target", views[image["bufferView"]])
                    data = m.view(image["bufferView"])
                    self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                    for side in struct.unpack(">II", data[16:24]):
                        self.assertEqual(side & (side - 1), 0, "cạnh ảnh phải là lũy thừa của 2")
                indices = {p["indices"] for _, _, p in m.surfaces()}
                for i, accessor in enumerate(accessors):
                    self.assertEqual(views[accessor["bufferView"]]["target"],
                                     34963 if i in indices else 34962)
                    values = m.read(i)
                    self.assertEqual(len(values), accessor["count"])
                    if "min" in accessor:
                        self.assertEqual([min(v) for v in zip(*values)], accessor["min"])
                        self.assertEqual([max(v) for v in zip(*values)], accessor["max"])

    def test_geometry(self):
        for name in props.ALL:
            with self.subTest(name):
                m = model(name)
                self.assertLess(m.triangles(), 18000 if name in FACADES else 15000)
                for part, _, primitive in m.surfaces():
                    attributes = primitive["attributes"]
                    self.assertIn("min", m.json["accessors"][attributes["POSITION"]])
                    points, normals = m.read(attributes["POSITION"]), m.read(attributes["NORMAL"])
                    self.assertEqual(len(points), len(normals))
                    self.assertEqual(len(points), len(m.read(attributes["TEXCOORD_0"])))
                    self.assertLess(max(abs(dot(n, n) - 1) for n in normals), 1e-4)
                    corners = [i for i, in m.read(primitive["indices"])]
                    self.assertEqual(len(corners) % 3, 0)
                    self.assertEqual(set(corners), set(range(len(points))))
                    for t in range(0, len(corners), 3):
                        a, b, c = corners[t:t + 3]
                        face = cross(sub(points[b], points[a]), sub(points[c], points[a]))
                        area = math.sqrt(dot(face, face)) / 2
                        self.assertGreater(area, 1e-9, f"{part}: tam giác suy biến")
                        for i in (a, b, c):
                            self.assertGreater(dot(face, normals[i]), 0, f"{part}: normal ngược")

    def test_nothing_is_inside_out(self):
        inner = Counter()
        for name in props.ALL:
            for node, piece in components(model(name)):
                with self.subTest(name, node=node):
                    edges = edges_of(piece)
                    # hai mặt chung cạnh phải đi ngược chiều nhau trên cạnh đó
                    self.assertTrue(all(n - edges[q, p] < 2 for (p, q), n in edges.items()),
                                    "có tam giác ngược chiều hàng xóm")
                    volume = volume_of(piece)
                    if is_closed(edges):
                        # gần 0 là hai nắp trùng nhau ở chỗ nối thân bút, nằm khuất bên trong
                        self.assertGreater(volume, -1e-10, "khối lộn trái")
                    elif abs(volume) < 1e-9:                # tấm phẳng: ngửa lên hoặc ra trước
                        facing = [sum(axis) for axis in zip(*(cross(sub(b, a), sub(c, a))
                                                              for a, b, c in piece))]
                        self.assertGreater(facing[1] + facing[2], 0, "tấm phẳng quay lưng")
                    elif volume < 0:
                        inner[name, node] += 1
        # vỏ hở cũng phải dương, trừ lòng hai cái bát
        self.assertEqual(inner, {("mam_com", "bat_1"): 1, ("mam_com", "bat_2"): 1, ("mam_mot_bat", "bat_1"): 1})

    def test_raincoats_show_no_back_face(self):
        """Hai mặt vải trùng hay xuyên nhau thì lộ mặt trong: preview tô hồng tím chỗ đó. Nhìn từ sáu phía."""
        self.assertEqual([self.pink(build.MODELS / f"{name}.glb", turn) for name in ("ghe_ao_mua", "ao_mua_ngoi")
                          for turn in range(0, 360, 60)], [0] * 12)

    def pink(self, path, turn):
        image = preview.render(path, 120, 120, turn, 20, fine=1)
        return sum(r > 100 and r > 1.5 * g and b > 1.5 * g for r, g, b in zip(*(image[k::3] for k in range(3))))

    def test_static_props_have_no_edge_the_unwrap_would_drop(self):
        # importer_mesh.cpp (4.8) bỏ hẳn tam giác có cạnh bình phương dưới 1,19e-7, tức 0,345 mm
        for name in props.ALL:
            if build.light_baking(name) == build.STATIC_LIGHTMAPS:
                with self.subTest(name):
                    shortest = min(math.dist(c[k], c[k - 1])
                                   for _, _, c in triangles(model(name)) for k in range(3))
                    self.assertGreater(shortest, 0.0004)

    def test_fronts_face_plus_z(self):
        def z_of(name, node, keep=lambda p: True, material=None):
            found = [p[2] for _, made, corners in triangles(model(name), node) for p in corners
                     if keep(p) and material in (None, made["name"])]
            self.assertTrue(found, name)
            return min(found), max(found)
        for name in ("ghe_go", "ghe_phu_khan"):             # lưng ghế
            self.assertLess(z_of(name, "than", lambda p: p[1] > 0.6)[1], -0.15)
        self.assertGreater(z_of("tivi", "man_hinh")[0], 0.15)
        self.assertGreater(z_of("ban_truc", "than", material="dong")[0], 0.25)      # núm ngăn kéo
        self.assertGreater(z_of("dep", "than", lambda p: p[1] > 0.045)[0], -0.02)   # quai ở nửa mũi
        self.assertGreater(z_of("canh_cua", "than", material="dong")[0], 0.02)      # ổ khóa
        self.assertGreater(z_of("mam_com", "bat_1", material="com")[0], 0)
        self.assertLess(z_of("mam_com", "bat_2", material="com")[1], 0)
        for name, node, made in (("tivi", "man_hinh", "kinh_man_hinh"),
                                 ("di_anh_thang", "than", "anh"), ("di_anh_liec", "than", "anh")):
            found = [cross(sub(b, a), sub(c, a))[2]
                     for _, material, (a, b, c) in triangles(model(name), node)
                     if material["name"] == made]
            self.assertTrue(found, f"{name}: không còn vật liệu {made}")
            self.assertGreater(min(found), 0, name)

    def test_materials(self):
        for name in props.ALL:
            with self.subTest(name):
                m = model(name)
                names = [material["name"] for material in m.json["materials"]]
                self.assertEqual(len(names), len(set(names)))
                for material in m.json["materials"]:
                    pbr = material["pbrMetallicRoughness"]
                    self.assertEqual(len(pbr["baseColorFactor"]), 4)
                    for value in (*pbr["baseColorFactor"], pbr["metallicFactor"],
                                  pbr["roughnessFactor"], *material.get("emissiveFactor", ())):
                        self.assertTrue(0 <= value <= 1)
                # đuôi tên mà bộ nhập của Godot hiểu thành lệnh
                magic = re.compile(r"[-_$](alpha|vcol|noimp|col\w*|convcol\w*|rigid|navmesh|occ\w*|"
                                   r"vehicle|wheel|loop|cycle)[\d_]*$", re.I)
                for label in names + [node["name"] for node in m.json["nodes"]]:
                    self.assertIsNone(magic.search(label), label)

    def test_sizes_and_origins(self):
        for name in props.ALL:
            with self.subTest(name):
                m = model(name)
                box = bounds(m.points())
                for (low, high), (least, most) in zip(box, SIZES[name]):
                    self.assertTrue(least - 1e-4 <= high - low <= most + 1e-4,
                                    f"{high - low:.3f} ngoài {least}..{most}")
                x, y, z = box
                if name == "quat_tran":
                    self.assertAlmostEqual(y[1], 0, 4)
                else:
                    # dây chăng trên đầu, quần áo treo trên dây: gốc vẫn ở mặt nền
                    base = {"canh_cua": 0.008, "day_dien": 3.10, "do_phoi": 0.418, "ao_dai": 0.408,
                            "dau_tay_bon": 2.020, "lua_mieu": 1.099, "lua_mieu_xanh": 1.004}.get(name, 0)     # lửa: gốc của miếu; tay: gốc của bồn
                    self.assertAlmostEqual(y[0], base, delta=0.003)
                if name == "canh_cua":                          # gốc ở bản lề
                    self.assertAlmostEqual(x[0], 0, 2)
                    continue
                if name != "quat_tran":                         # ba cánh nên không cân
                    # chuồng cọp có lá cây thò ra một bên
                    self.assertLess(abs(x[0] + x[1]), {"chuong_cop": 0.04, "do_phoi": 0.1, "vung_nuoc": 0.5,
                                                            # gốc ở giữa bồn, tán ngả ra; bước chân lẻ
                                                            "cay_bang": 2.4, "dau_tay_bon": 0.81, "dau_chan_uot": 0.03}.get(name, 0.007))
                if name in WALL_MOUNTED:
                    self.assertAlmostEqual(z[0], 0, 3)
                elif name != "quat_tran":
                    # lưng ghế và khăn phủ ngả ra sau; vải rủ qua mép bàn máy khâu; món khác cân quanh gốc
                    back = {"ghe_go": -0.094, "ghe_phu_khan": -0.079, "tivi": 0.0145, "tivi_nhieu": 0.0145, "tivi_hanh_lang": 0.0145,
                            "ghe_be": -0.033, "mieu": 0.010, "lua_mieu": 0.43, "lua_mieu_xanh": 0.43, "cay_bang": 1.882,
                            "dau_tay_bon": 0.799, "ao_mua_ngoi": 0.239, "bong_nguoi": 0.455,
                            "ma_no_canh": 0.013, "may_khau": 0.0225, "xe_may": -0.091, "xe_may_phu_bat": -0.081,
                            # cần đèn vươn ra trước, thang tựa, thanh chắn đặt trước rào
                            "cot_den": 0.965, "bon_nuoc": 0.052, "rao_cong_truong": 0.932, "vung_nuoc": 0.112,
                            "ao_dai": -0.005,
                            # ổ khoá cổng nhô ra trước
                            **{f"cong_xep_{w}": 0.012 for w in (140, 200, 240)}}.get(name, 0)
                    self.assertLess(abs(z[0] + z[1] - back), 0.007)

    def test_named_parts(self):
        for name, wanted in PARTS.items():
            nodes = {node["name"] for node in model(name).json["nodes"]}
            self.assertLessEqual(wanted | (set() if name.startswith("cong_xep") else {"than"}), nodes, name)
        for name, part in (("ban_tho", "den_do"), ("den_ong", "ong_sang"),
                           ("ban_truc", "bong_den")):
            m = model(name)
            lit = [m.json["materials"][p["material"]] for node, _,
                   p in m.surfaces() if node == part]
            self.assertTrue(any(any(material.get("emissiveFactor", (0,))) for material in lit))
        candles = model("ban_tho").points("den_do")            # chỉ có hai cây đèn, không lẫn nhang
        self.assertTrue(all(0.12 < abs(x) < 0.15 for x, _, _ in candles))

    def test_motorbikes_stay_cheap(self):
        for name in ("xe_may", "xe_may_phu_bat"):
            self.assertLess(model(name).triangles(), 12000, name)

    def test_folding_gate_shrinks_towards_its_hinge(self):
        # area_gate.gd thu node "la" theo X: gốc của nó phải ở mép -X, ngay trong khung
        for width in (140, 200, 240):
            m = model(f"cong_xep_{width}")
            node = next(n for n in m.json["nodes"] if n["name"] == "la")
            low, high = bounds(m.points("la"))[0]
            self.assertAlmostEqual(node["translation"][0], low, delta=0.012)
            self.assertGreater(high - low, width / 100 * 0.9)

    def test_doors_fit_the_opening(self):
        for name in ("cua_go", "khung_cua"):
            x, y, _ = bounds(model(name).points())
            self.assertLessEqual(x[1] - x[0], layout.DOOR_WIDTH + 1e-4)
            self.assertLessEqual(y[1], layout.DOOR_HEIGHT + 1e-4)
        z = bounds(model("khung_cua").points())[2]
        self.assertGreater(z[1] - z[0], layout.WALL)        # nhô ra hai mặt tường
        leaf = bounds(model("canh_cua").points())
        self.assertLess(leaf[0][1], layout.DOOR_WIDTH - 0.08)

    def test_fan_blades_turn_around_their_own_node(self):
        m = model("quat_tran")
        node = next(n for n in m.json["nodes"] if n["name"] == "canh")
        self.assertEqual((node["translation"][0], node["translation"][2]), (0, 0))
        reach = [math.hypot(p[0], p[2]) for p in m.points("canh")]
        for turn in (0, 1, 2):                              # ba cánh dài bằng nhau
            angle = turn * math.tau / 3
            side = max(p[0] * math.cos(angle) + p[2] * math.sin(angle) for p in m.points("canh"))
            self.assertAlmostEqual(side, max(reach), 2)

    def test_screen_uv_covers_the_picture_upright(self):
        for name in ("tivi", "tivi_nhieu", "tivi_hanh_lang"):
            m = model(name)
            for node, _, primitive in m.surfaces():
                if node == "man_hinh":
                    points = m.read(primitive["attributes"]["POSITION"])
                    uvs = m.read(primitive["attributes"]["TEXCOORD_0"])
                    glass = m.json["materials"][primitive["material"]]
            self.assertEqual([tuple(round(v, 3) for v in side) for side in bounds(uvs)], [(0, 1)] * 2)
            left = min(range(len(uvs)), key=lambda i: uvs[i][0] + uvs[i][1])
            right = max(range(len(uvs)), key=lambda i: uvs[i][0] + uvs[i][1])
            self.assertLess(points[left][0], points[right][0])
            self.assertGreater(points[left][1], points[right][1])
            # đang bật thì chính tấm ảnh tự sáng
            self.assertEqual("emissiveTexture" in glass, name != "tivi")

    def test_shrine_flames_sit_on_their_wicks(self):
        wick = yard.WICK_Y
        for name in ("lua_mieu", "lua_mieu_xanh"):
            points = model(name).points()
            for side in (-1, 1):
                own = [p for p in points if p[0] * side > 0]
                x, y, z = bounds(own)
                self.assertTrue(x[0] < side * yard.CANDLE_X < x[1] and z[0] < yard.CANDLE_Z < z[1])
                self.assertTrue(y[0] < wick < y[1], name)
                up, down = y[1] - wick, wick - y[0]                 # lửa thường lên, lửa lạ chúc xuống
                self.assertGreater(up / down if name == "lua_mieu" else down / up, 4)
        candles = [p for p in model("mieu").points() if abs(p[1] - wick) < 1e-4 and p[2] > 0.2]
        self.assertEqual({round(abs(p[0]) - yard.CANDLE_X, 2) for p in candles}, {0})

    def test_tv_noise_can_be_shifted_anywhere(self):
        """tv_screen.gd dời ảnh nhiễu ngẫu nhiên: ảnh phải sáng đều và lặp liền mạch, không có góc tối."""
        def rows(name):
            m = model(name)
            (primitive,) = [p for node, _, p in m.surfaces() if node == "man_hinh"]
            glass = m.json["materials"][primitive["material"]]
            source = m.json["textures"][glass["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]
            width, height, image = preview.unpack(m.view(m.json["images"][source]["bufferView"]))
            return [[sum(image[j][i]) / 3 for i in range(width)] for j in range(height)]
        mean = lambda values: sum(values) / len(values)

        def patches(image):                                     # độ sáng trung bình của 8 x 8 ô
            size = len(image) // 8
            return [[mean([v for row in image[b * size:(b + 1) * size] for v in row[a * size:(a + 1) * size]])
                     for a in range(8)] for b in range(8)]
        noise = patches(rows("tivi_nhieu"))
        flat = [v for row in noise for v in row]
        self.assertLess(max(flat) / min(flat), 1.35)
        corners = mean([noise[j][i] for j in (0, 7) for i in (0, 7)])
        self.assertAlmostEqual(corners / mean([noise[j][i] for j in (3, 4) for i in (3, 4)]), 1, delta=0.12)
        # chỗ nối hai mép không lệch hơn hai cột, hai dòng quét kề nhau ở giữa ảnh
        image = rows("tivi_nhieu")
        for lines in (image, list(zip(*image))):
            step = lambda a, b: mean([abs(p - q) for p, q in zip(lines[a], lines[b])])
            inside = [step(k, k + 1) for k in range(1, len(lines) - 2, 2)]
            self.assertLess(step(-1, 0), 1.25 * max(inside))
        still = patches(rows("tivi_hanh_lang"))                 # ảnh đứng yên thì vẫn có góc tối
        self.assertLess(still[7][0], 0.8 * still[7][3])

    def test_two_portraits_differ_only_in_the_picture(self):
        a, b = model("di_anh_thang"), model("di_anh_liec")
        self.assertEqual(a.points(), b.points())
        pictures = [m.view(m.json["images"][0]["bufferView"]) for m in (a, b)]
        # chỉ vùng hai mắt đổi, và đổi rõ
        size, rows = struct.unpack(">I", pictures[0][16:20])[0], []
        for data in pictures:
            at, packed = 8, b""
            while at < len(data):
                length, kind = struct.unpack(">I4s", data[at:at + 8])
                packed += data[at + 8:at + 8 + length] if kind == b"IDAT" else b""
                at += 12 + length
            raw, line, image = zlib.decompress(packed), bytes(size), []
            for start in range(0, len(raw), size + 1):      # bộ lọc Up, ảnh xám
                self.assertEqual(raw[start], 2)
                line = bytes((p + q) & 255 for p, q in zip(line, raw[start + 1:start + 1 + size]))
                image.append(line)
            rows.append(image)
        moved = [(x, y, abs(p - q)) for y, (one, two) in enumerate(zip(*rows))
                 for x, (p, q) in enumerate(zip(one, two)) if p != q]
        self.assertTrue(all(0.38 < y / size < 0.54 and 0.17 < x / size < 0.83 for x, y, _ in moved))
        self.assertGreater(sum(d > 80 for _, _, d in moved), 1500)


class BuildTest(unittest.TestCase):
    def test_every_source_is_hashed(self):
        hashed = {(build.HERE / name).resolve() for name in build.SOURCES}
        used = set()
        for path in hashed:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.ImportFrom) and node.level:
                    folder = path.parents[node.level - 1].joinpath(*(node.module or "").split("."))
                    names = [folder / alias.name for alias in node.names]
                    used |= {p.with_suffix(".py") for p in (folder, *names)
                             if p.with_suffix(".py").is_file()}
        only_uid = ROOT / "tools" / "assetgen" / "build.py"    # test_import_settings lo phần này
        only_speed = ROOT / "tools" / "workers.py"             # số tiến trình, không đổi kết quả
        self.assertEqual(used - hashed, {only_uid, only_speed})

    def test_files_match_their_script(self):
        self.assertEqual(build.problems(), [])

    def test_files_are_small(self):
        for name in props.ALL:
            self.assertLess((build.MODELS / f"{name}.glb").stat().st_size, 1.5e6, name)

    def test_import_settings(self):
        ids = set()
        for name in props.ALL:
            text = (build.MODELS / f"{name}.glb.import").read_text(encoding="utf-8")
            # Godot ghi lại file .import khi nhập: đủ mọi dòng script viết là được,
            # thứ tự khác hay thêm dòng thì không sao.
            self.assertLessEqual(set(build.scene_import(name).splitlines()),
                                 set(text.splitlines()), name)
            ids.add(re.search(r'uid="(.+)"', text).group(1))
        self.assertEqual(len(ids), len(props.ALL))
        for name in ("dep", "di_anh_thang", "di_anh_liec", "quat_tran"):
            self.assertEqual(build.light_baking(name), 3)


if __name__ == "__main__":
    unittest.main()
