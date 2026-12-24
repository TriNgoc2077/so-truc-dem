# Mốc 3: Đủ cách chơi Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Chơi được liền mạch từ ca làm quen, qua 5 đêm, tới một trong hai kết thúc, tắt máy mở lại vẫn chơi tiếp.

**Architecture:** Trạng thái cả lượt chơi nằm trong một lớp thuần dữ liệu (`RunState`), test được bằng GDScript không cần cảnh. `main.gd` chỉ nối trạng thái đó với cảnh. Các thay đổi theo độ lấn nằm trong một node riêng nghe theo mức.

**Tech Stack:** Godot 4.8 (GDScript, Forward+, Jolt), Python 3 chỉ thư viện chuẩn, gdtoolkit.

**Spec:** `docs/superpowers/specs/2026-12-24-ma-trong-chung-cu-design.md`; nội dung và mọi câu chữ: `docs/noi-dung.md`; danh sách sai lệch: `data/anomalies.json`

## Global Constraints

- KHÔNG cài, KHÔNG chạy Godot, Blender hay game ở máy này, kể cả `--headless`. Chỉ Python và `gdparse`. Không bao giờ nói GDScript "đã chạy được".
- Không tải tài nguyên. Không remote, không push. Commit cục bộ trên nhánh `hoan-thien`.
- 1080p, 60 FPS trên GTX 1650, dưới 3 GB VRAM. Đèn động có bóng: đèn pin và tối đa 2 đèn khác. Chỉ LightmapGI.
- Vật có thể sai lệch không bake và có bóng giả; vật bình thường trông giống nó phải cư xử giống hệt (tầm nhìn, bóng, ánh sáng).
- Chữ trong game là tiếng Việt có dấu, lấy nguyên văn từ `docs/noi-dung.md` qua `data/`. Tên file và biến không dấu.
- File test GDScript có `fails`, `checks`, `eq()`. Sau mỗi việc: bộ test Python đạt, `project_check` và `gdparse` sạch, checklist đúng số.

## Quy tắc tính độ lấn

- Bỏ sót một sai lệch của đêm: +1. Chốt một ảnh sai: +1, tối đa +3 mỗi đêm. Ca làm quen không tính.
- Mức: 0 khi dưới 3; 1 từ 3; 2 từ 8; 3 từ 14.
- Kết thúc **Rời ca** khi độ lấn từ 8 trở xuống; **Ở lại** khi trên 8.

- Mỗi đêm có 4 sai lệch. Sổ không cho biết còn thiếu bao nhiêu trước khi chốt.

## Quyết định sau review mốc 2

- **Miếu nhỏ và cây bàng ở sân:** mốc 2 còn thiếu cả hai. Task 2 dựng chúng trước khi làm các sai lệch ở khu `san`.
- **Số lệnh vẽ:** ước tính đã gần trần 1.500 của test. Đồ của sai lệch đang ẩn không được tính vào; nếu vẫn vượt thì gộp thêm mesh, không nâng trần.
- **Vùng của từng khu:** chưa có `Area3D` nào báo người chơi vào khu. Task 1 tạo đủ chín vùng, tên trùng id khu, và nối vào `ShiftClock.on_area`.
- **Ảnh mẫu:** mới có tầng 2 và giếng trời. Task 2 thêm ảnh mẫu cho mọi khu có sai lệch.
- **Chơi tiếp từ đêm 4 hoặc 5:** các cổng đã mở từ đêm trước phải mở im lặng; chỉ cổng mới của đêm đó phát tiếng. Có test cho đêm 5.
- **ReflectionProbe:** ảnh phản chiếu chụp lúc một khu đang ẩn sẽ thiếu khu đó. Task 1 cho mọi khu hiện trong khung hình đầu của đêm rồi mới ẩn.

## Review Focus

1. File lưu hỏng, cụt hoặc của bản cũ: game vẫn mở được và nói rõ bằng tiếng Việt (Task 3).
2. Mất điện giữa lúc ghi file lưu: bản lưu trước còn nguyên (Task 3).
3. Nộp sổ khi chưa chụp tấm nào, hoặc nộp hai lần liên tiếp (Task 1).
4. Sai lệch của đêm trước còn nằm lại ở đêm sau (Task 2).
5. Đang đứng trong đoạn hành lang dài thêm lúc nó biến mất khi sang đêm (Task 4).

---

### Task 1: Trạng thái lượt chơi, đồng hồ, ghi chú nhận ca (3A)

**Files:** Create `src/night/run_state.gd`, `src/night/shift_clock.gd`, `data/shift_notes.json`, `tests/test_run_state.gd`, `tests/test_shift_clock.gd`; Modify `src/night/night_flow.gd`, `src/main/main.gd`, `src/ui/log_book.*`

**Interfaces — Produces:**
- `class_name RunState`: `night: int`, `encroachment: int`; `func apply(result: NightResult) -> int` (trả số vừa cộng); `func level() -> int`; `func is_over() -> bool`; `func ending() -> StringName` (`&"roi_ca"` hoặc `&"o_lai"`); `func to_dict() -> Dictionary`; `static func from_dict(d: Dictionary) -> RunState` (null nếu sai kiểu hoặc ngoài khoảng).
- `class_name ShiftClock`: `func on_area(area: StringName) -> void`, `func on_photo() -> void`, `func text() -> String` (`"23:40"`); ca từ 22:00 tới 05:00. Một đêm mới là một đối tượng mới.

