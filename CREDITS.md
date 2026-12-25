# Nguồn gốc tài nguyên

Mọi ảnh bề mặt trong `assets/textures/` và mọi âm thanh trong `assets/audio/` đều do script của chính dự án này
sinh ra (`tools/assetgen/`), chỉ dùng thư viện chuẩn của Python. Khung nhà trong `scenes/generated/` và `assets/khung/` do
`tools/levelgen/` sinh ra. Đồ vật trong `assets/models/`, kể cả ảnh nhúng bên trong, do `tools/propgen/` sinh ra;
thành phố phía xa (`assets/models/thanh_pho.glb`) và ảnh trong `assets/thanh_pho/` do `tools/citygen/` sinh ra;
biểu tượng `assets/icon.png` do `tools/assetgen/icon.py` vẽ;
chân dung trong khung ảnh là nhân vật hư cấu, vẽ bằng công thức. Không có ảnh, âm thanh, mô hình hay phông chữ nào tải về từ bên ngoài.

Sinh lại: `python3 -m tools.assetgen.build`, `python3 -m tools.propgen.build` và `python3 -m tools.citygen.build`. So với file đang có: thêm `--check`.
Khung nhà: `python3 -m tools.levelgen.build`.
Biểu tượng: `python3 -m tools.assetgen.icon`.

Game chạy trên Godot Engine, giấy phép MIT: <https://godotengine.org/license>.

Giấy phép của chính dự án này: xem [LICENSE.md](LICENSE.md).
