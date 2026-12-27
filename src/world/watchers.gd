class_name Watchers
extends Node3D
## Mỗi đêm một lần: vào căn 407 rồi nhìn ra thì thấy mấy bóng tóc dài đứng bên hành lang bắc.
## Thấy rồi thì chúng chạy dồn về một chỗ và lao vào mảng tường trống cạnh cửa 404.

const FLOOR := 10.2
## Đứng sát lan can bắc, ba bóng trước tường sáng đỏ đèn bàn thờ, trong khoảng nhìn được qua khung cửa 407.
const PLACES: Array[Vector3] = [
	Vector3(2.4, FLOOR, -4.75), Vector3(3.15, FLOOR, -4.5), Vector3(3.95, FLOOR, -4.7), Vector3(5.6, FLOOR, -4.75)]
const TILT: Array[float] = [0.22, 0.0, -0.3, 0.12]
const TURN := Vector3(4.15, FLOOR, -5.0)    # giữa bàn thờ và cửa 404, tường không có gì
const WALL := Vector3(4.15, FLOOR, -6.7)
const WATCH := 1.3                          # thấy chừng này giây thì chạy
const SPEED := 6.5
const GAP := 0.28                           # đứa sau chạy trễ hơn đứa trước
const CHEST := Vector3(0, 1.35, 0)
const STEP := preload("res://assets/audio/buoc_tran.wav")
const HIT := preload("res://assets/audio/dong_xa.wav")

enum Phase { IDLE, STAND, RUN, DONE }

var _phase := Phase.DONE
var _enabled := true
var _time := 0.0
var _next := 0.0
var _bodies: Array[Node3D] = []
var _room: OpenRoom
var _sound := AudioStreamPlayer3D.new()


## Đã đi được `distance` mét thì ở đâu: dọc hành lang trước, rồi quay vào tường.
static func along(start: Vector3, distance: float) -> Vector3:
	var first := start.distance_to(TURN)
	if distance < first:
		return start.move_toward(TURN, distance)
	return TURN.move_toward(WALL, distance - first)


## Giây tính từ lúc đứa đầu tiên chạy tới lúc đứa thứ `i` khuất hẳn.
static func gone_at(i: int) -> float:
	return GAP * i + (PLACES[i].distance_to(TURN) + TURN.distance_to(WALL)) / SPEED


func setup(room: OpenRoom) -> void:
	_room = room
	_sound.bus = SettingsApply.EFFECTS_BUS
	_sound.unit_size = 7
	_sound.max_db = 3
	add_child(_sound)
	for i in PLACES.size():
		var body := Glimpse.figure()
		add_child(body)
		_bodies.append(body)
	stop()


func start(night: int) -> void:
	stop()
	if night > 0:
		_phase = Phase.IDLE


func stop() -> void:
	_phase = Phase.DONE
	_sound.stop()
	for body in _bodies:
		body.hide()


func set_enabled(on: bool) -> void:
	_enabled = on
	if not on and _phase in [Phase.STAND, Phase.RUN]:
		stop()


func _in_view(camera: Camera3D) -> int:
	var count := 0
	for place in PLACES:
		var point := place + CHEST
		if camera.is_position_in_frustum(point) and Glimpse.clear_line(camera, point, {}):
			count += 1
	return count


func _stand() -> void:
	_phase = Phase.STAND
	_time = 0
	for i in _bodies.size():
		var body := _bodies[i]
		body.position = PLACES[i]
		body.look_at(Vector3(4, FLOOR, 7), Vector3.UP, true)
		for limb in ["chan_trai", "chan_phai", "tay_trai", "tay_phai"]:
			body.get_node(limb).rotation.x = 0
		body.get_node("dau").rotation.z = TILT[i]
		body.show()


func _run() -> void:
	for i in _bodies.size():
		var t := _time - GAP * i
		var body := _bodies[i]
		if t < 0 or not body.visible:
			continue
		var at := along(PLACES[i], t * SPEED)
		if at.is_equal_approx(WALL):
			body.hide()
			_play(HIT, WALL + CHEST, 0)
			continue
		body.position = at
		body.look_at(along(PLACES[i], t * SPEED + 0.3) if at.distance_to(WALL) > 0.3 else WALL + Vector3.FORWARD,
				Vector3.UP, true)
		body.rotate_object_local(Vector3.RIGHT, 0.3)
		var swing := sin((t + i * 0.1) * TAU / 0.3)
		body.get_node("chan_trai").rotation.x = swing * 0.95
		body.get_node("chan_phai").rotation.x = -swing * 0.95
		body.get_node("tay_trai").rotation.x = -swing * 1.2
		body.get_node("tay_phai").rotation.x = swing * 1.2
		if _time >= _next:
			_play(STEP, at, 3)
			_next = _time + 0.075
	if _time > gone_at(_bodies.size() - 1) + 1:
		stop()


func _play(clip: AudioStream, at: Vector3, db: float) -> void:
	_sound.global_position = at
	_sound.stream = clip
	_sound.volume_db = db
	_sound.pitch_scale = randf_range(0.92, 1.08)
	_sound.play()


func tick(delta: float, playing: bool, camera: Camera3D, feet: Vector3, phone: PhoneCamera) -> void:
	if not _enabled or _phase == Phase.DONE:
		return
	# Không để lọt vào ảnh.
	if phone.is_capturing() and _phase != Phase.IDLE:
		stop()
		return
	_sound.stream_paused = not playing
	if not playing:
		return
	var inside := OpenRoom.holds(_room.to_local(feet))
	match _phase:
		Phase.IDLE:
			if inside and _in_view(camera) == 0:
				_stand()
		Phase.STAND:
			var open := _room.wide_open() or not inside
			if open and _in_view(camera) >= 2:
				_time += delta
				if _time >= WATCH:
					_phase = Phase.RUN
					_time = 0
					_next = 0
			elif not inside and _in_view(camera) == 0:
				# Ra khỏi phòng mà chưa kịp nhìn: để dành lần vào sau.
				stop()
				_phase = Phase.IDLE
		Phase.RUN:
			_time += delta
			_run()
