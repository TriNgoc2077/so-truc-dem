# Trạm A: đi thử khối xám (làm ở máy nhà)

Code này **chưa chạy thử lần nào**. Gặp lỗi đỏ là chuyện có thể xảy ra, cứ chép lại rồi gửi.

## 1. Tải Godot (một lần)

1. Vào <https://godotengine.org/download/windows/>, lấy bản **4.8 thường** cho Windows x86_64, **không** lấy bản ".NET".
2. File tải về: `Godot_v4.8-stable_win64.exe.zip` (bản có chữ `mono` là .NET, bỏ qua).
   Trang lưu trữ nếu trang trên đã lên bản mới: <https://godotengine.org/download/archive/4.8-stable/>.
3. Giải nén, ví dụ vào `C:\Godot`. Không cần cài đặt. Bên trong có hai file `.exe`;
   dùng file tên kết thúc bằng **`_console.exe`** thì mới thấy chữ in ra. Giữ hai file cạnh nhau.

## 2. Chép dự án

Chọn một cách:

- USB: chép cả thư mục `game`, kể cả thư mục ẩn `.git`. Bỏ `.venv` và `.godot` nếu có.
- Repo **riêng tư** của bạn: đẩy nhánh `moc-1-goc-tang-2` lên, rồi ở nhà clone và chuyển sang nhánh đó.

## 3. Chạy

Mở **PowerShell**, đi vào thư mục dự án (chỗ có `project.godot`). Sửa đường dẫn cho đúng máy bạn:

```powershell
cd C:\duong\dan\game
$godot = (Get-ChildItem C:\Godot -Recurse -Filter *_console.exe).FullName
$godot
```

Dòng `$godot` phải in ra **đúng một** đường dẫn. Không in gì, hoặc in nhiều dòng, thì xem lại thư mục giải nén
(đổi `C:\Godot` nếu bạn giải nén chỗ khác, và chỉ để một bản Godot trong đó).

Lệnh trong các tài liệu khác viết là `godot`; ở đây là `& $godot`. Chạy **đúng thứ tự**, lần đầu phải import trước:

```powershell
& $godot --headless --path . --import
& $godot --headless --path . --script tests/run_tests.gd
& $godot --path .
& $godot --path . -- --bench
```

Lệnh 3 để đi dạo. Chuột bị giữ trong cửa sổ và thanh tiêu đề có thể nằm ngoài màn hình:
**Alt+F4 để thoát, Esc để nhả chuột**.

Lệnh 4 tự chạy khoảng 35 giây (lần đầu có thể lâu hơn vì phải dựng shader) rồi tự thoát.

## 4. Điều khiển

| Phím | Việc |
|---|---|
| W A S D | đi |
| Shift | chạy |
| Chuột | nhìn |
| F | bật, tắt đèn pin |
| F3 | hiện FPS và VRAM |
| Esc | nhả chuột |
| Chuột trái | giữ chuột lại |
| Alt+F4 | thoát |

## 5. Bạn sẽ thấy gì

Đây là **khối xám**, chưa phải đồ họa cuối: các khối hộp màu trơn, không ảnh bề mặt, đèn tạm không đổ bóng
(chỉ đèn pin có bóng), ánh sáng phẳng, hơi giống mô hình chưa tô. Trời đêm, sương nhẹ. Bậc thang, lan can, cửa
chỉ là khối đơn giản. Chưa có đồ vật, âm thanh, chụp ảnh hay sổ trực. Cửa đóng không mở được.

Bạn bắt đầu ở hành lang tầng 2, nhìn ra giếng trời. Cầu thang ở phía đông, bên trái bạn lúc mới vào.

## 6. Việc cần kiểm

- [ ] **Test:** lệnh 1 và 2 không có lỗi, và lệnh 2 in đúng dòng `PASS 11`.
      Không thấy dòng này, hoặc số khác 11, là **không đạt**.
- [ ] **Cầu thang:** bạn bắt đầu ở tầng 2, nên trước hết đi cầu thang phía đông **xuống sân**, rồi đi lên lại.
      Cả hai chiều không bị khựng.
- [ ] **Lan can:** cố lọt qua lan can quanh giếng trời và chỗ đầu cầu thang tầng 2: không rơi xuống.
- [ ] **Căn 203:** vào được (cửa đang mở nằm ngay sau lưng bạn lúc bắt đầu).
- [ ] **Đo:** chạy lệnh 4, chép dòng `BENCH`. Đừng chạm chuột phím, đừng thu nhỏ cửa sổ khi đang đo.

Để ý thêm ba chỗ, gặp thì ghi lại:

- Chân có vẻ lún nhẹ vào bậc thang.
- Vòng sáng đèn pin rộng quá.
- Vướng, giật ở chỗ nối thang: đầu thang, chân thang, chiếu nghỉ.

## 7. Kiểm tra card đồ họa

Đầu phần chữ in ra của lệnh 3 hoặc 4 có dòng `... Using Device #...`. Phải là **NVIDIA GeForce GTX 1650**.
Nếu là Intel thì số đo vô nghĩa: vào Settings > System > Display > Graphics, thêm cả hai file `.exe` của Godot,
chọn **High performance**, rồi chạy lại.

Số `BENCH` lần này chỉ là mốc so sánh cho khối xám, chưa phải kết quả đạt hay trượt của game.

## 8. Gửi lại (chép mẫu này)

```text
Card đồ họa (dòng Using Device):
Độ phân giải màn hình:
PASS:
BENCH:
Cầu thang lên xuống: đạt / không, vì ...
Lan can: đạt / không, vì ...
Căn 203: đạt / không, vì ...
Lún chân ở bậc:
Đèn pin:
Vướng ở chỗ nối thang:
Chữ lỗi (chép nguyên văn):
Ảnh chụp màn hình (Win+Shift+S): đính kèm
```
