class_name LossFilm
extends CanvasLayer
## Cả khu nhà đứng yên, chỉ máy quay, bóng và loa này chạy.

signal finished

enum Shot { DAWN, FIVE, THREE, GROUND, GLASS, BLACK, TURN, HIT, TEXT, END }

const START := [0.0, 3.0, 6.0, 9.0, 12.0, 15.5, 17.0, 21.0, 21.8, 29.0]
const SEAT := Vector3(5.12, 1.28, 7.83)
const WINDOW := Vector3(5.12, 0, 5.69)
const EYES := [Vector3(6.5, 16.38, 5.76), Vector3(5.8, 9.55, 5.8), Vector3(2.6, 2.55, 5.8)]
const FEET := [Vector3(-2.5, 13.6, 5), Vector3(1, 6.8, 5), Vector3(5.12, 0, 5.1)]
const NAMES := ["CAM 05", "CAM 03", "CAM 01"]
const LINES := ["Cáo phó đã điền tên.", "Người trực ca đêm: bạn.", "3 giờ 40 sáng."]
const STEP := preload("res://assets/audio/buoc_tran.wav")
const KNOCK := preload("res://assets/audio/go_kinh.wav")
const BREATH := preload("res://assets/audio/hoi_tho.wav")
const HIT := preload("res://assets/audio/thet_dap.wav")
const LIGHTS := [
	["Tang5/Do/ong_nam_5/ong_sang", "Tang5/Do/sang_nam_5"],
	["Tang5/Do/ong_nam_phai_5/ong_sang"],
	["Tang3/Do/ong_nam_trai_3/ong_sang", "Tang3/Do/sang_nam_trai_3"],
	["Tang3/Do/ong_nam_phai_3/ong_sang", "Tang3/Do/sang_nam_phai_3"],
	["San/Do/den_phong_truc", "San/Do/bong_phong_truc", "San/Do/den_ban"],
	["San/Do/den_cong", "San/Do/bong_cong"],
]

var _eye := Camera3D.new()
var _body := Glimpse.figure()
var _speaker := AudioStreamPlayer.new()
var _screen := ColorRect.new()
var _label := Label.new()
var _grain := ShaderMaterial.new()
var _original := {}
var _volumes := {}
var _time := 0.0
var _held := 0.0
var _focused := true
var _space := false
var _shot := -1
var _step := 0
var _dawn: float

@onready var _world: Encroachment = $"../DoLan"
@onready var _cull: AreaCull = $"../AnKhu"
@onready var _bake: LightmapGI = $"../KhuNha/LightmapGI"
@onready var _baked := _bake.light_data


static func shot_at(seconds: float) -> int:
	for i in range(START.size() - 1, 0, -1):
		if seconds >= START[i]:
			return i
	return Shot.DAWN


static func obituary(seconds: float) -> String:
	var lines := PackedStringArray()
	for i in LINES.size():
		var elapsed := seconds - 2.0 * i
		if elapsed >= 0:
			lines.append(LINES[i].left(int(elapsed * 14)))
	return "\n".join(lines)


static func hold(previous: float, pressed: bool, delta: float) -> float:
	return previous + delta if pressed else 0.0


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	layer = 20
	_dawn = _world.dawn
	# Khi chạy thử ngay từ đầu, loa tự phát có thể khởi động sau lúc tạm dừng.
	for kind in ["AudioStreamPlayer", "AudioStreamPlayer3D"]:
		for source in get_parent().find_children("*", kind, true, false):
			_volumes[source] = source.get("volume_db")
			source.set("volume_db", -100.0)
	get_tree().paused = true
	add_child(_eye)
	_eye.make_current()
	add_child(_body)
	_body.get_node("dau").hide()
	_speaker.bus = SettingsApply.EFFECTS_BUS
	add_child(_speaker)
	add_child(_screen)
	_screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_screen.color = Color.BLACK
	_grain.shader = preload("res://src/ending/security.gdshader")
	add_child(_label)
	_label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_label.offset_left = 44
	_label.offset_top = 32
	_frame()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_focused = false
		_space = false
		_held = 0
		_speaker.stream_paused = true
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_focused = true
		_speaker.stream_paused = false


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.physical_keycode == KEY_SPACE and not event.echo:
		_space = event.pressed and _focused
		if not _space:
			_held = 0
	get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	if not _focused:
		return
	_held = hold(_held, _space, delta)
	_time += delta
	if _held >= 1.0 or _time >= START[Shot.END]:
		_speaker.stop()
		_restore()
		_bake.light_data = _baked
		_world.set_dawn(_dawn)
		_body.hide()
		hide()
		for source: Node in _volumes:
			source.set("volume_db", _volumes[source])
		get_tree().paused = false
		finished.emit()
		return
	_frame()


