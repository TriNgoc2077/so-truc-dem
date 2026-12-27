class_name RunState
extends RefCounted
## Trạng thái cả lượt chơi, chỉ dữ liệu: đêm đang chơi, độ lấn và các sai lệch đã tìm được.
## Đêm 0 là ca làm quen. Đây là chỗ duy nhất giữ số đêm.

const LAST_NIGHT := 5
## Ảnh báo nhầm tính tối đa chừng này mỗi đêm.
const MAX_WRONG := 3
## Độ lấn từ đây trở lên thì tòa nhà ở mức 1, 2, 3.
const LEVELS: Array[int] = [3, 8, 14]
## Kết thúc Rời ca khi độ lấn không quá số này.
const LEAVE_MAX := 8
## Mỗi đêm có chừng này sai lệch.
const PER_NIGHT := 4
const TOTAL := LAST_NIGHT * PER_NIGHT

var papers: Array[String] = []
var night := 0
var encroachment := 0
## Id các sai lệch đã tìm được, không trùng.
var found: Array[StringName] = []
## Id các góc ngắm đẹp đã chụp được, không trùng. File lưu cũ không có mục này thì là chưa có.
var views: Array[StringName] = []
## Đã xem xong kết thúc. Chỉ đúng khi lượt đã xong; file lưu cũ không có mục này thì là chưa.
var ended := false


## Tính kết quả đêm `night` và sang đêm kế trong cùng một bước; trả số độ lấn vừa cộng.
## Kết quả của đêm khác (đã tính rồi) hoặc lượt đã xong thì không làm gì, nên nộp hai
## lần không sao. Ca làm quen chỉ sang đêm, không cộng gì.
func apply(result: NightResult) -> int:
	if result == null or result.night != night or is_over():
		return 0
	var added := 0
	if night > 0:
		added = result.missed.size() + mini(result.wrong_photo_ids.size(), MAX_WRONG)
		encroachment += added
		for id in result.found:
			if not id in found:
				found.append(id)
	night += 1
	return added


## 0 đến 3.
func level() -> int:
	var reached := 0
	for least in LEVELS:
		if encroachment >= least:
			reached += 1
	return reached


## true khi đêm cuối đã nộp.
func is_over() -> bool:
	return night > LAST_NIGHT


## Mở lượt này lên thì vào đâu: &"dem" là đêm `night`, &"ket_thuc" là kết thúc còn dở,
## &"het" là chỉ còn màn hình cuối.
func phase() -> StringName:
	if not is_over():
		return &"dem"
	return &"het" if ended else &"ket_thuc"


func ending() -> StringName:
	return &"roi_ca" if encroachment <= LEAVE_MAX else &"o_lai"


func to_dict() -> Dictionary:
	var names: Array = []
	for id in found:
		names.append(String(id))
	var seen: Array = []
	for id in views:
		seen.append(String(id))
	return {"night": night, "encroachment": encroachment, "found": names,
			"ended": ended, "views": seen, "papers": papers.duplicate()}


## null nếu thiếu mục, sai kiểu hoặc ngoài khoảng. Số đọc từ JSON là float.
static func from_dict(d: Dictionary) -> RunState:
	var at: Variant = d.get("night")
	if not _whole_in(at, 0, LAST_NIGHT + 1):
		return null
	# Số đêm (không tính ca làm quen) đã nộp.
	var played := maxi(0, int(at) - 1)
	var grown: Variant = d.get("encroachment")
	if not _whole_in(grown, 0, played * (PER_NIGHT + MAX_WRONG)):
		return null
	var names: Variant = d.get("found")
	if not names is Array or (names as Array).size() > played * PER_NIGHT:
		return null
	var over: Variant = d.get("ended", false)
	if not over is bool or (over and int(at) <= LAST_NIGHT):
		return null
	var seen: Variant = d.get("views", [])
	if not seen is Array:
		seen = []
	var run := RunState.new()
	run.ended = over
	if d.get("papers") is Array:
		for id: Variant in d["papers"]:
			if id is String and not id in run.papers:
				run.papers.append(id)
	for name: Variant in seen:
		# Góc ngắm chỉ để kỷ niệm: mục hỏng thì bỏ qua, không vì nó mà coi cả file là hỏng.
		if not (name is String or name is StringName) or String(name).is_empty() \
				or StringName(name) in run.views:
			continue
		run.views.append(StringName(name))
	for name: Variant in names:
		if not (name is String or name is StringName) or String(name).is_empty() \
				or StringName(name) in run.found:
			return null
		run.found.append(StringName(name))
	run.night = int(at)
	run.encroachment = int(grown)
	return run


static func _whole_in(value: Variant, low: int, high: int) -> bool:
	if not typeof(value) in [TYPE_INT, TYPE_FLOAT]:
		return false
	var number := float(value)
	return is_finite(number) and number == floorf(number) and number >= low and number <= high
