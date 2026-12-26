class_name AnomalyDB
extends RefCounted
## Danh sách sai lệch và các khu đọc từ data/anomalies.json. File thiếu hay sai dạng thì
## báo lỗi và cho một danh sách rỗng.

## Khu không có trong file thì không bao giờ mở.
const NEVER := 1 << 30

var _entries: Dictionary = {}           # StringName -> Dictionary
var _order: Array[StringName] = []      # theo thứ tự trong file
var _areas: Dictionary = {}             # StringName -> Dictionary, theo thứ tự trong file


static func load_file(path := "res://data/anomalies.json") -> AnomalyDB:
	var db := AnomalyDB.new()
	if not FileAccess.file_exists(path):
		push_error("AnomalyDB: không có file %s" % path)
		return db
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK:
		push_error("AnomalyDB: %s dòng %d: %s"
				% [path, json.get_error_line(), json.get_error_message()])
		return db
	var data: Variant = json.data
	if not (data is Dictionary and data.get("anomalies") is Array):
		push_error("AnomalyDB: %s không có danh sách anomalies" % path)
		return db
	var entries := {}
	var order: Array[StringName] = []
	for item: Variant in data["anomalies"]:
		if not _is_entry(item) or entries.has(StringName(item["id"])):
			push_error("AnomalyDB: %s có mục sai dạng hoặc trùng id: %s" % [path, item])
			return db
		var id := StringName(item["id"])
		entries[id] = item
		order.append(id)
	var areas := {}
	var listed: Variant = data.get("areas")
	if not listed is Dictionary:
		push_error("AnomalyDB: %s không có danh sách areas" % path)
		return db
	for id: Variant in listed:
		if not _is_area(listed[id]):
			push_error("AnomalyDB: %s có khu sai dạng: %s" % [path, id])
			return db
		areas[StringName(id)] = listed[id]
	db._areas = areas
	db._entries = entries
	db._order = order
	return db


func all_ids() -> Array[StringName]:
	return _order.duplicate()


func ids_for_night(night: int) -> Array[StringName]:
	var ids: Array[StringName] = []
	for id in _order:
		if int(_entries[id]["night"]) == night:
			ids.append(id)
	return ids


## "" nếu không có id này.
func name_of(id: StringName) -> String:
	return _entries[id]["name"] if _entries.has(id) else ""


## 0 nếu không có id này, nên ảnh không bao giờ được tính.
func max_distance(id: StringName) -> float:
	return float(_entries[id]["max_distance"]) if _entries.has(id) else 0.0


func area_of(id: StringName) -> StringName:
	return StringName(_entries[id]["area"]) if _entries.has(id) else &""


## Đêm mà khu này mở cổng, NEVER nếu không có khu này.
func opens(area: StringName) -> int:
	return int(_areas[area]["opens"]) if _areas.has(area) else NEVER


## Các khu đang mở trong đêm này.
func open_areas(night: int) -> Array[StringName]:
	var areas: Array[StringName] = []
	for area: StringName in _areas:
		if opens(area) <= night:
			areas.append(area)
	return areas


## Tên các khu mở thêm đúng vào đêm này. Đêm 0 không tính: các khu đó vốn đã mở.
func opening_on(night: int) -> Array[String]:
	var names: Array[String] = []
	for area: StringName in _areas:
		if night > 0 and opens(area) == night:
			names.append(_areas[area]["name"])
	return names


# Nhận cả int lẫn float cho số, để không phụ thuộc cách bộ đọc JSON trả số.
static func _is_entry(item: Variant) -> bool:
	return item is Dictionary \
			and item.get("id") is String and item.get("name") is String \
			and item.get("area") is String \
			and typeof(item.get("night")) in [TYPE_INT, TYPE_FLOAT] \
			and typeof(item.get("max_distance")) in [TYPE_INT, TYPE_FLOAT]


static func _is_area(item: Variant) -> bool:
	return item is Dictionary and item.get("name") is String \
			and typeof(item.get("opens")) in [TYPE_INT, TYPE_FLOAT]
