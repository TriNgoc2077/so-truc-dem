class_name TvScreen
extends Node3D
## Màn hình tivi đang bật. Cần con "man_hinh" có ảnh trong vật liệu.
## Người nhạy cảm ánh sáng: nhiễu chỉ dời chỗ các hạt, độ sáng cả màn hình không đổi.

## Mỗi lần dời cách nhau chừng này giây.
const STEP := 0.08

## Nhiễu hạt nhảy liên tục; tắt thì hình đứng yên.
@export var noisy := false

var _left := 0.0
var _material: BaseMaterial3D

@onready var _screen: MeshInstance3D = $man_hinh


func _ready() -> void:
	_material = _screen.get_active_material(0).duplicate() as BaseMaterial3D
	# Bộ nhập .glb có thể cộng màu phát sáng vào ảnh, khi đó màn hình trắng xoá.
	_material.emission = Color.WHITE
	_material.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	_screen.set_surface_override_material(0, _material)
	set_process(noisy)


func _process(delta: float) -> void:
	_left -= delta
	if _left > 0.0 or not is_visible_in_tree():
		return
	_left = STEP
	_material.uv1_offset = Vector3(randf(), randf(), 0.0)
