class_name ShiftNotes
extends RefCounted
## Ghi chú nhận ca của từng đêm, đọc từ data/shift_notes.json (chữ lấy từ docs/noi-dung.md).

const PATH := "res://data/shift_notes.json"


## Ghi chú của đêm này; "" (và báo lỗi) nếu file thiếu, sai dạng hoặc không có đêm đó.
static func text(night: int, path := PATH) -> String:
	var data: Variant = _load(path)
	if data is Dictionary and data.get("notes") is Array:
		var notes: Array = data["notes"]
		if night >= 0 and night < notes.size() and notes[night] is String:
			return notes[night]
	push_error("ShiftNotes: %s không có ghi chú cho đêm %d" % [path, night])
	return ""


## Lời ghi thêm dưới ghi chú, không phải chữ của Bảy; "" nếu đêm đó không có.
static func aside(night: int, path := PATH) -> String:
	var data: Variant = _load(path)
	if data is Dictionary and data.get("asides") is Dictionary:
		var line: Variant = data["asides"].get(str(night))
		if line is String:
			return line
	return ""


static func _load(path: String) -> Variant:
	if not FileAccess.file_exists(path):
		return null
	return JSON.parse_string(FileAccess.get_file_as_string(path))
