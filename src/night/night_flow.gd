class_name NightFlow
extends RefCounted
## Đêm đang chơi của một lượt: những sai lệch nào đang lạ, sổ của đêm và việc nộp sổ.
## Số đêm nằm ở RunState, ở đây không giữ bản thứ hai.

var night: int:
	get:
		return _run.night

var _db: AnomalyDB
var _placed: Array[StringName] = []
var _run: RunState
## Sổ của đêm chưa nộp.
var _open: NightLog


func _init(db: AnomalyDB, placed: Array[StringName], run: RunState) -> void:
	_db = db
	_placed.assign(placed)
	_run = run


## Chỉ gồm sai lệch đã đặt trong cảnh: dữ liệu có cả những cái ở khu chưa dựng.
func active_ids() -> Array[StringName]:
	var ids: Array[StringName] = []
	for id in _db.ids_for_night(night):
		if id in _placed:
			ids.append(id)
	return ids


## Sổ mới cho đêm đang chơi.
func start_night() -> NightLog:
	_open = NightLog.new(active_ids(), night)
	return _open


## Chấm sổ và ghi vào lượt chơi ngay: sau lời gọi này `night` đã là đêm kế.
## null nếu sổ này không còn mở (đã nộp).
func submit(log_of_night: NightLog) -> NightResult:
	if log_of_night == null or log_of_night != _open:
		return null
	_open = null
	var result := log_of_night.submit()
	_run.apply(result)
	return result


## true khi đã nộp đêm cuối.
func is_over() -> bool:
	return _run.is_over()
