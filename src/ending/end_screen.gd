class_name EndScreen
extends Control
## Màn hình cuối: tên game, số sai lệch đã tìm được, chơi ca mới, tùy chọn hoặc thoát.

signal new_run
signal quit
## Mở trang tùy chọn; cảnh chính lo.
signal settings

const FADE_SECONDS := 1.5

var _fade: Tween

@onready var _count: Label = $Cot/DemSaiLech
@onready var _notice: Label = $Cot/LoiBao
@onready var _new_button: Button = $Cot/Nut/CaMoi
@onready var _settings_button: Button = $Cot/Nut/TuyChon
@onready var _quit_button: Button = $Cot/Nut/Thoat


func _ready() -> void:
	visible = false
	_new_button.pressed.connect(new_run.emit)
	_settings_button.pressed.connect(settings.emit)
	_quit_button.pressed.connect(quit.emit)


## `notice` là lời báo về file lưu, thường là rỗng. Hiện rõ hẳn rồi các nút mới bấm được: phím hay chuột
## bấm dở từ lúc đang chơi không được mở ca mới hay thoát.
func open(found: int, notice := "") -> void:
	_count.text = count_text(found)
	_notice.text = notice
	_notice.visible = notice != ""
	_new_button.disabled = true
	_settings_button.disabled = true
	_quit_button.disabled = true
	visible = true
	$Cot.modulate.a = 0.0
	if _fade:
		_fade.kill()
	_fade = create_tween()
	_fade.tween_property($Cot, "modulate:a", 1.0, FADE_SECONDS)
	_fade.tween_callback(_allow_buttons)


func _allow_buttons() -> void:
	_new_button.disabled = false
	_settings_button.disabled = false
	_quit_button.disabled = false
	_new_button.grab_focus()


func close() -> void:
	visible = false


## Từ trang tùy chọn trở lại: hiện ngay, không mờ dần.
func return_from_settings() -> void:
	visible = true
	_settings_button.grab_focus()


static func count_text(found: int) -> String:
	return "Đã tìm được %d trên %d sai lệch" % [found, RunState.TOTAL]


func set_result(kind: StringName) -> void:
	var won := kind == EndingProgress.LEAVE
	$Cot/KetQua.text = "BẠN ĐÃ THẮNG" if won else "BẠN ĐÃ THUA"
	$Cot/KetQua.modulate = Color("#ffca68") if won else Color("#bb3636")
	if won:
		$Cot/LoiKet.text = "Bạn mang cuốn sổ ra khỏi cổng. Trong đó có tên Toàn, bà Tư, Na và Bảy. Còn người nhớ thì khu nhà không giữ họ được nữa."
	else:
		$Cot/LoiKet.text = "Tờ cáo phó đã có tên. Sáng mai sẽ không ai nhớ khu nhà từng có một người trực đêm như bạn. Tối mai, có người mới tới nhận ca."
