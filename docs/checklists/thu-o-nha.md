# Thử game ở máy nhà

Code này **chưa chạy thử lần nào**. Gặp lỗi đỏ là chuyện có thể xảy ra, bạn chỉ cần gửi lại file kết quả.

## 1. Tải Godot (một lần)

1. Vào <https://godotengine.org/download/windows/>, lấy bản **4.8 thường** cho Windows x86_64, **không** lấy bản ".NET".
2. File tải về: `Godot_v4.8-stable_win64.exe.zip` (bản có chữ `mono` là .NET, bỏ qua).
   Trang lưu trữ nếu trang trên đã lên bản mới: <https://godotengine.org/download/archive/4.8-stable/>.
3. Giải nén, ví dụ vào `C:\Godot`. Không cần cài đặt. Bên trong có hai file `.exe`;
   dùng file tên kết thúc bằng **`_console.exe`** thì mới thấy chữ in ra. Giữ hai file cạnh nhau.

## 2. Chép dự án

Chọn một cách:

- USB: chép cả thư mục `game`, kể cả thư mục ẩn `.git`. Bỏ `.venv` và `.godot` nếu có.
- Repo **riêng tư** của bạn: đẩy nhánh `hoan-thien` lên, rồi ở nhà clone và chuyển sang nhánh đó.

## 3. Chạy

Mở **PowerShell** (có sẵn trong Windows), đi vào thư mục dự án, chỗ có file `project.godot`:

```powershell
cd C:\duong\dan\game
```

### Kiểm tra (một lệnh)

```powershell
powershell -ExecutionPolicy Bypass -File tools\kiem_tra.ps1
```

`-ExecutionPolicy Bypass` chỉ cho phép chạy script trong đúng lần này, không đổi cài đặt của Windows.

Lệnh tự làm bốn việc: nhập tài nguyên, nạp thử mọi file, chạy test, đo tốc độ. Mất vài phút, lần đầu lâu hơn.
Đến bước đo, một cửa sổ game mở ra, tự chạy khoảng 35 giây rồi tự đóng.
Nếu cửa sổ không tự đóng thì cứ để yên, tối đa 10 phút script sẽ tự tắt nó.
**Đừng chạm chuột phím, đừng thu nhỏ cửa sổ khi đang đo.** Một bước hỏng thì các bước sau vẫn chạy.

Xong, màn hình hiện mục **TÓM TẮT**, và có file **`ket-qua.txt`** trong thư mục dự án.

Godot giải nén chỗ khác `C:\Godot` thì thêm đường dẫn tới file `_console.exe`:

```powershell
powershell -ExecutionPolicy Bypass -File tools\kiem_tra.ps1 -Godot "D:\cho-khac\Godot_v4.8-stable_win64_console.exe"
```

### Đi dạo

Chạy sau bước kiểm tra:

```powershell
powershell -ExecutionPolicy Bypass -File tools\kiem_tra.ps1 -Choi
```

(Thêm `-Godot "..."` như trên nếu cần.) Chuột bị giữ trong cửa sổ và thanh tiêu đề có thể nằm ngoài màn hình:
**Alt+F4 để thoát, Esc để nhả chuột**. Thoát game xong, chữ lỗi (nếu có) được ghi thêm vào cuối `ket-qua.txt`.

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

- [ ] **Tóm tắt:** cả bốn bước ghi **ĐẠT**.
- [ ] **Nạp file:** có dòng `LOAD OK 17`, và không có dòng nào bắt đầu bằng `FAIL`.
- [ ] **Test:** có dòng `PASS 11`. Không thấy dòng này, hoặc số khác 11, là **không đạt**.
- [ ] **Đo:** có dòng `BENCH`.
- [ ] **Cầu thang:** bạn bắt đầu ở tầng 2, nên trước hết đi cầu thang phía đông **xuống sân**, rồi đi lên lại.
      Cả hai chiều không bị khựng.
- [ ] **Lan can:** cố lọt qua lan can quanh giếng trời và chỗ đầu cầu thang tầng 2: không rơi xuống.
- [ ] **Căn 203:** vào được (cửa đang mở nằm ngay sau lưng bạn lúc bắt đầu).

Để ý thêm ba chỗ, gặp thì ghi lại:

- Chân có vẻ lún nhẹ vào bậc thang.
- Vòng sáng đèn pin rộng quá.
- Vướng, giật ở chỗ nối thang: đầu thang, chân thang, chiếu nghỉ.

## 7. Kiểm tra card đồ họa

Trong mục TÓM TẮT, dưới bước đo, có dòng `... Using Device #...`. Phải là **NVIDIA GeForce GTX 1650**.
Nếu là Intel thì số đo vô nghĩa: vào Settings > System > Display > Graphics, thêm cả hai file `.exe` của Godot,
chọn **High performance**, rồi chạy lại.

Số `BENCH` lần này chỉ là mốc so sánh cho khối xám, chưa phải kết quả đạt hay trượt của game.

## 8. Gửi lại

Gửi file **`ket-qua.txt`** (sau khi đã đi dạo), kèm mẫu này:

```text
Độ phân giải màn hình:
Cầu thang lên xuống: đạt / không, vì ...
Lan can: đạt / không, vì ...
Căn 203: đạt / không, vì ...
Lún chân ở bậc:
Đèn pin:
Vướng ở chỗ nối thang:
Lỗi khác bạn thấy:
Ảnh chụp màn hình (Win+Shift+S): đính kèm
```

Nếu lệnh không chạy được và không có `ket-qua.txt`, chép nguyên văn chữ trên màn hình PowerShell.
