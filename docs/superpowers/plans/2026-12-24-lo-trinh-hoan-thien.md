# Lộ trình tới bản hoàn thiện

Người dùng yêu cầu (2026-12-24): lên kế hoạch tới lúc hoàn thiện, dùng agent phụ triển khai và review cho tới khi hết token. Nhánh `hoan-thien`; tag `tram-a` là bản chờ thử ở nhà.

Spec: `docs/superpowers/specs/2026-12-24-ma-trong-chung-cu-design.md`. Nội dung: `docs/noi-dung.md`, `data/anomalies.json`.

## Quy tắc chung

- Global Constraints của kế hoạch mốc 1 vẫn áp dụng. Không chạy Godot, Blender hay game ở máy này. Không remote, không push, không tải tài nguyên.
- Sau mỗi việc, repo phải ở trạng thái mang về thử được. `docs/checklists/thu-o-nha.md` luôn khớp với bản hiện tại, kể cả số `PASS`.
- Mỗi việc: một agent làm, một agent review. Cuối mỗi mốc: review toàn mốc, sửa một lượt, gắn tag `moc-N`.
- Kế hoạch chi tiết của mốc sau được viết ngay trước khi làm mốc đó.
- Gần chạm giới hạn token (khoảng 90%) thì không giao việc mới.

## Thay đổi so với spec và kế hoạch cũ

| Thay đổi | Lý do |
|---|---|
| Một LightmapGI cho cả khối quanh giếng trời; nhà xe và hẻm bake riêng | LightmapGI chỉ thấy node cùng nhánh; bake từng tầng thì tầng dưới sáng như không có tầng trên che |
| Mỗi khu chỉ một StaticBody3D cho mỗi lớp va chạm | Jolt chỉ khử mối nối trong cùng một thân, đi sẽ bớt gợn |
| Đồ vật sinh bằng Python ra `.glb`, không dùng Blender | Kiểm tra được ngay ở máy này, bớt một phần mềm phải cài |
| Bề mặt và âm thanh tự sinh bằng Python | Không phải tải gì; nâng cấp bằng tài nguyên CC0 sau nếu người dùng đồng ý |
| Bốn căn vào được là 203, 303, 403, 503, chồng lên nhau | Dùng lại được khung căn hộ |

## Các mốc

| Mốc | Việc | Xong khi |
|---|---|---|
| **1. Góc tầng 2** | 1A nền tảng và bộ kiểm tra; 1B sai lệch và chụp ảnh; 1C sổ trực và chuyển đêm; 1D bề mặt và âm thanh; 1E đồ vật; 1F bày đồ và ánh sáng | Chơi trọn đêm 1 ở tầng 2 (3 sai lệch), hình gần bản cuối |
| **2. Cả tòa nhà** | 2A tầng 3 đến 5 đi được, cầu thang lên tới mái; 2B sân, tầng trệt, phòng bảo vệ, nhà xe; 2C sân thượng, hẻm, thành phố xa; 2D che khuất và đường đo FPS mới | Đi từ hẻm lên sân thượng không màn hình tải |
| **3. Đủ cách chơi** | 3A mở khu theo đêm, đồng hồ, ghi chú nhận ca; 3B đủ 20 sai lệch; 3C độ lấn và tòa nhà biến đổi; 3D hai kết thúc; 3E lưu game và album | Chơi được từ ca làm quen tới kết thúc |
| **4. Làm đẹp** | 4A bày đồ từng khu; 4B bốn câu chuyện; 4C âm thanh theo khu; 4D 8 góc ngắm, mưa, hiệu ứng; 4E thêm tương tác; 4F chi tiết động gây rợn | Khu nào cũng có thứ đáng nhìn |
| **5. Phát hành** | 5A menu và tùy chọn; 5B cấu hình xuất Windows và Linux; 5C tối ưu, trang giới thiệu, `CREDITS.md` | Có bản xuất. Đưa lên itch.io là việc của người dùng |

## Góp ý sau lần chơi thử đầu (2026-12-26)

Người dùng chơi thử ở máy nhà (Arch Linux, GTX 1650 Max-Q, chưa bake): cảm giác, đồ họa, lượt chơi và đi hết tòa nhà đều ổn. Đã duyệt bản thiết kế, `docs/noi-dung.md` và kế hoạch mốc 3. Còn thiếu ba điểm, làm về sau:

| Điểm | Người dùng muốn | Làm ở |
|---|---|---|
| Menu tùy chọn | Chỉnh được độ nhạy chuột, âm thanh, FPS và các cấu hình khác như game thông thường | 5A. Lần chơi thử là bản `main` cũ; nhánh này đã có menu 13 tùy chọn, còn thiếu giới hạn FPS và hiện FPS |
| Tương tác | Hiện chỉ có E để mở sổ. Cần thêm thứ để tương tác khi đi quanh | 4E |
| Chi tiết động gây rợn | Ví dụ: bóng người chạy qua; nhìn lên hoặc xuống một chỗ thấy điều lạ, tới tận nơi thì bình thường | 4F |

Cần chốt khi viết kế hoạch 4E và 4F:

- Tương tác được với những gì, và có ảnh hưởng tới cách chơi không.
- Chi tiết động không được lẫn với 20 sai lệch cần chụp: chụp trúng nó thì tính thế nào.
- Spec ghi "không phải vì hù giật". Hai ví dụ trên vẫn hợp với câu này; muốn hù giật thật thì phải sửa spec và README.

## Chỉ làm được ở máy nhà

Chạy thử, bake ánh sáng, bake vật che, chụp ảnh đối chiếu, đo FPS, xuất bản. Chừng nào chưa có kết quả từ đó, mọi thứ ghi là "chưa chạy thử".
