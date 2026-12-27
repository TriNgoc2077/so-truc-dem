class_name Watcher
extends Node3D
## Mỗi đêm một lần: vào căn 407 rồi nhìn ra thì thấy một bóng đàn ông đứng bên hành lang bắc.
## Thấy rồi thì nó chạy vụt sang trái, tới tường cuối hành lang thì mất.

const FLOOR := 10.2
## Trước mảng tường sáng đỏ đèn bàn thờ, nhìn được qua khung cửa 407.
const PLACE := Vector3(3.15, FLOOR, -4.6)
const WALL := Vector3(-7.45, FLOOR, -4.9)   # sau mặt tường tây, đủ khuất cả người
const WATCH := 1.3                          # thấy chừng này giây thì chạy
const RUN := 0.5                            # cả quãng chạy
const CHEST := Vector3(0, 1.35, 0)
const BODY := preload("res://assets/models/bong_nam.glb")
const STEP := preload("res://assets/audio/buoc_tran.wav")
const HIT := preload("res://assets/audio/dong_xa.wav")

enum Phase { IDLE, STAND, RUN, DONE }

var _phase := Phase.DONE
var _enabled := true
var _time := 0.0
var _next := 0.0
var _body: Node3D
var _room: OpenRoom
var _sound := AudioStreamPlayer3D.new()


## Lấy đà rồi lao nhanh dần, nên còn kịp thấy nó rời chỗ đứng.
static func along(seconds: float) -> Vector3:
	return PLACE.lerp(WALL, pow(clampf(seconds / RUN, 0, 1), 1.6))


func setup(room: OpenRoom) -> void:
	_room = room
	_sound.bus = SettingsApply.EFFECTS_BUS
	_sound.unit_size = 7
	_sound.max_db = 3
	add_child(_sound)
	_body = Glimpse.figure(BODY)
	add_child(_body)
	stop()


func start(night: int) -> void:
	stop()
	if night > 0:
		_phase = Phase.IDLE


func stop() -> void:
	_phase = Phase.DONE
	_sound.stop()
	_body.hide()


func set_enabled(on: bool) -> void:
	_enabled = on
	if not on and _phase in [Phase.STAND, Phase.RUN]:
		stop()


func _in_view(camera: Camera3D) -> bool:
	var point := PLACE + CHEST
	return camera.is_position_in_frustum(point) and Glimpse.clear_line(camera, point, {})


func _stand() -> void:
	_phase = Phase.STAND
	_time = 0
	_body.position = PLACE
	_body.look_at(Vector3(4, FLOOR, 7), Vector3.UP, true)
	for limb in ["chan_trai", "chan_phai", "tay_trai", "tay_phai"]:
		_body.get_node(limb).rotation.x = 0
	_body.get_node("dau").rotation.z = 0.2
	_body.show()


func _run() -> void:
	if not _body.visible:
		if _time > RUN + 1.5:       # để tiếng đập tường kêu hết
			stop()
		return
	if _time >= RUN:
		_body.hide()
		_play(HIT, WALL + CHEST, 3)
		return
	_body.position = along(_time)
	_body.look_at(WALL, Vector3.UP, true)
	_body.rotate_object_local(Vector3.RIGHT, 0.32)
	var swing := sin(_time * TAU / 0.2)
	_body.get_node("chan_trai").rotation.x = swing * 0.95
	_body.get_node("chan_phai").rotation.x = -swing * 0.95
	_body.get_node("tay_trai").rotation.x = -swing * 1.2
	_body.get_node("tay_phai").rotation.x = swing * 1.2
	if _time >= _next:
		_play(STEP, _body.position, 3)
		_next = _time + 0.08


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
			if inside and not _in_view(camera):
				_stand()
		Phase.STAND:
			var open := _room.wide_open() or not inside
			if open and _in_view(camera):
				_time += delta
				if _time >= WATCH:
					_phase = Phase.RUN
					_time = 0
					_next = 0
			elif not inside and not _in_view(camera):
				# Ra khỏi phòng mà chưa kịp nhìn: để dành lần vào sau.
				stop()
				_phase = Phase.IDLE
		Phase.RUN:
			_time += delta
			_run()
