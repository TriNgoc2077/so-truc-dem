extends Node
## Chỉ cho bản debug, để thử chụp ảnh khi chưa có luật đêm: F4 đổi mọi sai lệch
## giữa bình thường và lạ; tấm ảnh mới nhất được lưu ra user://anh_cuoi.png.

const PHOTO_PATH := "user://anh_cuoi.png"

var _odd := false

@onready var _phone: PhoneCamera = $"../Player/PhoneCamera"


func _ready() -> void:
	if not OS.is_debug_build():
		set_process_unhandled_input(false)
		return
	_phone.photo_taken.connect(_save)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("debug_odd"):
		_odd = not _odd
		get_tree().call_group("anomaly", "set_odd", _odd)
		print("DEBUG sai lệch: %s" % ("lạ" if _odd else "bình thường"))


func _save(image: Image, _ids: Array[StringName]) -> void:
	if image.save_png(PHOTO_PATH) == OK:
		print("DEBUG ảnh: %s" % ProjectSettings.globalize_path(PHOTO_PATH))
