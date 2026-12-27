class_name Player
extends CharacterBody3D
## Người chơi góc nhìn thứ nhất: đi, nhìn quanh, đèn pin.
## Gốc thân ở dưới chân. Chế độ chuột do cảnh chính quản lý.

## Vừa được đưa tới chỗ đứng mới.
signal respawned

const WALK_SPEED := 2.2
const RUN_SPEED := 3.8
const CROUCH_SPEED := 1.1
const CROUCH_SECONDS := 0.15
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
var seated := false
var _seat_eye: Vector3
var _standing: Transform3D
var _standing_head: Vector3
var _crouch := 0.0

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
	if seated and (event.is_action_pressed("move_left") or event.is_action_pressed("move_right") \
			or event.is_action_pressed("move_forward") or event.is_action_pressed("move_back")):
		place(_standing, _standing_head)
	elif event.is_action_pressed("flashlight"):
		_flashlight.visible = not _flashlight.visible
	elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_look(event.screen_relative)


static func speed(crouching: bool, running: bool) -> float:
	if crouching:
		return CROUCH_SPEED
	return RUN_SPEED if running else WALK_SPEED


## Thân chỉ đi 60 lần mỗi giây: màn hình nhanh hơn thì đầu phải lướt giữa hai chỗ đứng gần nhất, không thì
## hình giật khi đi. Chỉ dời chỗ, hướng nhìn vẫn theo chuột ngay. Không đặt `global_position`: nó tính lại cả hướng của đầu.
func _process(delta: float) -> void:
	if seated:
		return
	_advance_crouch(delta)
	var behind := (_from - global_position) * (1.0 - Engine.get_physics_interpolation_fraction())
	_head.position = _eye() + global_basis.inverse() * behind


func _advance_crouch(delta: float) -> void:
	if input_enabled:
		var target := 1.0 if Input.is_action_pressed("crouch") else 0.0
		_crouch = move_toward(_crouch, target, delta / CROUCH_SECONDS)


func _eye() -> Vector3:
	return _head_rest + Vector3.DOWN * 0.7 * smoothstep(0.0, 1.0, _crouch)


func _physics_process(delta: float) -> void:
	if seated:
		return
	_from = global_position
	if not is_on_floor():
		velocity += get_gravity() * delta

	var move := Vector3.ZERO
	if input_enabled:
		var axes := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
		var pace := speed(Input.is_action_pressed("crouch"), Input.is_action_pressed("run"))
		move = global_transform.basis * Vector3(axes.x, 0.0, axes.y) * pace
	velocity.x = move.x
	velocity.z = move.z

	move_and_slide()

	if global_position.y < FALL_LIMIT:
		respawn()


## Giữ thân ở chỗ an toàn. Chỉ dời mắt tới ghế, nhìn theo +Z của ghế.
func rest(chair: Transform3D) -> void:
	_standing = global_transform
	_standing_head = _head.rotation
	seated = true
	velocity = Vector3.ZERO
	_seat_eye = chair * Vector3(0, 1.12, -0.08)
	global_basis = chair.basis.rotated(Vector3.UP, PI)
	_head.rotation = Vector3.ZERO
	_head.position = to_local(_seat_eye)


## Về chỗ đứng và hướng nhìn lúc _ready, vận tốc bằng 0.
func respawn() -> void:
	_crouch = 0.0
	place(_start_transform, _start_head_rotation)


## Cùng buồng đổi tầng, giữ cả đoạn nội suy của đầu.
func travel(height: float) -> void:
	global_position.y += height
	_from.y += height
	reset_physics_interpolation()


func place(at: Transform3D, head_rotation := Vector3.ZERO) -> void:
	seated = false
	global_transform = at
	_head.rotation = head_rotation
	# Tới nơi ngay, không lướt qua cả khu nhà.
	_from = global_position
	_head.position = _eye()
	velocity = Vector3.ZERO
	respawned.emit()


## Không nhân delta: quãng chuột đi đã không phụ thuộc số khung hình.
func _look(motion: Vector2) -> void:
	rotation.y -= motion.x * mouse_sensitivity
	if seated:
		_head.position = to_local(_seat_eye)
	var up := motion.y if invert_y else -motion.y
	_head.rotation.x = clampf(
			_head.rotation.x + up * mouse_sensitivity, -MAX_PITCH, MAX_PITCH)
