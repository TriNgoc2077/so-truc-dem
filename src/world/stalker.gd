class_name Stalker
extends Node3D
## Vết mới nhất ở cuối. Chỉ dựng bóng khi người chơi nhìn lại.

const STEP := preload("res://assets/audio/buoc_tran.wav")
const BREATH := preload("res://assets/audio/hoi_tho.wav")
const HIT := preload("res://assets/audio/dong_xa.wav")
const SLAM := preload("res://assets/audio/cua_sap.wav")
const AWAY := preload("res://assets/audio/chan_tran.wav")
const APPROACH := 4.5
const FLOOR := 3.4

enum Phase { IDLE, STEPS, WAIT, STILL, RUN }

var _phase := Phase.IDLE
var _delay := 0.0
var _used := false
var _forced := false
var _time := 0.0
var _next := 0.0
var _trail: Array[Vector3] = []
var _stairs: Array[Vector3] = []
var _landings: Array[Vector3] = []
var _exit: Vector3
var _stand: Vector3
var _body: Node3D
var _sound := AudioStreamPlayer3D.new()


static func corridor(p: Vector3) -> bool:
	return p.y >= -0.1 and p.y <= 4 * FLOOR + 0.1 and absf(p.y - snappedf(p.y, FLOOR)) < 0.1 \
			and absf(p.x) <= 7 and absf(p.z) <= 6 and (absf(p.x) >= 5 or absf(p.z) >= 4)


static func stands(trail: Array[Vector3], feet: Vector3) -> Array[Vector3]:
	var choices: Array[Vector3] = []
	for i in range(trail.size() - 1, -1, -1):
		var d := feet.distance_to(trail[i])
		if d > 4:
			break
		if d >= 2.5 and absf(feet.y - trail[i].y) < 0.15:
			choices.append(trail[i])
	choices.sort_custom(func(a, b): return absf(feet.distance_to(a) - 3) < absf(feet.distance_to(b) - 3))
	return choices


## Lùi dọc từng đoạn, không cắt góc hành lang.
static func behind_on_trail(trail: Array[Vector3], feet: Vector3, behind: float) -> Vector3:
	var p := feet
	for i in range(trail.size() - 1, -1, -1):
		var length := p.distance_to(trail[i])
		p = p.move_toward(trail[i], behind)
		behind -= length
		if behind <= 0:
			break
	return p


static func safe(a: Vector3, b: Vector3, feet: Vector3) -> bool:
	if a.distance_to(b) <= 0.05:
		return false
	var gap := Geometry3D.get_closest_point_to_segment(feet, a, b).distance_to(feet)
	return gap > 0.8 and not is_equal_approx(gap, 0.8)


static func nearest(at: Vector3, exits: Array[Vector3], feet: Vector3) -> Vector3:
	var best := Vector3.INF
	for end in exits:
		if absf(end.y - at.y) < 0.15 and safe(at, end, feet) and at.distance_to(end) < at.distance_to(best):
			best = end
	return best


static func volume(seconds: float) -> float:
	return lerpf(-29, 3, clampf(seconds / APPROACH, 0, 1))


static func interval(seconds: float) -> float:
	return lerpf(0.44, 0.17, clampf(seconds / APPROACH, 0, 1))


func setup(stops: Node) -> void:
	for stop: Area3D in stops.get_children():
		var p := stop.global_position
		_landings.append(p + Vector3.FORWARD * 0.72)
		_stairs.append(Vector3(6.9, p.y, 0.8))
		if p.y > 0:
			_stairs.append(Vector3(6.9, p.y, -0.8))
	add_child(_sound)
	_sound.bus = SettingsApply.EFFECTS_BUS
	_sound.max_db = 3
	_sound.unit_size = 3
	_body = Glimpse.figure()
	add_child(_body)
	_body.hide()


func start() -> void:
	cancel()
	_used = false
	_delay = randf_range(40, 120)


func force() -> void:
	_forced = true


func cancel(played := 0.0) -> void:
	_delay -= played
	_phase = Phase.IDLE
	_forced = false
	_trail.clear()
	_sound.stop()
	_body.hide()


func _clear(a: Vector3, b: Vector3) -> bool:
	var space := get_world_3d().direct_space_state
	for h: float in [0.18, 0.95, 1.65]:
		var offset := Vector3.UP * h
		var ray := PhysicsRayQueryParameters3D.create(a + offset, b + offset, 3)
		ray.hit_from_inside = true
		if not space.intersect_ray(ray).is_empty():
			return false
	return true


func _escape(at: Vector3, feet: Vector3) -> Vector3:
	var exits := _landings + _stairs
	for door: Interactable in get_tree().get_nodes_in_group("interactable"):
		if door.kind == &"door" and door.is_visible_in_tree():
			exits.append(door.to_global(Vector3(0, 0, 0.28)))
	while true:
		var end := nearest(at, exits, feet)
		if end == Vector3.INF or _clear(at, end):
			return end
		exits.erase(end)
	return Vector3.INF


