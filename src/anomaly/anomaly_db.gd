class_name AnomalyDB
extends RefCounted
## Danh sách sai lệch đọc từ data/anomalies.json. File thiếu hay sai dạng thì
## báo lỗi và cho một danh sách rỗng.

var _entries: Dictionary = {}           # StringName -> Dictionary
var _order: Array[StringName] = []      # theo thứ tự trong file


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
	db._entries = entries
	db._order = order
	return db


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


# Nhận cả int lẫn float cho số, để không phụ thuộc cách bộ đọc JSON trả số.
static func _is_entry(item: Variant) -> bool:
	return item is Dictionary \
			and item.get("id") is String and item.get("name") is String \
			and item.get("area") is String \
			and typeof(item.get("night")) in [TYPE_INT, TYPE_FLOAT] \
			and typeof(item.get("max_distance")) in [TYPE_INT, TYPE_FLOAT]
