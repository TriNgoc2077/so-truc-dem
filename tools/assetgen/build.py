"""Sinh assets/textures và assets/audio. Chạy: python3 -m tools.assetgen.build

`--check` sinh lại tất cả trong bộ nhớ và so với file đang có, không ghi gì.
Cả hai mất hơn một phút. manifest.json giữ mã băm của script sinh và của từng file,
để bộ test biết ngay khi có một bên đổi mà bên kia chưa.
"""
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import audio, textures

ROOT = Path(__file__).resolve().parents[2]
TEXTURES = ROOT / "assets" / "textures"
AUDIO = ROOT / "assets" / "audio"
HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.json"
SOURCES = ("audio.py", "build.py", "textures.py")
STAIN_SIZE = 512                        # vết loang rất mờ nhòe, không cần nét hơn


def texture_files(name, size=textures.SIZE):
    """{tên file: nội dung} của một bề mặt: màu, normal và độ nhám (một kênh)."""
    red, green, blue, height, rough = getattr(textures, name)(size)
    normal = textures.normal_map(height, size, textures.METRES[name])
    return {
        f"{name}_mau.png": textures.png(size, size, 3, textures.to_bytes(red, green, blue)),
        f"{name}_normal.png": textures.png(size, size, 3, normal),
        f"{name}_nham.png": textures.png(size, size, 1, textures.to_bytes(rough)),
    }


def make(job):
    """Một việc, chạy trong tiến trình riêng. Trả {đường dẫn: nội dung}."""
    kind, name = job
    if kind == "sound":
        return {f"assets/audio/{name}.wav": audio.render(name)}
    if name == "loang":
        image = textures.png(STAIN_SIZE, STAIN_SIZE, 4,
                             textures.to_bytes(*textures.loang(STAIN_SIZE)))
        return {"assets/textures/loang.png": image}
    return {f"assets/textures/{file}": data for file, data in texture_files(name).items()}


def generate():
    jobs = [("texture", name) for name in (*textures.METRES, "loang")]
    jobs += [("sound", name) for name in (*audio.LOOPS, *audio.SHOTS)]
    files = {}
    with ProcessPoolExecutor() as pool:
        for made in pool.map(make, jobs):
            files |= made
    return dict(sorted(files.items()))


# --- File .import -------------------------------------------------------------------
# Godot tự sinh các file này, nhưng mặc định là ảnh 2D: không mipmap, sàn sẽ lấp lánh.
# Chế độ tự nhận ra ảnh 3D chỉ chạy trong trình soạn thảo, không chạy với `--import`
# rồi mở game. Tham số theo resource_importer_texture.cpp và _wav.cpp của 4.8.

def text(value):
    if isinstance(value, bool):
        return str(value).lower()
    return json.dumps(value)


def uid(path):
    """Mã cố định theo đường dẫn, viết bằng bảng chữ của Godot (a-y, 0-8)."""
    number = int.from_bytes(hashlib.sha256(path.encode()).digest()[:8], "big") >> 1
    letters = "abcdefghijklmnopqrstuvwxy012345678"
    out = ""
    while number:
        number, digit = divmod(number, len(letters))
        out = letters[digit] + out
    return "uid://" + out


def import_file(path, importer, kind, extension, params, variant="", meta=()):
    res = f"res://{path}"
    name = f"{path.rsplit('/', 1)[-1]}-{hashlib.md5(res.encode()).hexdigest()}"
    target = f"res://.godot/imported/{name}{'.' + variant if variant else ''}.{extension}"
    return "\n".join([
        "[remap]", "", f'importer="{importer}"', f'type="{kind}"', f'uid="{uid(res)}"',
        f'path{"." + variant if variant else ""}="{target}"', *meta, "",
        "[deps]", "", f'source_file="{res}"', f'dest_files=["{target}"]', "",
        "[params]", "", *(f"{key}={text(value)}" for key, value in params.items()), ""])


