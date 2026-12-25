class_name ShiftClock
extends RefCounted
## Đồng hồ trong ca, 22:00 tới 05:00. Không chạy theo thời gian thật: chỉ nhích khi vào
## một khu lần đầu trong đêm hoặc khi chụp ảnh. Một đêm mới là một đối tượng mới.

const START_MINUTES := 22 * 60
const AREA_MINUTES := 25
const PHOTO_MINUTES := 7
## 04:50: không bao giờ tới giờ hết ca, nên đồng hồ không ép ai.
const MAX_MINUTES := 6 * 60 + 50
## Giờ hết ca, chỉ hiện trong sổ lúc kết thúc.
const END_TEXT := "05:00"

var _passed := 0
var _visited := {}


## `start_area` là khu đang đứng lúc nhận ca: coi như đã vào, không tính giờ.
func _init(start_area := &"") -> void:
	if start_area != &"":
		_visited[start_area] = true


func on_area(area: StringName) -> void:
	if _visited.has(area):
		return
	_visited[area] = true
	_advance(AREA_MINUTES)


func on_photo() -> void:
	_advance(PHOTO_MINUTES)


func text() -> String:
	var now := START_MINUTES + _passed
	return "%02d:%02d" % [floori(now / 60.0) % 24, now % 60]


func _advance(minutes: int) -> void:
	_passed = mini(_passed + minutes, MAX_MINUTES)
