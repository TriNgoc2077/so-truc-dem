# Mốc 2: Cả tòa nhà Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Đi liền mạch từ hẻm lên sân thượng, không màn hình tải, đủ 9 khu trong `data/anomalies.json`.

**Architecture:** Mở rộng bộ sinh khung nhà: mỗi tầng dùng chung một hàm, mỗi khu một cảnh. Khu nào chưa mở thì có cổng sắt chặn. Vật che khuất cũng do bộ sinh tạo ra, không cần bake tay.

**Tech Stack:** Godot 4.8 (GDScript, Forward+, Jolt), Python 3 chỉ thư viện chuẩn, gdtoolkit.

**Spec:** `docs/superpowers/specs/2026-12-24-ma-trong-chung-cu-design.md`; lộ trình: `docs/superpowers/plans/2026-12-24-lo-trinh-hoan-thien.md`; nội dung: `docs/noi-dung.md`

## Global Constraints

- KHÔNG cài, KHÔNG chạy Godot, Blender hay game ở máy này, kể cả `--headless`. Chỉ Python và `gdparse`. Không bao giờ nói GDScript "đã chạy được".
- Không tải tài nguyên. Không remote, không push. Commit cục bộ trên nhánh `hoan-thien`.
- 1080p, 60 FPS trên GTX 1650, dưới 3 GB VRAM. Đèn động có bóng: đèn pin và tối đa 2 đèn khác. Chỉ LightmapGI, không SDFGI, không VoxelGI.
- Vật có thể sai lệch không bake và có bóng giả dưới chân; một số vật bình thường cũng vậy.
- Lớp va chạm: 1 world, 2 barrier, 3 player. Mọi khối va chạm có metadata `vat_lieu`.
- Chữ trong game là tiếng Việt có dấu. Tên file và biến không dấu. File test GDScript có `fails`, `checks`, `eq()`.
- Giữ nguyên id khu: `san`, `tret`, `tang2`, `tang3`, `tang4`, `tang5`, `nha_xe`, `san_thuong`, `hem`.
- Sau mỗi việc: `python3 -m unittest discover -s tests` đạt, `project_check` sạch, `gdparse` sạch, `docs/checklists/thu-o-nha.md` đúng với bản hiện tại.

## Mặt bằng mới (mét, Y hướng lên)

- **Tầng 3, 4, 5:** sàn ở y = 6,8; 10,2; 13,6. Giống tầng 2: hành lang, lan can, tấm chắn giếng, cửa đóng, và căn 303, 403, 503 nằm trên căn 203. Tầng 4 có đoạn nam hành lang bỏ hoang: gạch vỡ, ván đóng cửa, vẫn đi được.
- **Cầu thang:** cùng giếng thang, lặp lại mỗi tầng. Vế 1 của tầng trên bắt đầu ngay tại x=7, z 0,1 đến 1,5, nên tấm chắn đầu thang chỉ còn ở mức mái.
- **Mái (sân thượng):** y = 17. Phủ hành lang và bốn căn, chừa giếng trời có lan can. Tường chắn mái cao 1,1. Có buồng thang, bồn nước, dây phơi.
- **Tầng trệt:** cửa đóng, tiệm tạp hóa kéo cửa sắt, dãy hộp thư, bảng thông báo, thang máy ở tường bắc.
- **Phòng bảo vệ:** x 2,7 đến 6,7; z 6,2 đến 9,2; cửa và cửa kính nhìn vào hành lang trệt, từ sân thấy được. Bàn trực chuyển vào đây.
- **Nhà xe:** phía tây tầng trệt, x -17 đến -7,2; z -6 đến 6; lối vào rộng 2 ở z=0; cao 2,8.
- **Hẻm:** ra từ cổng, x -2,5 đến 2,5; z 6,2 đến 46; hai bên là tường và mặt tiền nhà, đầu hẻm có rào.

## Quyết định sau review mốc 1

- **Biển số và cửa do sai lệch giữ:** bộ sinh nhận danh sách chừa ra. Không sinh biển 204 (thuộc `so_phong_trung`) và 503 (thuộc `so_503_nguoc`). Cửa 304 sinh thành node riêng để sai lệch sau này ẩn được.
- **Ba lần bake riêng:** giếng trời (mọi tầng, sân, trệt, mái), `nha_xe`, `hem`. Mỗi khối có đúng một `LightmapGI` trong cảnh của nó. Test đếm theo khối, không đếm một cái cho cả game.
- **Bản bake ở nhà:** tới lúc này chưa có bản nào mang về, nên cứ sửa `main.tscn`. Checklist nói rõ: sau mốc 2 phải bake lại từ đầu, bản bake của mốc 1 bỏ đi.
- **Sương:** đường chân trời phải thấy được. Vật liệu thành phố bỏ qua sương (`disable_fog`) và tự ngả màu theo khoảng cách.
- **Kính phòng bảo vệ:** nằm ở lớp 2 (chặn người), không ở lớp 1, để tia chụp ảnh đi xuyên qua.
- **Số lệnh vẽ:** tầng 2 đã khoảng 523 trước khi cắt. Gộp lan can, cửa giả và các khối tĩnh cùng vật liệu thành ít mesh cho mỗi mặt nhà. Mục tiêu: cả khối giếng trời dưới 1.500 trước khi cắt.
- **Vị trí bàn trực** chỉ khai báo một chỗ; `main.gd` và `dressing.py` cùng đọc từ đó.
- **Khu lạ:** `build.py` báo lỗi khi gặp khu không khai báo, không bỏ qua im lặng. `layout.py` không ghi cứng `"tang2"`.
- **Âm trong nhà:** một node duy nhất quyết định độ nhỏ của tiếng mưa, đếm số vùng trong nhà đang đứng trong đó.

