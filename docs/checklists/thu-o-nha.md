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

**Đã bake ở nhà rồi thì đừng chép đè** bản mới từ máy làm việc lên thư mục đó: `main.tscn` đã bake sẽ mất. Cũng **đừng
`git pull` trong thư mục đã bake**: Git báo xung đột ở `main.tscn`, `nha_xe.tscn`, `hem.tscn` và `tang4_dai.tscn`, hoặc trộn khung nhà mới với ánh sáng
cũ. Chép hay clone bản mới vào một thư mục khác.

## 3. Chạy

Mở **PowerShell** (có sẵn trong Windows), đi vào thư mục dự án, chỗ có file `project.godot`:

```powershell
cd "C:\duong\dan\game"
```

### Kiểm tra (một lệnh)

```powershell
powershell -ExecutionPolicy Bypass -File tools\kiem_tra.ps1
```

`-ExecutionPolicy Bypass` chỉ cho phép chạy script trong đúng lần này, không đổi cài đặt của Windows.

Lệnh tự làm sáu việc: nhập tài nguyên, nạp thử mọi file, chạy test, chụp ảnh đối chiếu, nhập ảnh vừa chụp,
đo tốc độ.
Mất vài phút, lần đầu lâu hơn. Bước chụp mở một cửa sổ game chừng nửa phút rồi tự đóng; 15 ảnh nằm trong
`assets\reference\`. Đến bước đo, cửa sổ game mở lại, tự chạy khoảng hai phút (30 giây đi qua
tầng 2 và sân, rồi quay một vòng ở từng khu trong chín khu) rồi tự đóng.
Nếu cửa sổ không tự đóng thì cứ để yên, tối đa 10 phút script sẽ tự tắt nó.
**Đừng chạm chuột phím, đừng thu nhỏ cửa sổ khi đang chụp và đo.** Một bước hỏng thì các bước sau vẫn chạy.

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

(Thêm `-Godot "..."` như trên nếu cần.) Cửa sổ mở ở cỡ 1600x900. Chuột bị giữ trong cửa sổ:
**Alt+F4 để thoát, Esc để mở menu**. `-Choi` vào thẳng game, không qua menu đầu. Thoát game xong, chữ lỗi (nếu có) được ghi thêm vào cuối `ket-qua.txt`.

## 4. Điều khiển

| Phím | Việc |
|---|---|
| W A S D | đi |
| Shift | chạy |
| Giữ Ctrl trái | ngồi, thả để đứng |
| 1 đến 5 (hàng trên hoặc bàn phím số) | chọn tầng khi đã vào hẳn buồng thang máy, 1 là trệt |
| Chuột | nhìn |
| F | bật, tắt đèn pin |
| Giữ chuột phải | giơ điện thoại, hủy lần bị đuổi, bóng thoáng qua mờ đi trong tối đa 0,2 giây. Thả ra để hạ |
| Chuột trái khi đang giơ | chụp |
| Tab | mở, đóng sổ trực (ở đâu cũng được; chỉ chốt được khi đứng cạnh bàn trực) |
| E | mở sổ ở bàn trực, ngồi ghế trực khi được nhắc. Mở thang máy, mở hoặc đóng cửa 207, 307, 407, 507. Nhìn gần để đọc giấy, xem hộp thư, bật tắt quạt hoặc ngồi ghế bố |
| E, Esc hoặc chuột trái khi đọc | đóng giấy |
| Mũi tên và Enter trong sổ | chọn Giấy tờ, mở tờ đã cất. Dùng chuột cũng được |
| WASD khi ngồi ghế bố | đứng dậy |
| F4 | (chỉ để thử) đổi mọi sai lệch giữa bình thường và lạ; ở hai kết thúc thì không làm gì |
| F5 | (chỉ để thử) mở mọi cổng khu cho tới khi sang đêm mới |
| F6 | (chỉ để thử) chuyển mức lấn 0, 1, 2, 3 rồi về 0, cho tới khi sang đêm mới; ở hai kết thúc thì không làm gì |
| Giữ phím cách 1 giây | bỏ qua phim thua |
| F3 | hiện FPS và VRAM; muốn đọc số để ghi lại thì chọn "Toàn màn hình" trong tùy chọn trước, vì cửa sổ mặc định chỉ 1600x900 |
| Esc | đang mở sổ: đóng sổ; đang chơi: mở menu; đang ở menu: lùi một trang hoặc chơi tiếp; ở trang kết quả: không làm gì |
| Chuột trái sau khi Alt+Tab | giữ chuột lại |
| Mũi tên, Enter | trong sổ và menu: chọn nút và bấm |
| Alt+F4 | thoát (game tự lưu; giữa ca thì lần sau chơi lại từ đầu ca đó) |

Ở trang kết quả sau khi chốt, Tab và Esc không làm gì: chỉ nút "Đêm tiếp theo" (bấm chuột, hoặc Enter, Space) sang đêm kế.
Sau đêm 5 nút đó ghi "Đợi trời sáng" và dẫn tới kết thúc.

## 5. Bạn sẽ thấy gì

Khối nhà là hình hộp đã có bề mặt, và tầng 2 đã **bày đồ, đặt đèn, có mưa**: sàn gạch bông hoa văn xanh xám và nâu đỏ, tường vôi
vàng bong lộ lớp xanh cũ, cầu thang và sân xi măng nứt, lan can sắt sơn xanh tróc gỉ, cửa ván sơn nâu mòn.
Hành lang có đèn huỳnh quang ám xanh, giữa các đèn là quãng tối; góc đông nam có bàn thờ hắt đỏ; góc tây nam có
một ống đèn sắp hỏng, chớp vài cái rồi yên. Căn 203 là nhà cụ Tư: đèn treo
trên mâm cơm hai người. Cửa đóng không mở được.

**Mặt trệt:** hành lang quanh sân ướt, đèn ống xanh lạnh: sáu cửa đóng (101 đến 106), tiệm tạp hoá kéo cửa cuốn, dãy hộp thư
dán tên, bảng tin, thang máy có bảng nút 1 đến 5. **Phòng bảo vệ** ở phía nam là một góc ấm: bàn trực, ghế, giường xếp,
lịch, bảng chìa khoá, quạt bàn; từ ngoài sân nhìn qua cửa kính thấy cái ghế. **Nhà xe** ở phía tây: thấp, dài, một ống đèn
chập chờn, xe máy hai dãy, vài chiếc phủ bạt, ô số 7 là xe phủ bạt xanh.

**Cổng sắt kéo** chắn các khu chưa mở, nhìn xuyên qua được: nhà xe mở từ đêm 1; tầng 3 đêm 2, tầng 4 đêm 3, tầng 5 và sân
thượng đêm 4, hẻm đêm 5. Muốn xem ngay tầng 3 trở đi mà chưa chơi tới đêm đó thì **bấm F5**. Mỗi tầng một kiểu:

- **Tầng 3** còn đông người ở: chuồng cọp sáng đèn, bàn cờ, nhiều dép và ghế. Căn 303 là nhà thợ may, áo cưới dở
  trên ma-nơ-canh giữa phòng.
- **Tầng 4** bỏ hoang nửa phía nam: gạch vỡ, ba cửa đóng ván, không đèn nào cháy; phía bắc còn một ống đèn và bàn thờ
  đỏ. Căn 403 gần như trống, có vạch đo chiều cao trẻ con bằng bút chì trên tường bên trái cửa.
- **Tầng 5** ngăn nắp và im. Căn 503 có hai mảng tường dán kín ảnh và một bàn trực giống bàn của bạn.
- **Sân thượng** ở cuối cầu thang: ra khỏi buồng thang là thấy cả thành phố trong mưa. Mái có bồn nước, dây phơi đồ (một chiếc áo
  dài treo riêng), ăng-ten, chậu cây, vũng nước, và một chiếc ghế bố bên tường chắn phía tây. **Chỗ ngắm đẹp nhất: đứng cạnh ghế bố,
  nhìn về phía tây**, nơi có cụm nhà cao và đại lộ sáng đèn.
- **Con hẻm** sau cổng phía nam (đêm 5, hoặc F5): dài 40 m, đường nhựa ướt, hai dãy nhà phố, dây điện chằng chịt, một cột đèn, xe hủ
  tiếu bốc hơi, áo mưa phủ trên ghế, cuối hẻm là rào công trường. Quay đầu lại là thấy mặt trước chung cư.

Bốn căn vào được đều đã bày đủ đồ. Chuyện của từng nhà nằm trong đồ vật, nên cứ lại gần mà nhìn.

Hình phác ở `docs\xem-truoc\` (`tang2_*`, `tang3_*`, `tang4_*`, `tang5_*`, `gieng_troi_nhin_len.png`, `phong_bao_ve.png`, `tret_nam.png`,
`nha_xe.png`, `san_thuong*.png`, `hem.png`, `mat_truoc.png`) do một script vẽ gần đúng, **không phải hình của Godot**, chỉ để biết bố
cục. Script không vẽ chữ, mưa, hơi nước. Các hình này vẽ trước khi bày thêm đồ ở mốc 4, có hình còn vẽ trước khi có thành phố, nên thiếu nhiều món.

**Trước khi bake** (mục 6, "Bake ánh sáng"): thấy đủ mọi thứ nhưng đèn đi xuyên tường, không có bóng, góc nào cũng
hơi xanh đều; đồ vật có vẻ nổi. **Sau khi bake:** góc tối hẳn lại, đèn có bóng mềm, tường gần đèn đỏ và vàng hắt
màu sang nhau.

Có tiếng mưa quanh giếng trời, đèn ù khi lại gần, quạt trần trong căn 203, tiếng cổng sắt kéo, cùng bước chân và tiếng chụp ảnh.

Game mở đầu bằng **ca làm quen** (không có gì sai). Chốt sổ xong thì sang **đêm 1** (bốn sai lệch: ba ở
tầng 2, một ở nhà xe), **đêm 2** (hai ở sân, hai ở tầng 3), **đêm 3** (một ở tầng trệt, ba ở tầng 4), **đêm 4**
(hai ở tầng 5, hai ở sân thượng) và **đêm 5** (hai ở hẻm, hai ở sân). Đủ hai mươi sai lệch. Chốt đêm 5 xong thì trời sáng, và là một trong **hai kết thúc**:
bỏ sót và báo nhầm ít thì "Rời ca" (tòa nhà bình thường trở lại, đi ra cổng hẻm là hết), nhiều thì "Ở lại". Hết thì hiện thắng hoặc thua, lời kết, tên game,
số sai lệch đã tìm được trên 20, nút "Ca mới", "Tùy chọn" và "Thoát".
Game **tự lưu** khi đọc tờ mới, khi chốt sổ và khi đóng cửa sổ; mở lại thì vào đầu đêm đang dở. Thoát giữa ca thì lần sau chơi lại từ đầu ca
đó và ảnh đang chụp mất; game nói trước điều này lúc vào đêm và khi nhả chuột. Ảnh đánh dấu "Album" được cất khi chốt sổ,
xem ở trang "Album" trong sổ (tối đa 200 tấm), lượt chơi mới không xoá.

File lưu nằm ở `%APPDATA%\Godot\app_userdata\Sổ Trực Đêm\` (dán dòng này vào thanh địa chỉ của File Explorer): `luu.json`,
`luu.json.bak` và thư mục `album`. Muốn chơi lại từ đầu thì đóng game rồi đổi tên `luu.json`, `luu.json.bak` (và `luu.json.tmp` nếu có).

Trên bàn trực, giữa đèn bàn và cuốn sổ, có **tờ ghi chú nhận ca** của đêm đó; đọc lại được ở trang "Ghi chú nhận ca" trong sổ.
**Đồng hồ** bắt đầu 22:00, chỉ nhích khi vào một khu lần đầu trong đêm (25 phút) hoặc chụp ảnh (7 phút), dừng ở 04:50.
Giờ hiện ở góc trên bên phải khi giơ điện thoại và ở đầu sổ.
Riêng đêm 5, dưới ghi chú (trên tờ giấy và trong sổ) có thêm dòng "Nét chữ đêm này giống chữ của bạn."

Bạn bắt đầu trong phòng bảo vệ, nhìn vào bàn trực. Cửa ra hành lang ở bên trái; ra khỏi cửa rẽ phải là tới cầu thang phía đông.

## 6. Việc cần kiểm

- [ ] **Tóm tắt:** cả sáu bước ghi **ĐẠT**. Bước ghi `ĐẠT, nhưng có N dòng lỗi` vẫn tính là qua, nhưng nhớ
      gửi `ket-qua.txt` về và nói là có dòng lỗi.
- [ ] **Nạp file:** có dòng `LOAD OK 121`, và không có dòng nào bắt đầu bằng `FAIL`.
- [ ] **Test:** có dòng `PASS 166`. Không thấy dòng này, hoặc số khác 166, là **không đạt**.
- [ ] Chạy `godot --path . -- --check-photos` có cửa sổ thật, thấy `PHOTO_CHECK OK 20` và 22 ảnh trong `user://kiem_tra_anh/`.
- [ ] **Ảnh đối chiếu:** có dòng `REFERENCE OK 15`. Mở các ảnh trong `assets\reference\`: thấy rõ hành lang
      bắc tầng 2 (hai biển cửa), đôi dép trước 206, hai mắt trong di ảnh căn 203, giếng trời, hai cây nến của miếu, bảng nút thang máy
      (số 1 đến 5), xe phủ bạt ở ô số 7, cửa 304 cùng tấm thảm, chậu cây cạnh cửa 306, trần tầng 4, hai ghế nhỏ trong căn 403,
      tivi nhiễu hạt trong căn 403, mâm cơm một bát trong căn 503, dây phơi trên sân thượng, ghế phủ áo mưa và xe hủ tiếu trong hẻm. Ảnh nào
      quá tối hay thiếu vật thì ghi tên file lại.
- [ ] **Đo:** có một dòng `BENCH`, rồi chín dòng `BENCH_KHU ten=... avg_fps=... low1_fps=...` (`san`, `tret`, `tang2`, `tang3`, `tang4`, `tang5`, `nha_xe`,
      `san_thuong`, `hem`). Thiếu dòng nào là đo dở chừng. Lần đầu là số trước bake.
      Dòng `BENCH` vẫn đo đúng đoạn đường cũ nên so được với lần trước. Khu nào `low1_fps` thấp nhất là khu nặng nhất.
- [ ] **Cầu thang:** từ phòng bảo vệ đi cầu thang phía đông **lên tầng 2**, rồi xuống lại.
      Cả hai chiều không bị khựng.
- [ ] **Lên hết toà nhà:** bấm F5 mở cổng, đi cầu thang từ sân lên tới sân thượng rồi xuống lại, thử cả chạy: không khựng ở
      chiếu nghỉ hay đầu thang, không cụng đầu (kể cả ở cửa buồng thang trên mái), không chỗ nào hụt chân.
- [ ] **Lan can:** ở **mỗi tầng** cố lọt qua lan can quanh giếng trời: không rơi xuống.
- [ ] **Căn 303, 403, 503:** cửa mở, vào được, đi quanh đồ đạc không bị kẹt.
- [ ] **Căn 203:** lên tầng 2, vào được (cửa giữa hành lang bắc, đang mở).

### Bóng thoáng qua

Không có phím gọi bóng. Trong bản thử có thể gọi `$GlimpseDirector.force(&"gieng")` từ main.gd khi đang chơi, thay mã theo bảng. Ở đúng tầng, để đích ngoài khung hoặc khuất rồi nhìn tới. Tọa độ dưới đây là (X, Z) theo mét, chân trên sàn tầng ghi trong bảng.

| Mã | Chỗ thử | Cần thấy |
|---|---|---|
| gieng | Đêm 2, tầng 2 ở (-5.4, 0), nhìn sang đông. Thử lại tầng 3 từ đêm 3 | Bóng không đầu, cổ cụt, vai lệch và tay quá gối ở lan can cao hơn một tầng. Đêm 1 tầng 3 còn khóa nên chưa hiện |
| chay | Đêm 2 tầng 3 hoặc đêm 3 tầng 4 ở (0, 5), nhìn qua giếng vào cửa x03 | Trôi ngang khoảng 3 giây, chân cách sàn 12 cm, tay chân bất động, chỉ có tiếng rít trầm rất nhỏ |
| san | Đêm 3–4, tầng 3 đến 5 đã mở ở (-5.5, 0.5), nhìn xuống phía (2, 3.3) trong sân | Bóng đen đứng trong mưa ngửa mặt lên |
| nup | Từ đêm 3, hành lang tây tầng 2–4 ở (-5.4, 0.5), nhìn sang cầu thang tầng trên khi tầng đó đã mở | Có người ló ra từ mép tường, đứng nhìn rồi rút vào |
| mai | Đêm 5, hẻm ở (0, 25), nhìn lên mép mái phía nam | Bóng sát tường chắn. Về phòng bảo vệ vẫn chụp được người ngồi bàn trực |

- [ ] Ca làm quen không có bóng. Khi không gọi thử, có thể gặp ngay, tối đa hai lần mỗi đêm, cách ít nhất 15 giây chơi và khác mã. Mở sổ hoặc Esc không chạy đồng hồ này.
- [ ] Thử cả 21:9. Nhìn sẵn vào đích thì không hiện. Đi ngang tầng hơn 25 giây rồi nhìn tới vẫn gặp. Chưa thấy đủ 0,3 giây thì không tính. Nhìn đủ rồi quay đi và quay lại thì bóng đã mất.
- [ ] Lại gần dưới 8 m hoặc giữ chuột phải thì mờ nhanh. Bấm trái ngay khi vừa giơ, kiểm ảnh trong Album. Đi thang, chốt sổ, vào kết thúc và chơi lại không mang bóng theo.
- [ ] Esc mở Tùy chọn, chuyển Bóng thoáng qua từ Bật sang Tắt khi đang thấy bóng. Bóng mất ngay. Mở lại game vẫn Tắt. Khôi phục mặc định thì Bật.

### Tiếng chân và bị bám theo

Không thêm phím. Để thử lại ngay, gọi `$GlimpseDirector.force(&"duoi")` một lần trong main.gd khi đang đi dọc hành lang. Vẫn cần vết đi và lối thoát an toàn.

- [ ] W đi nghe rõ trên mưa, giữ Shift chạy to hơn, giữ Ctrl trái đi nhỏ hơn. Thử gạch và xi măng, nghe xem có rè khi bước trùng tiếng khác.
- [ ] Từ đêm 1, đi hành lang tầng 1–5 sau 40–120 giây chơi. Mỗi đêm một lần riêng, không trùng bóng khác. Đeo tai nghe, đi qua góc, nghe từng bước sau lưng nhanh và to dần, bước cuối nổi hẳn lên sau khoảng 4,5 giây.
- [ ] Quay lại sau 1,5 giây hoặc lúc nghe thở. Tiếng chân ngắt, có tiếng đập và rung nhẹ. Bóng có đầu nhìn mình cách khoảng 3 m, khựng 0,35 giây rồi chúi người vung tay chân chạy nhanh. Chặn đường thử, bóng không xuyên người hay tường. Cửa sập ở căn hộ hoặc thang máy, tiếng chân xa dần ở cầu thang.
- [ ] Không quay lại thì nghe thở rồi im sau 6 giây. Thử chuột phải, Tab, Esc và đi thang trước và sau khi thấy. Hủy ngay, chỉ tính nếu đã thấy. Kiểm ảnh không có bóng và tùy chọn Tắt chặn cả tiếng bám theo.

### Tương tác và FPS

**Giấy tờ và cốt truyện**

- [ ] Ca làm quen không có giấy ở mép phải bàn, không có gợi ý ở hộp thư hay mâm cơm 203. Tab → Giấy tờ ghi “Đã tìm được 0 trên 14 tờ”.
- [ ] Đêm 1, kiểm tra lời nhắc mới trước chữ ký Bảy và hướng dẫn trong menu. Nhìn thẳng trang bên phải bút thấy “E: đọc trang sổ cũ”. Nhìn chỗ trống ở bàn thấy “E: mở sổ trực”.
- [ ] Đi bộ đến dãy hộp thư hành lang bắc tầng trệt và cả bốn căn. Thử E trong 1,8 m và ngoài tầm. Kiểm tra tờ dưới mâm 203, sổ trên chiếu 303, vở bên cặp 403, chữ và nét bút sổ mở 503.
- [ ] Mỗi đêm thêm một tờ ở bàn và một ở hộp thư. Đêm 1–4 lần lượt thêm giấy 203, 303, 403, 503. Nếu nhặt đủ thì tổng từng đêm là 3, 6, 9, 12, 14.
- [ ] Để dồn vài đêm. Mở lần lượt từ cũ đến mới, hết thì mở tờ mới nhất. Mép trắng ở bàn và hộp thư chỉ hiện khi còn tờ chưa đọc. Không có chữ nổi. Ô thư kết thúc Ở lại vẫn trống trước khi trời sáng.
- [ ] Lần đầu có “Đã cất vào mục Giấy tờ (Tab).” Mở Tab bằng phím, dùng mũi tên và Enter rồi thử chuột. Chỉ hiện tờ đã đọc, theo đêm. So từng tờ với `docs/noi-dung.md` ở 1280×720, đủ tiêu đề và dòng cuối, không cuộn.
- [ ] Thử file lưu cũ thiếu `papers`. Đọc giữa đêm rồi mở lại, giấy còn, số đêm và độ lấn không đổi. Ca mới xóa giấy và giữ album. Thử cả hai kết thúc khi bỏ qua giấy.
- [ ] Đối chiếu chữ thắng, thua và ba dòng cuối phim với `docs/noi-dung.md`.

**Các tương tác khác**

- [ ] Mục Phím trong Hướng dẫn có E. Nhìn vật trong 1,8 m, thử lùi xa và đứng sau tường. Chỉ có một gợi ý. Thử E khi giơ máy, đi thang, mở sổ và menu.
- [ ] Nhìn gần cửa gỗ cả năm tầng. Chỉ 207, 307, 407 và 507 có gợi ý E, các cửa khác không có gì.
- [ ] So chữ bảng tin cả hai trạng thái đêm 2, thiệp và bao thư 303, nét bút đang dở ở sổ 503. Chữ to giữa màn hình. WASD không đi khi đọc. E và Esc đóng mà không mở menu.
- [ ] Đứng giữa bàn và cửa kính, nhìn quạt. Thử tắt, bật giữa chừng, đợi dừng hẳn. Cánh và tiếng cùng chậm, nhỏ dần. Về bên bàn vẫn mở sổ và ngồi ghế trực được.
- [ ] Ghế bố hạ mắt nhìn ra phố, quay đầu và chụp được. Thử từng phím WASD để về chỗ cũ. Qua đêm, vào kết thúc và chọn ca mới đều đứng bình thường, quạt bật lại.
- [ ] Trong bản xuất, tắt VSync, thử Giới hạn FPS lần lượt Không, 30, 60, 120 và Hiện FPS Tắt, Bật. Đổi có hiệu lực ngay, mở lại game vẫn giữ. Kiểm tra ảnh không có số FPS. Trả giới hạn về Không trước khi đo.

### Bề mặt

Lần nhập tài nguyên đầu tiên lâu hơn trước vì phải nén 17 ảnh bề mặt và ảnh cửa sổ của thành phố.

- [ ] Không chỗ nào màu trơn, hồng tím hay đen kịt. Hoa văn sàn gồm bông hoa trong vòng tròn, ghép kín từ bốn viên;
      mỗi viên rộng cỡ 20 cm (gần bằng chiều dài bàn chân), mạch gạch chạy thẳng sát chân tường.
- [ ] Đi dọc hành lang bắc, nhìn ra xa: sàn và tường **không lấp lánh, không nhiễu hạt** khi di chuyển. Nếu có,
      ghi lại: ảnh chưa có mipmap, tức là cài đặt nhập (`*.png.import`) không được dùng.
- [ ] Bật đèn pin, rọi xiên theo sàn và tường: chỗ gạch mòn bóng hơn, vệt sáng gãy ở từng viên; mép vôi bong và
      mạch gạch **lõm xuống**, không lồi lên.
- [ ] Đứng giữa sân nhìn lên mặt tường các tầng: có thấy cùng một vết lặp đi lặp lại đến khó chịu không.
- [ ] Ở góc tường và chỗ hai khối giáp nhau, bề mặt chạy liền, không có đường cắt ngang hoa văn.
- [ ] Ván cửa chạy dọc, không nằm ngang.

### Bake ánh sáng (bốn cảnh, làm sau khi chạy xong lệnh kiểm tra lần đầu)

**Bản bake của mốc 1 không dùng được nữa**: khung nhà, đồ và đèn đã đổi. Nếu chép `main.lmbake` hay `main*.exr` cũ sang
thì xóa đi. **Bản bake làm trước mốc 4 cũng bỏ**, cả bốn cảnh: mốc 4 bày thêm nhiều món ở mọi khu, bake cũ không có bóng của chúng.
Bake đủ cả bốn cảnh dưới đây, rồi mang kết quả về máy làm việc (mục 8).

**Bản bake và ảnh đối chiếu chụp trước khi bảng nút thang máy sáng lên cũng bỏ:** chỗ đó có thêm một đèn, nên bake cũ và ảnh
`assets\reference\thang_may.jpg` cũ không còn khớp. Bake lại rồi chạy lại lệnh kiểm tra thì cả hai đều mới.

Bake là để Godot tính sẵn ánh sáng và bóng rồi ghi vào file. Ước chừng vài phút tới nửa giờ trên GTX 1650 (chưa đo).

**Trước khi bake**, theo đúng thứ tự:

1. Cho Godot dùng card GTX 1650: Windows Settings > System > Display > Graphics, thêm `Godot_v4.8-stable_win64.exe`
   (bản không có `_console`) và cả bản `_console.exe`, mỗi file chọn **High performance**. Rồi xem mục 7: nếu lần
   kiểm tra đầu chạy bằng card Intel thì chạy lại lệnh kiểm tra, xong mới làm tiếp.
2. Đi dạo một vòng bằng lệnh `-Choi` (mục 3), chụp vài màn hình (Win+Shift+S): hành lang bắc, căn 203, sân.
   Lưu lại với tên có chữ `truoc`. Thoát game.
3. Giữ lại kết quả, vì lần kiểm tra sau **ghi đè** `ket-qua.txt`:

   ```powershell
   Copy-Item ket-qua.txt ket-qua-truoc-bake.txt
   ```

**Bake bốn lần, ở bốn cảnh khác nhau.** Lần một là toà nhà kể cả sân thượng (`main.tscn`), lần hai là nhà xe (`nha_xe.tscn`), lần ba là
con hẻm (`hem.tscn`), lần bốn là đoạn hành lang tầng 4 dài thêm (`tang4_dai.tscn`). Mỗi cảnh có đúng một node LightmapGI, và nó chỉ bake phần của mình. Thiếu lần nào thì khu đó vẫn như chưa bake.

**Lần một, toà nhà:**

1. Bấm đúp file `Godot_v4.8-stable_win64.exe` (bản không có `_console`). Cửa sổ Project Manager hiện ra: bấm
   **Import**, chọn file `project.godot` của dự án, bấm **Import** hoặc **Open** lần nữa. Lần sau dự án có sẵn trong danh sách.
2. Khung **FileSystem** (góc dưới bên trái): mở `src`, `main`, bấm đúp **`main.tscn`**.
3. Khung **Scene** (góc trên bên trái) hiện cây node. Bấm mũi tên cạnh **KhuNha**, rồi bấm một lần vào **LightmapGI**.
4. Nhìn thanh công cụ ngay trên khung hình 3D ở giữa (không thấy khung 3D thì bấm chữ **3D** trên cùng): có nút
   **Bake Lightmaps**. Bấm.
5. Lần đầu nó hỏi chỗ lưu: để nguyên tên `main.lmbake` trong `src/main`, bấm **Save**. Máy sẽ chậm; chờ thanh
   tiến độ chạy hết, đừng bấm Cancel.
6. Kiểm là bake xong thật (ô kiểm đầu tiên bên dưới), rồi bấm **Ctrl+S** để lưu cảnh. **Quên bước này thì game vẫn như chưa bake.**

**Lần hai, nhà xe:**

7. Khung **FileSystem**: mở `scenes`, `areas`, bấm đúp **`nha_xe.tscn`**. Khung **Scene**: kéo xuống cuối, bấm vào **LightmapGI**
   (mục cuối cùng trong `NhaXe`, dưới `PhanChieu`), rồi **Bake Lightmaps**. Để nguyên tên `nha_xe.lmbake` trong `scenes/areas`, bấm **Save**, chờ xong, **Ctrl+S**.
   Cảnh này mở riêng thì trời xám sáng quanh nó, đó là trời của trình soạn thảo, không phải lỗi.

**Lần ba, con hẻm:**

8. Cũng trong `scenes`, `areas`, bấm đúp **`hem.tscn`**. Khung **Scene**: bấm vào **LightmapGI** (mục cuối cùng trong `Hem`), rồi
   **Bake Lightmaps**. Để nguyên tên `hem.lmbake` trong `scenes/areas`, bấm **Save**, chờ xong, **Ctrl+S**.

**Lần bốn, đoạn hành lang tầng 4 dài thêm:**

9. Cũng trong `scenes`, `areas`, bấm đúp **`tang4_dai.tscn`**. Khung **Scene**: bấm vào **LightmapGI** (mục cuối cùng trong `Tang4Dai`),
   rồi **Bake Lightmaps**. Để nguyên tên `tang4_dai.lmbake` trong `scenes/areas`, bấm **Save**, chờ xong, **Ctrl+S**. Đoạn này nhỏ nên nhanh.
   Trong `main.tscn` nó bị ẩn sẵn (chỉ hiện ở mức lấn 3): để nguyên như vậy.

**Xong cả bốn lần:**

10. Đóng Godot. Chạy lại lệnh kiểm tra ở mục 3: các ảnh đối chiếu và số `BENCH` lần này mới là số dùng được.
    Rồi đi dạo lại bằng `-Choi` và chụp đúng những chỗ đã chụp ở trên để so.

Bake tạo `main.lmbake` và ảnh `main*.exr` trong `src\main\`, `nha_xe.lmbake`, `hem.lmbake`, `tang4_dai.lmbake` và ảnh `nha_xe*.exr`, `hem*.exr`, `tang4_dai*.exr` trong `scenes\areas\`, và sửa
`main.tscn`, `nha_xe.tscn`, `hem.tscn`, `tang4_dai.tscn`: giữ lại hết, và mang cả
thư mục dự án về máy làm việc (mục 8).
Sau này đèn hay đồ đạc đổi chỗ thì phải bake lại.

- [ ] Bake xong thật khi có **đủ ba điều**: có file `src\main\main.lmbake` (lần hai: `scenes\areas\nha_xe.lmbake`, lần ba: `scenes\areas\hem.lmbake`, lần bốn: `scenes\areas\tang4_dai.lmbake`); không có hộp thoại cảnh báo nào hiện ra; và
      dòng `Done baking lightmaps in ...` **cuối cùng** trong khung Output ghi thời gian khác 0. Riêng dòng này chưa nói
      lên gì: Godot in nó cả khi hỏng, và in một dòng gần 0 giây ngay lúc mới hỏi chỗ lưu (bỏ qua dòng đầu đó).
      Có cảnh báo thì chụp lại, gửi kèm. Xong thì ghi lại thời gian của dòng cuối.
- [ ] Trước và sau khi bake đều nhìn thấy đường đi; không chỗ nào đen kịt hay cháy trắng.
- [ ] Đủ cả nhà, không chỉ tầng 2: nhìn kỹ **mảng tường bắc tầng 5 cạnh cửa 503** và **gầm, mặt bậc cầu thang giữa tầng 3 và 4**.
      Chỗ nào sáng đều như chưa bake, đen kịt, hoặc lem vệt vuông là lưới gộp trong `assets\khung\` không có lightmap: ghi lại.
- [ ] Chỗ nối hai bản bake, ở lối vào nhà xe: sàn, hai mép cửa và tường quanh cổng không có đường sáng gãy khúc; hành lang tây
      không có vệt trời xanh trên sàn trước cổng; từ trong nhà xe nhìn ra và từ ngoài nhìn vào đều hợp lý.
- [ ] Chỗ nối ở cổng ra hẻm: nền và hai mép cổng không có đường sáng gãy khúc.
- [ ] **Sân thượng sau khi bake phải tối như đêm**, chỉ sáng ấm quanh cửa buồng thang; giếng trời thì vẫn sáng như trước. Mái mà sáng
      xanh đều như ban ngày, hoặc giếng trời tối đen, là tấm sáng `troi_gieng` không được bake đúng: chụp gửi lại.
- [ ] Sau khi bake: không có vệt sáng lọt ở chân tường, không có đốm loang lổ hay đường nối lộ trên tường và sàn.
- [ ] Dép, ghế nhựa, di ảnh, vỏ tivi, đồ thờ trên bàn thờ (những thứ không bake) không sáng hay tối lệch hẳn so với chỗ chúng đứng.

### Đi dạo tầng 2 (tắt đèn pin mà đi)

- [ ] Hành lang bắc: vũng sáng xanh dưới từng đèn, quãng giữa tối hơn. Cửa lá sách, dép, chậu cây, chuồng cọp có
      đồ phơi đều đứng trên sàn hoặc sát tường, không lơ lửng, không cắm vào nhau.
- [ ] Góc tây nam: ống đèn chớp vài cái rồi yên ít nhất 5 giây. Tường, ống đèn và tiếng ù tắt sáng **cùng lúc**, các ống
      khác không chớp theo. Nhìn có khó chịu, nhức mắt không.
- [ ] Căn 203: bàn hai chỗ, một ghế phủ khăn trắng, hai vỉ thuốc, bàn thờ, tivi, quạt trần quay chậm, đúng chiều.
      Đi quanh bàn không bị kẹt.
- [ ] Mưa chỉ rơi trong giếng trời, không lọt vào hành lang, có gợn nước trên nền sân. Nhìn lên, nhìn ngang, nhìn
      xuống đều thấy vệt mưa hợp lý, không to như que.
- [ ] Nền sân bóng ướt, có soi đèn. Mưa không lọt vào phòng bảo vệ.
- [ ] Bóng dưới dép và ghế nhựa mềm, không nhấp nháy, không lộ viền vuông.
- [ ] Đi lại gần rồi lùi xa các món nhỏ (dép từ 18 m, thảm 14 m, biển số cửa 22 m): có thấy chúng hiện ra, biến mất đột ngột không.
      Đèn, cửa và bàn thờ nhìn chéo qua giếng trời thì không bao giờ được mất.
- [ ] Màn hình trên 60 Hz: đi thẳng và đi ngang nhìn vào tường, hình lướt đều, không giật; xoay chuột không thấy trễ.
- [ ] Vùng tối và quầng đèn: chuyển màu mịn, không thành từng sọc.
- [ ] **Vật che khuất** (thứ sau tường đặc không được vẽ): đi sát mép cửa, mép tường, đầu cầu thang, và cúi nhìn qua lan can, quay
      chuột nhanh. Không món nào, mảng tường nào biến mất khi đáng ra phải thấy. Có thì chụp lại, ghi chỗ đứng; để chắc là do nó,
      mở `project.godot` bằng Notepad, đổi `use_occlusion_culling=true` thành `false`, xem lại chỗ đó, rồi đổi về như cũ.

### Đi dạo mặt trệt và nhà xe (tắt đèn pin mà đi)

- [ ] Phòng bảo vệ: vào game là thấy ngay bàn trực. Phòng ấm hẳn so với hành lang. Quạt bàn quay quanh trục của nó, không
      lắc, không văng khỏi lồng. Đi quanh ghế và giường không kẹt; ra vào cửa không vướng.
- [ ] Từ giữa sân nhìn vào cửa kính: thấy rõ ghế sau bàn. Kính gần như trong, không đục, không nhấp nháy; không đi xuyên qua được.
- [ ] Bảng tin: đọc được tờ thông báo cúp nước ở giữa. Hộp thư: tên nằm gọn trong ô nhãn, đủ dấu; góc trên bên phải dãy
      thiếu một hộp (cố ý). Bảng nút thang máy: 1 ở dưới tới 5. Biển "TẠP HÓA CÔ BA" và "BẢO VỆ" không chìm, không tràn khung.
- [ ] Bảng nút thang máy giờ sáng hơn trước (thêm một đèn yếu, lạnh ở cạnh nó): tắt đèn pin vẫn đọc được số, mà chỗ đó vẫn là một góc
      tối của hành lang, không thành vũng sáng lạ. Ảnh "Lúc bình thường" của thang máy sáng giống như khi đứng đó.
- [ ] Biển số 101 đến 106 đúng cửa, chữ xuôi.
- [ ] Nhà xe (đêm 1, hoặc F5): số ô đọc xuôi khi đứng ở lối đi giữa, số 7 trước xe phủ bạt xanh. Xe đứng trên nền, có bóng
      dưới bánh, không lún. Trần thấp nhưng không cụng. Đèn chớp dễ chịu; lúc nó tắt vẫn thấy lối đi.
- [ ] **F3 trong nhà xe:** lệnh đo đã quay một vòng ở lối vào (`BENCH_KHU ten=nha_xe`). Bấm F3, đi vào tận cuối rồi quay lại nhìn ra:
      ghi lại nếu FPS thấp hơn hẳn số đó, và VRAM (trước và sau khi bake).
- [ ] Vào phòng bảo vệ và nhà xe: tiếng mưa nhỏ và đục lại; bước ra thì rõ lại.

### Cổng khu

Các mục trên có bấm F5, mà F5 mở hết cổng cho tới khi sang đêm mới. Để chắc chắn, **thoát game, đổi tên `luu.json`, `luu.json.bak` (và `luu.json.tmp` nếu có)** (xem mục 5) để bắt đầu
lại từ ca làm quen, mở lại, chưa bấm F5, sau đó mới làm phần này.

- [ ] **Ca làm quen:** sáu cổng đều đóng: ra hẻm (nam), nhà xe (tây), và ở chân mỗi vế thang đi lên từ tầng 2, 3, 4, 5. Nhìn xuyên
      qua song được, đẩy, chạy, đi xiên vào đều không lọt. Khi chưa bấm F5 bạn chỉ thấy ba cổng đầu.
- [ ] **Đêm 1:** hiện "Đêm nay mở thêm: Nhà xe" và nghe tiếng sắt kéo từ phía tây. Cổng nhà xe đã xếp gọn về một bên, đi qua
      được. Mở sổ: dòng đó ở chân trang.
- [ ] **Đêm 2 đến 5** (chốt liên tiếp ở bàn trực): mỗi đêm chỉ cổng mới mở của đêm đó có tiếng sắt kéo (đêm 4 là
      cổng tầng 5 và sân thượng). Chơi hết kết thúc rồi bấm "Ca mới": về ca làm quen, các cổng đóng lại, không tiếng.
- [ ] Đang đứng **trong nhà xe** mở sổ thì không chốt được, nên không ai bị nhốt sau cổng. Chốt ở bàn trực xong bạn luôn
      về phòng bảo vệ.
- [ ] Bấm F5: mọi cổng mở. Phần sắt xếp lại nhìn có ra một xấp song sắt không, hay bẹp dúm khó coi.
- [ ] Alt+F4 không làm sai lệch đổi trạng thái trước khi cửa sổ đóng.

### Đi dạo tầng 3, 4, 5 (bấm F5 trước, tắt đèn pin mà đi)

- [ ] Ba tầng nhìn khác nhau rõ, không có cảm giác một tầng chép ra ba lần. Tầng nào thích nhất, tầng nào chán.
- [ ] Đứng giữa sân nhìn lên, và đứng ở lan can tầng 5 nhìn xuống: đủ bốn tầng, không tường nào nhấp nháy, thiếu hay
      vẽ chồng. Lướt nhanh chuột: không mảng tường hay lan can nào biến mất rồi hiện lại.
- [ ] Hành lang nam tầng 4 tối nhưng vẫn thấy đường đi; gạch vỡ không làm khựng chân, không nhấp nháy trên sàn.
- [ ] Ống đèn đã chết nhìn xám, không phát sáng, không ù.
- [ ] Biển số: 301 đến 307, 401 đến 407, 501 đến 507. Chữ đọc xuôi, đúng cửa.
- [ ] Căn 303: máy khâu, bàn cắt, áo cưới. Căn 403: tìm được vạch chiều cao. Căn 503: ảnh trên tường đúng chiều.
- [ ] Vào căn 303, 403, 503: tiếng mưa nhỏ và đục lại, bước ra thì rõ lại, như căn 203.
- [ ] Bậc thang: chân không lún hay lơ lửng rõ rệt; lan can trên cùng có trụ ở hai đầu.

### Sân thượng (bấm F5 trước, tắt đèn pin mà đi)

- [ ] Bước ra khỏi buồng thang: thành phố hiện ra đủ lớp gần xa, cửa sổ sáng lác đác, đèn đỏ trên nóc cao, ba bảng đèn chữ (KHÁCH SẠN,
      RẠP HÁT, TIỆM MÌ). **Có muốn đứng lại ngắm không?** Chỗ nào trông giả, chỗ nào trống.
- [ ] Trời đầy mây thấp ửng cam ở phía tây; không có đường nối dọc trên trời, không vỡ dải màu, không quá sáng.
- [ ] Đi dọc cả vòng tường chắn, cúi nhìn xuống bốn phía: thấy mái nhà và đường, không thấy mép thế giới, không có nhà lơ lửng. Cửa sổ
      ở xa không lấp lánh khi xoay chuột.
- [ ] Cố leo qua tường chắn, lan can quanh giếng trời, cả ở mái căn 503: không rơi được.
- [ ] Quần áo trên dây đung đưa nhẹ, cùng chiều, không giật, không rách ở vai áo. Đi xuyên qua được (cố ý).
- [ ] Mưa rơi quanh bạn, không rơi trong buồng thang; vòng nước chỉ có trên nền, không lơ lửng trên miệng giếng. Đi nhanh có thấy
      đám mưa chạy theo không. Cúi nhìn qua tường chắn: không thấy vệt mưa đứt giữa trời.
- [ ] Từ mái đi xuống vế thang cuối, nhìn vào hành lang tầng 5: không có mưa rơi trong nhà.
- [ ] Đi từ mái chính sang mái căn 503 và quay lại: mưa liền mạch ở cả hai mái, không nhảy chỗ.
- [ ] Đi lên vế thang cuối: tiếng mưa trong buồng thang nhỏ và đục, bước ra mái thì rõ hẳn.
- [ ] Vũng nước và nền ướt có soi trời. Vũng nào trông như lỗ đen thì ghi lại.
- [ ] Từ hành lang tầng 4 và 5 nhìn lên qua miệng giếng: thấy vài ngọn nhà cao và cột phát sóng.
- [ ] **F3 trên sân thượng:** đứng cạnh ghế bố, rồi ở góc đông bắc nhìn chéo xuống giếng trời, xoay chậm một vòng; ghi FPS thấp nhất và VRAM.

### Con hẻm (bấm F5 trước, tắt đèn pin mà đi)

- [ ] Qua cổng, đi tới tận rào cuối hẻm và quay lại: không kẹt, không lọt qua rào, không trèo được tường. Đứng ở cổng không bị kẹt.
- [ ] Mặt trước chung cư nhìn từ giữa hẻm: đủ bốn tầng cửa sổ, chuồng cọp, bảng "CHUNG CƯ SỐ 9" đọc rõ, không tràn khung.
- [ ] Tên tiệm trên các tấm biển nằm gọn trong khung, đủ dấu; chữ "HỦ TIẾU" nằm trên xe.
- [ ] Vũng sáng dưới cột đèn khớp với bóng đèn. Xe hủ tiếu có đèn ấm, có hơi bốc từ nồi, có bóng dưới chân.
- [ ] Áo mưa phủ trên ghế: thoạt nhìn có giật mình không.
- [ ] Mưa chỉ rơi giữa hẻm, không rơi xuyên mái hiên; tiếng mưa rõ. Đi từ hẻm qua cổng tới giữa sân: tiếng
      nhỏ dần đều, không có chỗ nào bật tắt; mưa nhìn qua cổng không tự hiện ra hay biến mất.
- [ ] Hơi trên nồi nước lèo nở to dần khi bay lên.
- [ ] Trong lúc đi cầu thang từ tầng 3 lên 5, nhìn xuống sân: nhà xe và hẻm không biến mất trước mắt (chúng được ẩn khi khuất).
- [ ] **F3 trong hẻm:** đứng ở cổng nhìn dọc hẻm, rồi ở xe hủ tiếu quay lại nhìn chung cư; ghi FPS thấp nhất và VRAM.

### Đồ vật

119 món nằm trong `assets\models\`; xem trước ở `docs\xem-truoc\do-vat.png` (chưa có các món thêm ở mốc 4). Dòng `LOAD OK` không đếm chúng.
Muốn xem riêng: mở dự án bằng Godot, bấm đúp một file `.glb` trong khung FileSystem.

- [ ] Bước nhập tài nguyên không có dòng lỗi nào nhắc tới `assets/models` hay `assets/khung`.
- [ ] Tường, bậc thang, lan can đều **nhìn thấy**. Chỗ nào vô hình mà vẫn chặn người, hoặc màu trắng trơn, là lưới gộp trong
      `assets\khung\` nhập hỏng: ghi lại tầng nào, mặt nào.
- [ ] Mở `dep`, `ban_tho`, `di_anh_liec`: có màu và hình vẽ như ảnh xem trước, không chỗ nào thủng hay lộn mặt.
- [ ] Trong `assets\models\` không có thêm file `.png` nào sau khi nhập (có thì cài đặt `.glb.import` không được dùng).

### Đồ bày thêm ở mốc 4 (bấm F5 trước)

Xem sau khi bake. Ở mọi khu: không món nào lơ lửng, cắm vào nhau, nhấp nháy hay làm vướng chân; lá cây và nét chữ mảnh không có đốm đen.
Món nào làm bạn tưởng là sai lệch phải chụp thì ghi lại.

- [ ] **Mặt trệt và sân:** kệ đồ trong phòng bảo vệ, bảng phấn và két nước trước tiệm tạp hoá, góc thư không người nhận, bảng đồng hồ điện, chổi và xô,
      góc giặt, chậu hoa giấy, nắp cống có lá.
- [ ] **Nhà xe:** bàn giữ xe, kệ đồ nghề, xe đạp cũ. Hai vết dầu không chớp khi nhìn từ xa.
- [ ] **Tầng 2:** đồng hồ điện và xe đạp nhỏ có đứng sát tường, không vướng lối đi không.
- [ ] **Căn 203:** tờ lịch bloc, kệ rửa mặt, nửa giường trống. Chỗ tối có cần đèn pin mới thấy không.
- [ ] **Tầng 3:** ván cờ tướng đang dở, kệ giày và tranh trẻ con trước nhà 302.
- [ ] **Căn 303:** đọc được chữ trên thiệp cưới và bao thư, chữ không tràn mép, không chìm. Áo sơ mi cắt dở, lai áo ghim kim.
- [ ] **Tầng 4:** vữa rơi, khung sắt cửa sổ gỉ, bốn đồng hồ điện mà chỉ một cái còn nối dây.
- [ ] **Căn 403:** cặp đi học trên phản, ba bức vẽ và một chỗ trống, thau hứng nước có thuyền giấy, chữ "Na: 1 m 12" cạnh vạch trên cùng.
- [ ] **Tầng 5 và căn 503:** chổi, ki, xô xếp ngay ngắn. Trong căn 503: cuốn sổ mở, bức vẽ và vạch đếm ở đầu giường, năm móc chìa khoá cạnh cửa.
- [ ] **Sân thượng:** vườn rau thùng xốp, chuồng bồ câu bỏ không, tôn và gạch ở góc đông nam.
- [ ] **Hẻm:** ra khỏi cổng nhìn hai bên: giàn bông giấy, chữ sơn quảng cáo và trang thờ nhỏ trên vách phòng bảo vệ; chồng ghế sau xe hủ tiếu, lá rụng.
- [ ] Từ sân thượng nhìn xuống hẻm, và từ hẻm nhìn lên: ăng-ten, chòi tôn trên mái nhà phố có thấy rõ không. Không thấy gì thì có thể bỏ bớt cho nhẹ.
- [ ] Đọc đồ vật trong bốn căn rồi tự kể lại: bạn hiểu chuyện gì ở mỗi nhà? Chỗ nào khó hiểu?

### Hiệu ứng nhỏ (bấm F5 trước)

- [ ] **Nước nhỏ giọt:** quanh giếng trời và mép mái hiên trong hẻm có giọt rơi thẳng, bắt đầu đúng ở mép, không xuyên qua lan can.
- [ ] **Côn trùng:** vài con bay quanh đèn cổng phía sân và ống đèn hành lang nam tầng 5, mỗi con một nhịp.
- [ ] **Sương thấp:** trong hẻm và dải mái phía tây, mờ, không thấy mép tấm; đất dưới xe hủ tiếu vẫn nhìn rõ. Lúc trời sáng ở kết thúc, sương không
      thành mảng tối.

### Tám góc ngắm

Góc chỉ có tên từ đêm khu đó mở, bấm F5 không đủ. Muốn thử cả tám thì vào thẳng đêm 5 (cách làm ở phần "Lưu game và album"), rồi bấm F5.

- [ ] Đứng ở từng góc rồi giơ điện thoại chụp: màn hình hiện tên góc.

      | Tên góc | Đứng ở đâu |
      |---|---|
      | Trời qua giếng trời | giữa sân, nhìn lên |
      | Mâm cơm dọn cho hai người | trong cửa căn 203, nhìn vào |
      | Hàng hộp thư | hành lang bắc tầng trệt |
      | Nhà xe lúc khuya | lối vào nhà xe, nhìn chếch vào trong (từ đêm 1) |
      | Áo cưới còn dang dở | cửa căn 303, nhìn vào (từ đêm 2) |
      | Sân nhìn từ tầng năm | lan can tầng 5, nhìn xuống (từ đêm 4) |
      | Phố đêm từ sân thượng | góc tây nam mái, nhìn ra phía tây (từ đêm 4) |
      | Đèn đỏ cuối hẻm | gần xe hủ tiếu, nhìn về cuối hẻm (đêm 5) |

- [ ] Chốt sổ rồi mở trang "Album": ảnh góc ngắm được cất dù chưa đánh dấu "Album", dưới ảnh có tên góc. Nó không bị tính là ảnh báo nhầm.
- [ ] Góc nào không đáng đứng lại, hoặc tên góc hiện ra khi ảnh chụp thứ khác: ghi lại.

### Âm thanh

- [ ] Đi trên gạch (hành lang) nghe gọn, hơi vang; xuống cầu thang và ra giữa sân (xi măng) nghe đục, có tiếng cát.
- [ ] Đi thường khoảng ba bước một giây, chạy gần bốn bước một giây. Nhịp có khớp tốc độ không, có dày quá không.
- [ ] Đứng yên, hoặc đi thẳng vào tường và giữ phím: **không** có tiếng bước. Đi xiên dọc theo tường thì vẫn có.
- [ ] Các bước liền nhau không giống hệt nhau. Tiếng không bị rè hay "bụp".
- [ ] Mở sổ, Esc, hoặc sang đêm mới: tiếng bước dừng, không vang thêm bước nào.
- [ ] Mỗi lần chụp được một tấm có một tiếng "tách" kép, nghe rõ và không chói.
- [ ] Mưa nghe được khắp hành lang và sân; bước vào căn 203 thì nhỏ và đục dần trong khoảng một giây, bước ra thì
      rõ lại. Đứng nghe một phút: có nhận ra chỗ lặp không, có tiếng vang kim loại không.
- [ ] Đứng dưới ống đèn nghe ù, đi xa vài mét thì hết. Trong căn 203 nghe quạt trần. Có giống thật không?
- [ ] **Tiếng riêng từng khu:** tivi sau cửa 301, tủ lạnh sau cửa 103, dế ngoài sân, giọt nước ở phía nam tầng 4, gió trên mái, nồi nước lèo trong hẻm.
      Đều nhỏ hơn bước chân, không nghe thấy chỗ nối vòng.
- [ ] **Tiếng thỉnh thoảng:** thạch sùng ngoài sân, xe máy chạy xa, tấm tôn kêu. Đứng yên hai ba phút: có quá dày hay làm giật mình không.
- [ ] Tiếng khu này không lọt rõ sang tầng khác: ở tầng 2 không nghe tivi, ở tầng 5 chỉ nghe gió mái rất nhẹ.

### Lưu game và album

Đóng game trước khi đụng vào file trong thư mục lưu, vì lúc đóng game ghi đè `luu.json`. Trước khi thử, chép cả thư mục lưu
sang chỗ khác nếu muốn giữ lượt đang chơi.

- [ ] **Chơi tiếp:** chốt sổ hết ca làm quen, sang đêm 1, Alt+F4. Mở lại: hiện "Đêm 1" và "Đêm nay mở thêm: Nhà xe", nghe tiếng sắt kéo
      (cổng này mở đúng đêm 1), sổ trống.
- [ ] **Thoát ở trang kết quả:** chốt đêm 1, chưa bấm "Đêm tiếp theo" thì Alt+F4. Mở lại: vào đêm 2, không chơi lại đêm 1.
- [ ] Lúc vào đêm có câu "Thoát giữa ca thì lần sau chơi lại từ đầu ca này, ảnh đang chụp sẽ mất."; bấm Esc thì menu cũng có câu đó.
      Chữ nằm gọn trong màn hình, đọc kịp, không đè lên nút hay chữ khác.
- [ ] **Vào thẳng đêm 5:** đóng game, mở `luu.json` bằng Notepad, thay hết bằng đúng dòng sau rồi lưu (giữ tên `luu.json`,
      không để Notepad thêm `.txt`):

      ```json
      {"version":1,"night":5,"encroachment":0,"found":[]}
      ```

      Mở game: hiện "Đêm 5" và "Đêm nay mở thêm: Hẻm". **Chỉ cổng hẻm có tiếng sắt kéo**; cổng nhà xe và các cổng cầu thang
      mở sẵn, không kêu. Bốn sai lệch của đêm 5 đang lạ.
- [ ] **File hỏng:** đóng game, xoá vài chữ cuối trong `luu.json` rồi lưu. Mở game: có câu "đang chơi tiếp từ bản lưu trước",
      thư mục có thêm file `luu-hong-....json`. Làm hỏng cả `luu.json` và `luu.json.bak`: có câu "File lưu bị hỏng...", vào ca
      làm quen, thư mục có thêm hai file `luu-hong-`, không file nào bị mất.
- [ ] **Album:** đánh dấu hai tấm "Album", chốt sổ. Trang "Album" trong sổ có hai tấm đó (cộng ảnh chụp đúng góc ngắm, nếu có), ảnh không lộn ngược hay sai màu;
      bấm một tấm thì hiện lớn kèm "Đêm N, tấm M". Đi được tới nút trong trang bằng mũi tên và Enter. Thư mục `album` có
      `demN_M.jpg` (ảnh góc ngắm có thêm tên góc ở đuôi). Thoát game, mở lại: ảnh vẫn còn. Khi có trên 12 tấm, nút "Trước", "Sau" lật trang và không khựng lâu.
      Ở trang đầu nút "Trước" mờ đi, ở trang cuối nút "Sau" mờ đi: vẫn đọc được chữ, vẫn cùng màu giấy.
- [ ] **Không ghi được file lưu:** đang chơi một đêm (đừng chọn đêm 4 hay đêm 5), bấm Alt+Tab ra tạo một **thư mục** tên `luu.json.tmp` trong thư mục lưu, rồi chốt sổ.
      Trang kết quả có câu "Không ghi được file lưu...". Sang đêm kế, câu đó hiện ở tin đầu đêm, khi Alt+Tab rồi quay lại và trong menu Esc, thay cho câu
      "Thoát giữa ca...". Xóa thư mục đó, chốt sổ lần nữa: từ đêm sau lại là câu "Thoát giữa ca...".

### Tòa nhà lấn dần (F6)

Từ đêm 2 trở đi, bỏ sót hay chụp nhầm nhiều thì đầu đêm sau tòa nhà đổi, và ghi chú của Bảy có thêm **đúng một câu** nói rõ là khỏi chụp.
Muốn xem ngay: vào chơi, bấm **F5** mở cổng, rồi bấm **F6** để lên từng mức (cửa sổ dòng lệnh in `DEBUG mức lấn: N`). F6 không đổi ghi chú.

- [ ] **Mức 1:** cả tòa nhà tối hơn, nhạt màu, sương dày hơn một chút. Đèn chập chờn góc tầng 2 yếu đi, đèn chập chờn giữa nhà xe tắt hẳn và
      im tiếng ù. Tắt đèn pin vẫn nhìn ra đường đi và đồ vật. Sang mức kế mà không thấy khác gì, hoặc tối tới mức không đọc được biển số
      phòng: ghi lại, số chỉnh nằm ở đầu `src\world\encroachment.gd`.
- [ ] **Mức 2:** cửa **404** và **504** (hành lang bắc, gần cầu thang) hé vào trong, khe hở là một khoảng tối; rọi đèn pin vào thì thấy vách
      hốc, không thấy trời hay phòng khác, và không chui vào được. Đứng yên một hai phút thì nghe tiếng bản lề kẹt hoặc tiếng động trầm ở
      xa: nhỏ, không giật mình. To quá hoặc không nghe thấy gì thì ghi lại.
- [ ] **Mức 3:** đầu phía đông của hành lang bắc tầng 4 (cạnh cửa 404) không còn tường, dài thêm 5 m, cuối có một ống đèn. Đi vào hết đoạn rồi
      quay ra: không vấp, không khựng ở chỗ nối, không lọt xuống. Chỗ nối không có vạch đen hay vạch sáng.
- [ ] Từ mái căn 503 cúi qua tường chắn phía đông: thấy mặt ngoài của đoạn đó như một khối tường, không đen kịt và không sáng bừng.
- [ ] Đang **đứng trong đoạn dài thêm** mà bấm F6 về mức 0: bạn được đưa về phòng bảo vệ, không kẹt trong tường. Lên lại: tường đã liền như cũ,
      mảng tường ấy liền màu với phần bên cạnh, cửa 404 và 504 đóng kín, đèn và màu trở lại y như đầu.
- [ ] Ở mức 3, chụp cửa hé và đoạn hành lang: dòng `PHOTO ids=[]`. Nhìn chúng, bạn có tưởng là sai lệch phải chụp không, dù đã đọc ghi chú?
- [ ] **Sau khi bake, ở mức 0:** cửa 404 so với 405 đến 407, và 504 so với 506, 507: cùng độ sáng, cùng màu gỗ, bóng dưới chân giống nhau. Hai cửa
      này không bake (để còn hé ra được); lệch hẳn thì chụp cả hai bên gửi lại.
- [ ] Bóng phản chiếu trên sàn gạch hành lang bắc tầng 4: chơi sang đêm mới có mức lấn khác (hoặc F6 lúc đứng ở phòng bảo vệ) rồi lên xem, sàn trước cửa
      404 không còn soi hình cánh cửa đóng, và ở mức 3 phản chiếu không gãy khúc ngay chỗ nối vào đoạn mới.
- [ ] Mức 3, xem vết ố trên trần hành lang bắc tầng 4 (`dau_chan_tran`): đây là chỗ có ít ánh sáng dư nhất, vẫn phải thấy được khi tắt đèn pin.
- [ ] Bật F3 ở mức 3, đứng ở hành lang bắc tầng 4 nhìn vào đoạn mới: FPS so với mức 0.

### Một lượt chơi trọn (đừng bấm F4)

F4 ghi đè trạng thái sai lệch của đêm cho tới khi sang đêm mới. Làm phần này trước phần "Chụp ảnh".
Bắt đầu từ lượt mới: đóng game, đổi tên `luu.json`, `luu.json.bak` (và `luu.json.tmp` nếu có).

**Ca làm quen**

- [ ] Vào game thấy chữ "Ca làm quen". Đi một vòng, chụp vài tấm; lúc giơ máy có số "Ảnh: n/40".
- [ ] Lời nhắc ở lại đến khi làm xong từng việc. Lại bàn bấm E đọc ghi chú, ra ngoài chụp, giữ Ctrl, Tab đánh dấu ảnh, về bàn bấm E chốt sổ.
      Thử ngồi và chụp trước khi đọc ghi chú. Các bước đã làm được bỏ qua. Đêm 1 trở đi không hiện nữa.
- [ ] Giữ Ctrl trái, mắt và đèn pin hạ từ 1,6 xuống 0,9 m trong 0,15 giây. Đi 1,1 m/s cả khi giữ Shift, bước thưa hơn.
      Vẫn chụp được, không lọt lan can hay cổng. Mở sổ hoặc menu giữ tư thế, thả Ctrl rồi đóng lại thì đứng. Sang ca đứng ngay.
- [ ] Ra hành lang bắc từng tầng, thử cả hai dãy số. Ca đầu chỉ đi trệt và tầng 2. Tầng 3 mở đêm 2, tầng 4 đêm 3, tầng 5 đêm 4.
      Gợi ý bỏ tầng hiện tại. Tầng khóa báo chưa mở, phím 6 luôn im kể cả đêm 3. Hai kết thúc đi được cả năm tầng.
- [ ] Đang giơ máy hay chụp thì không gọi được thang. Bấm E mở cửa, nhìn lá xếp và hai cánh kính, tự bước vào. Ở ngưỡng chưa chọn được tầng. Thử E khi cửa vừa khép để mở lại trước khi máy kéo.
- [ ] Đi cả hai chiều, kiểm nút sáng, ô số đổi mỗi giây một tầng, gờ và vệt sáng trôi ngược chiều. Không tối màn hình, không lộ hành lang.
      Rung nhẹ khi chạy và dừng, trĩu khi lên. Nghe cửa, máy kéo liên tục và tiếng keng. Esc dừng cả tiếng lẫn hình, đóng menu đi tiếp.
      Thử nhìn, nhích chân, ngồi, Tab, giơ máy. Không mở sổ hay máy. Tới nơi giữ chỗ đứng, tư thế, hướng nhìn. Tự đi ra.
- [ ] Đứng sát cửa, lùi xa hơn 2 m trong 1,5 giây rồi quay lại khi cửa đang khép. Kiểm các căn x03 khi thang đóng, không kẹt hoặc nhấp nháy.
      Thử đổi ca và hai kết thúc. Kiểm đồng hồ chỉ cộng 25 phút lần đầu vào khu.
- [ ] Ca đầu bấm E ở 207, nghe bản lề, vào phòng xem giường chiếu, tủ, bàn ấm chén, ghế, lịch, dép và đèn vàng. Đóng mở từ hai phía.
      Thử đứng ngay ngưỡng và cạnh cánh. Làm lại với 307, 407, 507. Rời tầng đó, ra hẻm nhìn lên trên phòng bảo vệ, không thấy phòng, ánh đèn hay khe tường.
- [ ] Ở trong từng căn, nhìn cánh cửa hoặc ô cửa rồi bấm E để đóng, đứng trong phòng kín, bấm E mở lại đi ra. Đứng vướng cánh thì mình tự lùi nhẹ một bước rồi cửa mới quay.
- [ ] Vào căn 407 rồi quay ra nhìn: một bóng đàn ông tóc ngắn đứng bên hành lang bắc, nhìn về phía mình. Khoảng một giây sau nó chạy vụt sang trái, 0,5 giây là tới tường cuối hành lang rồi mất. Mỗi đêm một lần, không tính vào hai lần bóng thoáng qua. Tắt bóng trong Tùy chọn thì không có.
- [ ] Bấm Tab ngay khi tin đầu ca còn hiện, đợi mười giây rồi đóng sổ: tin vẫn còn đó thêm vài giây cho đọc nốt.
- [ ] Bấm Tab: sổ mở ra như trang giấy cũ, chữ tiếng Việt đủ dấu, đọc rõ. Chọn ảnh thì hiện lớn bên phải.
      Ảnh mới ghi "Chưa phân loại". Đứng xa bàn trực thì không có nút "Chốt sổ", có dòng "Về bàn trực để chốt sổ".
- [ ] Trang "Lúc bình thường" ở ca làm quen có sáu ảnh kèm chú thích, chỉ của các khu đang mở (tầng 2, sân, tầng trệt), xếp ba cột. Bấm một
      ảnh: nó phóng to cả trang; bấm lần nữa: hiện lại đủ sáu, không thêm khu chưa mở. Đang phóng to mà đổi trang rồi quay lại cũng vậy.
      Đêm 1 thêm nhà xe (bảy ảnh), đêm 2 thêm tầng 3 (chín), đêm 3 thêm tầng 4 (mười hai), đêm 4 thêm căn 503
      và sân thượng (mười bốn), đêm 5 thêm hẻm (mười lăm): cuộn được tới ảnh cuối, và phóng to
      ảnh cuối rồi thu lại thì trang vẫn ở chỗ cũ. Dùng mũi tên đi tới ảnh khuất thì trang tự cuộn theo.
- [ ] Đêm 4 hoặc đêm 5: trang "Lúc bình thường" có ảnh "Căn 403, góc tivi", thấy rõ tivi đang nhiễu hạt, giống tivi thật trong căn 403 đêm đó.
- [ ] Chụp từ 10 tấm trở lên rồi bấm Tab: thấy ngay tấm mới nhất cùng ba nút của nó, không phải cuộn tay.
- [ ] Lại bàn trực trong phòng bảo vệ: hiện "E: mở sổ trực".
      Bấm Tab ở đó: sổ có nút "Chốt sổ" và không có dòng "Về bàn trực"; bấm Tab đóng lại.
      Bấm E, đánh dấu một tấm "Sai lệch", bấm "Chốt sổ": câu hỏi ghi đúng số ảnh. "Xem lại" quay về sổ.
- [ ] Bấm "Chốt": kết quả ghi "Đêm nay không có gì sai lệch", "Ảnh báo nhầm: 1" kèm ảnh nhỏ. Bấm Tab, rồi
      Esc: trang kết quả vẫn nguyên, chuột vẫn hiện. Nút "Đêm tiếp theo" nằm sát đáy trang.
- [ ] Bấm "Đêm tiếp theo": bạn về chỗ xuất phát trong phòng bảo vệ, hiện "Đêm 1" và "Đêm nay mở thêm: Nhà xe", sổ trống.

**Đêm 1**

- [ ] Bốn chỗ của đêm 1 trong bảng ở phần "Chụp ảnh" đều đang lạ, các chỗ khác bình thường. Chụp ít nhất hai chỗ, thêm một tấm chỗ bình thường.
- [ ] Trong sổ: chỗ lạ đánh dấu "Sai lệch", tấm thường đánh dấu "Album"; thử "Bỏ" một tấm thừa.
      Đổi trang qua lại, không lỗi.
- [ ] Trong lúc chơi không chỗ nào cho biết tổng số sai lệch.
- [ ] Chốt ở bàn trực: kết quả ghi số và tên tìm thấy, tên bỏ sót, không tính tấm "Album".
      Lần này xác nhận "Chốt" bằng Enter (chọn bằng mũi tên): trang kết quả hiện ra và không tự nhảy sang đêm kế;
      bấm Enter thêm một lần mới sang.
- [ ] Sang đêm kế: hiện "Đêm 2", bốn chỗ đêm 1 trở lại bình thường (xe ở ô số 7 lại đứng dưới đất), bốn chỗ của đêm 2 đang lạ, sổ trống. Chưa lại bàn trực mà bấm Tab
      thì không có nút "Chốt sổ".

**Đêm 2 và 3**

- [ ] Đêm 2: đi tìm bốn chỗ mà chưa nhìn bảng. Đêm 3 cũng vậy. Ghi chỗ nào thấy ngay, chỗ nào phải có bảng mới ra.
- [ ] Sang đêm 4: cả tám chỗ của đêm 2 và 3 trở lại bình thường.

**Đêm 4 và 5**

- [ ] Đi tìm bốn chỗ của mỗi đêm mà chưa nhìn bảng. Ghi chỗ nào thấy ngay, chỗ nào phải có bảng mới ra.
- [ ] Đêm 5 bắt đầu trong phòng bảo vệ: **ghế trống**, không có gì cạnh bạn, đi ra được ngay. Ra sân rồi quay lại nhìn qua kính: có
      người ngồi ở ghế của bạn. Đi về phía cửa phòng, vừa đi vừa nhìn: tới ngưỡng cửa thì người đó mất. Ra lại mà vẫn
      nhìn vào ghế thì ghế trống; quay đi chỗ khác rồi nhìn lại thì có người. Không lúc nào nó hiện ra ngay trước mắt.
- [ ] Đêm 5: chụp người đó từ sân qua kính thì `PHOTO` có `bong_nguoi_ban_truc`; chụp cái ghế khi đứng trong phòng thì không.
- [ ] Đêm 5: rọi đèn pin vào xe hủ tiếu: xe không có bóng, còn ghế nhựa quanh đó có. Hơi nồi vẫn bốc như thường.
- [ ] Đêm 5: góc tây bắc sân chỉ còn nền lành và miếu, đi qua chỗ cũ của cây không vướng gì vô hình.
- [ ] Đêm 5: chụp góc tây bắc trống (thấy cả nền chỗ gốc cây cũ) thì `PHOTO` có `cay_bang_doi_cho`; chụp tán cây ở chỗ mới từ hành lang tầng 2 cũng có.
- [ ] Đêm 5: đứng sát góc trống, chụp thẳng hàng hộp thư ở phía sau, không để lọt nền góc đó: `PHOTO ids=[]`.
- [ ] Đêm 5: ra hẻm quá 12 m rồi quay vào cổng vài lần: có khựng lúc tầng 3, 4 hiện lại không?
- [ ] Bốn chỗ của đêm 4 đã bình thường từ đêm 5. Chốt đêm 5, bấm "Đợi trời sáng": cả hai mươi chỗ bình thường.

**Ghi chú và đồng hồ** (mở lại game)

- [ ] Tờ giấy trên bàn: nằm phẳng trên mặt bàn, không chạm đèn hay sổ, chữ xuôi khi đứng phía ghế, đủ dấu, không tràn giấy.
      Đứng gần có đọc được không, giơ máy lên thì sao.
- [ ] Lần đầu bấm E ở bàn khi không nhìn trang sổ cũ và chưa chụp tấm nào: sổ mở ngay trang "Ghi chú nhận ca". Đóng rồi mở lại: mở ở trang ảnh.
- [ ] Giờ lúc nhận ca là 22:00. Ra hành lang nam: vẫn 22:00 (cùng khu "Sân"). Đi sang dãy hành lang bên: 22:25.
      Đi đi lại lại không tăng thêm; chụp một tấm tăng 7 phút. Ảnh chụp không dính đồng hồ.
- [ ] Đi một vòng cả chín khu (đêm sau hoặc bấm F5): giờ chỉ tăng khi tới khu mới, cầu thang không tính.
- [ ] Đầu mỗi đêm đi nhìn sàn sân ướt, sàn hành lang các tầng và hẻm: ảnh phản chiếu có thiếu cả một mảng khu nào không.
- [ ] Bật đèn pin ngay lúc đêm bắt đầu, đi vài bước rồi tắt: sàn ướt không còn giữ vệt sáng của đèn.
- [ ] Sang đêm mới (được đưa về phòng bảo vệ): tới nơi ngay, hình không trượt qua khu nhà.

**Các trường hợp khó**

- [ ] Giữ chuột phải rồi bấm Tab: máy hạ, sổ mở, con trỏ hiện. Bấm Tab lần nữa: chơi tiếp, máy không tự giơ.
- [ ] Mở sổ rồi bấm Esc: sổ đóng, chuột vẫn bị giữ (một lần Esc không làm hai việc).
- [ ] Alt+Tab lúc đang chơi rồi quay lại: hiện "Bấm chuột trái để chơi tiếp", bấm thì chơi tiếp, không chụp ảnh.
- [ ] Alt+Tab lúc đang mở sổ rồi quay lại: sổ còn đó; đóng sổ thì chơi được ngay.
- [ ] Chốt sổ khi chưa chụp tấm nào: hỏi "Chưa có ảnh nào. Chốt sổ trống?", chốt được, không lỗi.
- [ ] Bấm thật nhanh hai lần vào "Chốt": chỉ sang một đêm.
- [ ] Chụp đủ 40 tấm rồi chụp tấm thứ 41: hiện "Sổ đã đầy, bỏ bớt ảnh cũ", **không chớp trắng, không có tiếng chụp**, sổ vẫn 40 tấm. Bỏ một tấm thì chụp được.
      Mở sổ ngay lúc câu đó còn hiện rồi đóng lại: câu đó không hiện lại.
- [ ] Trong sổ chỉ dùng bàn phím (mũi tên, Enter) vẫn chọn được ảnh và bấm được nút.
- [ ] Đổi tên thư mục `assets\reference` rồi mở game: trang "Lúc bình thường" ghi "Chưa có ảnh khu này",
      không lỗi. Đổi tên lại sau khi thử.

### Hai kết thúc

Không cần chơi cả lượt: đóng game, chép thư mục lưu ra chỗ khác nếu muốn giữ, mở `luu.json` bằng Notepad, thay hết bằng một trong hai
dòng dưới đây rồi lưu (không để Notepad thêm `.txt`), mở lại game. Vào thẳng lúc trời bắt đầu sáng. Muốn thử lại thì thay lại dòng đó.

**Rời ca**

```json
{"version":1,"night":6,"encroachment":0,"found":["di_anh_nhin","ghe_quay_tuong","ao_mua_ngoi"]}
```

- [ ] Hiện "Trời sáng dần. Hết ca rồi, điện thoại đã cất đi.", nghe **một** tiếng sắt kéo từ cổng hẻm. Mọi cổng mở, không có sai lệch nào.
- [ ] Tờ giấy trên bàn, và sổ (E ở bàn, hoặc Tab ở bất cứ đâu), ghi "Cảm ơn đã nhìn kỹ. Bảy." Đầu sổ ghi 05:00. Sổ không có trang ảnh, không có nút
      "Chốt sổ", không có dòng "Về bàn trực"; "Lúc bình thường" và "Album" vẫn xem được.
- [ ] Giữ chuột phải: điện thoại không giơ lên. Đèn pin và chạy vẫn dùng được.
- [ ] Trong khoảng 40 giây trời sáng dần, **không có bước nhảy**: cả cảnh sáng hơn, nhạt màu hơn, sương ngả trắng, trời thành xám nhạt. Đèn trong nhà
      vẫn cháy, mưa vẫn rơi, thành phố xa là bóng đen còn vài cửa sổ sáng, vũng nước vẫn phản chiếu cảnh đêm: có chướng không? Lên mái và ra hẻm xem.
      Quá sáng, quá tối, hay sương che mất đường: ghi lại, số chỉnh là các dòng `DAWN_` ở đầu `src\world\encroachment.gd`.
- [ ] Mở sổ hoặc bấm Esc thì trời ngừng sáng thêm; quay lại thì sáng tiếp. Menu khi bấm Esc không còn nói tới "chơi lại từ đầu ca này".
- [ ] Bước qua cổng một hai bước rồi quay vào: chưa hết. Đi hẳn vào hẻm (khoảng 4 m sau cổng) khi trời đã sáng: hiện màn hình cuối. Đi ra ngay từ đầu,
      lúc trời còn tối: đứng ngoài đó vài giây trời sáng nhanh rồi mới hết.
- [ ] Đứng yên trong phòng một phút: hiện "Cổng ra hẻm đang mở, về được rồi.", không có gì khác xảy ra.
- [ ] Màn hình cuối: "Sổ Trực Đêm", "BẠN ĐÃ THẮNG" vàng ấm, câu bắt đầu bằng "Bạn mang cuốn sổ ra khỏi cổng.", "Đã tìm được 3 trên 20 sai lệch", hiện dần trong khoảng một giây rưỡi. Hiện rõ hẳn thì nút "Ca mới" mới được chọn;
      trước đó bấm Enter, Space hay chuột vào ba nút đều không có gì xảy ra, và màu nút không đổi đột ngột. Mũi tên và Enter dùng được, chuột hiện ra; Esc không làm gì.

**Ở lại**

```json
{"version":1,"night":6,"encroachment":9,"found":["di_anh_nhin","ghe_quay_tuong","ao_mua_ngoi"]}
```

- [ ] Trời cũng sáng dần nhưng tòa nhà vẫn ở mức 2: tối và nhạt hơn Rời ca, cửa 404 và 504 vẫn hé. Đổi số 9 thành 14 thì là mức 3, hành lang tầng 4 vẫn dài.
- [ ] Tờ giấy trên bàn là lời nhắn cho người trực sau, bên dưới có "Đây là chữ của bạn." Chữ không tràn giấy. Mở sổ đọc lại được.
- [ ] Dãy hộp thư ở hành lang bắc tầng trệt có thêm một ô ở trên cùng, bên phải, thẻ ghi "Bảo vệ ca đêm": đọc rõ, liền với dãy, cùng màu, không chớp,
      không hở. Ở mọi đêm khác và ở Rời ca, chỗ đó chỉ có tường và hai lỗ vít.
- [ ] Đọc ghi chú (mở sổ **ở bàn trực**; mở bằng Tab ở chỗ khác thì đọc được nhưng chưa tính) **và** nhìn thẳng ô thư từ gần khoảng một giây, thứ tự nào cũng được, rồi về bàn trực: dòng "E: mở sổ trực" đổi thành
      "E: ngồi vào ghế trực". Bấm E: chạy phim thua 29 giây. Thiếu một trong hai thì E chỉ mở sổ.
- [ ] Đi ra hẻm: không hết game, hiện ngay một câu gợi ý về việc còn lại.

**Phim thua**

Thử riêng bằng `C:\Godot\Godot_v4.8-stable_win64_console.exe --path . -- --phim-thua` từ thư mục dự án.
Chế độ này không ghi lượt thật khi xem hoặc thoát. Thử lưu bằng lượt Ở lại ở trên.

- [ ] Từ ghế nhìn qua kính, trời tối lại trong 3 giây, mưa im, đèn chớp. Không thấy người chơi, điện thoại hay giao diện.
- [ ] CAM 05, CAM 03, CAM 01 mỗi góc 3 giây, ít màu, nhiễu và tối viền. Bóng không đầu gần dần, chân trần rõ dần, đèn tắt lần lượt. Không mất sàn hay tường.
- [ ] Bóng sát kính, ba tiếng gõ. Đen 1,5 giây chỉ còn tiếng thở. Đèn chớp, kính trống. Máy quay chậm về sau, bóng chồm tới, rung và thét kèm đập 0,8 giây rồi đen im. Thử giảm tiếng động trong tùy chọn.
- [ ] Gõ lần lượt “Cáo phó đã điền tên.”, “Người trực ca đêm: bạn.”, “3 giờ 40 sáng.” rồi hiện “BẠN ĐÃ THUA” đỏ sẫm và câu bắt đầu bằng “Tờ cáo phó đã có tên.”
- [ ] Esc không mở menu. Alt+Tab dừng phim, quay lại chạy tiếp. Nhả cách sớm không bỏ qua. Giữ đủ một giây ở từng góc thì ra màn hình thua, không tự bấm Ca mới.
- [ ] Alt+F4 giữa phim trong lượt thật rồi mở lại thấy ngay thua, đúng lời kết và số sai lệch tìm được. Thử cả mở lại lượt thắng. Sau phim và sau bỏ qua, chọn Ca mới, kiểm tra máy quay, đèn, mưa, điều khiển và giao diện trở lại.

**Lưu**

- [ ] Alt+F4 giữa kết thúc trước khi ngồi ghế hoặc ra khỏi cổng rồi mở lại: vẫn vào kết thúc đó, trời sáng lại từ đầu.
- [ ] Ở màn hình cuối bấm "Thoát", mở lại: hiện ngay màn hình cuối, đúng số cũ. Bấm "Ca mới": ca làm quen, trời đêm, màu và sương như cũ, điện thoại giơ
      được, cổng đóng, ô thư biến mất, album còn nguyên ảnh.
- [ ] Rời ca: đợi trời sáng hẳn, đi các tầng và lên mái một vòng, rồi ra hẻm cho hết. Bấm "Ca mới", bấm F5: nhìn vũng nước ngoài sân, trên mái, trong
      hẻm và sàn gạch các hành lang. Chúng soi trời **đêm**, không còn mảng sáng trắng của buổi sáng.
- [ ] Không ghi được file lưu lúc hết kết thúc (thử được thì thử: đang ở kết thúc, bấm Alt+Tab ra tạo một **thư mục** tên `luu.json.tmp` trong thư mục
      lưu, rồi đi hết kết thúc): màn hình cuối có câu "Không ghi được file lưu...". Xong thì xóa thư mục đó.
- [ ] Từ đêm 5 thật: chốt sổ, nút ở trang kết quả ghi "Đợi trời sáng". Alt+F4 ngay ở trang đó rồi mở lại: vào kết thúc.

### Menu và tùy chọn

Menu đầu chỉ có khi mở không kèm `--choi`: `& "C:\Godot\Godot_v4.8-stable_win64_console.exe" --path .`

- [ ] Mở "Hướng dẫn" từ menu đầu và menu Esc. Đọc đủ năm mục ở 1280×720, thử Esc và "Quay lại" để về đúng menu.
- [ ] **Chữ tiếng Việt:** nhìn menu và một trang sổ: đủ dấu, không chữ nào thành ô vuông hay khác kiểu chữ bên cạnh.
- [ ] Chưa có file lưu: menu chỉ có các nút "Ca mới", "Hướng dẫn", "Tùy chọn", "Thoát". Thoát ngay thì không có file `luu.json`.
- [ ] Có file lưu: "Chơi tiếp (Đêm ...)" ghi đúng đêm, bấm vào mới hiện tin đầu đêm. "Ca mới" hỏi lại, nút đang chọn là "Quay lại".
- [ ] Đang chơi bấm Esc: menu hiện, chuột hiện, chữ đọc rõ. "Chơi tiếp" hoặc Esc lần nữa thì chơi tiếp, chuột bị giữ lại.
- [ ] Dưới các nút của menu (lúc mở game và khi bấm Esc) có ba dòng chỉ phím, nằm gọn trong khung giấy ở cả 1920x1080 lẫn 1280x720, kể cả khi
      có thêm lời báo về file lưu. Trong hai kết thúc thì không có ba dòng đó, vì điện thoại đã cất.
- [ ] Chỉ dùng mũi tên, Enter và Esc cũng đi hết được menu và trang tùy chọn; nút đang chọn luôn thấy rõ.
- [ ] Đổi từng tùy chọn: thấy hoặc nghe được ngay, không khựng. Thoát, mở lại: vẫn còn. "Đặt lại mặc định" đưa hết về như đầu.
- [ ] Trang tùy chọn có 13 mục, thấy hết mà không phải cuộn, cả khi thu cửa sổ còn 1280x720.
- [ ] "Khử răng cưa": Tắt thì mép lan can, dây điện có răng cưa; SMAA thì mượt hơn mà số nhà và bảng chữ vẫn đọc rõ; MSAA 2x thì mượt nhất. Tắt VSync và chọn "Toàn màn hình" rồi ghi FPS (F3) của từng mức; xong bật lại.
- [ ] "Mưa và ngoài trời" 0%: im cả trong nhà lẫn ngoài sân, tiếng bước chân vẫn còn. "Tiếng động" 0% thì ngược lại.
- [ ] "Góc nhìn" 60: giơ rồi hạ điện thoại, góc nhìn vẫn là 60; ảnh chụp như ở góc 75.
- [ ] Chữ và nút to nhỏ theo cửa sổ: thử cửa sổ nhỏ, phóng to, "Toàn màn hình", và màn hình 2K hay 4K nếu có. Chữ vẫn nét, không tràn khung.
      Ở cỡ nào, thứ nằm sát trong viền điện thoại cũng có trong ảnh, và tên trong dòng `PHOTO` vẫn đúng.
- [ ] "Độ nét khung cảnh" 60%: mắt trong di ảnh và số nhà trên cửa còn nhìn ra được.
- [ ] Màn hình cuối: "Tùy chọn" mở trang tùy chọn; "Quay lại" hay Esc về màn hình cuối, vẫn chưa sang ca mới.
- [ ] Sửa `cai_dat.cfg` (cạnh `luu.json`) thành chữ lung tung rồi mở game: tùy chọn về mặc định, game vẫn chạy.
- [ ] Chép `luu.json` ra chỗ khác, sửa `"version"` thành 99 rồi mở game: đầu ca và menu Esc nói lượt này sẽ không được lưu, không có câu
      "chơi lại từ đầu ca này". Xong thì chép file cũ về.

### Bản xuất (làm sau cùng)

- [ ] Khi các phần trên đã ổn và đã bake xong, làm theo [docs/phat-hanh.md](../phat-hanh.md): script `tools\xuat_ban.ps1` xuất bản Windows và Linux thành hai
      file zip trong `build\`. Script này chưa chạy lần nào; hỏng thì chép chữ trên màn hình gửi lại.
- [ ] Giải nén bản Windows ra ngoài dự án rồi chạy: file `.exe` có biểu tượng trang sổ và trăng khuyết, vào thẳng menu, F3 đến F6 không làm gì.

### Chụp ảnh

Hai mươi chỗ có sai lệch. **Bảng này lộ hết**: muốn tự tìm thì chơi đêm 1 đến 5 trước. Làm phần này ở ca làm quen (mở lại game):
tất cả ở trạng thái **bình thường**; bấm **F5** để mở cổng, **F4** để đổi.

| Chỗ | Bình thường | Lạ | Tên in ra | Xa tối đa |
|---|---|---|---|---|
| Biển số ở cửa bên phải căn 203 | 204 | 203 | `so_phong_trung` | 6 m |
| Đôi dép trước cửa 206 (đối diện căn 203, bên kia giếng trời) | quai đỏ (mũi) phía cửa | mũi quay ra hành lang | `dep_quay_ra` | 5 m |
| Di ảnh trên tường trái trong căn 203 | mắt nhìn thẳng | mắt liếc về phía cửa ra vào | `di_anh_nhin` | 5 m |
| Ô số 7 trong nhà xe | xe phủ bạt đứng dưới đất | xe treo ngược trên trần, ô trống | `xe_tren_tran` | 9 m |
| Miếu ngoài sân, cạnh cây bàng | hai lửa nến vàng, cháy lên | lửa xanh chúc xuống dưới | `mieu_lua_xanh` | 6 m |
| Bảng tin ở hành lang nam tầng trệt | thông báo cúp nước | cáo phó viền đen, ghi ngày mai | `bang_tin_ngay_mai` | 4 m |
| Cạnh cửa 306 | chậu cây dưới sàn | chậu cây mọc ngược từ trần, ngay trên chỗ cũ | `chau_cay_nguoc` | 7 m |
| Cuối hành lang bắc tầng 3, phía đông | có cửa 304 | chỉ còn mảng tường, thảm vẫn nằm đó | `mat_cua_304` | 8 m |
| Bảng nút cạnh thang máy tầng trệt | nút 1 đến 5 | thêm nút 6 đang sáng | `thang_may_tang_6` | 4 m |
| Trần hành lang bắc tầng 4, phía tây | ba vết ố | thêm một hàng dấu chân ướt | `dau_chan_tran` | 7 m |
| Giữa căn 403 | hai ghế nhỏ quay vào nhau | hai ghế sát tường trái, quay mặt vào tường | `ghe_quay_tuong` | 5 m |
| Tivi căn 403 | nhiễu hạt, nhấp nháy | hành lang tầng 4, có người đứng, hình đứng yên | `tivi_thay_ban` | 5 m |
| Biển số cửa 503 | 503 | số 503 lật như trong gương | `so_503_nguoc` | 6 m |
| Mâm cơm trong căn 503 | một bát, phía chiếc ghế | thêm bát thứ hai đối diện, bốc khói | `mam_com_them_bat` | 4 m |
| Áo dài trên dây phơi ở sân thượng | bay cùng chiều các món khác | bay ngược chiều gió | `quan_ao_nguoc_gio` | 9 m |
| Bồn nước trên sân thượng, mặt quay về phía tây nam | tôn trơn | năm bàn tay phồng ra từ bên trong | `bon_nuoc_dau_tay` | 6 m |
| Xe hủ tiếu trong hẻm | có bóng dưới gầm | không có bóng, kể cả khi rọi đèn pin | `hu_tieu_khong_bong` | 9 m |
| Ghế nhựa gần đầu hẻm | áo mưa phủ trên ghế | áo mưa ngồi thẳng, mũ rỗng | `ao_mua_ngoi` | 7 m |
| Cây bàng ở góc tây bắc sân | cây và bồn ở cạnh miếu | cả cây lẫn bồn ở góc đông nam | `cay_bang_doi_cho` | 10 m |
| Ghế trực, nhìn từ sân qua kính | ghế trống | có người ngồi; **chỉ thấy khi đứng ngoài phòng** | `bong_nguoi_ban_truc` | 9 m |

Mỗi lần chụp, game in một dòng `PHOTO ids=[...]`: trong ngoặc là những sai lệch ảnh đó **được tính**. Ngay
trên nó, mỗi điểm ngắm của sai lệch đang lạ có một dòng (`tên/điểm`) cho biết có trong khung không, cách bao xa, có bị che không.
Chơi bằng `-Choi` thì các dòng này nằm trong `ket-qua.txt` sau khi thoát. Muốn xem ngay khi đang chơi thì mở bằng lệnh này thay cho `-Choi` (chữ hiện trong PowerShell):

```powershell
& "C:\Godot\Godot_v4.8-stable_win64_console.exe" --path . '--' --choi
```

Tấm ảnh mới nhất được lưu ở đường dẫn in sau dòng `DEBUG ảnh:`.

- [ ] Giữ chuột phải: góc nhìn hẹp lại, hiện khung điện thoại. Thả ra: trở lại như cũ.
- [ ] Đang giơ máy bấm Esc, hoặc Alt+Tab rồi quay lại: máy đã hạ, không kẹt; chọn "Chơi tiếp" (sau Esc) hay bấm chuột trái (sau Alt+Tab) thì chơi tiếp được.
- [ ] Sau khi bấm F4, chụp từng chỗ ở gần: dòng `PHOTO` có đúng tên.
- [ ] Chụp lúc đang bình thường (bấm F4 lần nữa): `PHOTO ids=[]`.
- [ ] Chụp xuyên tường (bấm F4 cho sai lệch thành lạ trước): từ hành lang bước vào căn 203, rẽ phải, đi tới góc
      phòng giữa tường có cửa và tường bên phải (chỗ x=2.6, z=-6.6, cách mỗi tường chừng nửa mét). Quay mặt ra
      phía hành lang, rồi xoay sang trái gần một góc vuông, tức là nhìn gần dọc theo tường có cửa, hơi chếch ra
      hành lang. Biển cửa bên phải căn 203 nằm ở mặt ngoài, sau góc tường đó, cách khoảng 3 m, cao ngang tầm
      mắt. Chụp: dòng `so_phong_trung/Diem` phải ghi `trong khung=true` và `bị che=true`, và `PHOTO ids=[]`.
      Cây bàng, xe trên trần và xe hủ tiếu in nhiều dòng, mỗi điểm ngắm một dòng: một dòng đạt cả ba điều kiện là được tính.
      Ghi `trong khung=false` nghĩa là ngắm chưa trúng, chưa thử được gì: ngắm lại.
- [ ] Đứng xa hơn mức trong bảng, hoặc để sai lệch lọt dưới viền đen của khung: không được tính.
- [ ] Bấm chuột trái thật nhanh: không lỗi; máy nháy trắng mỗi tấm chụp được.
- [ ] Bấm chụp là có chớp và tiếng ngay. Bản này còn ghi thêm file PNG để thử nên có thể khựng nhẹ **sau** chớp; bản xuất thì không ghi file này.
- [ ] Mở file ảnh: không có khung điện thoại, dấu ngắm, chớp trắng hay chữ FPS (thử cả khi đang bật F3).
- [ ] Số trên biển cửa đọc xuôi, không bị ngược hay chìm vào tường.
- [ ] Chỗ cửa 304 lúc lạ: mảng tường **sau khi bake** có liền màu với tường hai bên không, có vệt tối hình cánh cửa không. Đi vào
      chỗ đó không bị cánh cửa vô hình chặn.
- [ ] Ô số 7 lúc xe ở trên trần: đi xuyên được chỗ xe đậu cũ, không còn bóng dưới đất. Xe trên trần không chắn lối.
- [ ] Hai ghế căn 403: lúc bình thường có va chạm ở giữa phòng, lúc lạ thì giữa phòng trống, va chạm theo ghế ra sát tường.
- [ ] Tivi căn 403: hình nhiễu hạt chạy đều, không cháy trắng cả màn hình; hình hành lang nhận ra được từ cửa căn hộ.
- [ ] Lửa nến, nút 6 và cáo phó: đọc được ở xa cỡ nào khi tắt đèn pin, khi bật đèn pin.
- [ ] Dấu chân và vết ố trên trần không nhấp nháy khi đi ngang.
- [ ] Ở khoảng 3 m, có nhận ra mắt trong di ảnh đã đổi không.

Để ý thêm ba chỗ, gặp thì ghi lại:

- Chân có vẻ lún nhẹ vào bậc thang.
- Vòng sáng đèn pin rộng quá.
- Vướng, giật ở chỗ nối thang: đầu thang, chân thang, chiếu nghỉ.

## 7. Kiểm tra card đồ họa

Trong mục TÓM TẮT, dưới bước đo, có dòng `... Using Device #...`. Phải là **NVIDIA GeForce GTX 1650**.
Nếu là Intel thì số đo vô nghĩa: làm bước chọn card ở đầu mục "Bake ánh sáng" (mục 6), rồi chạy lại. Xem dòng này
**trước khi bake**, vì bake cũng chạy trên card đó.

