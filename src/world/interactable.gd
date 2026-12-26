class_name Interactable
extends Area3D
## Vùng dưới món đồ. Chỉ tia tương tác mới thấy lớp 4.

signal read_paper(text: String, page: MeshInstance3D)

const Spin := preload("res://src/fx/spin.gd")
const REACH := 1.8
const KNOCKS := [
	preload("res://assets/audio/go_cua.wav"),
	preload("res://assets/audio/go_dep.wav"),
	preload("res://assets/audio/go_tivi.wav"),
	preload("res://assets/audio/go_dap.wav"),
]

@export var kind: StringName
@export var room := 0
@export var source: NodePath
@export var envelope: NodePath

var _fan: Spin
var _speaker: AudioStreamPlayer3D


func _ready() -> void:
	add_to_group("interactable")
	if kind == &"fan":
		_fan = get_node(source)
	elif kind == &"door":
		_speaker = AudioStreamPlayer3D.new()
		_speaker.position = Vector3(0, 1.3, -0.45)
		_speaker.volume_db = -10
		_speaker.max_distance = 6
		add_child(_speaker)


func reset() -> void:
	if _speaker:
		_speaker.stop()
	if _fan:
		_fan.reset()


## Ba trong mười một cửa có tiếng đáp. Không dùng bộ số ngẫu nhiên của lượt chơi.
static func reply(night: int, number: int) -> int:
	if night <= 0:
		return 0
	var roll := (number * 7 + night * 5) % 11
	return roll if roll <= 3 else 0


static func aimed(camera: Camera3D) -> Interactable:
	var eye := camera.global_position
	# Tường và tấm chắn cũng dự tia, lấy đúng thứ gặp đầu tiên.
	var ray := PhysicsRayQueryParameters3D.create(eye, eye - camera.global_basis.z * REACH, 8 | 3)
	ray.collide_with_areas = true
	var hit := camera.get_world_3d().direct_space_state.intersect_ray(ray)
	var item := hit.get("collider") as Interactable
	return item if item and item.is_visible_in_tree() else null


func prompt() -> String:
	match kind:
		&"door":
			return "E: gõ cửa"
		&"chair":
			return "E: ngồi nghỉ"
		&"fan":
			return "E: tắt quạt" if _fan.on else "E: bật quạt"
	return "E: đọc giấy"


func use(player: Player, night: int) -> void:
	match kind:
		&"door":
			if not _speaker.playing:
				_speaker.stream = KNOCKS[reply(night, room)]
				_speaker.play()
		&"fan":
			_fan.on = not _fan.on
		&"chair":
			player.rest(global_transform)
		&"board":
			var board: Anomaly = get_node(source)
			_read(board.odd_node if board.is_odd else board.normal_node)
		&"invite":
			var card: Label3D = get_node(source)
			var cover: Label3D = get_node(envelope)
			read_paper.emit(card.text + "\n\n" + cover.text, null)
		&"journal":
			read_paper.emit("", get_node(source))


func _read(paper: Node3D) -> void:
	var lines: PackedStringArray = []
	for child in paper.get_children():
		if child is Label3D:
			lines.append(child.text)
	read_paper.emit("\n\n".join(lines), null)
