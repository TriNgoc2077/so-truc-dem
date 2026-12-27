class_name Interactable
extends Area3D
## Vùng dưới món đồ. Chỉ tia tương tác mới thấy lớp 4.

signal read_paper(text: String)
signal read_story(place: String)

const Spin := preload("res://src/fx/spin.gd")
const REACH := 1.8
const BEATS := [0.04, 0.29, 0.56]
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

var home: Room207
var _leaf: Node3D
var _rest: Vector3
var _beat := 0
var _camera: CameraShake
var _phone: PhoneCamera

var _fan: Spin
var _speaker: AudioStreamPlayer3D


func _ready() -> void:
	add_to_group("interactable")
	if kind == &"fan":
		_fan = get_node(source)
	elif kind == &"door" and room != 207:
		_leaf = get_node(source)
		_rest = _leaf.position
		_speaker = AudioStreamPlayer3D.new()
		_speaker.position = Vector3(0, 1.3, 0.11)
		_speaker.volume_db = 0
		_speaker.bus = &"HieuUng"
		_speaker.max_distance = 6
		add_child(_speaker)


func reset() -> void:
	if _speaker:
		_speaker.stop()
		_leaf.position = _rest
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


func paper_place() -> String:
	match kind:
		&"journal":
			return "503"
		&"ban_truc", &"hop_thu", &"203", &"303", &"403":
			return String(kind)
	return ""


func prompt() -> String:
	match kind:
		&"ban_truc":
			return "E: đọc trang sổ cũ"
		&"hop_thu":
			return "E: xem hộp thư"
		&"door":
			if home:
				return "E: đóng cửa" if home.opened else "E: mở cửa"
			return "E: gõ cửa"
		&"chair":
			return "E: ngồi nghỉ"
		&"fan":
			return "E: tắt quạt" if _fan.on else "E: bật quạt"
	return "E: đọc giấy"


func use(player: Player, night: int) -> void:
	match kind:
		&"door":
			if home:
				home.toggle()
			elif not _speaker.playing:
				_camera = player.get_node("Head/Camera3D")
				_phone = player.get_node("PhoneCamera")
				_beat = 0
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
			read_paper.emit(card.text + "\n\n" + cover.text)
		_:
			read_story.emit(paper_place())


func _read(paper: Node3D) -> void:
	var lines: PackedStringArray = []
	for child in paper.get_children():
		if child is Label3D:
			lines.append(child.text)
	read_paper.emit("\n\n".join(lines))


func _process(_delta: float) -> void:
	if not _speaker or not _speaker.playing:
		return
	var time := _speaker.get_playback_position()
	while _beat < BEATS.size() and time >= BEATS[_beat]:
		_beat += 1
		if not _phone.is_raised and not _phone.is_capturing():
			_camera.shake(0.009, 0.14)
	if _beat > 0:
		var t: float = time - BEATS[_beat - 1]
		_leaf.position.z = _rest.z + 0.009 * sin(t * 105) * maxf(0, 1 - t / 0.14)
