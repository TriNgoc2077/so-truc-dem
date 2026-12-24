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

**Đã bake ở nhà rồi thì đừng chép đè** bản mới từ máy làm việc lên thư mục đó: `main.tscn` đã bake sẽ mất. Chép
bản mới vào một thư mục khác.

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
Mất vài phút, lần đầu lâu hơn. Bước chụp mở một cửa sổ game vài giây rồi tự đóng; bốn ảnh nằm trong
`assets\reference\`. Đến bước đo, cửa sổ game mở lại, tự chạy khoảng 35 giây rồi tự đóng.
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

(Thêm `-Godot "..."` như trên nếu cần.) Chuột bị giữ trong cửa sổ và thanh tiêu đề có thể nằm ngoài màn hình:
**Alt+F4 để thoát, Esc để nhả chuột**. Thoát game xong, chữ lỗi (nếu có) được ghi thêm vào cuối `ket-qua.txt`.

## 4. Điều khiển

| Phím | Việc |
|---|---|
| W A S D | đi |
| Shift | chạy |
| Chuột | nhìn |
| F | bật, tắt đèn pin |
| Giữ chuột phải | giơ điện thoại, thả ra thì hạ |
| Chuột trái khi đang giơ | chụp |
| Tab | mở, đóng sổ trực (ở đâu cũng được; chỉ chốt được khi đứng cạnh bàn trực) |
| E | đứng cạnh bàn trực dưới sân: mở sổ để chốt |
| F4 | (chỉ để thử) đổi mọi sai lệch giữa bình thường và lạ |
| F3 | hiện FPS và VRAM |
| Esc | đang mở sổ: đóng sổ; đang chơi: nhả chuột; ở trang kết quả: không làm gì |
| Chuột trái sau khi Esc hay Alt+Tab | giữ chuột lại |
| Mũi tên, Enter | trong sổ: chọn nút và bấm |
| Alt+F4 | thoát |

Ở trang kết quả sau khi chốt, Tab và Esc không làm gì: chỉ nút "Đêm tiếp theo" (bấm chuột, hoặc Enter, Space) sang đêm kế.

## 5. Bạn sẽ thấy gì

Khối nhà là hình hộp đã có bề mặt, và tầng 2 đã **bày đồ, đặt đèn, có mưa**: sàn gạch bông hoa văn xanh xám và nâu đỏ, tường vôi
vàng bong lộ lớp xanh cũ, cầu thang và sân xi măng nứt, lan can sắt sơn xanh tróc gỉ, cửa ván sơn nâu mòn.
Hành lang có đèn huỳnh quang ám xanh, giữa các đèn là quãng tối; góc đông nam có bàn thờ hắt đỏ; góc tây nam có
một ống đèn sắp hỏng, chớp vài cái rồi yên. Dưới sân bóng tròn vàng, nền sân ướt. Căn 203 là nhà cụ Tư: đèn treo
trên mâm cơm hai người. Cửa đóng không mở được.

**Tầng 3, 4, 5 đi được hết** (theo cầu thang phía đông), chưa có cổng nào chặn, mỗi tầng một kiểu:

- **Tầng 3** còn đông người ở: chuồng cọp sáng đèn, bàn cờ, nhiều dép và ghế. Căn 303 là nhà thợ may, áo cưới dở
  trên ma-nơ-canh giữa phòng.
- **Tầng 4** bỏ hoang nửa phía nam: gạch vỡ, ba cửa đóng ván, không đèn nào cháy; phía bắc còn một ống đèn và bàn thờ
  đỏ. Căn 403 gần như trống, có vạch đo chiều cao trẻ con bằng bút chì trên tường bên trái cửa.
- **Tầng 5** ngăn nắp và im. Căn 503 có hai mảng tường dán kín ảnh và một bàn trực giống bàn của bạn.
- Cầu thang lên tiếp tới buồng thang trên mái; cửa sắt ra sân thượng đang khoá.

Ba căn này mới có vài món chính, và chưa có sai lệch nào ở tầng 3 đến 5. Cửa 503 cố ý chưa có biển số. Mặt trệt còn sơ sài.

Hình phác ở `docs\xem-truoc\` (`tang2_*`, `tang3_*`, `tang4_*`, `tang5_*`, `gieng_troi_nhin_len.png`) do một script vẽ gần đúng, **không phải hình của Godot**, chỉ để biết bố cục.

**Trước khi bake** (mục 6, "Bake ánh sáng"): thấy đủ mọi thứ nhưng đèn đi xuyên tường, không có bóng, góc nào cũng
hơi xanh đều; đồ vật có vẻ nổi. **Sau khi bake:** góc tối hẳn lại, đèn có bóng mềm, tường gần đèn đỏ và vàng hắt
màu sang nhau.

Có tiếng mưa quanh giếng trời, đèn ù khi lại gần, quạt trần trong căn 203, cùng bước chân và tiếng chụp ảnh.

Game mở đầu bằng **ca làm quen** (không có gì sai). Chốt sổ xong thì sang **đêm 1** (ba sai lệch ở
tầng 2). Chốt đêm 1 xong thì quay lại ca làm quen.

Bạn bắt đầu ở hành lang tầng 2, nhìn ra giếng trời. Cầu thang ở phía đông, bên trái bạn lúc mới vào.

## 6. Việc cần kiểm

- [ ] **Tóm tắt:** cả sáu bước ghi **ĐẠT**. Bước ghi `ĐẠT, nhưng có N dòng lỗi` vẫn tính là qua, nhưng nhớ
      gửi `ket-qua.txt` về và nói là có dòng lỗi.
- [ ] **Nạp file:** có dòng `LOAD OK 45`, và không có dòng nào bắt đầu bằng `FAIL`.
- [ ] **Test:** có dòng `PASS 31`. Không thấy dòng này, hoặc số khác 31, là **không đạt**.
- [ ] **Ảnh đối chiếu:** có dòng `REFERENCE OK 4`. Mở bốn ảnh trong `assets\reference\`: thấy rõ hành lang
      bắc (hai biển cửa), đôi dép trước 206, hai mắt trong di ảnh căn 203, và giếng trời.
- [ ] **Đo:** có dòng `BENCH`. Lần đầu là số trước bake.
- [ ] **Cầu thang:** bạn bắt đầu ở tầng 2, nên trước hết đi cầu thang phía đông **xuống sân**, rồi đi lên lại.
      Cả hai chiều không bị khựng.
- [ ] **Lên hết toà nhà:** đi cầu thang từ sân lên tới cửa sắt trên mái rồi xuống lại, thử cả chạy: không khựng ở
      chiếu nghỉ hay đầu thang, không cụng đầu, không chỗ nào hụt chân. Cửa sắt trên mái không mở, không lọt qua.
- [ ] **Lan can:** ở **mỗi tầng** cố lọt qua lan can quanh giếng trời; trên cùng cố lọt qua lan can cạnh cửa sắt:
      không rơi xuống.
- [ ] **Căn 303, 403, 503:** cửa mở, vào được, đi quanh đồ đạc không bị kẹt.
- [ ] **Căn 203:** vào được (cửa đang mở nằm ngay sau lưng bạn lúc bắt đầu).

### Bề mặt

Lần nhập tài nguyên đầu tiên lâu hơn trước vì phải nén 16 ảnh bề mặt.

- [ ] Không chỗ nào màu trơn, hồng tím hay đen kịt. Hoa văn sàn gồm bông hoa trong vòng tròn, ghép kín từ bốn viên;
      mỗi viên rộng cỡ 20 cm (gần bằng chiều dài bàn chân), mạch gạch chạy thẳng sát chân tường.
- [ ] Đi dọc hành lang bắc, nhìn ra xa: sàn và tường **không lấp lánh, không nhiễu hạt** khi di chuyển. Nếu có,
      ghi lại: ảnh chưa có mipmap, tức là cài đặt nhập (`*.png.import`) không được dùng.
- [ ] Bật đèn pin, rọi xiên theo sàn và tường: chỗ gạch mòn bóng hơn, vệt sáng gãy ở từng viên; mép vôi bong và
      mạch gạch **lõm xuống**, không lồi lên.
- [ ] Đứng giữa sân nhìn lên mặt tường các tầng: có thấy cùng một vết lặp đi lặp lại đến khó chịu không.
- [ ] Ở góc tường và chỗ hai khối giáp nhau, bề mặt chạy liền, không có đường cắt ngang hoa văn.
- [ ] Ván cửa chạy dọc, không nằm ngang.

### Bake ánh sáng (một lần, làm sau khi chạy xong lệnh kiểm tra lần đầu)

**Bản bake của mốc 1 không dùng được nữa**: khung nhà, đồ và đèn đã đổi. Nếu chép `main.lmbake` hay `main*.exr` cũ sang
thì xóa đi. Mốc 2 còn thêm khu mới, nên bản bake để giữ lại là bản làm **sau khi xong cả mốc 2**, bake lại từ đầu;
bake bây giờ chỉ để xem thử ánh sáng.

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

**Bake:**

1. Bấm đúp file `Godot_v4.8-stable_win64.exe` (bản không có `_console`). Cửa sổ Project Manager hiện ra: bấm
   **Import**, chọn file `project.godot` của dự án, bấm **Import** hoặc **Open** lần nữa. Lần sau dự án có sẵn trong danh sách.
2. Khung **FileSystem** (góc dưới bên trái): mở `src`, `main`, bấm đúp **`main.tscn`**.
3. Khung **Scene** (góc trên bên trái) hiện cây node. Bấm mũi tên cạnh **KhuNha**, rồi bấm một lần vào **LightmapGI**.
4. Nhìn thanh công cụ ngay trên khung hình 3D ở giữa (không thấy khung 3D thì bấm chữ **3D** trên cùng): có nút
   **Bake Lightmaps**. Bấm.
5. Lần đầu nó hỏi chỗ lưu: để nguyên tên `main.lmbake` trong `src/main`, bấm **Save**. Máy sẽ chậm; chờ thanh
   tiến độ chạy hết, đừng bấm Cancel.
6. Kiểm là bake xong thật (ô kiểm đầu tiên bên dưới), rồi bấm **Ctrl+S** để lưu cảnh. **Quên bước này thì game vẫn như chưa bake.**
7. Đóng Godot. Chạy lại lệnh kiểm tra ở mục 3: bốn ảnh đối chiếu và số `BENCH` lần này mới là số dùng được.
   Rồi đi dạo lại bằng `-Choi` và chụp đúng những chỗ đã chụp ở trên để so.

Bake tạo `main.lmbake` và ảnh `main*.exr` trong `src\main\`, và sửa `main.tscn`: giữ lại cả ba, và mang cả
thư mục dự án về máy làm việc (mục 8).
Sau này đèn hay đồ đạc đổi chỗ thì phải bake lại.

- [ ] Bake xong thật khi có **đủ ba điều**: có file `src\main\main.lmbake`; không có hộp thoại cảnh báo nào hiện ra; và
      dòng `Done baking lightmaps in ...` **cuối cùng** trong khung Output ghi thời gian khác 0. Riêng dòng này chưa nói
      lên gì: Godot in nó cả khi hỏng, và in một dòng gần 0 giây ngay lúc mới hỏi chỗ lưu (bỏ qua dòng đầu đó).
      Có cảnh báo thì chụp lại, gửi kèm. Xong thì ghi lại thời gian của dòng cuối.
- [ ] Trước và sau khi bake đều nhìn thấy đường đi; không chỗ nào đen kịt hay cháy trắng.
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
- [ ] Nền sân bóng ướt, có soi đèn. Mưa không rơi lên bàn trực.
- [ ] Bóng dưới dép và ghế nhựa mềm, không nhấp nháy, không lộ viền vuông.
- [ ] Đi lại gần rồi lùi xa các món nhỏ: có thấy chúng hiện ra, biến mất đột ngột không.

### Đi dạo tầng 3, 4, 5 (tắt đèn pin mà đi)

- [ ] Ba tầng nhìn khác nhau rõ, không có cảm giác một tầng chép ra ba lần. Tầng nào thích nhất, tầng nào chán.
- [ ] Đứng giữa sân nhìn lên, và đứng ở lan can tầng 5 nhìn xuống: đủ bốn tầng, không tường nào nhấp nháy, thiếu hay
      vẽ chồng. Lướt nhanh chuột: không mảng tường hay lan can nào biến mất rồi hiện lại.
- [ ] Hành lang nam tầng 4 tối nhưng vẫn thấy đường đi; gạch vỡ không làm khựng chân, không nhấp nháy trên sàn.
- [ ] Ống đèn đã chết nhìn xám, không phát sáng, không ù.
- [ ] Biển số: 301 đến 307, 401 đến 407, 501 đến 507, trừ 503. Chữ đọc xuôi, đúng cửa.
- [ ] Căn 303: máy khâu, bàn cắt, áo cưới. Căn 403: tìm được vạch chiều cao. Căn 503: ảnh trên tường đúng chiều.
- [ ] Vào căn 303, 403, 503: tiếng mưa nhỏ và đục lại, bước ra thì rõ lại, như căn 203.
- [ ] Bậc thang: chân không lún hay lơ lửng rõ rệt; lan can trên cùng có trụ ở hai đầu.

### Đồ vật

24 món nằm trong `assets\models\`; 19 món đầu xem trước ở `docs\xem-truoc\do-vat.png`. Dòng `LOAD OK` không đếm chúng.
Muốn xem riêng: mở dự án bằng Godot, bấm đúp một file `.glb` trong khung FileSystem.

- [ ] Bước nhập tài nguyên không có dòng lỗi nào nhắc tới `assets/models` hay `assets/khung`.
- [ ] Tường, bậc thang, lan can đều **nhìn thấy**. Chỗ nào vô hình mà vẫn chặn người, hoặc màu trắng trơn, là lưới gộp trong
      `assets\khung\` nhập hỏng: ghi lại tầng nào, mặt nào.
- [ ] Mở `dep`, `ban_tho`, `di_anh_liec`: có màu và hình vẽ như ảnh xem trước, không chỗ nào thủng hay lộn mặt.
- [ ] Trong `assets\models\` không có thêm file `.png` nào sau khi nhập (có thì cài đặt `.glb.import` không được dùng).

### Âm thanh

- [ ] Đi trên gạch (hành lang) nghe gọn, hơi vang; xuống cầu thang và ra giữa sân (xi măng) nghe đục, có tiếng cát.
- [ ] Đi thường khoảng ba bước một giây, chạy gần bốn bước một giây. Nhịp có khớp tốc độ không, có dày quá không.
- [ ] Đứng yên, hoặc đi thẳng vào tường và giữ phím: **không** có tiếng bước. Đi xiên dọc theo tường thì vẫn có.
- [ ] Các bước liền nhau không giống hệt nhau. Tiếng không bị rè hay "bụp".
- [ ] Mở sổ, Esc, hoặc sang đêm mới: tiếng bước dừng, không vang thêm bước nào.
- [ ] Mỗi lần chụp được một tấm có một tiếng "tách" kép, to hơn hẳn tiếng bước chân nhưng không chói.
- [ ] Mưa nghe được khắp hành lang và sân; bước vào căn 203 thì nhỏ và đục dần trong khoảng một giây, bước ra thì
      rõ lại. Đứng nghe một phút: có nhận ra chỗ lặp không, có tiếng vang kim loại không.
- [ ] Đứng dưới ống đèn nghe ù, đi xa vài mét thì hết. Trong căn 203 nghe quạt trần. Có giống thật không?

### Một lượt chơi trọn (đừng bấm F4)

F4 ghi đè trạng thái sai lệch của đêm cho tới khi sang đêm mới. Làm phần này trước phần "Chụp ảnh".

**Ca làm quen**

- [ ] Vào game thấy chữ "Ca làm quen". Đi một vòng, chụp vài tấm; lúc giơ máy có số "Ảnh: n/40".
- [ ] Bấm Tab: sổ mở ra như trang giấy cũ, chữ tiếng Việt đủ dấu, đọc rõ. Chọn ảnh thì hiện lớn bên phải.
      Ảnh mới ghi "Chưa phân loại". Đứng xa bàn trực thì không có nút "Chốt sổ", có dòng "Về bàn trực để chốt sổ".
- [ ] Trang "Lúc bình thường" có bốn ảnh kèm chú thích. Bấm một ảnh: nó phóng to cả trang; bấm lần nữa: hiện
      lại cả bốn. Đang phóng to mà đổi trang rồi quay lại cũng hiện đủ bốn.
- [ ] Chụp từ 10 tấm trở lên rồi bấm Tab: thấy ngay tấm mới nhất cùng ba nút của nó, không phải cuộn tay.
- [ ] Xuống sân, lại bàn trực (dưới mái hiên phía nam sân, bên phải cổng khi nhìn ra cổng): hiện "E: mở sổ trực".
      Bấm Tab ở đó: sổ có nút "Chốt sổ" và không có dòng "Về bàn trực"; bấm Tab đóng lại.
      Bấm E, đánh dấu một tấm "Sai lệch", bấm "Chốt sổ": câu hỏi ghi đúng số ảnh. "Xem lại" quay về sổ.
- [ ] Bấm "Chốt": kết quả ghi "Đêm nay không có gì sai lệch", "Ảnh báo nhầm: 1" kèm ảnh nhỏ. Bấm Tab, rồi
      Esc: trang kết quả vẫn nguyên, chuột vẫn hiện. Nút "Đêm tiếp theo" nằm sát đáy trang.
- [ ] Bấm "Đêm tiếp theo": bạn về chỗ xuất phát ở tầng 2, hiện "Đêm 1", sổ trống.

**Đêm 1**

- [ ] Ba chỗ trong bảng ở phần "Chụp ảnh" đều đang lạ. Chụp ít nhất hai chỗ, thêm một tấm chỗ bình thường.
- [ ] Trong sổ: chỗ lạ đánh dấu "Sai lệch", tấm thường đánh dấu "Album"; thử "Bỏ" một tấm thừa.
      Đổi trang qua lại, không lỗi.
- [ ] Trong lúc chơi không chỗ nào cho biết tổng số sai lệch.
- [ ] Chốt ở bàn trực: kết quả ghi số và tên tìm thấy, tên bỏ sót, không tính tấm "Album".
      Lần này xác nhận "Chốt" bằng Enter (chọn bằng mũi tên): trang kết quả hiện ra và không tự nhảy sang đêm kế;
      bấm Enter thêm một lần mới sang.
- [ ] Sang đêm kế: quay lại "Ca làm quen", ba chỗ trở lại bình thường, sổ trống. Chưa ra bàn trực mà bấm Tab
      thì không có nút "Chốt sổ".

**Các trường hợp khó**

- [ ] Giữ chuột phải rồi bấm Tab: máy hạ, sổ mở, con trỏ hiện. Bấm Tab lần nữa: chơi tiếp, máy không tự giơ.
- [ ] Mở sổ rồi bấm Esc: sổ đóng, chuột vẫn bị giữ (một lần Esc không làm hai việc).
- [ ] Alt+Tab lúc đang chơi rồi quay lại: hiện "Bấm chuột trái để chơi tiếp", bấm thì chơi tiếp, không chụp ảnh.
- [ ] Alt+Tab lúc đang mở sổ rồi quay lại: sổ còn đó; đóng sổ thì chơi được ngay.
- [ ] Chốt sổ khi chưa chụp tấm nào: hỏi "Báo 0 ảnh sai lệch...", chốt được, không lỗi.
- [ ] Chụp đủ 40 tấm rồi chụp tấm thứ 41: hiện "Sổ đã đầy, bỏ bớt ảnh cũ", sổ vẫn 40 tấm. Bỏ một tấm thì chụp được.
- [ ] Trong sổ chỉ dùng bàn phím (mũi tên, Enter) vẫn chọn được ảnh và bấm được nút.
- [ ] Đổi tên thư mục `assets\reference` rồi mở game: trang "Lúc bình thường" ghi "Chưa có ảnh khu này",
      không lỗi. Đổi tên lại sau khi thử.

### Chụp ảnh

Ba chỗ có sai lệch ở tầng 2. Làm phần này ở ca làm quen (mở lại game): tất cả ở trạng thái **bình thường**;
bấm **F4** để đổi.

| Chỗ | Bình thường | Lạ | Tên in ra | Xa tối đa |
|---|---|---|---|---|
| Biển số ở cửa bên phải căn 203 | 204 | 203 | `so_phong_trung` | 6 m |
| Đôi dép trước cửa 206 (đối diện căn 203, bên kia giếng trời) | quai đỏ (mũi) phía cửa | mũi quay ra hành lang | `dep_quay_ra` | 5 m |
| Di ảnh trên tường trái trong căn 203 | mắt nhìn thẳng | mắt liếc về phía cửa ra vào | `di_anh_nhin` | 4 m |

Mỗi lần chụp, game in một dòng `PHOTO ids=[...]`: trong ngoặc là những sai lệch ảnh đó **được tính**. Ngay
trên nó, mỗi sai lệch đang lạ có một dòng cho biết có trong khung không, cách bao xa, có bị che không.
Chơi bằng `-Choi` thì các dòng này nằm trong `ket-qua.txt` sau khi thoát. Muốn xem ngay khi đang chơi thì mở bằng lệnh này thay cho `-Choi` (chữ hiện trong PowerShell):

```powershell
& "C:\Godot\Godot_v4.8-stable_win64_console.exe" --path .
```

Tấm ảnh mới nhất được lưu ở đường dẫn in sau dòng `DEBUG ảnh:`.

- [ ] Giữ chuột phải: góc nhìn hẹp lại, hiện khung điện thoại. Thả ra: trở lại như cũ.
- [ ] Đang giơ máy bấm Esc, hoặc Alt+Tab rồi quay lại: máy đã hạ, không kẹt; bấm chuột trái thì chơi tiếp được.
- [ ] Sau khi bấm F4, chụp từng chỗ ở gần: dòng `PHOTO` có đúng tên.
- [ ] Chụp lúc đang bình thường (bấm F4 lần nữa): `PHOTO ids=[]`.
- [ ] Chụp xuyên tường (bấm F4 cho sai lệch thành lạ trước): từ hành lang bước vào căn 203, rẽ phải, đi tới góc
      phòng giữa tường có cửa và tường bên phải (chỗ x=2.6, z=-6.6, cách mỗi tường chừng nửa mét). Quay mặt ra
      phía hành lang, rồi xoay sang trái gần một góc vuông, tức là nhìn gần dọc theo tường có cửa, hơi chếch ra
      hành lang. Biển cửa bên phải căn 203 nằm ở mặt ngoài, sau góc tường đó, cách khoảng 3 m, cao ngang tầm
      mắt. Chụp: dòng của `so_phong_trung` phải ghi `trong khung=true` và `bị che=true`, và `PHOTO ids=[]`.
      Ghi `trong khung=false` nghĩa là ngắm chưa trúng, chưa thử được gì: ngắm lại.
- [ ] Đứng xa hơn mức trong bảng, hoặc để sai lệch lọt dưới viền đen của khung: không được tính.
- [ ] Bấm chuột trái thật nhanh: không lỗi; máy nháy trắng mỗi tấm chụp được.
- [ ] Mở file ảnh: không có khung điện thoại, dấu ngắm, chớp trắng hay chữ FPS (thử cả khi đang bật F3).
- [ ] Số trên biển cửa đọc xuôi, không bị ngược hay chìm vào tường.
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
`ket-qua-truoc-bake.txt`.

### Nếu dưới 60 FPS

F3 khi đang chơi bị VSync chặn ở tần số màn hình (màn hình 60 Hz thì không bao giờ hơn 60): thấy 60 nghĩa là
"ít nhất 60". Số `BENCH` thì tắt VSync nên không bị chặn.

Thử ba cách dưới đây **theo đúng thứ tự**, sau khi đã bake. Đóng cửa sổ Godot trước khi sửa file. Để đo lại, dùng
lệnh này (đừng dùng `kiem_tra.ps1`: nó ghi đè `ket-qua.txt` và chụp lại ảnh đối chiếu), rồi đọc dòng `BENCH` in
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

Ghi lại số của từng lần vào mẫu ở mục 8. Đừng giữ lại chỗ sửa nào.

## 8. Gửi lại

### Mang cả dự án về

Bake và Godot tạo, sửa nhiều file trong thư mục dự án, nên chỉ gửi hai file chữ là **mất bản bake**. Đóng Godot, chép
**cả thư mục `game`** sang USB, rồi xóa thư mục `.godot` **trong bản trên USB** (Godot tự tạo lại được). Trên máy làm
việc, chép vào một thư mục **mới** (ví dụ `game-tu-nha`), đừng đè lên thư mục đang có.

Trong bản chép phải có:

- thư mục ẩn `.git` (trong File Explorer: bật View > Hidden items để thấy);
- `src\main\main.tscn` đã bake, `src\main\main.lmbake`, các ảnh `src\main\main*.exr` và file `main*.exr.import`;
- các file `assets\models\*.unwrap_cache` và `assets\khung\*.unwrap_cache`;
- bốn ảnh `assets\reference\*.jpg` và file `.jpg.import` đi kèm;
- các file `*.gd.uid` Godot tạo cạnh mỗi script, các file `.import` và `project.godot` (Godot có thể đã ghi lại);
- `ket-qua.txt` và `ket-qua-truoc-bake.txt`.

Cứ chép cả thư mục là đủ hết, đừng nhặt từng file. Sau đó **đừng chép đè** thư mục ở nhà bằng bản từ máy làm việc:
lần sau chép bản mới vào một thư mục khác.

### Cảm nhận

Gửi kèm (ngoài thư mục dự án ở trên) ảnh màn hình trước và sau bake, và mẫu này. Không mang được cả thư mục thì
ít nhất gửi **hai file** `ket-qua-truoc-bake.txt` và `ket-qua.txt` (lần chạy sau khi bake, đã đi dạo). Ba câu đầu quan trọng nhất:

```text
1. Chỉ đi dạo và nhìn ngó có thích không? Chỗ nào muốn đứng lại lâu, chỗ nào chán:
2. Tìm điểm lạ có vui không? Quá dễ, vừa, hay quá khó:
3. Có đạt 60 FPS không (số BENCH sau khi bake, và lúc bật F3 đi dạo):

