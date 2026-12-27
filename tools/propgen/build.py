"""Sinh assets/models/*.glb. Chạy: python3 -m tools.propgen.build

`--check` sinh lại tất cả trong bộ nhớ và so với file đang có, không ghi gì.
manifest.json giữ mã băm của script sinh và của từng file, để bộ test biết ngay khi
một bên đổi mà bên kia chưa. Muốn làm nhanh một món: thêm tên món vào sau lệnh.
"""
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..assetgen.build import uid
from ..workers import workers
from . import glb, props

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets" / "models"
HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.json"
# Mọi file góp phần vào nội dung .glb. textures.py ở bên assetgen cho nhiễu, làm tròn màu
# và cách ghi PNG của các ảnh nhúng. assetgen/build.py chỉ góp uid của file .import, và
# bộ test so thẳng chữ trong file .import.
SOURCES = ("build.py", "common.py", "glb.py", "mesh.py", "pictures.py", "props.py", "street.py",
           "alley.py", "houses.py", "roof.py", "yard.py", "odd.py",
           "dep_tret.py", "dep_t23.py", "dep_t45.py", "dep_ngoai.py", "../assetgen/textures.py")

STATIC_LIGHTMAPS, DYNAMIC = 2, 3
# Không bake: món đổi trạng thái (tầng 2, bảng nút, xe máy, cổng) và quạt đang quay. Các món khác đều có UV2;
# chỗ nào là sai lệch (cửa 304, tivi, mâm, ghế...) thì cảnh đặt gi_mode = 2 cho riêng nó.
UNBAKED = {"bong_gay", "bong_nam", "dep", "di_anh_thang", "di_anh_liec", "quat_tran", "quat_ban", "bang_nut", "xe_may", "xe_may_phu_bat",
           "cong_xep_140", "cong_xep_200", "cong_xep_240",
           "xe_hu_tieu", "ghe_ao_mua", "day_dien", "do_phoi", "ao_dai", "vung_nuoc", "cay_bang", "lua_mieu", "lua_mieu_xanh",
           "bang_nut_sau", "tivi_nhieu", "tivi_hanh_lang", "ghe_be", "dau_chan_uot",
           "dau_tay_bon", "ao_mua_ngoi", "bong_nguoi", "mam_mot_bat", "hop_thu_bao_ve"}
# Lưới do bộ sinh khác giữ (tools/citygen).
OTHERS = {"thanh_pho"}


def make(name):
    return glb.write(name, props.ALL[name]())


def generate(names=None):
    names = names or list(props.ALL)
    with ProcessPoolExecutor(workers()) as pool:
        return dict(zip(names, pool.map(make, names)))


# --- File .import -------------------------------------------------------------------
# Mặc định của Godot không tạo UV2 và tách ảnh trong .glb thành file rời cạnh nó.
# Tham số và thứ tự theo ResourceImporterScene::get_import_options (4.8-stable) rồi tới
# EditorSceneFormatImporterGLTF::get_import_options.

def light_baking(name):
    return DYNAMIC if name in UNBAKED else STATIC_LIGHTMAPS


def scene_import(name, folder="assets/models", texel=0.05, whole=False):
    """`whole`: khung nhà gộp (tools/levelgen/batch.py), khối thẳng nên không cần bớt chi tiết
    theo khoảng cách, và không nén toạ độ để các khối kề nhau không hở."""
    res = f"res://{folder}/{name}.glb"
    target = f"res://.godot/imported/{name}.glb-{hashlib.md5(res.encode()).hexdigest()}.scn"
    return f'''[remap]

importer="scene"
importer_version=1
type="PackedScene"
uid="{uid(res)}"
path="{target}"

[deps]

source_file="{res}"
dest_files=["{target}"]

[params]

nodes/root_type=""
nodes/root_name=""
nodes/root_script=null
mesh_library/use_node_names_as_mesh_names=false
mesh_library/create_categories_from_hierarchy=false
array_mesh/deduplicate_surfaces=true
nodes/apply_root_scale=true
nodes/root_scale=1.0
nodes/import_as_skeleton_bones=false
nodes/use_name_suffixes=true
nodes/use_node_type_suffixes=true
meshes/ensure_tangents=true
meshes/generate_lods={str(not whole).lower()}
meshes/create_shadow_meshes=true
meshes/light_baking={light_baking(name)}
meshes/lightmap_texel_size={texel}
meshes/force_disable_compression={str(whole).lower()}
skins/use_named_skins=true
animation/import=false
animation/fps=30
animation/trimming=false
animation/remove_immutable_tracks=true
animation/import_rest_as_RESET=false
import_script/path=""
materials/extract=0
materials/extract_format=0
materials/extract_path=""
_subresources={{}}
gltf/naming_version=2
gltf/embedded_image_handling=2
gltf/texture_map_mode=1
'''


# --- Ghi và soát --------------------------------------------------------------------

def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    return {name: digest((HERE / name).read_bytes()) for name in SOURCES}


def problems():
    """So script và các file với manifest, không sinh lại gì."""
    saved = json.loads(MANIFEST.read_text(encoding="utf-8"))
    found = [f"{name} đã đổi, cần chạy lại tools.propgen.build"
             for name, code in sources().items() if saved["sources"].get(name) != code]
    present = {path.stem: path for path in MODELS.glob("*.glb") if path.stem not in OTHERS}
    for name in sorted(present.keys() | saved["files"].keys()):
        if name not in present:
            found.append(f"thiếu {name}.glb")
        elif saved["files"].get(name) != digest(present[name].read_bytes()):
            found.append(f"{name}.glb khác manifest")
    return found


def write(name, data):
    (MODELS / f"{name}.glb").write_bytes(data)
    (MODELS / f"{name}.glb.import").write_text(scene_import(name), encoding="utf-8", newline="\n")
    print(f"{len(data) / 1024:7.0f} KB  {name}.glb")


def main(arguments=()):
    if "--check" in arguments:
        wrong = problems()
        for name, data in generate().items():
            path = MODELS / f"{name}.glb"
            if not path.is_file() or path.read_bytes() != data:
                wrong.append(f"{name}.glb khác bản sinh lại")
        print("\n".join(wrong) or f"ĐẠT: {len(props.ALL)} món đúng với script sinh")
        return 1 if wrong else 0
    MODELS.mkdir(parents=True, exist_ok=True)
    files = generate(arguments)
    for name, data in files.items():
        write(name, data)
    if not arguments:                                   # làm lẻ thì manifest cố ý bị lệch
        saved = {"sources": sources(), "files": {n: digest(d) for n, d in files.items()}}
        MANIFEST.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"Tổng {sum(map(len, files.values())) / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
