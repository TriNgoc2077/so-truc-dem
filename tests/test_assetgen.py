"""Kiểm tra bề mặt và âm thanh tự sinh. So toàn bộ file với script sinh (hơn một phút):
python3 -m tools.assetgen.build --check
"""
import math
import re
import struct
import unittest
import zlib
from array import array
from pathlib import Path

from tools.assetgen import audio, build, textures
from tools.check import project_check

ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "assets" / "materials"


def png_columns(data, columns):
    """(rộng, cao, số kênh, {cột: các hàng}) của PNG ghi bằng bộ lọc Up."""
    width, height, depth, kind = struct.unpack(">IIBB", data[16:26])
    assert depth == 8
    channels = {0: 1, 2: 3, 6: 4}[kind]
    at, packed = 8, b""
    while at < len(data):
        size, name = struct.unpack(">I4s", data[at:at + 8])
        if name == b"IDAT":
            packed += data[at + 8:at + 8 + size]
        at += 12 + size
    raw = zlib.decompress(packed)
    stride = width * channels + 1
    assert set(raw[::stride]) == {2}
    out = {}
    for x in columns:
        lines = []
        for c in range(channels):
            total, values = 0, []
            for delta in raw[1 + x % width * channels + c::stride]:
                total = (total + delta) & 255
                values.append(total)
            lines.append(values)
        out[x] = [v for line in lines for v in line]
    return width, height, channels, out


def png_rows(data, width, height, channels):
    """Mọi hàng, chỉ dùng cho ảnh nhỏ."""
    columns = png_columns(data, range(width))[3]
    return {y: [columns[x][c * height + y] for x in range(width) for c in range(channels)]
            for y in range(height)}


def gap(a, b):
    return sum(abs(p - q) for p, q in zip(a, b)) / len(a)