Bake: xong / lỗi, mất bao lâu:
Nếu dưới 60 FPS, ba cách thử (tắt đèn pin / scale 0.5 / tắt lớp loang) cho ra:
Trước và sau bake: đẹp hơn / xấu hơn ở chỗ nào:
Đèn chớp: ổn / khó chịu
Độ phân giải màn hình:
Cầu thang lên xuống: đạt / không, vì ...
Lan can: đạt / không, vì ...
Căn 203: đạt / không, vì ...
Lên tới mái và xuống lại: đạt / không, vì ...
Tầng 3 / 4 / 5: thích / chán chỗ nào:
Một lượt chơi trọn (ca làm quen, đêm 1): đạt / không, vì ...
Các trường hợp khó của sổ: đạt / không, vì ...
Ảnh đối chiếu (gửi kèm 4 file): rõ / không rõ, vì ...
Chụp ảnh: đạt / không, vì ...
Di ảnh: thấy / không thấy mắt đổi
Lún chân ở bậc:
Đèn pin:
Bề mặt (gạch, tường, xi măng, sắt, cửa): đẹp / chưa, vì ...
Lấp lánh khi nhìn xa: có / không
Tiếng bước chân, tiếng chụp: ổn / chưa, vì ...
Mưa, đèn ù, quạt trong cảnh: giống / chưa, vì ...
Vướng ở chỗ nối thang:
Lỗi khác bạn thấy:
Ảnh chụp màn hình trước và sau bake (Win+Shift+S): đính kèm
```

Nếu lệnh không chạy được và không có `ket-qua.txt`, chép nguyên văn chữ trên màn hình PowerShell.
