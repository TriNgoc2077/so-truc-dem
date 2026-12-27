class_name Interactable
extends Area3D
## Vùng dưới món đồ. Chỉ tia tương tác mới thấy lớp 4.

signal read_paper(text: String)
signal read_story(place: String)

const Spin := preload("res://src/fx/spin.gd")
const REACH := 1.8

@export var kind: StringName
@export var room := 0
@export var source: NodePath
@export var envelope: NodePath

var home: OpenRoom
var _fan: Spin


func _ready() -> void:
	add_to_group("interactable")
	if kind == &"fan":
		_fan = get_node(source)


func reset() -> void:
	if _fan:
		_fan.reset()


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
			return "E: đóng cửa" if home.opened else "E: mở cửa"
		&"chair":
			return "E: ngồi nghỉ"
		&"fan":
			return "E: tắt quạt" if _fan.on else "E: bật quạt"
	return "E: đọc giấy"


func use(player: Player) -> void:
	match kind:
		&"door":
			home.toggle()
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
