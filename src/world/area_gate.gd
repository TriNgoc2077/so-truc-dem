class_name AreaGate
extends Node3D
## Cổng sắt kéo chắn lối vào một khu, nhìn xuyên qua được. Mặc định đóng; cảnh chính
## mở theo đêm lúc người chơi đang ở chỗ xuất phát.
##
## Khối chắn ở lớp 2, nên tia chụp ảnh đi qua cả cổng: song mỏng quá, chặn tia ở đúng
## từng song thì cùng một chỗ đứng lúc chụp được lúc không.
##
## Mỗi chỗ đặt cổng thêm một con "Cong" (assets/models/cong_xep_*.glb): "khung" đứng yên,
## "la" có gốc ở mép bản lề nên thu theo X là xếp lại.

## Phần bề ngang còn lại khi xếp, giống GATE_FOLDED trong tools/levelgen/geometry.py.
const FOLDED := 0.16

## Khu ở sau cổng, theo data/anomalies.json.
@export var area: StringName

var is_open := false

@onready var _shape: CollisionShape3D = $Than/Chan
@onready var _sound: AudioStreamPlayer3D = $Tieng


func _ready() -> void:
	_apply()


## Lúc vào đêm `night`, cổng của khu mở từ đêm `opens` có kêu hay không: chỉ cổng mở
## đúng đêm đó. Cổng đã mở từ đêm trước thì mở im lặng (chơi tiếp từ đêm sau).
static func chimes(opens: int, night: int) -> bool:
	return night > 0 and opens == night


## Đối số cho `set_open` lúc vào đêm `night`: {"open": bool, "quiet": bool}.
static func night_state(opens: int, night: int) -> Dictionary:
	return {"open": opens <= night, "quiet": not chimes(opens, night)}


## Gọi lại với trạng thái đang có thì không làm gì. Chỉ lúc mở mới có tiếng, trừ khi `quiet`.
func set_open(on: bool, quiet := false) -> void:
	if on == is_open:
		return
	is_open = on
	if not is_node_ready():
		return
	_apply()
	if on and not quiet and is_inside_tree():
		_sound.play()


func _apply() -> void:
	# Đổi shape ngay giữa một bước vật lý thì Godot báo lỗi.
	_shape.set_deferred("disabled", is_open)
	var leaf := get_node_or_null(^"Cong/la") as Node3D
	if leaf == null:
		push_error("%s: thiếu Cong/la, cổng %s không xếp lại được" % [name, area])
		return
	leaf.scale.x = FOLDED if is_open else 1.0