def texture_import(path):
    stem = path.rsplit("/", 1)[-1].removesuffix(".png")
    colour = stem == "loang" or stem.endswith("_mau")
    rough = stem.endswith("_nham")
    source = f"res://{path.replace('_nham', '_normal')}" if rough else ""
    params = {
        "compress/mode": 2,                                 # nén trong VRAM
        "compress/high_quality": colour,                    # BC7: chuyển màu không bị vỡ ô
        "compress/high_quality_mode": 0,
        "compress/lossy_quality": 0.7,
        "compress/uastc_level": 0,
        "compress/rdo_quality_loss": 0.0,
        "compress/hdr_compression": 1,
        "compress/normal_map": 1 if stem.endswith("_normal") else 2,
        "compress/channel_pack": 0,
        "mipmaps/generate": True,
        "mipmaps/limit": -1,
        "mipmaps/preserve_alpha_test_coverage": False,
        "mipmaps/alpha_test_threshold": 0.5,
        "roughness/mode": 2 if rough else 1,                # kênh đỏ, nhám thêm theo normal
        "roughness/src_normal": source,
        "process/channel_remap/red": 0,
        "process/channel_remap/green": 1,
        "process/channel_remap/blue": 2,
        "process/channel_remap/alpha": 3,
        "process/fix_alpha_border": False,
        "process/premult_alpha": False,
        "process/normal_map_invert_y": False,
        "process/hdr_as_srgb": False,
        "process/hdr_clamp_exposure": False,
        "process/size_limit": 0,
        "detect_3d/compress_to": 0,
    }
    meta = ('metadata={', '"imported_formats": ["s3tc_bptc"],', '"vram_texture": true', '}')
    return import_file(path, "texture", "CompressedTexture2D", "ctex", params,
                       "bptc" if colour else "s3tc", meta)


def sound_import(path):
    params = {
        "force/8_bit": False, "force/mono": False, "force/max_rate": False,
        "force/max_rate_hz": 44100, "edit/trim": False, "edit/normalize": False,
        "edit/loop_mode": 0,                                # đọc điểm lặp trong WAV
        "edit/loop_begin": 0, "edit/loop_end": -1,
        "compress/mode": 0,                                 # PCM, giữ nguyên chỗ nối vòng
    }
    return import_file(path, "wav", "AudioStreamWAV", "sample", params)


# --- Ghi và soát --------------------------------------------------------------------

def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    return {name: digest((HERE / name).read_bytes()) for name in SOURCES}


def problems():
    """So script và các file với manifest, không sinh lại gì."""
    saved = json.loads(MANIFEST.read_text(encoding="utf-8"))
    found = [f"{name} đã đổi, cần chạy lại tools.assetgen.build"
             for name, code in sources().items() if saved["sources"].get(name) != code]
    present = {p.relative_to(ROOT).as_posix(): p
               for folder, end in ((TEXTURES, "*.png"), (AUDIO, "*.wav"))
               for p in folder.glob(end)}
    for path in sorted(present.keys() | saved["files"].keys()):
        if path not in present:
            found.append(f"thiếu {path}")
        elif saved["files"].get(path) != digest(present[path].read_bytes()):
            found.append(f"{path} khác manifest")
    return found


def main(arguments=()):
    files = generate()
    if "--check" in arguments:
        wrong = problems() + [f"{path} khác bản sinh lại" for path, data in files.items()
                              if not (ROOT / path).is_file() or (ROOT / path).read_bytes() != data]
        print("\n".join(wrong) or f"ĐẠT: {len(files)} file đúng với script sinh")
        return 1 if wrong else 0
    for folder in (TEXTURES, AUDIO):
        folder.mkdir(parents=True, exist_ok=True)
    for path, data in files.items():
        (ROOT / path).write_bytes(data)
        settings = texture_import(path) if path.endswith(".png") else sound_import(path)
        (ROOT / f"{path}.import").write_text(settings, encoding="utf-8", newline="\n")
        print(f"{len(data) / 1024:7.0f} KB  {path}")
    saved = {"sources": sources(), "files": {path: digest(data) for path, data in files.items()}}
    MANIFEST.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"Tổng {sum(map(len, files.values())) / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