Đọc số `BENCH` của lần chạy **sau khi bake**. Đích là **60 FPS** ở 1080p và dưới 3 GB VRAM. Số trước bake nằm trong
`ket-qua-truoc-bake.txt`. Đích cho từng dòng `BENCH_KHU` cũng là `avg_fps` từ 60 trở lên; `low1_fps` thấp hơn nhiều nghĩa là có khựng.
Bốn bản bake ước lượng chiếm thêm dưới 300 MB VRAM: tăng quá 600 MB so với trước bake thì ghi lại.

### Nếu dưới 60 FPS

F3 khi đang chơi bị VSync chặn ở tần số màn hình (màn hình 60 Hz thì không bao giờ hơn 60): thấy 60 nghĩa là
"ít nhất 60". Số `BENCH` thì tắt VSync nên không bị chặn. F3 đo ở cỡ đang chơi: cửa sổ mặc định chỉ 1600x900 nên
chọn "Toàn màn hình" trước khi đọc. `BENCH` luôn đo ở 1920x1080.

Thử bốn cách dưới đây **theo đúng thứ tự**, sau khi đã bake. Đóng cửa sổ Godot trước khi sửa file. Để đo lại, dùng
lệnh này (**sửa đường dẫn** cho đúng chỗ bạn giải nén Godot; đừng dùng `kiem_tra.ps1`: nó ghi đè `ket-qua.txt` và chụp lại ảnh đối chiếu), rồi đọc dòng `BENCH` in
ra trong PowerShell:

