class_name EndingProgress
extends RefCounted
## Diễn tiến của một kết thúc, chỉ dữ liệu: trời sáng tới đâu, người chơi đã thấy gì, lúc nào thì hết.
##
## Không có gì hết hạn: đứng yên bao lâu cũng được, chỉ là lâu không thấy gì mới thì có lời gợi ý.
## Rời ca hết khi đã ra khỏi cổng và trời đã sáng. Ở lại hết khi ngồi vào ghế trực, sau khi đã đọc
## ghi chú và thấy ô thư mới, theo thứ tự nào cũng được.

const LEAVE := &"roi_ca"
const STAY := &"o_lai"

const DAWN_SECONDS := 40.0
## Đã ra khỏi cổng mà trời chưa sáng thì sáng nhanh hơn, để không ai phải đứng đợi ngoài hẻm.
const HURRY_SECONDS := 5.0
## Nhìn thẳng vào ô thư từ gần chừng này lâu thì tính là đã thấy.
const LOOK_SECONDS := 0.8
const LOOK_DISTANCE := 2.2
const LOOK_DEGREES := 20.0
const HINT_SECONDS := 60.0

const HINT_LEAVE := "Cổng ra hẻm đang mở, về được rồi."
const HINT_NOTE := "Trên bàn trực có một tờ ghi chú mới."
const HINT_BOX := "Dãy hộp thư ở hành lang bắc tầng trệt có thêm một ô."
const HINT_SEAT := "Ghế trực ở phòng bảo vệ đang trống."

var kind: StringName
## 0 là đêm, 1 là sáng hẳn.
var dawn := 0.0
var note_read := false
var box_seen := false

var _seated := false
var _outside := false
var _looked := 0.0
var _idle := 0.0


func _init(ending: StringName) -> void:
	kind = ending


## `outside`: đang ở ngoài cổng hẻm. `on_box`: đang nhìn vào ô thư mới.
func tick(delta: float, outside: bool, on_box: bool) -> void:
	var leaving := kind == LEAVE and outside
	dawn = minf(1.0, dawn + delta / (HURRY_SECONDS if leaving else DAWN_SECONDS))
	_idle += delta
	if kind == STAY:
		# Ra cổng mà không có gì xảy ra là lúc cần gợi ý nhất.
		if outside and not _outside:
			_idle = HINT_SECONDS
		_looked = _looked + delta if on_box else 0.0
		if not box_seen and _looked >= LOOK_SECONDS:
			box_seen = true
			_idle = 0.0
	_outside = outside


func read_note() -> void:
	if not note_read:
		note_read = true
		_idle = 0.0


## Ngồi vào ghế trực bây giờ thì hết.
func can_sit() -> bool:
	return kind == STAY and note_read and box_seen


func sit() -> void:
	_seated = can_sit()


func is_done() -> bool:
	return _seated if kind == STAY else _outside and dawn >= 1.0


## Việc còn lại, nói thành lời.
func hint() -> String:
	if kind == LEAVE:
		return HINT_LEAVE
	if not note_read:
		return HINT_NOTE
	return HINT_SEAT if box_seen else HINT_BOX


## Lời gợi ý nếu đã lâu không thấy gì mới, không thì "". Đã ở ngoài cổng lúc Rời ca thì thôi.
func take_hint() -> String:
	if _idle < HINT_SECONDS or (kind == LEAVE and _outside):
		return ""
	_idle = 0.0
	return hint()


## Mắt ở `eye` nhìn về `ahead` (dài 1) có đang nhìn thẳng vào `at` từ gần không.
static func looks_at(eye: Vector3, ahead: Vector3, at: Vector3) -> bool:
	var toward := at - eye
	return toward.length() <= LOOK_DISTANCE and ahead.angle_to(toward) <= deg_to_rad(LOOK_DEGREES)
