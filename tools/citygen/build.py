"""Sinh thành phố xa và bầu trời. Chạy: python3 -m tools.citygen.build

Ra assets/models/thanh_pho.glb, assets/thanh_pho/cua_so.png, assets/thanh_pho/may_dem.png và các file .import.
`--check` sinh lại trong bộ nhớ và so với file đang có. manifest.json giữ mã băm như ở tools/propgen.
"""
import hashlib
import json
import sys
from pathlib import Path

from ..assetgen import build as textures
from ..propgen import build as models, glb
from . import city, pictures

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = HERE / "manifest.json"
MODEL = f"assets/models/{city.NAME}.glb"
PICTURES = "assets/thanh_pho"
# Kích thước khu nhà lấy từ levelgen/geometry.py chỉ để chừa chỗ (city.KEEP), test riêng soát phần đó.
SOURCES = ("build.py", "city.py", "pictures.py", "../propgen/glb.py", "../propgen/mesh.py",
           "../assetgen/textures.py")


def model_import():
    """Không UV2, không bake, không LOD: nhìn từ đâu cũng xa, LOD tự động sẽ làm sập các cột mảnh."""
    text = models.scene_import(city.NAME, whole=True)
    assert "meshes/light_baking=2" in text
    return text.replace("meshes/light_baking=2", "meshes/light_baking=0").encode()


def picture_import(path):
    """Cửa sổ nén BC7 như các ảnh màu khác. Trời để nguyên, không mipmap: nén khối thì vỡ dải màu tối."""
    text = textures.texture_import(path)
    if path.endswith("may_dem.png"):
        changes = (("compress/mode=2", "compress/mode=0"), ("mipmaps/generate=true", "mipmaps/generate=false"),
                   ('"imported_formats": ["s3tc_bptc"],\n', ""), ('"vram_texture": true', '"vram_texture": false'),
                   ("path.s3tc=", "path="), (".s3tc.ctex", ".ctex"))
    else:
        changes = (("compress/high_quality=false", "compress/high_quality=true"),
                   ("path.s3tc=", "path.bptc="), (".s3tc.ctex", ".bptc.ctex"))
    for old, new in changes:
        assert old in text, old
        text = text.replace(old, new)
    return text.encode()


def generate():
    """{đường dẫn từ gốc dự án: bytes}"""
    made = {MODEL: glb.write(city.NAME, city.build()), MODEL + ".import": model_import()}
    for name in ("cua_so", "may_dem"):
        path = f"{PICTURES}/{name}.png"
        made[path] = getattr(pictures, name)()
        made[path + ".import"] = picture_import(path)
    return made


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    return {name: digest((HERE / name).read_bytes()) for name in SOURCES}


def problems():
    """So script và các file với manifest, không sinh lại gì."""
    saved = json.loads(MANIFEST.read_text(encoding="utf-8"))
    found = [f"{name} đã đổi, cần chạy lại tools.citygen.build"
             for name, code in sources().items() if saved["sources"].get(name) != code]
    for name, code in saved["files"].items():
        path = ROOT / name
        if not path.is_file() or digest(path.read_bytes()) != code:
            found.append(f"{name} khác manifest")
    return found


def main(arguments=()):
    files = generate()
    if "--check" in arguments:
        wrong = problems() + [f"{name} khác bản sinh lại" for name, data in files.items()
                              if not (ROOT / name).is_file() or (ROOT / name).read_bytes() != data]
        print("\n".join(wrong) or f"ĐẠT: {len(files)} file đúng với script sinh")
        return 1 if wrong else 0
    for name, data in files.items():
        (ROOT / name).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / name).write_bytes(data)
        print(f"{len(data) / 1024:7.0f} KB  {name}")
    saved = {"sources": sources(), "files": {name: digest(data) for name, data in files.items()}}
    MANIFEST.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
