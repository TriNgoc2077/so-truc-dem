# Sổ Trực Đêm

Game kinh dị 3D ngắn, góc nhìn thứ nhất, làm bằng Godot 4.8.

Bạn là bảo vệ ca đêm của một chung cư cũ ở Sài Gòn. Đi tuần khắp tòa nhà, giơ điện thoại chụp lại những chỗ không còn
giống bình thường, rồi về phòng bảo vệ chốt sổ trực.

![Con hẻm trước chung cư](docs/xem-truoc/hem.png)

> **Đang làm, chưa có bản chơi chính thức.** Các ảnh ở đây là hình phác do script của dự án vẽ gần đúng, không phải ảnh
> chụp trong game.

## Trong game có gì

- **Một tòa nhà liền mạch:** năm tầng quanh giếng trời, nhà xe, sân thượng và con hẻm trước cổng, thiết kế để đi lại không có màn hình tải.
- **Rợn vì chi tiết sai:** không hù giật, không ma rượt đuổi, không chiến đấu.
- **Không đếm ngược:** cứ thong thả đi và ngắm. Đêm chỉ kết thúc khi bạn chốt sổ.
- **Chất chung cư Việt Nam:** gạch bông, chuồng cọp, bàn thờ hắt đèn đỏ, xe hủ tiếu trong mưa.

| | |
|---|---|
| ![Hành lang tầng 2](docs/xem-truoc/tang2_hanh_lang.png) | ![Phòng bảo vệ](docs/xem-truoc/phong_bao_ve.png) |
| Hành lang tầng 2 | Phòng bảo vệ |
| ![Giếng trời nhìn từ dưới lên](docs/xem-truoc/gieng_troi_nhin_len.png) | ![Thành phố nhìn từ sân thượng](docs/xem-truoc/san_thuong_nhin_ra.png) |
| Giếng trời | Nhìn từ sân thượng |

## Tiến độ

| Mốc | Nội dung | Tình trạng |
|---|---|---|
| 1 | Góc tầng 2: chụp ảnh, sổ trực, ca làm quen và đêm 1 | Đã viết, chờ chạy thử |
| 2 | Dựng cả tòa nhà, sân thượng, hẻm và thành phố phía xa | Đã viết, chờ chạy thử |
| 3 | Đủ năm đêm, 20 điểm sai lệch, các kết thúc, lưu game | Đã viết, chờ chạy thử |
| 4 | Bày đồ, câu chuyện cư dân, âm thanh từng khu | Đã viết, chờ chạy thử |
| 5 | Menu, tùy chọn, bản xuất cho Windows và Linux | Đã viết menu và cấu hình xuất, chờ thử ở máy nhà |

Các bài test Python đã đạt, nhưng phần chạy trong Godot chưa được thử, nên lần mở đầu tiên có thể gặp lỗi.

## Chạy thử

1. Tải [Godot 4.8](https://godotengine.org/download/archive/4.8-stable/), bản thường, không phải bản .NET.
2. Lấy mã nguồn về:

   ```bash
   git clone -b hoan-thien https://github.com/TriNgoc2077/so-truc-dem.git
   ```

3. Mở Godot, chọn **Import**, trỏ tới file `project.godot`, chờ nhập tài nguyên xong rồi bấm F5 để chạy.

Trên Windows có sẵn script kiểm tra và đo tốc độ, xem [hướng dẫn thử game](docs/checklists/thu-o-nha.md). Cấu hình nhắm
tới là GTX 1650, 1080p, 60 FPS; con số này chưa được đo.

Xuất bản chơi cho Windows và Linux: `tools\xuat_ban.ps1`, xem [các bước phát hành](docs/phat-hanh.md).

## Điều khiển

| Phím | Việc |
|---|---|
| W A S D | Đi |
| Shift | Chạy |
| Chuột | Nhìn |
| F | Bật, tắt đèn pin |
| Giữ chuột phải | Giơ điện thoại |
| Chuột trái khi đang giơ | Chụp |
| Tab | Mở, đóng sổ trực |
| E ở bàn trực | Mở sổ để chốt |
| Esc | Đóng sổ; đang chơi thì mở menu (chơi tiếp, ca mới, tùy chọn, thoát) |
| Alt+F4 | Thoát |

## Dành cho người đọc mã

| Thư mục | Nội dung |
|---|---|
| `src/` | Mã game, viết bằng GDScript |
| `scenes/` | Các khu của tòa nhà; `scenes/generated/` do script sinh ra |
| `tools/` | Script Python sinh khung nhà, đồ vật, bề mặt, âm thanh và thành phố |
| `data/` | Danh sách điểm sai lệch, ghi chú nhận ca, góc ngắm |
| `tests/` | Test Python và GDScript |
| `docs/` | Thiết kế, kế hoạch, nội dung |

Chạy test Python từ thư mục gốc:

```bash
python3 -m unittest discover -s tests
```

**Coi chừng lộ nội dung:** `docs/` và `data/` có đủ các điểm sai lệch, câu chuyện và kết thúc. Muốn chơi thì đừng đọc trước.

## Tài nguyên và giấy phép

Hình ảnh, âm thanh và mô hình đều do script của dự án sinh ra, xem [CREDITS.md](CREDITS.md).

Mã nguồn công khai, **không dùng cho mục đích thương mại**:

- **Mã nguồn:** [PolyForm Noncommercial 1.0.0](LICENSES/PolyForm-Noncommercial-1.0.0.md)
- **Hình ảnh, âm thanh, mô hình, cảnh, nội dung và tài liệu:** [CC BY-NC-SA 4.0](LICENSES/CC-BY-NC-SA-4.0.txt)

Phạm vi cụ thể của từng giấy phép và cách ghi nguồn: xem [LICENSE.md](LICENSE.md).