## Review Focus

1. Lọt ra ngoài ở chỗ nối giữa hai khu, mép mái, sau cổng chưa mở (Task 1, 2, 3).
2. Kẹt đầu ở cầu thang các tầng trên hoặc buồng thang mái (Task 1).
3. Hai cảnh khu cùng vẽ một mặt tường, gây nhấp nháy (Task 1, 2, 3).
4. Người chơi đứng trong ô cổng đúng lúc cổng đóng khi sang đêm (Task 2).
5. Vật che lớn hơn tường thật làm biến mất đồ vật đang nhìn thấy (Task 4).

---

### Task 1: Tầng 3 đến 5 và cầu thang lên mái (2A)

**Files:** Modify `tools/levelgen/*.py`, `tests/test_levelgen.py`; Create `scenes/areas/tang{3,4,5}.tscn`

**Interfaces — Produces:** `layout.build()` trả `Box` có `area` thuộc 9 id khu; hàm một tầng dùng chung cho tầng 2 đến 5; `build.SCENES` liệt kê đủ khu đã có.

- [ ] **Step 1:** Test đi bộ: loang từ điểm xuất phát với capsule 0,3 × 1,75 phải tới được mọi tầng, cả bốn căn và chân mái; không có điểm rơi; không ra khỏi khối nhà.
- [ ] **Step 2:** Tách `layout.py` thành các file theo khu nếu quá 350 dòng. Kích thước của tầng 2 không đổi.
- [ ] **Step 3:** Căn 303, 403, 503 mở cửa; biển số mọi cửa sinh tự động cho mọi tầng.
- [ ] **Step 4:** Test không có hai mặt trùng nhau giữa các khu. Commit `add floors 3 to 5`.

### Task 2: Tầng trệt, phòng bảo vệ, nhà xe và cổng khu (2B)

**Files:** Create `scenes/areas/{tret,nha_xe}.tscn`, `src/world/area_gate.gd`, `src/world/area_gate.tscn`; Modify bộ sinh, `scenes/areas/san.tscn`, `src/main/main.gd`

**Interfaces — Produces:** `class_name AreaGate extends Node3D`: `@export area: StringName`; `func set_open(on: bool) -> void`; nhóm `"area_gate"`. `AnomalyDB.opens(area: StringName) -> int`.

- [ ] **Step 1:** Tầng trệt, phòng bảo vệ và nhà xe theo mặt bằng. Chuyển bàn trực vào phòng bảo vệ.
- [ ] **Step 2:** Cổng sắt kéo: chặn lối vào nhà xe, đầu cầu thang lên tầng 3, 4, 5, mái, và cổng ra hẻm. Đóng thì chặn cả người lẫn tia chụp ở phần song sắt đặc; vẫn nhìn xuyên qua được.
- [ ] **Step 3:** `main.gd` mở cổng theo đêm lúc bắt đầu đêm, khi người chơi đã về điểm xuất phát. F5 trong bản debug mở hết cổng để đi thử.
- [ ] **Step 4:** Test loang lại cho hai trạng thái: đóng hết và mở hết. Commit `add ground floor garage and area gates`.

### Task 3: Sân thượng, hẻm, thành phố xa (2C)

**Files:** Create `scenes/areas/{san_thuong,hem}.tscn`, `tools/citygen/`, `assets/models/thanh_pho.glb`; Modify bộ sinh

- [ ] **Step 1:** Sân thượng và hẻm theo mặt bằng, kèm mặt ngoài của tòa nhà nhìn từ hẻm và từ mái.
- [ ] **Step 2:** Thành phố xa: khối nhà đơn giản quanh 40 đến 300 m, cửa sổ sáng lác đác, ăng ten, bồn nước, đèn đỏ trên cao. Một mesh, không va chạm, không bake, dưới 30.000 tam giác. Xem trước bằng bộ vẽ Python từ góc nhìn trên mái.
- [ ] **Step 3:** Trời đêm có mây thấp ám màu đèn thành phố. Commit `add rooftop alley and skyline`.

### Task 4: Che khuất, hiệu năng, đường đo mới (2D)

**Files:** Modify bộ sinh, `src/debug/bench.gd`, `src/main/main.tscn`, `tools/kiem_tra.ps1`, `tests/test_dressing.py`, checklist

- [ ] **Step 1:** Bộ sinh tạo `OccluderInstance3D` với `BoxOccluder3D` cho tường và sàn đặc, nhỏ hơn khối thật 2 cm mỗi phía. Test: không vật che nào thò ra ngoài khối đặc hay phủ ô cửa.
- [ ] **Step 2:** Bóng đèn và đồ nhỏ có `visibility_range_end` hợp lý. Đếm số mesh và số đèn mỗi khu, ghi vào báo cáo.
- [ ] **Step 3:** Bench đi qua mọi khu, in thêm một dòng cho từng khu: `BENCH_KHU ten=… avg_fps=… low1_fps=…`. Dòng `BENCH` cũ giữ nguyên định dạng. `kiem_tra.ps1` đưa cả các dòng này vào phần tóm tắt.
- [ ] **Step 4:** Lightmap: tính trước kích thước ước lượng cho khối giếng trời; chỉnh `lightmap_texel_scale` để tổng texture dưới 600 MB VRAM. Commit `add occluders and per area bench`.