func _restore() -> void:
	for lamp: Node3D in _original:
		lamp.visible = _original[lamp]
	_original.clear()


func _off(group: int) -> void:
	# Đèn đã bake thì ẩn đi tường vẫn sáng. Tháo bản bake ngay lần chớp đầu, từ đó đèn sáng tối thật tới hết phim.
	_bake.light_data = null
	for path: String in LIGHTS[group]:
		var lamp := $"../KhuNha".get_node(path) as Node3D
		if not _original.has(lamp):
			_original[lamp] = lamp.visible
		lamp.hide()


func _play(sound: AudioStream, db: float) -> void:
	_speaker.stream = sound
	_speaker.volume_db = db
	_speaker.play()


func _cut() -> void:
	_restore()
	_speaker.stop()
	_eye.position = SEAT
	_eye.rotation = Vector3.ZERO
	_eye.fov = 68
	_body.hide()
	_screen.material = null
	_screen.visible = _shot in [Shot.BLACK, Shot.TEXT]
	_label.hide()
	match _shot:
		Shot.FIVE, Shot.THREE, Shot.GROUND:
			var i := _shot - Shot.FIVE
			_eye.position = EYES[i]
			_eye.look_at(FEET[i] + Vector3.UP)
			_eye.fov = 48
			_stand(FEET[i])
			_screen.material = _grain
			_screen.show()
			_label.text = NAMES[i]
			_label.add_theme_font_size_override("font_size", 26)
			_label.show()
			_step = 0
		Shot.GLASS:
			_stand(WINDOW)
			_play(KNOCK, 0)
		Shot.BLACK:
			_play(BREATH, -2)
		Shot.HIT:
			_eye.rotation.y = PI
			_stand(SEAT + Vector3(0, -SEAT.y, 0.5))
			_play(HIT, 2.0) # File -3,02 dB, phát ở -1,02 dB.
		Shot.TEXT:
			_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			_label.add_theme_font_size_override("font_size", 42)
			_label.show()
	_cull.refresh()


func _stand(at: Vector3) -> void:
	_body.position = at
	_body.look_at(Vector3(_eye.position.x, at.y, _eye.position.z), Vector3.UP, true)
	_body.show()


func _frame() -> void:
	var next := shot_at(_time)
	if next != _shot:
		_shot = next
		_cut()
	var t: float = _time - START[_shot]
	if _shot <= Shot.FIVE:
		_world.set_dawn(1.0 - smoothstep(0, 3, _time))
	match _shot:
		Shot.DAWN:
			if (t > 1.8 and t < 1.91) or (t > 2.3 and t < 2.52):
				_off(4)
			else:
				_restore()
		Shot.FIVE, Shot.THREE, Shot.GROUND:
			var i := _shot - Shot.FIVE
			if t >= 1.2:
				_off(i * 2)
			if t >= 2.35:
				_off(i * 2 + 1)
			if t >= 0.2 + _step * 0.76:
				_play(STEP, -24 + i * 8 + _step * 2)
				_step += 1
		Shot.BLACK:
			_off(4)
		Shot.TURN:
			if t > 0.28:
				_off(4)
			_eye.rotation.y = PI * smoothstep(0.55, 4, t)
		Shot.HIT:
			var reach := smoothstep(0, 0.65, t)
			_body.rotation.x = 0.23 * reach
			for arm in ["tay_trai", "tay_phai"]:
				_body.get_node(arm).rotation.x = -1.5 * reach
			_eye.rotation = Vector3(0.07 * sin(t * 89), PI + 0.08 * sin(t * 71), 0.06 * cos(t * 55))
		Shot.TEXT:
			_label.text = obituary(t)
