class_name Flicker
extends Node3D
## Ống huỳnh quang sắp hỏng: sáng yên một lúc, giật vài cái, thỉnh thoảng tắt hẳn
## một hai giây. Đèn, ống sáng và tiếng ù luôn đi cùng nhau.
##
## Cần các con: "Den" (den_ong.glb), "Sang" (Light3D), "U" (AudioStreamPlayer3D).
## Người nhạy cảm ánh sáng: hai lần chớp cách nhau ít nhất MIN_GAP giây, và một
## đợt không quá MAX_DIPS lần.

const MIN_GAP := 0.42
const MAX_DIPS := 5
## Mức sáng đổi tối đa chừng này mỗi giây, để không có bước nhảy gắt.
const SPEED := 22.0
const SILENT := 0.03

## Phần sáng còn lại của cả cây đèn (0 đến 1), do Encroachment đặt theo mức lấn; nhịp chớp không đổi.
## 0 là hỏng hẳn: tắt đèn, tắt ống, im tiếng ù.
var strength := 1.0:
	set(value):
		strength = clampf(value, 0.0, 1.0)
		if is_node_ready():
			_apply(_level)

var _rng := RandomNumberGenerator.new()
## Các đoạn sắp tới: x là mức sáng (0 đến 1), y là số giây.
var _plan: Array[Vector2] = []
var _target := 1.0
var _left := 8.0
var _level := 1.0
var _energy := 1.0
var _glow := 1.0
var _volume := 0.0
var _material: BaseMaterial3D

@onready var _tube: MeshInstance3D = $Den/ong_sang
@onready var _light: Light3D = $Sang
@onready var _hum: AudioStreamPlayer3D = $U


func _ready() -> void:
	_rng.randomize()
	_energy = _light.light_energy
	_volume = _hum.volume_db
	# Mọi ống đèn dùng chung một vật liệu: phải tách ra, nếu không tất cả cùng chớp.
	_material = _tube.get_active_material(0).duplicate() as BaseMaterial3D
	_tube.set_surface_override_material(0, _material)
	_glow = _material.emission_energy_multiplier
	_apply(_level)


func _process(delta: float) -> void:
	_left -= delta
	if _left <= 0.0:
		if _plan.is_empty():
			_plan = make_plan(_rng)
		var next: Vector2 = _plan.pop_front()
		_target = next.x
		_left = next.y
	if _level != _target:
		_apply(move_toward(_level, _target, SPEED * delta))


## Giữ đèn sáng đều, để ảnh đối chiếu lần nào chụp cũng như nhau.
func hold() -> void:
	set_process(false)
	_apply(1.0)


## Một đợt chớp rồi một quãng yên.
static func make_plan(rng: RandomNumberGenerator) -> Array[Vector2]:
	var plan: Array[Vector2] = []
	for i in rng.randi_range(1, MAX_DIPS):
		var dark := rng.randf_range(0.05, 0.16)
		plan.append(Vector2(rng.randf_range(0.08, 0.55), dark))
		plan.append(Vector2(rng.randf_range(0.8, 1.0), rng.randf_range(MIN_GAP, 1.1) - dark))
	if rng.randf() < 0.3:
		plan.append(Vector2(0.04, rng.randf_range(0.7, 2.0)))
	plan.append(Vector2(1.0, rng.randf_range(5.0, 16.0)))
	return plan


func _apply(level: float) -> void:
	_level = level
	var power := level * strength
	_light.visible = strength > 0.0
	_light.light_energy = _energy * power
	_material.emission_energy_multiplier = _glow * power
	# Dừng hẳn chứ không stream_paused: tạm dừng một tiếng autoplay chưa kịp phát thì có thể không ăn.
	if strength <= 0.0:
		_hum.stop()
	elif not _hum.playing:
		_hum.play()
	_hum.volume_db = _volume + linear_to_db(maxf(power, SILENT))
