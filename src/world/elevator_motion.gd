class_name ElevatorMotion
extends Node3D
## Một buồng dùng chung. Tấm bịt vẫn chặn chân cho tới khi cả hai lớp mở hết.

const State := Elevator.State
const RATTLE := preload("res://assets/audio/cong_keo.wav")
const MOTOR := preload("res://assets/audio/thang_may.wav")
const BELL := preload("res://assets/audio/keng.wav")

var rules := Elevator.new()
var _player: Player
var _camera: CameraShake
var _doors: Dictionary[int, Node3D] = {}
var _plugs: Dictionary[int, MeshInstance3D] = {}
var _barriers: Dictionary[int, CollisionShape3D] = {}
var _panels: Dictionary[Node3D, float] = {}
var _landing := 0
var _lit := 0

@onready var _car: Node3D = $Buong
@onready var _light: float = $Buong/Sang.light_energy
@onready var _body: StaticBody3D = $Buong/than
@onready var _speaker: AudioStreamPlayer = $May
@onready var _bell: AudioStreamPlayer = $Keng


func setup(house: Node3D, player: Player, camera: CameraShake) -> void:
	_player = player
	_camera = camera
	for i in Elevator.AREAS.size():
		var number := i + 1
		var area := String(Elevator.AREAS[i])
		var floor_node := house.get_node(area.left(1).to_upper() + area.substr(1))
		var name_end := "" if number == 1 else "_%d" % number
		_doors[number] = floor_node.get_node("Do/cua_thang_may" + name_end)
		_plugs[number] = floor_node.get_node("Khung/chan_bit_thang_" + area)
		_barriers[number] = floor_node.get_node("Khung/chan/chan_bit_thang_" + area)
		var stop: Area3D = get_node("../VungKhu/ThangMay/Tang%d" % number)
		stop.body_entered.connect(_stop_changed.bind(number, true))
		stop.body_exited.connect(_stop_changed.bind(number, false))
	for child: Node3D in _car.get_children():
		if child.name.begins_with("Trai") or child.name.begins_with("Phai"):
			_panels[child] = child.position.x
	$Buong/So.shaded = false
	_bell.stream = BELL
	reset()


func _stop_changed(body: Node3D, number: int, entered: bool) -> void:
	if body == _player and (entered or _landing == number):
		_landing = number if entered else 0


func reset() -> void:
	_speaker.stop()
	_bell.stop()
	_camera.shake(0, 0)
	_landing = 0
	rules = Elevator.new()
	_draw_car()


func pause(on: bool) -> void:
	_speaker.stream_paused = on
	_bell.stream_paused = on
	_camera.set_process(not on)


func hint(db: AnomalyDB, night: int) -> String:
	if rules.state == State.OPEN and Elevator.inside(_car.to_local(_player.global_position)):
		return Elevator.prompt(Elevator.destinations(db, night, rules.current))
	if rules.state == State.CLOSED and _landing != 0:
		return "E: mở cửa thang"
	return ""


func summon() -> void:
	if rules.state == State.CLOSED and _landing != 0:
		rules.summon(_landing)
		_play(RATTLE, 1.6)
		_draw_car()


func reopen() -> bool:
	if not rules.reopen():
		return false
	_play(RATTLE, 1.6)
	return true


func choose(number: int, db: AnomalyDB, night: int) -> String:
	if not number or number == rules.current or rules.state != State.OPEN:
		return ""
	var at := _car.to_local(_player.global_position)
	if not Elevator.inside(at):
		return ""
	if rules.select(number, Elevator.destinations(db, night, rules.current), at):
		_play(RATTLE, 1.85)
		_draw_car()
		return ""
	return Elevator.locked(number)


func _play(stream: AudioStream, pitch: float) -> void:
	_speaker.stream = stream
	_speaker.pitch_scale = pitch
	_speaker.play()


func tick(delta: float) -> void:
	if rules.state == State.CLOSED:
		return
	var before := rules.state
	rules.tick(delta, _car.to_local(_player.global_position))
	if rules.state != before:
		match rules.state:
			State.MOVING:
				_play(MOTOR, 1)
				_camera.shake(0.007, 0.36, rules.target > rules.current)
			State.OPENING:
				if before == State.MOVING:
					_player.travel(_doors[rules.current].global_position.y - _car.global_position.y)
					_camera.shake(0.008, 0.24)
					_bell.play()
				_play(RATTLE, 1.6)
			State.CLOSING:
				_play(RATTLE, 1.85)
	if before != rules.state or rules.state != State.OPEN:
		_draw_car()


func _draw_car() -> void:
	var active := rules.state != State.CLOSED
	_car.visible = active
	_body.collision_layer = 2 if active else 0
	for n: int in _doors:
		var here := active and rules.current == n
		_plugs[n].visible = not here
		_barriers[n].disabled = here and rules.state == State.OPEN
		_doors[n].get_node("gieng").visible = not here
		var leaf: Node3D = _doors[n].get_node("la")
		var fold := 0.88 * rules.gap if here else 0.0
		leaf.scale.x = 1 - fold
		leaf.position.x = -0.54 * fold
	if not active:
		return
	_car.global_position = _doors[rules.current].global_position
	for panel: Node3D in _panels:
		var x := _panels[panel]
		panel.position.x = x + signf(x) * 0.56 * rules.gap
	$Buong/So.text = str(rules.display_floor())
	if _lit != rules.target:
		_lit = rules.target
		for i in range(1, 6):
			var button: MeshInstance3D = _car.get_node("Nut%d" % i)
			var label: Label3D = _car.get_node("Chu%d" % i)
			button.material_override = $Buong/Vet.get_active_material(0) if i == _lit else null
			label.shaded = i != _lit
			label.modulate = Color.BLACK if i == _lit else Color.WHITE
	var moving := rules.state == State.MOVING
	$Buong/Gieng.visible = moving or rules.state == State.SEALED
	$Buong/Go.visible = moving
	$Buong/Vet.visible = moving
	var y := 1.4 + signi(rules.target - rules.current) * (0.5 - fmod(rules.elapsed, 1)) * 2.6
	$Buong/Go.position.y = y
	$Buong/Vet.position.y = y + 0.16
	var slide := -signi(rules.target - rules.current) * rules.elapsed * 3.4
	for k in 5:
		var line: Node3D = _car.get_node("Mach%d" % k)
		line.visible = $Buong/Gieng.visible
		line.position.y = fposmod(k * 0.65 + slide, 3.25) - 0.5
	# Đèn hành lang mỗi tầng quét vào buồng lúc trôi qua ô kính.
	$Buong/Sang.light_energy = _light * (1.0 + (2.2 * maxf(0.0, 1.0 - absf(y - 1.4) / 0.6) if moving else 0.0))
