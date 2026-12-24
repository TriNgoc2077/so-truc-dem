# Mốc 1, phần còn lại: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Chơi trọn đêm 1 ở tầng 2, với hình và tiếng gần bản cuối. Thay cho Task 5 đến 7 của kế hoạch `2026-12-24-moc-1-goc-tang-2.md`.

**Architecture:** Mỗi khu là một cảnh riêng, `main.tscn` chỉ ghép lại. Khung nhà, đồ vật, bề mặt và âm thanh đều do Python sinh ra và kiểm tra ở đây. Luật chơi là GDScript thuần, dữ liệu nằm trong JSON.

**Tech Stack:** Godot 4.8 (GDScript, Forward+, Jolt), Python 3 chỉ thư viện chuẩn, gdtoolkit.

**Spec:** `docs/superpowers/specs/2026-12-24-ma-trong-chung-cu-design.md`; lộ trình: `docs/superpowers/plans/2026-12-24-lo-trinh-hoan-thien.md`

## Global Constraints

- KHÔNG cài, KHÔNG chạy Godot, Blender hay game ở máy này, kể cả `--headless`. Chỉ Python và `gdparse`. Không bao giờ nói GDScript "đã chạy được".
- Không tải tài nguyên. Không remote, không push. Commit cục bộ trên nhánh `hoan-thien`.
- 1080p, 60 FPS trên GTX 1650, dưới 3 GB VRAM. Đèn động có bóng: đèn pin và tối đa 2 đèn khác. Chỉ LightmapGI, không SDFGI, không VoxelGI.
- Vật có thể sai lệch không bake. Vì vậy chúng cần bóng giả dưới chân, và một số vật bình thường cũng để không bake, để người chơi không nhận ra nhờ thiếu bóng.
- Lớp va chạm: 1 world, 2 barrier, 3 player. Tia chụp ảnh chỉ dùng lớp 1.
- Chữ trong game là tiếng Việt có dấu. Tên file và biến không dấu. File test GDScript có `fails`, `checks`, `eq()`.
- Sau mỗi việc: `python3 -m unittest discover -s tests` đạt, `gdparse` sạch, `docs/checklists/thu-o-nha.md` đúng với bản hiện tại (gồm số `PASS`).

## Review Focus

1. Chụp sai lệch xuyên tường, quá xa, hoặc khi nó đang bình thường: không tính (1B).
2. Mở sổ khi đang giơ máy, Alt+Tab, Esc: chuột và điều khiển không kẹt (1C).
3. Chốt sổ với 0 ảnh; chụp tấm thứ 41: có thông báo rõ, không lỗi (1C).
4. Thiếu ảnh đối chiếu vì chưa chụp ở nhà: sổ vẫn mở được (1C).
5. File sinh ra bị lệch với script sinh: test phải bắt được (1A, 1D, 1E).

---

### Task 1: Nền tảng và bộ kiểm tra (1A)

**Files:** Modify `tools/levelgen/*.py`, `src/main/main.tscn`; Create `scenes/areas/{san,tang2}.tscn`, `tools/check/project_check.py`, `tests/test_project.py`, `tests/test_data.py`, `tests/load_all.gd`, `tools/kiem_tra.ps1`, `docs/checklists/thu-o-nha.md`

**Interfaces — Produces:**
- `scenes/areas/<khu>.tscn`: Node3D gốc, chứa cảnh khung trong `scenes/generated/`. Các việc sau đặt đồ, đèn, sai lệch vào đây, không đặt vào `main.tscn`.
- `main.tscn`: node `KhuNha` chứa mọi khu quanh giếng trời và đúng một `LightmapGI`.
- `project_check.check(root: Path) -> list[str]`: danh sách lỗi, rỗng nếu ổn.