def places(size, shift=0, joint=False):
    """Các cặp hàng liền nhau làm chuẩn: ngay cạnh hai mép; hoặc, khi mép ảnh nằm đúng
    trên một mạch gạch hay khe ván, bảy mạch giống hệt nó ở bên trong."""
    if joint:
        return [(size * k // 8 - 1, size * k // 8) for k in range(1, 8)]
    return [(shift, shift + 1), (shift + size - 2, shift + size - 1)]


def seam_ok(lines, size, shift=0, joint=False):
    """Bước nhảy qua mép không lớn hơn hẳn các bước nhảy làm chuẩn."""
    inside = max(gap(lines[a], lines[b]) for a, b in places(size, shift, joint))
    return gap(lines[shift + size - 1], lines[shift]) <= 1.4 * inside + 1.0


def joint_across(file):
    return file.startswith(("gach_bong", "go_cua"))


def wav_parts(data):
    parts, at = {}, 12
    while at < len(data):
        name, size = struct.unpack("<4sI", data[at:at + 8])
        parts[name] = data[at + 8:at + 8 + size]
        at += 8 + size + size % 2
    return parts


def samples_of(data):
    return array("h", wav_parts(data)[b"data"])


def db(value):
    return 20 * math.log10(max(value, 1e-9) / 32768)


class TextureTest(unittest.TestCase):
    def test_committed_images_wrap_left_to_right(self):
        for path in sorted(build.TEXTURES.glob("*.png")):
            with self.subTest(path.name):
                data = path.read_bytes()
                size = struct.unpack(">I", data[16:20])[0]
                self.assertEqual(struct.unpack(">I", data[20:24])[0], size)
                self.assertEqual(size, build.SOFT.get(path.stem, 1024))
                joint = joint_across(path.name)
                near = {0, size - 1} | {x for pair in places(size, 0, joint) for x in pair}
                lines = png_columns(data, sorted(near))[3]
                self.assertTrue(seam_ok(lines, size, 0, joint))

    def test_seam_check_catches_a_cut(self):
        # cắt một phần ảnh thì hai mép không còn khớp
        for name in ("xi_mang_mau", "xi_mang_normal", "tuong_voi_mau", "sat_son_nham"):
            data = (build.TEXTURES / f"{name}.png").read_bytes()
            columns = sorted({x for pair in places(400, 100) for x in pair})
            self.assertFalse(seam_ok(png_columns(data, columns)[3], 400, 100), name)
        for name, file in (("go_cua", "go_cua_mau.png"), ("sat_son", "sat_son_mau.png")):
            rows = png_rows(build.texture_files(name, 128)[file], 128, 128, 3)
            self.assertFalse(seam_ok(rows, 80, 20), f"{file}: trên dưới")

    def test_small_images_wrap_both_ways_and_repeat_exactly(self):
        size = 128
        for name in textures.METRES:
            with self.subTest(name):
                first = build.texture_files(name, size)
                self.assertEqual(first, build.texture_files(name, size))
                for file, data in first.items():
                    width, height, channels, lines = png_columns(data, range(size))
                    self.assertEqual((width, height), (size, size))
                    self.assertTrue(seam_ok(lines, size, 0, joint_across(file)),
                                    f"{file}: trái phải")
                    self.assertTrue(seam_ok(png_rows(data, size, size, channels), size, 0,
                                            name == "gach_bong"),
                                    f"{file}: trên dưới")

    def test_normal_map_is_opengl(self):
        # một gò tròn: sườn phải nghiêng sang phải (đỏ cao), sườn trên nghiêng lên (lục cao)
        n = 32
        hill = [20 * math.exp(-((x - 16) ** 2 + (y - 16) ** 2) / 40)
                for y in range(n) for x in range(n)]
        image = textures.normal_map(hill, n, 0.1)
        at = lambda x, y: image[(y * n + x) * 3:(y * n + x) * 3 + 3]
        self.assertGreater(at(20, 16)[0], 150)
        self.assertLess(at(12, 16)[0], 105)
        self.assertGreater(at(16, 12)[1], 150)
        self.assertLess(at(16, 20)[1], 105)
        self.assertEqual(tuple(at(16, 16)), (128, 128, 255))

    def test_stain_layer_stays_faint(self):
        # Lớp chi tiết của Godot kéo phẳng normal theo độ đục này.
        self.assertLessEqual(max(textures.loang(64)[3]), 0.5)

    def test_fake_shadow_is_dark_inside_and_gone_at_the_edge(self):
        n = 64
        alpha = textures.bong_gia(n)[3]
        self.assertGreater(alpha[n // 2 * n + n // 2], 0.95)
        edge = [alpha[i] for k in range(n) for i in (k, k * n, k * n + n - 1, (n - 1) * n + k)]
        self.assertEqual(max(edge), 0)


class MaterialTest(unittest.TestCase):
    def test_materials_use_their_maps_at_real_size(self):
        for name, metres in textures.METRES.items():
            with self.subTest(name):
                text = (MATERIALS / f"{name}.tres").read_text(encoding="utf-8")
                parts = project_check.sections(*project_check.mask(text, project_check.CFG_TOKEN))
                ids = {Path(p.attrs["path"]).stem: p.attrs["id"]
                       for p in parts if p.kind == "ext_resource"}
                for prop, kind in (("albedo_texture", "mau"), ("normal_texture", "normal"),
                                   ("roughness_texture", "nham")):
                    self.assertIn(f'{prop} = ExtResource("{ids[f"{name}_{kind}"]}")', text)
                # bằng mặc định của Godot: lưu lại thì dòng này biến mất, vẫn đúng
                for prop, value in (("roughness", "1.0"), ("roughness_texture_channel", "0")):
                    found = re.search(rf"^{prop} = (.+)$", text, re.M)
                    self.assertEqual(found.group(1) if found else value, value, prop)
                for line in ("normal_enabled = true", "uv1_triplanar = true",
                             "uv1_world_triplanar = true",
                             "texture_filter = 5"):
                    self.assertIn(line, text)
                self.assertNotIn("albedo_color", text)
                scale = re.search(r"uv1_scale = Vector3\(([\d.]+), ([\d.]+), ([\d.]+)\)", text)
                x, y, z = map(float, scale.groups())
                self.assertAlmostEqual(x * metres, 1, places=3)
                self.assertEqual(x, z)
                self.assertAlmostEqual(y * metres, 0.5 if name == "go_cua" else 1, places=3)


class AudioTest(unittest.TestCase):
    def files(self):
        return {p.stem: p.read_bytes() for p in sorted(build.AUDIO.glob("*.wav"))}

    def test_all_sounds_present_in_the_right_format(self):
        files = self.files()
        steps = {f"buoc_{k}_{i}" for k in ("gach", "xi_mang") for i in range(1, 5)}
        khu = {"tivi_lap", "mai_lap", "de_lap", "tu_lanh_lap", "noi_lap", "xe_may_qua", "giot_nuoc", "thach_sung", "ton_long"}
        knocks = {"go_cua", "go_dep", "go_tivi", "go_dap"}
        self.assertEqual(set(files), {"thet_dap", "go_kinh", "buoc_tran", "hoi_tho", "rit", "cua_sap", "keng", "chan_tran", "mua_lap", "den_u_lap", "quat_lap", "chup_anh", "cong_keo", "thang_may", "cua_ken_xa", "dong_xa"} | khu | steps | knocks)
        for name, data in files.items():
            self.assertEqual(struct.unpack("<I", data[4:8])[0], len(data) - 8, name)
            self.assertEqual(struct.unpack("<HHIIHH", wav_parts(data)[b"fmt "]),
                             (1, 1, 44100, 88200, 2, 16), name)
        self.assertEqual(len(samples_of(files["mua_lap"])), 20 * 44100 + 1)

    def test_levels(self):
        files = self.files()
        for name, data in files.items():
            samples = samples_of(data)
            peak = db(max(map(abs, samples)))
            if name == "buoc_tran":
                self.assertAlmostEqual(peak, -2, delta=.01)
                self.assertLess(len(samples), .17 * audio.RATE)
            else:
                self.assertLessEqual(peak, -3, name)
            self.assertLess(abs(sum(samples) / len(samples)), 33, name)       # dưới 0,1%
        click = db(max(map(abs, samples_of(files["chup_anh"]))))
        for name in files:
            if name.startswith(("buoc_gach_", "buoc_xi_mang_")):
                self.assertLess(db(max(map(abs, samples_of(files[name])))), click - 6, name)

    def test_three_knocks_and_reply(self):
        for name in ("go_cua", "go_dep", "go_tivi", "go_dap"):
            samples = samples_of(self.files()[name])
            peak = lambda a, b: db(max(map(abs, samples[int(a * audio.RATE):int(b * audio.RATE)])))
            self.assertAlmostEqual(peak(0, 1), -3, delta=0.1)
            for t in (0.04, 0.29, 0.56):
                self.assertGreater(peak(t, t + 0.08), -6)
                self.assertLess(peak(t + 0.2, t + 0.24), -20)
            if name != "go_cua":
                self.assertTrue(-15 < peak(1, 3) < -5)

    def test_loops_close(self):
        for name in audio.LOOPS:
            with self.subTest(name):
                data = self.files()[name]
                samples = samples_of(data)
                loop = struct.unpack("<15I", wav_parts(data)[b"smpl"])
                self.assertEqual(loop[7], 1)
                # Godot phát cả mẫu loop_end rồi nhảy về loop_begin + 1
                self.assertEqual(loop[10:13], (0, 0, len(samples) - 1))
                self.assertEqual(samples[0], samples[-1])
                steps = sorted(abs(b - a) for a, b in zip(samples, samples[1:]))
                usual = steps[int(0.999 * len(steps))]
                self.assertLessEqual(abs(samples[1] - samples[0]), usual)
                self.assertLessEqual(abs(samples[-1] - samples[-2]), usual)
                # độ dốc hai bên điểm nối cũng không gãy
                bend = sorted(abs(c - 2 * b + a) for a, b, c in
                              zip(samples, samples[1:], samples[2:]))
                self.assertLessEqual(abs(samples[1] - 2 * samples[0] + samples[-2]),
                                     bend[int(0.999 * len(bend))])

    def test_short_sounds_end_in_silence(self):
        for name, data in self.files().items():
            if name not in audio.LOOPS:
                self.assertNotIn(b"smpl", wav_parts(data), name)
                samples = samples_of(data)
                self.assertLess(max(map(abs, samples[-200:])), 20, name)
                self.assertLess(abs(samples[0]), 20, name)


class BuildTest(unittest.TestCase):
    def test_files_match_manifest(self):
        self.assertEqual(build.problems(), [])

    def test_committed_sound_matches_generator(self):
        for name in ("buoc_tran", "rit", "hoi_tho", "cua_sap", "buoc_gach_1", "chup_anh", "thang_may", "go_cua", "go_dep", "go_tivi", "go_dap"):
            self.assertEqual((build.AUDIO / f"{name}.wav").read_bytes(), audio.render(name))

    def test_size_in_git(self):
        total = sum(p.stat().st_size for d in (build.TEXTURES, build.AUDIO) for p in d.iterdir())
        self.assertLess(total, 40_000_000)

    def test_import_settings(self):
        # Godot ghi lại file .import khi nhập, nên chỉ soát các dòng có ý nghĩa.
        for path in sorted(build.TEXTURES.glob("*.png")):
            text = Path(f"{path}.import").read_text(encoding="utf-8")
            lines = set(text.splitlines())
            expect = {'importer="texture"', "compress/mode=2", "mipmaps/generate=true",
                      "detect_3d/compress_to=0"}
            kind = path.stem.rsplit("_", 1)[-1]
            expect.add(f"compress/normal_map={1 if kind == 'normal' else 2}")
            if kind == "nham":
                source = path.name.replace("_nham", "_normal")
                expect |= {"roughness/mode=2",
                           f'roughness/src_normal="res://assets/textures/{source}"'}
            self.assertLessEqual(expect, lines, path.name)
        for path in sorted(build.AUDIO.glob("*.wav")):
            lines = Path(f"{path}.import").read_text(encoding="utf-8").splitlines()
            for line in ('importer="wav"', "edit/loop_mode=0", "compress/mode=0", "edit/trim=false",
                         "edit/normalize=false"):
                self.assertIn(line, lines, path.name)


if __name__ == "__main__":
    unittest.main()
