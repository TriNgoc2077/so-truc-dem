class_name Glimpse
extends Node3D
## Một lần chờ ở một chỗ. Chỉ bắt đầu chuyển động khi người chơi quay lại.

const BODY := preload("res://assets/models/bong_gay.glb")
const HISS := preload("res://assets/audio/rit.wav")
const SMOKE := preload("res://src/fx/bong.gdshader")
const FADE := 0.15
const POOL := 7.0

var id: StringName
var seen := false
var _view: Dictionary
var _model: Node3D
var _hiss: AudioStreamPlayer3D
var _motion := -1.0
var _watch := 0.0
var _fade := 0.0


static func inside(view: Dictionary, feet: Vector3) -> bool:
	return absf(feet.y - view.floor) < 0.35


static func target(view: Dictionary) -> Vector3:
	var p: Array = view.at
	return Vector3(p[0], p[1], p[2]) + Vector3.UP * (1.32 if view.id == "gieng" else 1.58)


static func can_start(distance: float, framed: bool, clear: bool) -> bool:
	return distance >= 8.0 and not (framed and clear)


static func hidden(camera: Camera3D, view: Dictionary) -> bool:
	var aim := target(view)
	for drop: float in [0.0, 0.65, 1.2]:
		var point := aim - Vector3.UP * drop
		var framed := camera.is_position_in_frustum(point)
		if not can_start(aim.distance_to(camera.global_position), framed,
				framed and clear_line(camera, point, view)):
			return false
	return true


static func watched(previous: float, delta: float, framed: bool, clear: bool) -> float:
	return previous + delta if framed and clear else 0.0


## Lan can phía tây chỉ có lưới vẽ. Kiểm thêm chỗ tia nhìn xuống sân cắt lan can.
static func past_rail(eye: Vector3, point: Vector3, floor_y: float) -> bool:
	var cut := eye.lerp(point, (-5.0 - eye.x) / (point.x - eye.x))
	var h := cut.y - floor_y
	return h > 1.1 or (h < 1.04 and (h < 0.5 or h > 0.54) and absf(cut.z - roundf(cut.z)) > 0.025)


static func clear_line(camera: Camera3D, point: Vector3, view: Dictionary) -> bool:
	if view.get("id") == "san" and camera.global_position.x < -5 \
			and not past_rail(camera.global_position, point, view.floor):
		return false
	var ray := PhysicsRayQueryParameters3D.create(camera.global_position, point, 1)
	return camera.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()


func setup(view: Dictionary) -> void:
	_view = view
	id = view.id
	var p: Array = view.at
	global_position = Vector3(p[0], p[1], p[2])
	_model = figure()
	add_child(_model)
	_model.rotation_degrees.y = view.yaw
	if id == &"san":
		_model.get_node("dau").rotation.x = -0.85
		# Người đen giữa sân đen thì không ai thấy: mặt đất ướt quanh chân sáng lên một vệt nhạt.
		var pool := SpotLight3D.new()
		pool.position = Vector3(0, 6, 0)
		pool.rotation_degrees.x = -90
		pool.spot_range = 9
		pool.spot_angle = 26
		pool.spot_angle_attenuation = 0.6
		pool.light_color = Color(0.62, 0.78, 0.86)
		pool.light_energy = POOL
		pool.light_specular = 0.3
		pool.light_volumetric_fog_energy = 0.0
		add_child(pool)
	if id == &"gieng":
		_model.get_node("dau").hide()
		# Xoay quanh vai để cổ vẫn liền thân.
		var torso: Node3D = _model.get_node("than")
		torso.rotation.z = 0.06
		torso.position.x = 1.36 * sin(0.06)
		for side in ["trai", "phai"]:
			var arm: Node3D = _model.get_node("tay_" + side)
			arm.position.y += arm.position.x * 0.06
			arm.scale.y = 1.25
	if id == &"chay":
		_hiss = AudioStreamPlayer3D.new()
		_hiss.stream = HISS
		_hiss.volume_db = -15
		_hiss.bus = SettingsApply.EFFECTS_BUS
		_model.add_child(_hiss)
	_model.visible = id != &"chay" and id != &"nup"


static func figure() -> Node3D:
	var model := BODY.instantiate() as Node3D
	var smoke := ShaderMaterial.new()
	smoke.shader = SMOKE
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		part.material_override = smoke
		part.layers = 2 # Lớp đèn pin, các probe bỏ qua.
		part.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return model


func _move() -> bool:
	if id == &"chay":
		# Qua hai mép khuất nhanh hơn đoạn giữa ô cửa rộng 90 cm.
		var t := _motion / 1.5 - 1.0
		_model.position = Vector3(0.52 * t + 1.08 * pow(t, 7), 0.12, 0)
		return _motion >= 3.0
	if id == &"nup":
		# Ló ra khỏi mép tường cầu thang, đứng nhìn rồi rút vào.
		var reach := smoothstep(0.0, 0.7, _motion) - smoothstep(2.2, 2.6, _motion)
		_model.position.z = -0.65 * (1.0 - reach)
		return _motion >= 2.6
	return false


func engaged() -> bool:
	return seen or _motion >= 0 or _watch > 0


## Trả true khi có thể cất hẳn.
func advance(delta: float, camera: Camera3D, feet: Vector3, raised: bool) -> bool:
	var aim := target(_view)
	var eye := camera.global_position
	var point := aim + _model.position
	if raised or _fade > 0.0 or eye.distance_to(point) < 8.0:
		_fade += delta
		for part: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
			part.set_instance_shader_parameter(&"fade", minf(1.0, _fade / FADE))
		return _fade >= FADE
	if not inside(_view, feet):
		return true
	if not _model.visible and camera.is_position_in_frustum(aim) \
			and clear_line(camera, aim, _view):
		_motion = 0.0
		_model.show()
		if _hiss:
			_hiss.play()
	if _motion >= 0:
		_motion += delta
		if _move():
			return true
		point = aim + _model.position
	var framed := _model.visible and camera.is_position_in_frustum(point)
	if not seen:
		_watch = watched(_watch, delta, framed, framed and clear_line(camera, point, _view))
		seen = _watch >= 0.3
	if seen:
		# Chờ cả thân ra khỏi mép khung.
		for plane in camera.get_frustum():
			if plane.distance_to(point) > 1.7:
				return true
	return false