```powershell
& "C:\Godot\Godot_v4.8-stable_win64_console.exe" --path . '--' --bench
```

1. **Đèn pin.** Chơi bằng `-Choi`, đứng ở chỗ chậm, bấm F3, rồi bấm F để tắt đèn pin. FPS tăng vọt nghĩa là đèn pin
   và bóng của nó nặng.
2. **Số điểm ảnh.** Mở `project.godot` bằng Notepad, tìm dòng `[rendering]`, thêm ngay dưới nó một dòng
   `scaling_3d/scale=0.5`, lưu lại, rồi đo. Hình sẽ mờ, đó là bình thường. So với số `BENCH` trong `ket-qua.txt`:
   tăng mạnh nghĩa là máy nghẽn ở việc tô từng điểm ảnh. Đo xong **xóa dòng vừa thêm**.
3. **Lớp loang trên bề mặt** (chỉ làm khi cách 2 tăng mạnh). Trong `assets\materials\`, mở bốn file
   `gach_bong.tres`, `tuong_voi.tres`, `xi_mang.tres`, `xi_mang_uot.tres` bằng Notepad, đổi `detail_enabled = true`
   thành `detail_enabled = false`, lưu, rồi đo (lúc này không còn dòng thêm ở cách 2). Đo xong **đổi lại `true`**.
4. **Khử răng cưa.** Trong `project.godot` đổi `anti_aliasing/quality/screen_space_aa=2` thành `0`, lưu, rồi đo.
   Đo xong **đổi lại `2`**.

Ghi lại số của từng lần vào mẫu ở mục 8. Đừng giữ lại chỗ sửa nào.

## 8. Gửi lại

### Mang cả dự án về

Bake và Godot tạo, sửa nhiều file trong thư mục dự án, nên chỉ gửi hai file chữ là **mất bản bake**. Đóng Godot, chép
**cả thư mục `game`** sang USB, rồi xóa thư mục `.godot` **trong bản trên USB** (Godot tự tạo lại được). Trên máy làm
việc, chép vào một thư mục **mới** (ví dụ `game-tu-nha`), đừng đè lên thư mục đang có.

Trong bản chép phải có:

- thư mục ẩn `.git` (trong File Explorer: bật View > Hidden items để thấy);
- `src\main\main.tscn` đã bake, `src\main\main.lmbake`, các ảnh `src\main\main*.exr` và file `main*.exr.import`;
- `scenes\areas\nha_xe.tscn` đã bake, `nha_xe.lmbake`, các ảnh `nha_xe*.exr` và file `.exr.import` cạnh nó;
- `scenes\areas\hem.tscn` đã bake, `hem.lmbake`, các ảnh `hem*.exr` và file `.exr.import` cạnh nó;
- `scenes\areas\tang4_dai.tscn` đã bake, `tang4_dai.lmbake`, các ảnh `tang4_dai*.exr` và file `.exr.import` cạnh nó;
- các file `assets\models\*.unwrap_cache` và `assets\khung\*.unwrap_cache`;
- 15 ảnh `assets\reference\*.jpg` và file `.jpg.import` đi kèm;
- các file `*.gd.uid` Godot tạo cạnh mỗi script, các file `.import` và `project.godot` (Godot có thể đã ghi lại);
- `ket-qua.txt` và `ket-qua-truoc-bake.txt`.

Cứ chép cả thư mục là đủ hết, đừng nhặt từng file. Sau đó **đừng chép đè** thư mục ở nhà bằng bản từ máy làm việc, và
**đừng `git pull`** vào đó: lần sau chép bản mới vào một thư mục khác.

### Cảm nhận

Gửi kèm (ngoài thư mục dự án ở trên) ảnh màn hình trước và sau bake, và mẫu này. Không mang được cả thư mục thì
ít nhất gửi **hai file** `ket-qua-truoc-bake.txt` và `ket-qua.txt` (lần chạy sau khi bake, đã đi dạo). Ba câu đầu quan trọng nhất:

```text
1. Chỉ đi dạo và nhìn ngó có thích không? Chỗ nào muốn đứng lại lâu, chỗ nào chán:
2. Tìm điểm lạ có vui không? Quá dễ, vừa, hay quá khó:
3. Có đạt 60 FPS không (số BENCH sau khi bake, và lúc bật F3 đi dạo):
   Khu có low1_fps thấp nhất trong chín dòng BENCH_KHU, trước và sau bake:

