class_name Ending
extends Node3D
## Hai kết thúc trong cảnh: trời sáng dần, chỗ tính là đã ra khỏi cổng, ô thư "Bảo vệ ca đêm".
## Lúc nào thì hết là việc của EndingProgress; người chơi, sổ và màn hình cuối do main.gd lo.

## Người chơi đã đi hết kết thúc.
signal finished
signal hinted(text: String)

## Khu có cánh cổng kêu lên lúc Rời ca.
const EXIT_AREA := &"hem"

var running: bool:
	get:
		return progress != null
## null khi không ở kết thúc nào.
var progress: EndingProgress

@onready var _outside: Area3D = $NgoaiCong
@onready var _box: Node3D = $"../KhuNha/Tret/HopThuBaoVe"
@onready var _box_name: Node3D = $"../KhuNha/Tret/HopThuBaoVe/Ten"
@onready var _player: Player = $"../Player"
@onready var _encroachment: Encroachment = $"../DoLan"


## Gọi sau khi đã đưa người chơi về chỗ xuất phát. Rời ca thì tòa nhà trở lại như ca làm quen;
## Ở lại thì giữ nguyên mức lấn `level`.
func start(kind: StringName, level: int) -> void:
	progress = EndingProgress.new(kind)
	var stay := kind == EndingProgress.STAY
	_encroachment.set_level(level if stay else 0)
	_box.visible = stay
	for gate: AreaGate in get_tree().get_nodes_in_group("area_gate"):
		var chimes := gate.area == EXIT_AREA and not stay
		# Cổng hẻm đã mở từ đêm 5: đóng rồi mở lại ngay thì mới có tiếng.
		if chimes:
			gate.set_open(false)
		gate.set_open(true, not chimes)


## Trả cảnh về như chưa có kết thúc nào. Trời thì `Encroachment.set_level` lúc vào đêm trả lại.
func stop() -> void:
	progress = null
	_box.visible = false


## main.gd gọi mỗi khung khi đang chơi: mở sổ hay nhả chuột thì trời cũng đợi.
func tick(delta: float) -> void:
	if not running:
		return
	progress.tick(delta, _outside.overlaps_body(_player), _on_box())
	var light := smoothstep(0.0, 1.0, progress.dawn)
	if light != _encroachment.dawn:
		_encroachment.set_dawn(light)
	var hint := progress.take_hint()
	if hint != "":
		hinted.emit(hint)
	if progress.is_done():
		finished.emit()


func _on_box() -> bool:
	var camera := get_viewport().get_camera_3d()
	return _box.visible and camera != null and EndingProgress.looks_at(
			camera.global_position, -camera.global_basis.z, _box_name.global_position)
