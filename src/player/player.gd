class_name Player
extends CharacterBody3D
## Người chơi góc nhìn thứ nhất: đi, nhìn quanh, đèn pin.
## Gốc thân ở dưới chân. Chế độ chuột do cảnh chính quản lý.

## Vừa được đưa về chỗ xuất phát.
signal respawned

const WALK_SPEED := 2.2
const RUN_SPEED := 3.8
const MAX_PITCH := deg_to_rad(85.0)
const FALL_LIMIT := -5.0

## Radian cho mỗi pixel chuột di chuyển.
@export var mouse_sensitivity := 0.0025
## Đẩy chuột lên thì nhìn xuống.
@export var invert_y := false

## Khi false: không đi, không nhìn, không bật tắt đèn pin. Vẫn chịu trọng lực.
var input_enabled := true

var _start_transform: Transform3D
var _start_head_rotation: Vector3
## Chỗ đứng trước bước vật lý mới nhất.
var _from: Vector3
var _head_rest: Vector3

@onready var _head: Node3D = $Head
@onready var _flashlight: SpotLight3D = $Head/Flashlight


func _ready() -> void:
	_start_transform = global_transform
	_start_head_rotation = _head.rotation
	_head_rest = _head.position
	_from = global_position
	# Dời đầu trước mọi node đọc chỗ của camera trong _process.
	process_priority = -1


func _unhandled_input(event: InputEvent) -> void:
	if not input_enabled:
		return
	if event.is_action_pressed("flashlight"):
		_flashlight.visible = not _flashlight.visible
	elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_look(event.screen_relative)


## Thân chỉ đi 60 lần mỗi giây: màn hình nhanh hơn thì đầu phải lướt giữa hai chỗ đứng gần nhất, không thì
## hình giật khi đi. Chỉ dời chỗ, hướng nhìn vẫn theo chuột ngay. Không đặt `global_position`: nó tính lại cả hướng của đầu.
func _process(_delta: float) -> void:
	var behind := (_from - global_position) * (1.0 - Engine.get_physics_interpolation_fraction())
	_head.position = _head_rest + global_basis.inverse() * behind


func _physics_process(delta: float) -> void:
	_from = global_position
	if not is_on_floor():
		velocity += get_gravity() * delta

	var move := Vector3.ZERO
	if input_enabled:
		var axes := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
		var speed := RUN_SPEED if Input.is_action_pressed("run") else WALK_SPEED
		move = global_transform.basis * Vector3(axes.x, 0.0, axes.y) * speed
	velocity.x = move.x
	velocity.z = move.z

	move_and_slide()

	if global_position.y < FALL_LIMIT:
		respawn()


## Về chỗ đứng và hướng nhìn lúc _ready, vận tốc bằng 0.
func respawn() -> void:
	global_transform = _start_transform
	_head.rotation = _start_head_rotation
	# Tới nơi ngay, không lướt qua cả khu nhà.
	_from = global_position
	_head.position = _head_rest
	velocity = Vector3.ZERO
	respawned.emit()


## Không nhân delta: quãng chuột đi đã không phụ thuộc số khung hình.
func _look(motion: Vector2) -> void:
	rotation.y -= motion.x * mouse_sensitivity
	var up := motion.y if invert_y else -motion.y
	_head.rotation.x = clampf(
			_head.rotation.x + up * mouse_sensitivity, -MAX_PITCH, MAX_PITCH)