- [ ] **Step 1:** Test trước, rồi sửa `tscn.render`: mỗi cảnh có tối đa một StaticBody3D `than` (lớp 1) và một `chan` (lớp 2) nằm dưới node gốc; mỗi khối va chạm là một CollisionShape3D mang đúng vị trí của khối đó.
- [ ] **Step 2:** Tách cảnh khu, gộp thành một `LightmapGI`. Test: `main.tscn` có đúng một LightmapGI và nó là anh em của các khu.
- [ ] **Step 3:** `project_check` soát mọi `.tscn`, `.tres`, `.gd`, `project.godot`: đường dẫn `res://` tồn tại; id ext/sub_resource duy nhất và đều được khai báo; `parent` tồn tại; input action dùng trong script có trong `project.godot`; đường `$A/B` trong script gắn với cảnh nào thì có trong cảnh đó. Mỗi loại lỗi có một test với file hỏng tạo tạm.
- [ ] **Step 4:** `test_data.py` soát `data/anomalies.json`: 20 mục, id duy nhất, 4 mỗi đêm từ 1 đến 5, mỗi đêm 2 hoặc 3 khu, khu đã mở ở đêm đó, đúng 6 mục `compare`.
- [ ] **Step 5:** Test: chạy lại bộ sinh vào thư mục tạm thì ra đúng các file đã commit.
- [ ] **Step 6:** `load_all.gd` (SceneTree) nạp mọi `.gd`, `.tscn`, `.tres` trong `src`, `scenes`, `assets`, tạo thử từng cảnh, in `LOAD OK n` hoặc từng lỗi, thoát mã 1 nếu lỗi.
- [ ] **Step 7:** `kiem_tra.ps1`: nhận đường dẫn Godot, chạy import, `load_all.gd`, `run_tests.gd`, bench; gom toàn bộ chữ in ra vào `ket-qua.txt` (bỏ khỏi git) và không dừng ở lỗi đầu tiên. `thu-o-nha.md` thay cho `tram-a.md`: người dùng chỉ chạy một lệnh rồi gửi file đó.
- [ ] **Step 8:** Commit `restructure areas and add project checks`.

### Task 2: Sai lệch và chụp ảnh (1B)

**Files:** Create `src/anomaly/anomaly.gd`, `src/anomaly/anomaly_db.gd`, `src/player/phone_camera.gd`, `tests/test_photo_rules.gd`, `tests/test_anomaly_db.gd`; Modify `src/player/player.tscn`, `scenes/areas/tang2.tscn`

**Interfaces — Produces:**
- `class_name AnomalyDB extends RefCounted`: `static func load_file(path := "res://data/anomalies.json") -> AnomalyDB`; `func ids_for_night(night: int) -> Array[StringName]`; `func name_of(id: StringName) -> String`; `func max_distance(id: StringName) -> float`; `func area_of(id: StringName) -> StringName`.
- `class_name Anomaly extends Node3D`: `@export id: StringName`, `normal_node: Node3D`, `odd_node: Node3D`, `target: Marker3D`; `var is_odd: bool`; `func set_odd(on: bool) -> void`; nhóm `"anomaly"`. Node bị ẩn thì tắt cả va chạm.
- `class_name PhoneCamera extends Node`: `signal photo_taken(image: Image, ids: Array[StringName])`; `var is_raised: bool`; `func set_raised(on: bool) -> void`; `static func counts(in_frame: bool, distance: float, max_distance: float, blocked: bool) -> bool`.

- [ ] **Step 1: Viết test**

```gdscript
func test_counts():
    eq(PhoneCamera.counts(true, 3.0, 5.0, false), true, "clear shot")
    eq(PhoneCamera.counts(true, 5.1, 5.0, false), false, "too far")
    eq(PhoneCamera.counts(true, 3.0, 5.0, true), false, "through wall")
    eq(PhoneCamera.counts(false, 3.0, 5.0, false), false, "out of frame")

func test_night_1():
    var db := AnomalyDB.load_file()
    eq(db.ids_for_night(1), [&"so_phong_trung", &"dep_quay_ra", &"di_anh_nhin", &"xe_tren_tran"], "night 1")
    eq(db.ids_for_night(0).size(), 0, "tutorial night")
    eq(db.name_of(&"dep_quay_ra"), "Đôi dép quay ra ngoài", "name")
```

