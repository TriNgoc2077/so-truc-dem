extends Node
## Chỉ cho bản debug, để thử chụp ảnh khi chưa có luật đêm: F4 đổi mọi sai lệch
## giữa bình thường và lạ; F5 mở mọi cổng khu; F6 chuyển mức lấn 0, 1, 2, 3 rồi về 0 (F4, F6 không dùng được ở hai kết thúc); tấm ảnh mới nhất được lưu ra user://anh_cuoi.png.

const PHOTO_PATH := "user://anh_cuoi.png"

@onready var _player: Player = $"../Player"
@onready var _phone: PhoneCamera = $"../Player/PhoneCamera"
@onready var _encroachment: Encroachment = $"../DoLan"
@onready var _ending: Ending = $"../KetThuc"


func _ready() -> void:
	if not OS.is_debug_build():
		set_process_unhandled_input(false)
		return
	_phone.photo_taken.connect(_save)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.alt_pressed:
		return                                  # Alt+F4 là đóng cửa sổ
	if event.is_action_pressed("debug_gates"):
		get_tree().call_group("area_gate", "set_open", true)
		print("DEBUG cổng khu: mở hết")
	elif _ending.running:
		return                                  # cảnh lúc này do kết thúc sắp đặt
	elif event.is_action_pressed("debug_level"):
		var level := (_encroachment.level + 1) % (Encroachment.TOP + 1)
		# Đang đứng trong đoạn hành lang sắp biến mất thì về chỗ xuất phát, như lúc sang đêm.
		if level < Encroachment.LONGER and Encroachment.in_extension(_player.global_position):
			_player.respawn()
		_encroachment.set_level(level)
		print("DEBUG mức lấn: %d" % level)
	elif event.is_action_pressed("debug_odd"):
		# Xét trạng thái thật, vì đêm cũng đổi sai lệch: còn cái nào lạ thì đưa tất
		# cả về bình thường, không thì làm lạ tất cả.
		var odd := not get_tree().get_nodes_in_group("anomaly").any(
				func(anomaly: Anomaly) -> bool: return anomaly.is_odd)
		get_tree().call_group("anomaly", "set_odd", odd)
		print("DEBUG sai lệch: %s" % ("lạ" if odd else "bình thường"))


# Ghi PNG làm khựng một nhịp: đợi khung có chớp sáng được vẽ ra đã.
func _save(image: Image, _ids: Array[StringName]) -> void:
	await RenderingServer.frame_post_draw
	if image.save_png(PHOTO_PATH) == OK:
		print("DEBUG ảnh: %s" % ProjectSettings.globalize_path(PHOTO_PATH))
