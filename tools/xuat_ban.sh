#!/usr/bin/env bash
# Xuất bản chơi cho Windows và Linux trên máy Linux, nén thành hai file zip trong build/.
# Làm cùng việc với tools/xuat_ban.ps1. Script không tải lên hay phát hành gì cả.
#
#   tools/xuat_ban.sh             (dùng lệnh godot trong PATH, hoặc đặt GODOT=/đường/dẫn/godot)
#   tools/xuat_ban.sh --ban-thu   (vẫn xuất khi thiếu ảnh đối chiếu hoặc chưa bake; đừng phát hành bản đó)
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
godot=${GODOT:-godot}
ban_thu=0
[[ ${1:-} == --ban-thu ]] && ban_thu=1

# --- Mẫu xuất ---
phien_ban_godot=$("$godot" --version | sed -nE 's/^([0-9.]+\.[a-z]+[0-9]*)\..*/\1/p')
mau="${XDG_DATA_HOME:-$HOME/.local/share}/godot/export_templates/$phien_ban_godot"
for ten in windows_release_x86_64.exe linux_release.x86_64; do
	if [[ ! -s "$mau/$ten" ]]; then
		echo "Thiếu mẫu xuất $mau/$ten"
		echo "Trong Godot: Editor > Manage Export Templates > Download and Install."
		exit 2
	fi
done

# --- Ảnh đối chiếu và ánh sáng đã bake ---
thieu=()
for ten in $(sed -nE 's/.*"slug": "([a-z0-9_]+)".*/\1/p' src/night/reference_photos.gd); do
	[[ -s assets/reference/$ten.jpg ]] || thieu+=("assets/reference/$ten.jpg")
done
while read -r canh; do
	goc=${canh%.tscn}
	[[ -s $goc.lmbake ]] || thieu+=("$goc.lmbake")
	compgen -G "$goc*.exr" >/dev/null || thieu+=("$goc*.exr")
	grep -qF "$(basename "$goc").lmbake" "$canh" || thieu+=("$canh (chưa lưu cảnh sau khi bake)")
done < <(grep -rl --include='*.tscn' 'type="LightmapGI"' src scenes)
if ((${#thieu[@]})); then
	echo "CẢNH BÁO: còn thiếu ${#thieu[@]} thứ mà bản phát hành cần:"
	printf '  %s\n' "${thieu[@]}"
	((ban_thu)) || exit 2
fi

phien_ban=$(sed -nE 's/^config\/version="([^"]+)"/\1/p' project.godot)
((ban_thu && ${#thieu[@]})) && phien_ban+="-thu"

# --- Xuất ---
mkdir -p build
touch build/.gdignore # để Godot không nhập các file trong build/ như tài nguyên của dự án
"$godot" --headless --path . --import

xuat() { # tên bản, thư mục, file chạy
	local thu_muc=build/$2 zip="$PWD/build/so-truc-dem-$phien_ban-$2.zip"
	# Xóa zip cũ trước: xuất hỏng thì không còn bản lần trước để tải nhầm lên.
	rm -rf "$thu_muc" "$zip"
	mkdir -p "$thu_muc"
	"$godot" --headless --path . --export-release "$1" "$thu_muc/$3"
	[[ -s $thu_muc/$3 && -s $thu_muc/so-truc-dem.pck ]] || { echo "$1: HỎNG"; exit 1; }
	cp -r LICENSE.md CREDITS.md LICENSES tools/GIAY-PHEP-GODOT.txt tools/HUONG-DAN-CHOI.txt "$thu_muc/"
	(cd "$thu_muc" && zip -qr "$zip" .) # zip giữ quyền chạy của bản Linux
	echo "$1: ĐẠT, $(du -h "$zip" | cut -f1) ($zip)"
}
xuat Windows windows so-truc-dem.exe
xuat Linux linux so-truc-dem.x86_64
echo "Chưa có gì được tải lên. Các bước tiếp theo: docs/phat-hanh.md"
