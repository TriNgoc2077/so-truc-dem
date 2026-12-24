extends Node3D
## Cảnh chính: giữ chuột khi chơi, hoặc chạy bài đo khi có `-- --bench`.

var _bench_mode := false

@onready var _player: Player = $Player
@onready var _bench: Bench = $Bench


func _ready() -> void:
	_bench_mode = OS.get_cmdline_user_args().has("--bench")
	if _bench_mode:
		_player.input_enabled = false
		var flashlight: SpotLight3D = $Player/Head/Flashlight
		_bench.start(flashlight)
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


## Esc nhả chuột, bấm chuột trái thì giữ lại.
func _unhandled_input(event: InputEvent) -> void:
	if _bench_mode:
		return
	if event.is_action_pressed("ui_cancel"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseButton and event.pressed \
			and event.button_index == MOUSE_BUTTON_LEFT \
			and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
