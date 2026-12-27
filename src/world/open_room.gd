class_name OpenRoom
extends Node3D
## Một căn x07 mở cửa vào được. Gốc nằm ngang sàn tầng của nó.
## Cánh quay vào nhà. Chặn ngưỡng trong lúc quay, chỉ chặn dọc lá khi mở hẳn.

const INTERIORS := {
	207: preload("res://scenes/generated/phong_207.tscn"),
	307: preload("res://scenes/generated/phong_307.tscn"),
	407: preload("res://scenes/generated/phong_407.tscn"),
	507: preload("res://scenes/generated/phong_507.tscn"),
}

@export var number := 207

const STEP_BACK := 1.8                      # m/s

var opened := false
var _gap := 0.0
var _player: Player
var _facade: Node3D
var _lining: MeshInstance3D
var _outside: CollisionShape3D
var _front: MeshInstance3D
var _plug: MeshInstance3D
var _barrier: CollisionShape3D
## Vệt sáng dưới khe cửa đóng, không phải căn nào cũng có.
var _glow: Array[Node3D] = []
var _leaf: Node3D
var _body: StaticBody3D
## Vùng bấm E trên cánh đang mở: nhìn cánh cửa mà đóng, không phải tìm ô cửa trống.
var _handle := CollisionShape3D.new()

@onready var _sound: AudioStreamPlayer3D = $BanLe


func setup(player: Player, floor_node: Node3D, alley: Node3D) -> void:
	_player = player
	var inner := (INTERIORS[number] as PackedScene).instantiate()
	add_child(inner)
	inner.show()
	_leaf = inner.get_node("Canh")
	_body = inner.get_node("than")
	add_to_group("phong_mo")
	# Lớp vữa riêng của hẻm và chuồng cọp nằm ngay trong phòng.
	_facade = alley.get_node("Do/mat_tien")
	_lining = alley.get_node("Khung/mat_truoc_tren")
	_outside = alley.get_node("Khung/than/mat_truoc_tren")
	_front = floor_node.get_node("Do/cua_%d/than" % number)
	_plug = floor_node.get_node("Khung/chan_bit_%d" % number)
	_barrier = floor_node.get_node("Khung/chan/chan_bit_%d" % number)
	var item: Interactable = floor_node.get_node("Do/cua_%d/Vung" % number)
	item.home = self
	var box := BoxShape3D.new()
	box.size = Vector3(0.12, 1.9, 0.84)
	_handle.shape = box
	item.add_child(_handle)
	_handle.global_transform = global_transform * Transform3D(Basis(), Vector3(4.4, 0.95, 6.66))
	for part in ["khe", "hat"]:
		var glow: Node3D = floor_node.get_node_or_null("Do/%s_%d" % [part, number])
		if glow:
			_glow.append(glow)
	reset()


func reset() -> void:
	opened = false
	_gap = 0
	_sound.stop()
	_show_room(false)


static func clear_to_swing(at: Vector3) -> bool:
	if absf(at.y) > 2:
		return true
	if absf(at.x - 4) < 0.76 and at.z > 5.71 and at.z < 6.51:
		return false
	return at.z < 6 or Vector2(at.x - 4.4, at.z - 6.24).length() > 1.16


## Chỗ đứng nhường cánh cửa: ở ngoài thì lùi ra hành lang, ở trong thì nép về phía tây cửa.
static func aside(at: Vector3) -> Vector3:
	return Vector3(at.x, at.y, 5.5) if at.z < 6.2 else Vector3(3.3, at.y, 7.0)


func toggle() -> void:
	# Đang đứng vướng thì tick() dắt người chơi tránh ra rồi cánh mới quay.
	opened = not opened
	_show_room(true)


func tick(delta: float, playing: bool) -> void:
	_sound.stream_paused = not playing
	if not playing or not visible:
		return
	var at := to_local(_player.global_position)
	if absf(at.y) > 2:
		opened = false
	if wide_open():
		return
	if _gap != float(opened):
		if clear_to_swing(at):
			if _gap == 0 or _gap == 1:
				_sound.play()
			_gap = move_toward(_gap, float(opened), delta / 0.9)
		else:
			_player.move_and_collide(global_basis * (aside(at) - at).limit_length(STEP_BACK * delta))
	_show_room(holds(at) or opened or _gap > 0)


## `at` tính theo gốc phòng.
static func holds(at: Vector3) -> bool:
	return absf(at.y) < 1 and at.z > 6.2 and at.z < 9.29 and at.x > 2.6 and at.x < 6.6


func wide_open() -> bool:
	return opened and _gap == 1


func _show_room(on: bool) -> void:
	visible = on
	_body.collision_layer = 2 if on else 0
	# Bốn căn chung một mặt tiền: còn căn nào mở thì chưa dựng lại.
	var any := get_tree().get_nodes_in_group("phong_mo").any(func(room: Node3D) -> bool: return room.visible)
	_facade.visible = not any
	_lining.visible = not any
	_outside.disabled = any
	for glow in _glow:
		glow.visible = not on
	_front.visible = not on
	_plug.visible = not on
	# Theo cánh cửa, không theo ý định: chưa quay thì ngưỡng vẫn trống cho người đang đứng ở đó.
	_barrier.disabled = _gap == 1
	_handle.disabled = _gap != 1
	_body.get_node("Canh").disabled = not _barrier.disabled
	_leaf.rotation.y = PI + smoothstep(0, 1, _gap) * PI / 2
