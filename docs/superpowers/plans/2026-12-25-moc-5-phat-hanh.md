# Mốc 5: Phát hành, phần làm được trước khi thử ở nhà

Người dùng yêu cầu (2026-12-25): rà soát, sửa và review liên tục bằng agent phụ, xong thì làm luôn mốc 5. Năm agent đã soát toàn dự án ở `moc-4`: không có lỗi nặng, các lỗi còn lại nằm trong bảng dưới.

**Ranh giới:** không chạy Godot ở máy này; không tải gì; không push; không thêm nội dung truyện; không đoán FPS. Không gắn tag `moc-5` trước khi có kết quả từ máy nhà.

## Mốc 5 so với lộ trình

| Mục | Đã có từ mốc 4 | Làm ở đây | Chờ máy nhà |
|---|---|---|---|
| 5A menu, tùy chọn | Menu, 12 tùy chọn (giờ là 13) | Thêm khử răng cưa; dòng chỉ phím trong game | Thử mọi mục |
| 5B xuất bản | `export_presets.cfg`, `xuat_ban.ps1` | Soát lại, sửa bước sai trong `phat-hanh.md` | Xuất và chạy thử hai bản |
| 5C tối ưu, trang giới thiệu, `CREDITS.md` | Bản nháp trang, `CREDITS.md` | Ảnh phản chiếu: 64 chỗ xuống 16, bớt chừng 300 MB VRAM (tính từ mã Godot 4.8); chống sọc màu | Đo FPS, VRAM, bake, chụp ảnh cho trang |

## Việc

| Việc | File chính | Xong khi |
|---|---|---|
| A. Ảnh chụp tính công bằng, đèn pin và ảnh phản chiếu | `src/anomaly/`, `src/player/phone_camera.gd`, `player.tscn`, `scenes/areas/`, `tools/levelgen/` | Góc cây cũ, tán cây nhìn từ tầng 2, xe trên trần nhìn từ góc ngắm đều được tính; không đôi dép nền nào giống sai lệch; đèn pin không in vào ảnh phản chiếu |
| B. Lời nhắn và tài liệu | `src/main/`, `src/ui/`, `src/debug/debug_odd.gd`, `docs/` | Ca làm quen chỉ cách dùng điện thoại; lỗi ghi file còn được nhắc tới khi ghi được; nút mờ đọc được |
| C. Hình và tùy chọn | `project.godot`, `src/settings/`, `src/player/player.gd`, `src/world/area_cull.gd` | Có khử răng cưa; VRAM bớt; đi mượt ở màn hình trên 60 Hz |

Mỗi việc một nhánh `m5-<chữ>`; review xong gộp lần lượt vào `hoan-thien`. File sinh ra không gộp tay.
Dừng khi một vòng review không còn lỗi quan trọng, nhiều nhất ba vòng.