- [ ] **Step 1:** Test bảng tính độ lấn ở các mốc 0, 2, 3, 7, 8, 9, 13, 14 và trần +3 ảnh sai; rồi viết `RunState`.
- [ ] **Step 2:** Đồng hồ không chạy theo thời gian thật. Nó chỉ nhích khi vào một khu lần đầu trong đêm (+25 phút) hoặc khi chụp ảnh (+7 phút), dừng ở 04:50, không ép giờ. Hiện trên điện thoại và trong sổ. Test: vào lại khu cũ không nhích; chụp 40 tấm không vượt 04:50.
- [ ] **Step 3:** Ghi chú nhận ca hiện trên bàn trực đầu mỗi đêm, đọc lại được trong sổ. `LAST_NIGHT` thành 5.
- [ ] **Step 4:** Nộp sổ trống được phép, có một câu hỏi lại. Commit `add run state clock and shift notes`.

### Task 2: Đủ 20 sai lệch (3B)

**Files:** Modify `scenes/areas/*.tscn`, `tools/propgen/`, `tests/test_anomaly_scene.py`, `src/night/reference_photos.gd`; Create `src/anomaly/` cho sai lệch cần chuyển động

Chia hai lượt giao việc: đêm 1 đến 3, rồi đêm 4 và 5.

- [ ] **Step 1:** Test Python đọc `data/anomalies.json`: mỗi id có đúng một node `Anomaly` trong đúng khu, đủ `normal_node`, `odd_node`, `target`; hai trạng thái khác nhau thật; điểm ngắm nhìn thấy được từ chỗ đứng hợp lệ trong `max_distance`.
- [ ] **Step 2:** Dựng từng sai lệch theo cột "Bình thường" và "Lạ" trong `docs/noi-dung.md`. Tivi chiếu hành lang dùng ảnh có sẵn, không dựng thêm khung nhìn thứ hai.
- [ ] **Step 3:** Sai lệch `compare: true` phải có mặt trong một ảnh gốc ở `ReferencePhotos.LIST`.
- [ ] **Step 4:** Đêm mới đặt lại mọi sai lệch. Commit `add all twenty anomalies`.

### Task 3: Lưu game và album (3E)

**Files:** Create `src/night/save_file.gd`, `tests/test_save_file.gd`, `src/ui/album.gd`, `src/ui/album.tscn`; Modify `src/main/main.gd`

**Interfaces — Produces:** `class_name SaveFile`: `static func write(state: RunState, path := "user://luu.json") -> Error`; `static func read(path := "user://luu.json") -> Dictionary` với `status` là `&"ok"`, `&"none"` hoặc `&"broken"`, và `state: RunState` (null nếu không ok).

- [ ] **Step 1:** Ghi vào `luu.json.tmp`, giữ bản cũ thành `luu.json.bak`, rồi đổi tên. Đọc hỏng thì thử `.bak`. Cả hai đều hỏng thì báo rõ và cho chơi lại từ đầu; file hỏng được đổi tên thành `luu-hong-<thời điểm>.json`, không bao giờ xóa. Có trường `version`.
- [ ] **Step 2:** Lưu khi chốt sổ và khi thoát game. Thoát giữa đêm thì lần sau chơi lại từ đầu đêm đó, và game nói trước điều này. Mở game thì chơi tiếp đầu đêm đang dở; menu đầy đủ ở mốc 5.
- [ ] **Step 3:** Album: ảnh chốt "giữ lại" lưu thành `user://album/dem<N>_<stt>.jpg`, tối đa 200 tấm, xem được trong sổ. Đĩa đầy hoặc không ghi được thì báo một câu, không mất đêm.
- [ ] **Step 4:** Commit `add save file and album`.

### Task 4: Tòa nhà đổi theo độ lấn (3C)

**Files:** Create `src/world/encroachment.gd`, `tests/test_encroachment.gd`; Modify `src/main/main.tscn`, `tools/levelgen/`, `scenes/areas/tang4.tscn`

**Interfaces — Produces:** `class_name Encroachment extends Node`: `func set_level(level: int) -> void` (0 đến 3), gọi lúc bắt đầu đêm.

- [ ] **Step 1:** Mức 1: tối hơn bằng chỉnh màu và sương, tắt vài đèn động. Mức 2: một số cửa đóng hé mở vào khoảng tối, thêm tiếng động xa. Mức 3: hành lang tầng 4 dài thêm một đoạn dựng và bake riêng.
- [ ] **Step 2:** Mức nào cũng phải đủ sáng để nhận ra sai lệch: test Python dùng bộ ước lượng ánh sáng tại mọi điểm ngắm.
- [ ] **Step 3:** Không thay đổi nào trông giống một sai lệch cần chụp; ghi chú nhận ca nói trước một câu ở mức 1. Test loang đi bộ cho cả bốn mức. Commit `add encroachment changes`.

### Task 5: Hai kết thúc (3D)

**Files:** Create `src/ending/ending.gd`, `src/ending/ending.tscn`, `tests/test_ending.gd`; Modify `src/main/main.gd`

- [ ] **Step 1:** Sau đêm 5, trời sáng dần. **Rời ca:** cổng hẻm mở, đi bộ ra khỏi cổng là hết; dòng cuối của Bảy trong sổ. **Ở lại:** dãy hộp thư có thêm ô "Bảo vệ ca đêm", ghi chú trên bàn viết cho người sau.
- [ ] **Step 2:** Người chơi tự đi và tự thấy, không cắt cảnh. Sau đó hiện tên game và số sai lệch đã tìm được trên 20.
- [ ] **Step 3:** Xong thì file lưu đánh dấu đã hết; mở lại được chơi ca mới, album còn nguyên. Commit `add two endings`.
