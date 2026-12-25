# Nguồn gốc tài nguyên

Mọi ảnh bề mặt trong `assets/textures/` và mọi âm thanh trong `assets/audio/` đều do script của chính dự án này
sinh ra (`tools/assetgen/`), chỉ dùng thư viện chuẩn của Python. Khung nhà trong `scenes/generated/` do
`tools/levelgen/` sinh ra. Đồ vật trong `assets/models/`, kể cả ảnh nhúng bên trong, do `tools/propgen/` sinh ra;
biểu tượng `assets/icon.png` do `tools/assetgen/icon.py` vẽ;
chân dung trong khung ảnh là nhân vật hư cấu, vẽ bằng công thức. Không có ảnh, âm thanh, mô hình hay phông chữ nào tải về từ bên ngoài.

Sinh lại: `python3 -m tools.assetgen.build` và `python3 -m tools.propgen.build`; biểu tượng: `python3 -m tools.assetgen.icon`. So với file đang có: thêm `--check`.

Game chạy trên Godot Engine, giấy phép MIT: <https://godotengine.org/license>.

Giấy phép của chính dự án này: xem [LICENSE.md](LICENSE.md).