func _place(feet: Vector3, camera: Camera3D, starting: bool) -> bool:
	for p in stands(_trail, feet):
		if starting and (p - feet).dot(camera.global_basis.z) <= 0:
			continue
		if starting and not _clear(p, feet):
			continue
		var end := _escape(p, feet)
		if end != Vector3.INF:
			_stand = p
			_exit = end
			return true
	return false


func _play(clip: AudioStream, at: Vector3, db: float) -> void:
	_sound.global_position = at
	_sound.stream = clip
	_sound.volume_db = db
	_sound.pitch_scale = randf_range(0.94, 1.06) if clip == STEP else 1.0
	_sound.play()


func _step(feet: Vector3, camera: CameraShake) -> void:
	var behind := lerpf(7, 0.65, minf(1, _time / APPROACH))
	var p := behind_on_trail(_trail, feet, behind)
	_play(STEP, p + Vector3.UP * 0.15, volume(_time))
	if _time > 3.5:
		camera.shake(0.006 * (_time - 3.5), 0.1)
	_next = minf(APPROACH, _time + interval(_time))


func _flee(delta: float, feet: Vector3) -> void:
	var p := _body.global_position
	if not safe(p, _exit, feet) or not _clear(p, _exit):
		_exit = _escape(p, feet)
		if _exit == Vector3.INF:
			cancel()
			return
	_body.look_at(_exit, Vector3.UP, true)
	_body.rotate_object_local(Vector3.RIGHT, 0.32)
	var swing := sin(_time * TAU / 0.31)
	_body.get_node("chan_trai").rotation.x = swing * 0.95
	_body.get_node("chan_phai").rotation.x = -swing * 0.95
	_body.get_node("tay_trai").rotation.x = -swing * 1.2
	_body.get_node("tay_phai").rotation.x = swing * 1.2
	_body.global_position = p.move_toward(_exit, delta * 10)
	if _body.global_position.distance_to(_exit) < 0.06:
		_body.hide()
		_phase = Phase.IDLE
		_play(AWAY if _exit in _stairs else SLAM, _exit + Vector3.UP, 3)


## Trả true khi đang chiếm chỗ của bóng thoáng qua.
func tick(delta: float, camera: CameraShake, feet: Vector3, busy: bool) -> bool:
	_delay -= delta
	if not corridor(feet):
		if _phase != Phase.IDLE:
			cancel()
		_trail.clear()
		return false
	feet.y = snappedf(feet.y, FLOOR)
	if _phase == Phase.STILL or _phase == Phase.RUN:
		_time += delta
		if _body.global_position.distance_to(feet) <= 0.8:
			cancel()
		elif _phase == Phase.RUN:
			_flee(delta, feet)
		elif _time >= 0.35:
			_phase = Phase.RUN
			_time = 0
		return true

	var moved := _trail.is_empty() or feet.distance_to(_trail.back()) >= 0.12
	if moved:
		if not _trail.is_empty() and feet.distance_to(_trail.back()) > 1:
			cancel()
		_trail.append(feet)
		if _trail.size() > 80:
			_trail.pop_front()
	if _phase == Phase.IDLE:
		if busy or not moved or ((_used or _delay > 0) and not _forced):
			return false
		if not _place(feet, camera, true):
			return false
		_forced = false
		_phase = Phase.STEPS
		_next = 0
		_time = 0
	elif moved and not _place(feet, camera, false):
		cancel()
		return false

	_time += delta
	var chest := _stand + Vector3.UP * 1.3
	if _time >= 1.5 and camera.is_position_in_frustum(chest) and Glimpse.clear_line(camera, chest, {}):
		_exit = _escape(_stand, feet)
		if _exit == Vector3.INF:
			cancel()
			return false
		_used = true
		_phase = Phase.STILL
		_time = 0
		_body.global_position = _stand
		_body.look_at(feet, Vector3.UP, true)
		for limb in ["chan_trai", "chan_phai", "tay_trai", "tay_phai"]:
			_body.get_node(limb).rotation.x = 0
		_body.show()
		_play(HIT, chest, 3)
		camera.shake(0.024, 0.24)
	elif _phase == Phase.STEPS and _time >= _next:
		_step(feet, camera)
		if _time >= APPROACH:
			_phase = Phase.WAIT
	elif _phase == Phase.WAIT:
		if _time >= APPROACH + 6:
			_used = true
			cancel()
		elif _sound.stream != BREATH and not _sound.playing:
			_play(BREATH, chest, -4)
		elif _sound.stream == BREATH:
			_sound.global_position = chest
	return true
