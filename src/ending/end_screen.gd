class_name EndScreen
extends Control
## Màn hình cuối: tên game, số sai lệch đã tìm được, chơi ca mới hoặc thoát.

signal new_run
signal quit

const FADE_SECONDS := 1.5

var _fade: Tween

@onready var _count: Label = $Cot/DemSaiLech
@onready var _notice: Label = $Cot/LoiBao
@onready var _new_button: Button = $Cot/Nut/CaMoi
@onready var _quit_button: Button = $Cot/Nut/Thoat


func _ready() -> void:
	visible = false
	_new_button.pressed.connect(new_run.emit)
	_quit_button.pressed.connect(quit.emit)


## `notice` là lời báo về file lưu, thường là rỗng.
func open(found: int, notice := "") -> void:
	_count.text = count_text(found)
	_notice.text = notice
	_notice.visible = notice != ""
	visible = true
	modulate.a = 0.0
	if _fade:
		_fade.kill()
	_fade = create_tween()
	_fade.tween_property(self, "modulate:a", 1.0, FADE_SECONDS)
	_new_button.grab_focus()


func close() -> void:
	visible = false


static func count_text(found: int) -> String:
	return "Đã tìm được %d trên %d sai lệch" % [found, RunState.TOTAL]
