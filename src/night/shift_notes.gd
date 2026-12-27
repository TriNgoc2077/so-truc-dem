class_name ShiftNotes
extends RefCounted
## Ghi chú nhận ca của từng đêm, đọc từ data/shift_notes.json (chữ lấy từ docs/noi-dung.md).

const PATH := "res://data/shift_notes.json"
const SIGNED := "Bảy."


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


## Câu của Bảy về những thứ tòa nhà tự đổi ở mức lấn này, không phải sai lệch; "" ở mức 0.
static func level_line(level: int, path := PATH) -> String:
	var data: Variant = _load(path)
	if data is Dictionary and data.get("levels") is Dictionary:
		var line: Variant = data["levels"].get(str(level))
		if line is String:
			return line
	return ""


## Tờ giấy trên bàn ở một kết thúc (RunState.ending()): `part` là "note" hoặc "aside".
static func ending_text(kind: StringName, part: String, path := PATH) -> String:
	var data: Variant = _load(path)
	if data is Dictionary and data.get("endings") is Dictionary:
		var own: Variant = data["endings"].get(String(kind))
		if own is Dictionary and own.get(part) is String:
			return own[part]
	push_error("ShiftNotes: %s không có %s của kết thúc %s" % [path, part, kind])
	return ""


## Ghi chú có thêm `line`, đặt trước chữ ký.
static func with_line(note: String, line: String) -> String:
	if line == "":
		return note
	if not note.ends_with(SIGNED):
		return (note + " " + line).strip_edges()
	return note.trim_suffix(SIGNED) + line + " " + SIGNED


static func _load(path: String) -> Variant:
	if not FileAccess.file_exists(path):
		return null
	return JSON.parse_string(FileAccess.get_file_as_string(path))


static func papers() -> Array:
	return _load("res://data/papers.json")


## File xếp theo đêm. Hết giấy mới thì xem lại tờ gần nhất.
static func next_paper(all: Array, place: String, night: int, read_ids: Array) -> Dictionary:
	var latest := {}
	for paper: Dictionary in all:
		if paper.place == place and paper.night <= night:
			if not paper.id in read_ids:
				return paper
			latest = paper
	return latest
