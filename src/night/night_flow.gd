class_name NightFlow
extends RefCounted
## Đang ở đêm nào và đêm đó những sai lệch nào đang lạ. Đêm 0 là ca làm quen.

var night := 0

var _db: AnomalyDB
var _placed: Array[StringName] = []
var _last_night := 0


func _init(db: AnomalyDB, placed: Array[StringName], last_night: int) -> void:
	_db = db
	_placed.assign(placed)
	_last_night = last_night


## Chỉ gồm sai lệch đã đặt trong cảnh: dữ liệu có cả những cái ở khu chưa dựng.
func active_ids() -> Array[StringName]:
	var ids: Array[StringName] = []
	for id in _db.ids_for_night(night):
		if id in _placed:
			ids.append(id)
	return ids


## Sang đêm kế. false nếu đang ở đêm cuối, khi đó `night` giữ nguyên.
func advance() -> bool:
	if night >= _last_night:
		return false
	night += 1
	return true
