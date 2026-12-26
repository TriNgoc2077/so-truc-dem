class_name GameSettings
extends RefCounted
## Các tùy chọn: mặc định, khoảng cho phép, đọc và ghi file. Không đụng gì tới cảnh; đưa vào
## game là việc của SettingsApply.
##
## Mặc định phải cho ra đúng game như khi chưa có tùy chọn nào.

const PATH := "user://cai_dat.cfg"
const SECTION := "cai_dat"
## Nhỏ nhất mà AudioServer còn nhận; dưới mức này coi như tắt tiếng.
const MUTE_DB := -80.0

## Theo thứ tự hiện trên trang tùy chọn. Mỗi mục là một trong ba kiểu:
## - `names`: chọn một trong các tên, giá trị là số thứ tự;
## - `percent`: số thực từ `low` đến `high`, mỗi lần bấm đổi `step`;
## - không có cả hai: số thực, hiện kèm `unit`.
## Bật hay tắt cũng là `names`, 0 là tắt.
## Góc nhìn chỉ hẹp lại được: 75 độ là góc dọc, rộng hơn thì mỗi khung hình phải vẽ nhiều hơn
## mức đã tính. Phải trên 50, là góc của điện thoại.
const ITEMS: Dictionary = {
	&"window": {"label": "Màn hình", "default": 0, "names": ["Cửa sổ", "Toàn màn hình"]},
	&"vsync": {"label": "Đồng bộ dọc (VSync)", "default": 1, "names": ["Tắt", "Bật"]},
	&"fps_limit": {"label": "Giới hạn FPS", "default": 0, "names": ["Không", "30", "60", "120"]},
	&"show_fps": {"label": "Hiện FPS", "default": 0, "names": ["Tắt", "Bật"]},
	&"glimpses": {"label": "Bóng thoáng qua", "default": 1, "names": ["Tắt", "Bật"]},
	&"render_scale": {"label": "Độ nét khung cảnh", "default": 1.0, "low": 0.6, "high": 1.0,
			"step": 0.05, "percent": true},
	&"fsr": {"label": "Làm nét khi giảm (FSR)", "default": 0, "names": ["Tắt", "Bật"]},
	&"antialias": {"label": "Khử răng cưa", "default": 1, "names": ["Tắt", "SMAA", "MSAA 2x"]},
	&"shadow": {"label": "Bóng đổ", "default": 1, "names": ["Thấp", "Vừa", "Cao"]},
	&"glow": {"label": "Quầng sáng quanh đèn", "default": 1, "names": ["Tắt", "Bật"]},
	&"fov": {"label": "Góc nhìn", "default": 75.0, "low": 60.0, "high": 75.0, "step": 1.0,
			"unit": "°"},
	&"master": {"label": "Âm lượng chung", "default": 1.0, "low": 0.0, "high": 1.0,
			"step": 0.1, "percent": true},
	&"rain": {"label": "Mưa và ngoài trời", "default": 1.0, "low": 0.0, "high": 1.0,
			"step": 0.1, "percent": true},
	&"effects": {"label": "Tiếng động", "default": 1.0, "low": 0.0, "high": 1.0,
			"step": 0.1, "percent": true},
	&"sensitivity": {"label": "Độ nhạy chuột", "default": 1.0, "low": 0.2, "high": 3.0,
			"step": 0.1, "percent": true},
	&"invert_y": {"label": "Đảo chiều nhìn lên xuống", "default": 0, "names": ["Tắt", "Bật"]},
}

var _values := {}


func _init() -> void:
	reset()


func reset() -> void:
	for key: StringName in ITEMS:
		_values[key] = ITEMS[key]["default"]


func number(key: StringName) -> float:
	return float(_values[key])


func choice(key: StringName) -> int:
	return int(_values[key])


func is_on(key: StringName) -> bool:
	return choice(key) > 0


func put(key: StringName, value: Variant) -> void:
	_values[key] = clamped(key, value)


## Bấm nút tăng (1) hoặc giảm (-1) một lần; tới đầu khoảng thì đứng lại.
func step(key: StringName, direction: int) -> void:
	var item: Dictionary = ITEMS[key]
	if item.has("names"):
		put(key, choice(key) + direction)
	else:
		put(key, snappedf(number(key) + direction * float(item["step"]), item["step"]))


## Chữ hiện giữa hai nút.
func text(key: StringName) -> String:
	var item: Dictionary = ITEMS[key]
	if item.has("names"):
		return item["names"][choice(key)]
	if item.has("percent"):
		return "%d%%" % roundi(number(key) * 100.0)
	return "%d%s" % [roundi(number(key)), item["unit"]]


## Giá trị dùng được cho mục này: ngoài khoảng thì về đầu gần nhất, sai kiểu thì về mặc định.
static func clamped(key: StringName, value: Variant) -> Variant:
	var item: Dictionary = ITEMS[key]
	if not typeof(value) in [TYPE_INT, TYPE_FLOAT] or not is_finite(float(value)):
		return item["default"]
	if item.has("names"):
		var last: int = item["names"].size() - 1
		return int(clampf(float(value), 0.0, last))
	return clampf(float(value), item["low"], item["high"])


## 1 là giữ nguyên, 0 là tắt hẳn.
static func volume_db(amount: float) -> float:
	return MUTE_DB if amount <= 0.0 else maxf(linear_to_db(amount), MUTE_DB)


## Chưa có file, hay file hỏng, thì mục nào không đọc được là mặc định.
static func load_file(path := PATH) -> GameSettings:
	var settings := GameSettings.new()
	# Trên Windows, đổi tên đè lên file cũ là xóa rồi mới dời: hỏng giữa chừng thì chỉ còn file tạm.
	var source := path if FileAccess.file_exists(path) else path + ".tmp"
	if not FileAccess.file_exists(source):
		return settings
	var config := ConfigFile.new()
	if config.load(source) != OK:
		return settings
	for key: StringName in ITEMS:
		if config.has_section_key(SECTION, key):
			settings.put(key, config.get_value(SECTION, key))
	return settings


## Ghi ra file tạm trước như file lưu: lỗi giữa chừng thì còn file cũ, hoặc file tạm đã ghi đủ
## mà `load_file` đọc thay.
func save_file(path := PATH) -> Error:
	var config := ConfigFile.new()
	for key: StringName in ITEMS:
		config.set_value(SECTION, key, _values[key])
	var tmp := path + ".tmp"
	var error := SaveFile.write_checked(tmp, config.encode_to_text().to_utf8_buffer())
	return error if error != OK else DirAccess.rename_absolute(tmp, path)
