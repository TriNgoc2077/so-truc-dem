extends Node3D
## Quay cánh quạt (node "canh" trong quat_tran.glb, quat_ban.glb) quanh `axis` của nó.

## Radian mỗi giây. Chậm để đếm được từng cánh.
@export var speed := 2.4
@export var axis := Vector3.UP

var on := true
var _rate := 1.0

@onready var _blades: Node3D = $canh
@onready var _sound: AudioStreamPlayer3D = $Tieng
@onready var _volume := _sound.volume_linear


func reset() -> void:
	on = true
	_rate = 1.0
	_sound.volume_linear = _volume
	if not _sound.playing:
		_sound.play()


static func next_rate(rate: float, enabled: bool, delta: float) -> float:
	return move_toward(rate, 1.0 if enabled else 0.0, delta / 1.5)


func _process(delta: float) -> void:
	var rate := next_rate(_rate, on, delta)
	if rate != _rate:
		_rate = rate
		_sound.volume_linear = _volume * rate
		if rate == 0.0:
			_sound.stop()
		elif not _sound.playing:
			_sound.play()
	if rate > 0.0:
		_blades.rotate_object_local(axis, speed * rate * delta)
