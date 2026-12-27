class_name PhoneCamera
extends Node
## Điện thoại của người chơi: giữ chuột phải để giơ, bấm chuột trái để chụp.
## Phải là con trực tiếp của Player.
##
## Giao diện khác không được lọt vào ảnh: cho CanvasItem hoặc CanvasLayer đó
## vào nhóm "hide_in_photo".

signal photo_taken(image: Image, ids: Array[StringName])

const PHOTO_SIZE := Vector2i(960, 540)
const PHOTO_ASPECT := 16.0 / 9.0
## Phần mỗi mép bị khung điện thoại che; còn lại là 90% giữa khung hình.
const FRAME_MARGIN := 0.05
const PHONE_FOV := 50.0
const ZOOM_SECONDS := 0.15
const FLASH_SECONDS := 0.25
## Chỉ lớp "world" che được ảnh.
const BLOCK_MASK := 1
const SHUTTER := preload("res://assets/audio/chup_anh.wav")

var is_raised := false
## false thì máy cất đi: không giơ, không chụp được.
var enabled := true

var _db: AnomalyDB
var _base_fov := 75.0
var _capturing := false
## Tăng mỗi lần chụp và khi rời cây, để lần chụp dở dang cũ tự bỏ.
var _shot := 0
var _hidden: Array = []
var _layer: CanvasLayer
var _frame: Control
var _flash: ColorRect
var _zoom: Tween
var _flash_tween: Tween
var _shutter: AudioStreamPlayer

@onready var _player: Player = get_parent()
@onready var _camera: CameraShake = $"../Head/Camera3D"


func _ready() -> void:
	_db = AnomalyDB.load_file()
	_base_fov = _camera.fov
	_build_ui()
	_shutter = AudioStreamPlayer.new()
	_shutter.stream = SHUTTER
	add_child(_shutter)
	_player.respawned.connect(set_raised.bind(false))
	if is_raised:
		_camera.fov = PHONE_FOV


func _unhandled_input(event: InputEvent) -> void:
	if not _can_use():
		return
	if event.is_action_pressed("phone"):
		set_raised(true)
	elif event.is_action_pressed("shoot") and is_raised and not _capturing:
		_capture()


# Hỏi trạng thái nút thay vì chờ sự kiện thả: sự kiện đó có thể mất.
func _process(_delta: float) -> void:
	if is_raised and not (_can_use() and Input.is_action_pressed("phone")):
		set_raised(false)


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		set_raised(false)


func _exit_tree() -> void:
	_shot += 1
	_capturing = false
	_restore_ui()
	if _zoom:
		_zoom.kill()
	if _flash_tween:
		_flash_tween.kill()
	_flash.color.a = 0.0
	is_raised = false
	_frame.visible = false
	_camera.fov = _base_fov


## Gọi lúc nào cũng được, kể cả giữa lúc đang chụp.
func set_raised(on: bool) -> void:
	if on == is_raised:
		return
	is_raised = on
	if not is_node_ready():
		return
	_frame.visible = on
	if _zoom:
		_zoom.kill()
	var fov := PHONE_FOV if on else _base_fov
	if is_inside_tree():
		_zoom = create_tween()
		_zoom.tween_property(_camera, "fov", fov, ZOOM_SECONDS)
	else:
		_camera.fov = fov


## Góc nhìn khi máy hạ. Góc của điện thoại luôn là PHONE_FOV.
func set_base_fov(fov: float) -> void:
	_base_fov = fov
	if is_raised or not is_node_ready():
		return
	if _zoom:
		_zoom.kill()
	_camera.fov = fov


## true từ lúc bấm chụp đến khi có ảnh.
func is_capturing() -> bool:
	return _capturing


## Ảnh có được tính cho một sai lệch đang lạ hay không.
static func counts(in_frame: bool, distance: float, max_distance: float, blocked: bool) -> bool:
	return in_frame and not blocked and distance <= max_distance


## Phần 16:9 lớn nhất nằm giữa một khung nhìn cỡ `size`: đó là tấm ảnh.
static func photo_rect(size: Vector2) -> Rect2:
	var fit := Vector2(
			minf(size.x, size.y * PHOTO_ASPECT), minf(size.y, size.x / PHOTO_ASPECT))
	return Rect2((size - fit) / 2.0, fit)


## Tấm ảnh cắt ra từ một khung hình: phần `photo_rect`, thu về PHOTO_SIZE.
static func to_photo(frame: Image) -> Image:
	var photo := frame.get_region(Rect2i(photo_rect(Vector2(frame.get_size()))))
	photo.resize(PHOTO_SIZE.x, PHOTO_SIZE.y, Image.INTERPOLATE_BILINEAR)
	return photo


## Điểm trên màn hình có nằm trong 90% giữa tấm ảnh không.
static func in_photo(point: Vector2, size: Vector2) -> bool:
	var photo := photo_rect(size)
	var margin := photo.size * FRAME_MARGIN
	return Rect2(photo.position + margin, photo.size - margin * 2.0).has_point(point)


func _can_use() -> bool:
	return enabled and _player.input_enabled and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED


func _capture() -> void:
	_capturing = true
	_camera.shake(0, 0)
	_shot += 1
	var shot := _shot
	_hide_ui()
	await RenderingServer.frame_post_draw
	if shot != _shot or not is_inside_tree():
		return
	# Không được await giữa hai dòng này: ảnh và phép kiểm phải cùng một khung hình.
	var image := get_viewport().get_texture().get_image()
	var ids := _ids_in_shot()
	_restore_ui()
	_capturing = false
	if image == null or image.is_empty():
		push_warning("PhoneCamera: không lấy được ảnh")
		return
	image = to_photo(image)
	if OS.is_debug_build():
		print("PHOTO ids=%s" % [ids])
	photo_taken.emit(image, ids)


## Kiểm tra khung hình hiện tại mà không phát tín hiệu chụp hay ghi vào album.
func ids_in_view() -> Array[StringName]:
	return _ids_in_shot()


func _ids_in_shot() -> Array[StringName]:
	var ids: Array[StringName] = []
	var view := get_viewport().get_visible_rect().size
	var eye := _camera.global_position
	for anomaly: Anomaly in get_tree().get_nodes_in_group("anomaly"):
		if not anomaly.is_odd or not anomaly.is_visible_in_tree():
			continue
		if _sees(anomaly, eye, view):
			ids.append(anomaly.id)
	return ids


## Một điểm phải tự đạt cả ba điều kiện: không ghép khung hình của điểm này với khoảng cách của điểm kia.
func _sees(anomaly: Anomaly, eye: Vector3, view: Vector2) -> bool:
	var far := _db.max_distance(anomaly.id)
	var seen := false
	for marker in anomaly.aim_points():
		var point := marker.global_position
		var in_frame := not _camera.is_position_behind(point) \
				and in_photo(_camera.unproject_position(point), view)
		var distance := eye.distance_to(point)
		var blocked := _is_blocked(eye, point, anomaly)
		if counts(in_frame, distance, far, blocked):
			seen = true
		if OS.is_debug_build():
			print("  %s/%s: trong khung=%s, cách %.1f/%.1f m, bị che=%s" % [
					anomaly.id, marker.name, in_frame, distance, far, blocked])
	return seen


func _is_blocked(from: Vector3, to: Vector3, anomaly: Anomaly) -> bool:
	var query := PhysicsRayQueryParameters3D.create(
			from, to, BLOCK_MASK, anomaly.collision_rids())
	return not _camera.get_world_3d().direct_space_state.intersect_ray(query).is_empty()


func _hide_ui() -> void:
	_layer.visible = false
	for node in get_tree().get_nodes_in_group("hide_in_photo"):
		if (node is CanvasItem or node is CanvasLayer) and node.visible:
			node.visible = false
			_hidden.append(node)


# Gọi nhiều lần cũng được.
func _restore_ui() -> void:
	for node in _hidden:
		if is_instance_valid(node):
			node.visible = true
	_hidden.clear()
	_layer.visible = true


## Chớp sáng và tiếng màn trập. Cảnh chính gọi khi ảnh đã vào sổ: sổ đầy thì không chớp.
func confirm_shot() -> void:
	_shutter.play()
	if _flash_tween:
		_flash_tween.kill()
	_flash.color.a = 0.8
	_flash_tween = create_tween()
	_flash_tween.tween_property(_flash, "color:a", 0.0, FLASH_SECONDS)


func _build_ui() -> void:
	_layer = CanvasLayer.new()
	add_child(_layer)

	# Khung điện thoại nằm đúng trên phần 16:9 sẽ thành ảnh.
	var fit := AspectRatioContainer.new()
	fit.ratio = PHOTO_ASPECT
	fit.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fit.set_anchors_preset(Control.PRESET_FULL_RECT)
	_layer.add_child(fit)
	_frame = Control.new()
	_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.visible = is_raised
	fit.add_child(_frame)

	var edge := Color(0.02, 0.02, 0.02, 0.92)
	_add_rect(_frame, Rect2(0.0, 0.0, 1.0, FRAME_MARGIN), edge)
	_add_rect(_frame, Rect2(0.0, 1.0 - FRAME_MARGIN, 1.0, FRAME_MARGIN), edge)
	_add_rect(_frame, Rect2(0.0, FRAME_MARGIN, FRAME_MARGIN, 1.0 - 2.0 * FRAME_MARGIN), edge)
	_add_rect(_frame, Rect2(1.0 - FRAME_MARGIN, FRAME_MARGIN, FRAME_MARGIN,
			1.0 - 2.0 * FRAME_MARGIN), edge)
	# Nút chụp ở mép phải và dấu ngắm giữa màn hình.
	_add_rect(_frame, Rect2(0.962, 0.467, 0.026, 0.046), Color(0.9, 0.9, 0.9))
	var mark := Color(1.0, 1.0, 1.0, 0.6)
	_add_rect(_frame, Rect2(0.485, 0.499, 0.03, 0.002), mark)
	_add_rect(_frame, Rect2(0.4995, 0.473, 0.001, 0.054), mark)

	_flash = _add_rect(_layer, Rect2(0.0, 0.0, 1.0, 1.0), Color(1.0, 1.0, 1.0, 0.0))


## `area` tính theo tỉ lệ của node cha.
func _add_rect(parent: Node, area: Rect2, color: Color) -> ColorRect:
	var rect := ColorRect.new()
	rect.color = color
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rect.anchor_left = area.position.x
	rect.anchor_top = area.position.y
	rect.anchor_right = area.end.x
	rect.anchor_bottom = area.end.y
	parent.add_child(rect)
	return rect