- [ ] **Step 2:** Viết ba lớp. Giơ máy: góc nhìn 75° xuống 50°, hiện khung điện thoại. Trong khung: không ở sau camera, và `unproject_position` nằm trong 90% giữa khung hình. Bị che: tia lớp 1 từ camera tới `target` chạm vật không thuộc chính sai lệch đó. Chỉ xét vật `is_odd`. `target` cách bề mặt 5 cm về phía người xem.
- [ ] **Step 3:** Khi chụp: ẩn giao diện, chờ `RenderingServer.frame_post_draw`, lấy ảnh viewport, thu về 960×540, hiện lại giao diện, phát tín hiệu. Bấm liên tục trong lúc đang chụp thì bỏ qua.
- [ ] **Step 4:** Đặt ba sai lệch tầng 2 của đêm 1 theo `data/anomalies.json`, hình tạm bằng khối đơn giản và Label3D cho biển số. Mọi cửa đóng ở tầng 2 đều có biển số.
- [ ] **Step 5:** `test_data.py` thêm: id của mọi Anomaly trong cảnh có trong JSON và không trùng. Commit `add anomalies and phone camera`.

### Task 3: Sổ trực và chuyển đêm (1C)

**Files:** Create `src/ui/log_book.gd`, `src/ui/log_book.tscn`, `src/night/night_flow.gd`, `src/debug/capture_reference.gd`, `tests/test_night_flow.gd`; Modify `src/main/main.gd`, `src/main/main.tscn`, `scenes/areas/san.tscn`

**Interfaces — Consumes:** `NightLog`, `AnomalyDB`, `PhoneCamera`, `Player.input_enabled`. **Produces:**
- `class_name NightFlow extends RefCounted`: `var night: int`; `func _init(db: AnomalyDB, placed: Array[StringName], last_night: int)`; `func active_ids() -> Array[StringName]` (chỉ gồm sai lệch đã có trong cảnh); `func advance() -> bool` (false khi đã qua đêm cuối).
- `class_name LogBook extends Control`: `signal submitted`, `signal closed`; `func open(night_log: NightLog, can_submit: bool) -> void`; `func close() -> void`; `func show_result(result: NightResult, db: AnomalyDB) -> void`.

- [ ] **Step 1:** Test `NightFlow`: đêm 0 không có sai lệch; đêm 1 chỉ trả id đã đặt trong cảnh; `advance()` trả false sau đêm cuối.
- [ ] **Step 2:** Sổ có trang **Ảnh đã chụp** (mỗi ảnh có nút "Sai lệch", "Album", "Bỏ") và **Lúc bình thường** (ảnh trong `assets/reference/`; thiếu thì ghi "Chưa có ảnh khu này"). Tấm thứ 41 báo "Sổ đã đầy, bỏ bớt ảnh cũ".
- [ ] **Step 3:** Tab mở sổ ở mọi nơi. Chỉ chốt được khi mở bằng E tại bàn trực dưới sân; phải xác nhận một lần, ghi rõ số ảnh sẽ báo. Tới gần bàn trực thì hiện gợi ý phím E.
- [ ] **Step 4:** `main.gd` có một hàm duy nhất, `_sync_input() -> void`, quyết định chuột, `input_enabled` và điện thoại. Gọi khi mở sổ, đóng sổ, bấm Esc, và khi cửa sổ mất hoặc lấy lại tiêu điểm.
- [ ] **Step 5:** Ca làm quen, đêm 1, kết quả (tìm thấy, tên cái bỏ sót, ảnh sai), rồi lặp lại từ đầu.
- [ ] **Step 6:** `-- --capture-reference` đưa mọi vật về bình thường, chụp hành lang bắc, hành lang nam, căn 203, giếng trời vào `assets/reference/`, rồi thoát. Thêm vào `kiem_tra.ps1`.
- [ ] **Step 7:** Commit `add log book and night flow`.

### Task 4: Bề mặt và âm thanh tự sinh (1D)