Bake: xong / lỗi, mất bao lâu:
Nếu dưới 60 FPS, bốn cách thử (tắt đèn pin / scale 0.5 / tắt lớp loang / tắt khử răng cưa) cho ra:
Trước và sau bake: đẹp hơn / xấu hơn ở chỗ nào:
Đèn chớp: ổn / khó chịu
Có món hay mảng tường nào tự biến mất không, đứng ở đâu:
Độ phân giải màn hình:
Cầu thang lên xuống: đạt / không, vì ...
Lan can: đạt / không, vì ...
Căn 203: đạt / không, vì ...
Lên tới mái và xuống lại: đạt / không, vì ...
Tầng 3 / 4 / 5: thích / chán chỗ nào:
Một lượt chơi trọn (ca làm quen tới đêm 5): đạt / không, vì ...
Rời ca: trời sáng có thấy nhẹ người không, đi ra cổng có hiểu là hết không:
Ở lại: có tự tìm ra ô thư không, có hiểu mình là ai không:
Ghi chú và đồng hồ: đạt / không, vì ...
Các trường hợp khó của sổ: đạt / không, vì ...
Ảnh đối chiếu (gửi kèm 15 file): rõ / không rõ, vì ...
Chụp ảnh: đạt / không, vì ...
Di ảnh: thấy / không thấy mắt đổi
Lún chân ở bậc:
Đèn pin:
Bề mặt (gạch, tường, xi măng, sắt, cửa): đẹp / chưa, vì ...
Lấp lánh khi nhìn xa: có / không
Tiếng bước chân, tiếng chụp: ổn / chưa, vì ...
Tiếng riêng từng khu: ổn / to quá / không nghe thấy, ở đâu:
Bốn căn hộ: hiểu được chuyện của nhà nào, nhà nào khó hiểu:
Góc ngắm: thích nhất / nên bỏ góc nào:
Menu và tùy chọn: ổn / chưa, vì ...
Mưa, đèn ù, quạt trong cảnh: giống / chưa, vì ...
Vướng ở chỗ nối thang:
Lỗi khác bạn thấy:
Ảnh chụp màn hình trước và sau bake (Win+Shift+S): đính kèm
```

Nếu lệnh không chạy được và không có `ket-qua.txt`, chép nguyên văn chữ trên màn hình PowerShell.
