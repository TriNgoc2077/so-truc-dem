class_name Elevator
extends RefCounted
## Tầng trệt là 1. Không có nút đi sân thượng.

const AREAS := [&"tret", &"tang2", &"tang3", &"tang4", &"tang5"]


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
	return "Thang máy: bấm phím %s để chọn tầng" % ", ".join(keys)


static func locked(number: int) -> String:
	return "Tầng %d chưa mở." % number
