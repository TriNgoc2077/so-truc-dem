class_name Elevator
extends RefCounted
## Tầng trệt là 1. Không có nút đi sân thượng.

enum State { CLOSED, OPENING, OPEN, CLOSING, SEALED, MOVING }

const AREAS := [&"tret", &"tang2", &"tang3", &"tang4", &"tang5"]
const DOOR_TIME := 0.95
const BRAKE_TIME := 0.25
const WAIT := 1.5

var state := State.CLOSED
var current := 0
var target := 0
var elapsed := 0.0
var gap := 0.0


## Theo chỗ của phím: bố cục tiếng Việt gõ hàng số ra chữ.
static func floor_key(key: Key) -> int:
	if key >= KEY_1 and key <= KEY_5:
		return key - KEY_1 + 1
	if key >= KEY_KP_1 and key <= KEY_KP_5:
		return key - KEY_KP_1 + 1
	return 0


static func destinations(db: AnomalyDB, night: int, current: int) -> Array[int]:
	var floors: Array[int] = []
	for i in AREAS.size():
		if current != i + 1 and db.opens(AREAS[i]) <= night:
			floors.append(i + 1)
	return floors


static func prompt(floors: Array[int]) -> String:
	var keys := PackedStringArray()
	for number in floors:
		keys.append(str(number))
	return "Bấm phím %s để chọn tầng" % ", ".join(keys)


static func locked(number: int) -> String:
	return "Tầng %d chưa mở." % number


func riding() -> bool:
	return target != 0


func display_floor() -> int:
	if state == State.MOVING:
		return current + signi(target - current) * floori(elapsed + 0.000001)
	return current


## Gốc ở giữa cửa hành lang. Chừa cả bán kính thân và bề dày tường.
static func inside(at: Vector3) -> bool:
	return absf(at.y) < 0.2 and absf(at.x) < 0.65 and at.z <= -0.5 and at.z >= -1.55


static func away(at: Vector3) -> bool:
	return absf(at.y) > 2.0 or Vector2(at.x, at.z).length() > 2.0


func summon(number: int) -> void:
	if state == State.CLOSED and number >= 1 and number <= 5:
		current = number
		state = State.OPENING


func select(number: int, available: Array[int], at: Vector3) -> bool:
	if state != State.OPEN or not inside(at) or number == current or number not in available \
			or number < 1 or number > 5:
		return false
	target = number
	elapsed = 0
	state = State.CLOSING
	return true


## Cửa đã khép nhưng máy chưa kéo, vẫn mở lại được.
func reopen() -> bool:
	if state != State.SEALED and state != State.CLOSING:
		return false
	target = 0
	elapsed = 0
	state = State.OPENING
	return true


func tick(delta: float, at: Vector3) -> void:
	match state:
		State.OPENING:
			gap = move_toward(gap, 1, delta / DOOR_TIME)
			if gap == 1:
				state = State.OPEN
				target = 0
		State.OPEN:
			elapsed = elapsed + delta if away(at) else 0.0
			if elapsed >= WAIT:
				elapsed = 0
				state = State.CLOSING
		State.CLOSING:
			if not riding() and not away(at):
				state = State.OPENING
				return
			gap = move_toward(gap, 0, delta / DOOR_TIME)
			if gap == 0:
				state = State.SEALED if riding() else State.CLOSED
		State.SEALED:
			elapsed += delta
			if elapsed >= BRAKE_TIME:
				elapsed = 0
				state = State.MOVING
		State.MOVING:
			elapsed += delta
			if elapsed + 0.000001 >= absi(target - current):
				current = target
				elapsed = 0
				state = State.OPENING
