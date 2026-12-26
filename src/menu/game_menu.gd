class_name GameMenu
extends Control
## Menu lúc mở game và lúc bấm Esc: chơi tiếp, ca mới, tùy chọn, thoát.
## Chỉ lo giao diện; phím Esc, chuột, lượt chơi và file lưu do cảnh chính lo.

## Vào chơi, hoặc quay lại chỗ đang chơi.
signal resumed
## Người chơi đã xác nhận nếu có lượt cũ.
signal new_run
signal quit
## Rời trang tùy chọn đã mở thẳng từ màn hình cuối.
signal settings_closed

enum Page {MAIN, CONFIRM, SETTINGS, GUIDE}

const CONTINUE := "Chơi tiếp"
## Phím thường dùng.
const HELP := "Giữ chuột phải: giơ điện thoại. Chuột trái: chụp.\nF: đèn pin. Shift: chạy. Ctrl: ngồi. Tab: sổ trực.\nĐứng gần mà chụp, đừng để bị che."

## Đang là menu lúc mở game: chưa vào lượt nào.
var at_start := false

var _page := Page.MAIN
## Chỉ mở trang tùy chọn: rời trang là đóng menu.
var _only_settings := false
## Lượt đang chơi hoặc đang lưu; null nếu chưa có.
var _run: RunState
var _saving := true

@onready var _main: Control = $Trang/Cot/Chinh
@onready var _notice: Label = $Trang/Cot/Chinh/LoiBao
@onready var _continue_button: Button = $Trang/Cot/Chinh/ChoiTiep
@onready var _new_button: Button = $Trang/Cot/Chinh/CaMoi
@onready var _settings_button: Button = $Trang/Cot/Chinh/TuyChon
@onready var _quit_button: Button = $Trang/Cot/Chinh/Thoat
@onready var _help: Label = $Trang/Cot/Chinh/HuongDan
@onready var _guide_button: Button = $Trang/Cot/Chinh/CachChoi
@onready var _guide: Control = $Trang/Cot/TrangHuongDan
@onready var _back: Button = $Trang/Cot/TrangHuongDan/QuayLai
@onready var _confirm: Control = $Trang/Cot/XacNhan
@onready var _question: Label = $Trang/Cot/XacNhan/CauHoi
@onready var _confirm_button: Button = $Trang/Cot/XacNhan/Nut/BatDau
@onready var _cancel_button: Button = $Trang/Cot/XacNhan/Nut/QuayLai
@onready var _settings: SettingsPage = $Trang/Cot/TrangTuyChon


func _ready() -> void:
	visible = false
	_help.text = HELP
	_continue_button.pressed.connect(_resume)
	_guide_button.pressed.connect(_show_page.bind(Page.GUIDE))
	_back.pressed.connect(back)
	_new_button.pressed.connect(_ask_new_run)
	_settings_button.pressed.connect(_show_page.bind(Page.SETTINGS))
	_quit_button.pressed.connect(quit.emit)
	_confirm_button.pressed.connect(_start_new_run)
	_cancel_button.pressed.connect(back)
	_settings.back_pressed.connect(back)


## Đọc file tùy chọn và áp dụng ngay.
func setup(target: SettingsApply) -> void:
	_settings.setup(GameSettings.load_file(), target)


## Lúc mở game. `run` là lượt trong file lưu, null nếu không có lượt nào dùng được. `notice` là
## lời báo về file lưu. `saving` là false nếu lần chơi này không ghi file lưu.
func open_start(run: RunState, notice: String, saving: bool) -> void:
	at_start = true
	_open(run, notice, saving)


## Lúc đang chơi. `notice` là điều cần biết trước khi thoát.
func open_pause(run: RunState, notice: String, saving: bool) -> void:
	at_start = false
	_open(run, notice, saving)


## Mở thẳng trang tùy chọn, cho màn hình cuối.
func open_settings() -> void:
	_only_settings = true
	visible = true
	_show_page(Page.SETTINGS)


## Phím Esc: lùi một trang; ở trang đầu thì quay lại chơi, còn lúc mở game thì không làm gì.
func back() -> void:
	match _page:
		Page.GUIDE:
			_show_page(Page.MAIN)
			_guide_button.grab_focus()
		Page.CONFIRM:
			_show_page(Page.MAIN)
			_new_button.grab_focus()
		Page.SETTINGS:
			_settings.save()
			if _only_settings:
				_only_settings = false
				visible = false
				settings_closed.emit()
				return
			_show_page(Page.MAIN)
			_settings_button.grab_focus()
		_:
			if not at_start:
				_resume()


## Lượt này đang ở đâu.
static func place_text(run: RunState) -> String:
	if run.is_over():
		return "Sau đêm cuối"
	return "Ca làm quen" if run.night == 0 else "Đêm %d" % run.night


static func continue_text(run: RunState) -> String:
	return "%s (%s)" % [CONTINUE, place_text(run)]


## `saving` là false thì ca mới không đè lên file lưu nào. `playing`: đang giữa ca, ảnh của ca này chưa vào album.
static func question_text(run: RunState, saving: bool, playing := false) -> String:
	return _question_about_run(run, saving) + (" Ảnh chụp trong ca này sẽ mất." if playing else "")


static func _question_about_run(run: RunState, saving: bool) -> String:
	if not saving:
		return "Bắt đầu ca mới? Lượt đang chơi (%s) sẽ bỏ dở. File lưu vẫn được giữ nguyên, ca mới sẽ không được lưu." \
				% place_text(run)
	return "Bắt đầu ca mới từ ca làm quen? Lượt đang chơi (%s) sẽ bị thay và không chơi tiếp được nữa. Ảnh trong album vẫn còn." \
			% place_text(run)


func _open(run: RunState, notice: String, saving: bool) -> void:
	_run = run
	_saving = saving
	_notice.text = notice
	_notice.visible = notice != ""
	# Sau đêm cuối thì điện thoại đã cất.
	_help.visible = run == null or not run.is_over()
	_continue_button.visible = run != null
	if run != null:
		_continue_button.text = continue_text(run)
	visible = true
	_show_page(Page.MAIN)


func _show_page(page: Page) -> void:
	_page = page
	_main.visible = page == Page.MAIN
	_confirm.visible = page == Page.CONFIRM
	_settings.visible = page == Page.SETTINGS
	_guide.visible = page == Page.GUIDE
	match page:
		Page.GUIDE:
			_back.grab_focus()
		Page.MAIN:
			(_continue_button if _run != null else _new_button).grab_focus()
		Page.CONFIRM:
			_cancel_button.grab_focus()
		Page.SETTINGS:
			_settings.focus_first()


func _resume() -> void:
	visible = false
	resumed.emit()


func _ask_new_run() -> void:
	if _run == null:
		_start_new_run()
		return
	_question.text = question_text(_run, _saving, not at_start and not _run.is_over())
	_show_page(Page.CONFIRM)


func _start_new_run() -> void:
	visible = false
	new_run.emit()
