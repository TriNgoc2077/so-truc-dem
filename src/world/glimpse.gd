class_name Glimpse
extends Node3D
## Một lần chờ ở một chỗ. Chỉ bắt đầu chuyển động khi người chơi quay lại.

const BODY := preload("res://assets/models/bong_gay.glb")
const STEPS := preload("res://assets/audio/chan_tran.wav")
const FADE := 0.15
## Giữa sân tối thì bóng đen không thấy được: người ướt mưa bạc màu, chỉ đủ tách khỏi nền.
const PALE := Color(0.42, 0.45, 0.47)
const PALE_GLOW := 0.10

var id: StringName
var seen := false
var _view: Dictionary
var _model: Node3D
var _steps: AudioStreamPlayer3D
var _age := 0.0
var _motion := -1.0
var _watch := 0.0
var _retiring := false
var _fade := 0.0


static func inside(view: Dictionary, feet: Vector3) -> bool:
	var zone: Array = view.zone
	return absf(feet.y - view.floor) < 0.35 and zone[0] <= feet.x and feet.x <= zone[2] \
			and zone[1] <= feet.z and feet.z <= zone[3]


static func target(view: Dictionary) -> Vector3:
	var p: Array = view.at
	return Vector3(p[0], p[1], p[2]) + Vector3.UP * 1.58


static func can_start(distance: float, angle: float, clear: bool) -> bool:
	return distance >= 8.0 and angle >= OnlyFromOutside.AWAY_DEGREES and clear


static func watched(previous: float, delta: float, framed: bool, clear: bool) -> float:
	return previous + delta if framed and clear else 0.0


static func expired(confirmed: bool, seconds: float, in_zone: bool) -> bool:
	return not confirmed and (seconds > 25.0 or not in_zone)


## Lan can phía tây chỉ có lưới vẽ. Kiểm thêm chỗ tia nhìn xuống sân cắt lan can.
static func past_rail(eye: Vector3, point: Vector3, floor_y: float) -> bool:
	var cut := eye.lerp(point, (-5.0 - eye.x) / (point.x - eye.x))
	var h := cut.y - floor_y
	return h > 1.1 or (h < 1.04 and (h < 0.5 or h > 0.54) and absf(cut.z - roundf(cut.z)) > 0.025)


static func clear_line(camera: Camera3D, point: Vector3, view: Dictionary) -> bool:
	if view.id == "san" and not past_rail(camera.global_position, point, view.floor):
		return false
	var ray := PhysicsRayQueryParameters3D.create(camera.global_position, point, 1)
	return camera.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()


func setup(view: Dictionary) -> void:
	_view = view
	id = view.id
	var p: Array = view.at
	global_position = Vector3(p[0], p[1], p[2])
	_model = BODY.instantiate()
	add_child(_model)
	_model.rotation_degrees.y = view.yaw
	for part: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		part.layers = 2 # Lớp đèn pin, các probe bỏ qua.
		part.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if id == &"san":
		_model.get_node("dau").rotation.x = -0.85
		var pale := StandardMaterial3D.new()
		pale.albedo_color = PALE
		pale.roughness = 0.8
		pale.emission_enabled = true
		pale.emission = PALE
		pale.emission_energy_multiplier = PALE_GLOW
		for part: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
			part.material_override = pale
	if id == &"chay":
		_steps = AudioStreamPlayer3D.new()
		_steps.stream = STEPS
		_steps.bus = SettingsApply.EFFECTS_BUS
		add_child(_steps)
	_model.visible = id != &"chay" and id != &"nup"


func _move() -> bool:
	if id == &"chay":
		_model.position.x = -1.6 + 2.0 * _motion
		var swing := sin(_motion * TAU / 0.49)
		_model.get_node("chan_trai").rotation.x = swing * 0.62
		_model.get_node("chan_phai").rotation.x = -swing * 0.62
		_model.get_node("tay_trai").rotation.x = -swing * 0.52
		_model.get_node("tay_phai").rotation.x = swing * 0.52
		return _motion >= 1.6
	if id == &"nup":
		# Ló ra khỏi mép tường cầu thang, đứng nhìn rồi rút vào.
		var reach := smoothstep(0.0, 0.7, _motion) - smoothstep(2.2, 2.6, _motion)
		_model.position.z = -0.65 * (1.0 - reach)
		return _motion >= 2.6
	return false


## Trả true khi có thể cất hẳn. Quá hạn giữa khung thì chờ khuất, không ghi nhận nữa.
func advance(delta: float, camera: Camera3D, feet: Vector3, raised: bool) -> bool:
	var aim := target(_view)
	var eye := camera.global_position
	var point := aim + _model.position
	if raised or _fade > 0.0 or eye.distance_to(point) < 8.0:
		_fade += delta
		for part: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
			part.transparency = minf(1.0, _fade / FADE)
		return _fade >= FADE
	_age += delta
	if expired(seen, _age, inside(_view, feet)):
		_retiring = true
	if not _model.visible and not _retiring and camera.is_position_in_frustum(aim) \
			and clear_line(camera, aim, _view):
		_motion = 0.0
		_model.show()
		if _steps:
			_steps.play()
	if _motion >= 0:
		_motion += delta
		if _move():
			return true
		point = aim + _model.position
	var framed := _model.visible and camera.is_position_in_frustum(point)
	if not _retiring and not seen:
		_watch = watched(_watch, delta, framed, framed and clear_line(camera, point, _view))
		seen = _watch >= 0.3
	if seen or _retiring:
		if not _model.visible:
			return true
		# Chờ cả thân ra khỏi mép khung.
		for plane in camera.get_frustum():
			if plane.distance_to(point) > 1.7:
				return true
	return false
