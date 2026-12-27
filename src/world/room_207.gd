class_name Room207
extends Node3D
## Cánh quay vào nhà. Chặn ngưỡng trong lúc quay, chỉ chặn dọc lá khi mở hẳn.

var opened := false
var _gap := 0.0
var _player: Player
var _facade: Node3D
var _lining: MeshInstance3D
var _outside: CollisionShape3D
var _front: MeshInstance3D
var _plug: MeshInstance3D
var _barrier: CollisionShape3D

@onready var _leaf: Node3D = $Canh
@onready var _body: StaticBody3D = $than
@onready var _sound: AudioStreamPlayer3D = $BanLe


func setup(player: Player, floor_node: Node3D, alley: Node3D) -> void:
	_player = player
	# Lớp vữa riêng của hẻm và chuồng cọp nằm ngay trong phòng.
	_facade = alley.get_node("Do/mat_tien")
	_lining = alley.get_node("Khung/mat_truoc_tren")
	_outside = alley.get_node("Khung/than/mat_truoc_tren")
	_front = floor_node.get_node("Do/cua_207/than")
	_plug = floor_node.get_node("Khung/chan_bit_207")
	_barrier = floor_node.get_node("Khung/chan/chan_bit_207")
	var item: Interactable = floor_node.get_node("Do/cua_207/Vung")
	item.home = self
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


func toggle() -> void:
	if clear_to_swing(to_local(_player.global_position)):
		opened = not opened
		_sound.play()
		_show_room(true)


func tick(delta: float, playing: bool) -> void:
	_sound.stream_paused = not playing
	if not playing or not visible:
		return
	var at := to_local(_player.global_position)
	if absf(at.y) > 2:
		opened = false
	if _gap == 1 and opened:
		return
	if clear_to_swing(at):
		_gap = move_toward(_gap, float(opened), delta / 0.9)
	var inside := absf(at.y) < 1 and at.z > 6.2 and at.z < 9.29 and at.x > 2.6 and at.x < 6.6
	_show_room(inside or opened or _gap > 0)


func _show_room(on: bool) -> void:
	visible = on
	_body.collision_layer = 2 if on else 0
	_facade.visible = not on
	_lining.visible = not on
	_outside.disabled = on
	_front.visible = not on
	_plug.visible = not on
	_barrier.disabled = opened and _gap == 1
	$than/Canh.disabled = not _barrier.disabled
	_leaf.rotation.y = PI + smoothstep(0, 1, _gap) * PI / 2
