# Phát hành Sổ Trực Đêm

## Việc cần làm, theo thứ tự (Windows; trên Linux xem dòng dưới)

Trên Linux: thay bước 6 bằng `tools/xuat_ban.sh`, zip cũng nằm trong `build/`.

1. [ ] Chạy `tools\kiem_tra.ps1`, mọi bước ĐẠT (xem [hướng dẫn thử game](checklists/thu-o-nha.md)).
2. [ ] Bake ánh sáng đủ bốn cảnh, lưu cảnh, rồi chạy lại `tools\kiem_tra.ps1` (ảnh đối chiếu phải chụp sau khi bake).
3. [ ] Chơi một lượt từ đầu tới hết, xem cả hai kết thúc.
4. [ ] Cài mẫu xuất: trong Godot, **Editor > Manage Export Templates > Download and Install** (một lần).
5. [ ] Tăng `config/version` trong `project.godot` nếu đã từng phát hành số đó.
6. [ ] Xuất: `powershell -ExecutionPolicy Bypass -File tools\xuat_ban.ps1`. Hai file zip nằm trong `build\`.
7. [ ] Giải nén từng zip vào thư mục mới, ngoài dự án, rồi chạy: có biểu tượng, vào được đêm đầu, trang "Lúc bình thường"
   trong sổ trực thấy ảnh đối chiếu, ánh sáng đúng như sau khi bake, thoát rồi mở lại còn lưu.
8. [ ] Bản Linux: chạy thử trên Linux thật (`chmod +x so-truc-dem.x86_64`). Chưa thử được thì ghi rõ trên trang.
9. [ ] Đo FPS trên GTX 1650 rồi mới điền số vào trang.
10. [ ] Chụp ảnh trong game cho trang (đừng chụp chỗ lạ). Đừng dùng các hình phác trong `docs/xem-truoc/`.
11. [ ] Kiểm trong zip không có `README.md` của kho mã, có `LICENSE.md`, `LICENSES/`, `CREDITS.md`, `GIAY-PHEP-GODOT.txt`. Các thư viện bên thứ ba
    trong Godot có giấy phép riêng, xem
    [hướng dẫn của Godot](https://docs.godotengine.org/en/stable/about/complying_with_licenses.html).
12. [ ] Trên itch.io, trả lời câu hỏi khai báo về AI tạo sinh theo đúng cách bạn đã làm dự án này (bạn tự quyết).
13. [ ] Tự tải hai zip lên, gắn đúng hệ điều hành, để trang ở chế độ nháp, tải về thử lại rồi mới công khai.

Script không tải lên hay phát hành gì.

## Bản nháp trang itch.io

**Tên:** Sổ Trực Đêm

**Mô tả ngắn** (itch.io giới hạn 120 ký tự): Trực đêm ở chung cư cũ Sài Gòn, chụp lại những chỗ không còn bình thường.

**Mô tả dài:**

> Bạn là bảo vệ ca đêm của một chung cư cũ ở Sài Gòn. Trời mưa, hành lang vắng, sổ trực nằm trên bàn.
>
> Đi tuần khắp tòa nhà, nhớ mọi thứ lúc còn bình thường. Khi có gì không đúng, giơ điện thoại lên chụp, rồi về phòng
> bảo vệ chốt sổ.
>
> - Một tòa nhà liền mạch: năm tầng quanh giếng trời, nhà xe, sân thượng và con hẻm trước cổng.
> - Rợn vì chi tiết sai và những cái bóng thoáng qua. Không chiến đấu.
> - Không đếm ngược: cứ thong thả. Đêm chỉ kết thúc khi bạn chốt sổ.
> - Chất chung cư Việt Nam: gạch bông, chuồng cọp, bàn thờ, xe hủ tiếu trong mưa.
>
> Trong game dùng tiếng Việt.

**Điều khiển:**

| Phím | Việc |
|---|---|
| W A S D | Đi |
| Shift | Chạy |
| Giữ Ctrl trái | Ngồi |
| Chuột | Nhìn |
| F | Bật, tắt đèn pin |
| Giữ chuột phải | Giơ điện thoại |
| Chuột trái khi đang giơ | Chụp |
| Tab | Mở, đóng sổ trực |
| E ở bàn trực | Mở sổ để chốt |
| E | Đọc giấy, mở thang máy, mở và đóng cửa phòng 207, 307, 407, 507 |
| 1 đến 5 | Chọn tầng khi đứng trong thang máy |
| Esc | Đóng sổ; đang chơi thì mở menu tạm dừng (chơi tiếp, ca mới, tùy chọn, thoát) |
| Alt+F4 | Thoát |

**Cấu hình:**

- Windows hoặc Linux 64 bit, card đồ họa chạy được Vulkan. (Bản Windows mới thử qua Wine, chưa thử trên Windows thật.)
- Giải nén cả file zip rồi mới chạy. Windows có thể báo "Windows protected your PC" vì game chưa ký số: bấm
  **More info > Run anyway**.
- Đo trên GTX 1650 Max-Q, 1080p, Linux: trung bình khoảng 90 FPS.
- Nên đeo tai nghe.

**Lưu ý nội dung:** game kinh dị tâm lý, **có cảnh giật mình với tiếng thét và tiếng động lớn**, có lúc bị bám theo, bóng
tối, ánh đèn chập chờn (người nhạy cảm với ánh sáng nhấp nháy nên cân nhắc), có nhắc tới cái chết và tang lễ. Không máu
me. Tắt được các bóng thoáng qua trong Tùy chọn.

**Ghi công và giấy phép:**

"Sổ Trực Đêm" của Tri Ngoc. Hình ảnh, âm thanh và mô hình đều do script của dự án sinh ra, không tải tài nguyên từ
bên ngoài. Mã nguồn theo PolyForm Noncommercial 1.0.0; hình ảnh, âm thanh, mô hình, cảnh, nội dung và tài liệu theo
CC BY-NC-SA 4.0. Không dùng cho mục đích thương mại. Chạy trên Godot Engine (MIT).
Mã nguồn: <https://github.com/TriNgoc2077/so-truc-dem>