**Files:** Create `tools/assetgen/{textures,audio,build}.py`, `tests/test_assetgen.py`, `assets/textures/*.png`, `assets/audio/*.wav`, `src/audio/footsteps.gd`; Modify `assets/materials/*.tres`

- [ ] **Step 1:** Bề mặt 1024×1024, lặp được không thấy mép, có ảnh màu, normal và độ nhám: gạch bông Sài Gòn hoa văn xanh xám và nâu đỏ, vôi vàng loang ố, xi măng nứt, sơn sắt tróc xanh, gỗ cửa sơn cũ. Test: mép trái khớp mép phải, mép trên khớp mép dưới, chạy hai lần ra cùng byte.
- [ ] **Step 2:** Mở từng PNG ra xem và sửa tới khi nhận ra được chất liệu.
- [ ] **Step 3:** Âm thanh WAV 44,1 kHz mono 16 bit: mưa lặp 20 giây, tiếng ù đèn huỳnh quang lặp, quạt trần lặp, 4 bước chân gạch, 4 bước chân xi măng, tiếng chụp ảnh. Test: không vỡ tiếng, điểm nối vòng lặp không nhảy.
- [ ] **Step 4:** `footsteps.gd` phát theo quãng đường đi, đổi theo mặt sàn, không phát khi đứng yên. Commit `add generated textures and audio`.

### Task 5: Đồ vật (1E)

**Files:** Create `tools/propgen/{mesh,glb,props,build}.py`, `tests/test_propgen.py`, `assets/models/*.glb`

**Interfaces — Produces:** `props.ALL: dict[str, Callable[[], Mesh]]`; mỗi món có gốc tọa độ ở đáy, mặt trước nhìn về +Z, dưới 15.000 tam giác.

- [ ] **Step 1:** Bộ dựng lưới: hộp vát cạnh, khối tròn xoay, ống theo đường cong, tấm vải rủ; tính normal và UV; ghi `.glb` với vật liệu theo tên.
- [ ] **Step 2:** Đồ vật: cửa gỗ có ô thoáng, chuồng cọp, bàn thờ, khung di ảnh (hình vẽ, hai kiểu mắt), đôi dép, chậu cây, bàn tròn, ghế, khăn phủ ghế, mâm cơm, tivi cũ, quạt trần, đèn ống, thảm chùi chân, bàn trực.
- [ ] **Step 3:** Test: chỉ số hợp lệ, normal dài 1, không tam giác suy biến, kích thước thật hợp lý, dưới giới hạn tam giác, đọc lại được file `.glb`.
- [ ] **Step 4:** Viết bộ vẽ xem trước đơn giản bằng Python ra PNG, xem từng món và sửa món khó nhận ra. Commit `add generated props`.

### Task 6: Bày đồ và ánh sáng tầng 2 (1F)

**Files:** Modify `scenes/areas/{tang2,san}.tscn`, `src/main/main.tscn`, `docs/checklists/thu-o-nha.md`; Create `src/fx/flicker.gd`, `src/fx/rain.tscn`

- [ ] **Step 1:** Thay hình tạm bằng đồ vật thật, giữ nguyên id và node của Anomaly. Căn 203 kể câu chuyện cụ Tư trong `docs/noi-dung.md`.
- [ ] **Step 2:** Bỏ đèn tạm. Đèn bake: huỳnh quang xanh ở hành lang, đỏ ở bàn thờ, vàng hắt từ sân. Đèn động: đèn pin và một ống chập chờn. Bóng giả cho vật không bake. ReflectionProbe ở hành lang bắc, bật sinh probe trong LightmapGI.
- [ ] **Step 3:** Mưa trong giếng trời, tiếng mưa, tiếng đèn, tiếng quạt đặt đúng chỗ.
- [ ] **Step 4:** Khi chưa bake, cảnh vẫn phải nhìn được: ánh sáng nền đủ để không tối đen. Checklist hướng dẫn bake từng bước, có mô tả chỗ bấm.
- [ ] **Step 5:** Checklist hỏi ba câu: đi dạo có thích không, tìm điểm lạ có vui không, có đạt 60 FPS không. Commit `dress and light floor 2`.
