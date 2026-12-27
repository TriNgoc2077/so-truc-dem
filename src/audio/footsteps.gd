class_name Footsteps
extends Node
## Tiếng bước chân theo quãng đường người chơi thật sự đi được trên sàn.
## Phải là con trực tiếp của Player: nhờ vậy chạy sau move_and_slide() của Player.

const WALK_STEP := 0.75
const RUN_STEP := 1.0
## Vận tốc ngang (m/s) từ mức này tính là chạy. Đi là 2.2, chạy lên dốc là 3.25.
const RUN_FROM := 2.8
## Chậm hơn mức này coi như đứng yên: đẩy vào tường, rung nhẹ khi va chạm.
const MIN_SPEED := 0.5
const FLOOR_MASK := 1
const VOLUME_SPREAD := 0.5
const PITCH_SPREAD := 0.06
const RUN_LOUDER := 2.0

const CLIPS := {
	&"gach": [
		preload("res://assets/audio/buoc_gach_1.wav"),
		preload("res://assets/audio/buoc_gach_2.wav"),
		preload("res://assets/audio/buoc_gach_3.wav"),
		preload("res://assets/audio/buoc_gach_4.wav"),
	],
	&"xi_mang": [
		preload("res://assets/audio/buoc_xi_mang_1.wav"),
		preload("res://assets/audio/buoc_xi_mang_2.wav"),
		preload("res://assets/audio/buoc_xi_mang_3.wav"),
		preload("res://assets/audio/buoc_xi_mang_4.wav"),
	],
}

var _distance := 0.0
var _last_position := Vector3.ZERO
var _last_clip := -1
## Hai loa thay phiên, để bước sau không cắt đuôi bước trước.
var _speakers: Array[AudioStreamPlayer] = []
var _turn := 0

@onready var _player: Player = get_parent()


func _ready() -> void:
	for i in 2:
		var speaker := AudioStreamPlayer.new()
		add_child(speaker)
		_speakers.append(speaker)
	_player.respawned.connect(_on_respawned)
	_on_respawned()


func _physics_process(delta: float) -> void:
	# Quãng đường thật, không phải vận tốc muốn đi: đẩy vào tường thì bằng 0.
	var here := _player.global_position
	var moved := Vector2(here.x - _last_position.x, here.z - _last_position.z).length()
	_last_position = here
	if advance(moved, delta, _player.is_on_floor()):
		_play(moved / delta >= RUN_FROM)


## Cộng quãng ngang `moved` mét vừa đi trong `delta` giây. true nếu tới lúc đặt chân.
func advance(moved: float, delta: float, on_floor: bool) -> bool:
	if not on_floor or delta <= 0.0 or moved / delta < MIN_SPEED:
		return false
	_distance += moved
	var length := RUN_STEP if moved / delta >= RUN_FROM else WALK_STEP
	if _distance < length:
		return false
	_distance = fmod(_distance, length)
	return true


func reset() -> void:
	_distance = 0.0


## Metadata `vat_lieu` của mặt sàn -> bộ tiếng. Mặt chưa có tiếng riêng thì dùng gạch.
static func surface_of(material: String) -> StringName:
	return &"xi_mang" if material.begins_with("xi_mang") else &"gach"


## Chọn một trong `count` tiếng, khác tiếng `last` (-1 là chưa có). `roll` là số
## ngẫu nhiên không âm.
static func next_clip(count: int, last: int, roll: int) -> int:
	if last < 0:
		return roll % count
	return (last + 1 + roll % (count - 1)) % count


func _on_respawned() -> void:
	reset()
	_last_position = _player.global_position


static func gain(running: bool, crouching: bool) -> float:
	if crouching:
		return -2.0
	return 9.0 + (RUN_LOUDER if running else 0.0)


func _play(running: bool) -> void:
	var clips: Array = CLIPS[surface_of(_floor_material())]
	_last_clip = next_clip(clips.size(), _last_clip, randi() >> 1)
	var speaker := _speakers[_turn]
	_turn = (_turn + 1) % _speakers.size()
	speaker.stream = clips[_last_clip]
	speaker.pitch_scale = 1.0 + randf_range(-PITCH_SPREAD, PITCH_SPREAD)
	speaker.volume_db = gain(running, Input.is_action_pressed("crouch")) + randf_range(-VOLUME_SPREAD, VOLUME_SPREAD)
	speaker.play()


## `vat_lieu` nằm trên từng CollisionShape3D, không nằm trên thân. "" nếu không rõ.
# get_meta với mặc định null vẫn báo lỗi khi thiếu, nên mặc định là "".
func _floor_material() -> String:
	var feet := _player.global_position
	var query := PhysicsRayQueryParameters3D.create(
			feet + Vector3.UP * 0.3, feet + Vector3.DOWN * 0.4, FLOOR_MASK, [_player.get_rid()])
	var hit := _player.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty() or not (hit["collider"] is CollisionObject3D):
		return ""
	var body: CollisionObject3D = hit["collider"]
	var shape: Object = body.shape_owner_get_owner(body.shape_find_owner(hit["shape"]))
	return str(shape.get_meta(&"vat_lieu", "")) if shape != null else ""
