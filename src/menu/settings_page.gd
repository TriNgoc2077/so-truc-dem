class_name SettingsPage
extends VBoxContainer
## Trang tùy chọn: mỗi mục của GameSettings.ITEMS một dòng, hai nút giảm và tăng. Đổi là áp dụng
## ngay; ghi file khi rời trang hoặc khi game đóng.

signal back_pressed

const BUTTON_WIDTH := 64.0
const VALUE_WIDTH := 220.0

var _settings: GameSettings
var _target: SettingsApply
## Mã mục -> Label chữ giá trị.
var _values := {}
var _first: Button
var _changed := false

@onready var _list: VBoxContainer = $Cuon/Danh
@onready var _reset_button: Button = $Nut/MacDinh
@onready var _back_button: Button = $Nut/QuayLai


func _ready() -> void:
	_reset_button.pressed.connect(_reset)
	_back_button.pressed.connect(back_pressed.emit)
	for key: StringName in GameSettings.ITEMS:
		_add_row(key)


# Thoát game khi đang mở trang này, kể cả Alt+F4.
func _exit_tree() -> void:
	save()


func setup(settings: GameSettings, target: SettingsApply) -> void:
	_settings = settings
	_target = target
	_target.apply(_settings)
	_show_values()


func focus_first() -> void:
	_first.grab_focus()


## Chưa đổi gì thì không ghi.
func save() -> void:
	if not _changed:
		return
	_changed = false
	var error := _settings.save_file()
	if error != OK:
		push_warning("Không ghi được file tùy chọn: %s" % error_string(error))


func _add_row(key: StringName) -> void:
	var row := HBoxContainer.new()
	_list.add_child(row)
	var label := Label.new()
	label.text = GameSettings.ITEMS[key]["label"]
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(label)
	var less := _add_button(row, "-", key, -1)
	var value := Label.new()
	value.custom_minimum_size.x = VALUE_WIDTH
	value.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	row.add_child(value)
	_values[key] = value
	_add_button(row, "+", key, 1)
	if _first == null:
		_first = less


func _add_button(row: Control, text: String, key: StringName, direction: int) -> Button:
	var button := Button.new()
	button.text = text
	button.custom_minimum_size.x = BUTTON_WIDTH
	button.pressed.connect(_step.bind(key, direction))
	row.add_child(button)
	return button


func _step(key: StringName, direction: int) -> void:
	_settings.step(key, direction)
	_on_changed()


func _reset() -> void:
	_settings.reset()
	_on_changed()


func _on_changed() -> void:
	_changed = true
	_target.apply(_settings)
	_show_values()


func _show_values() -> void:
	for key: StringName in _values:
		_values[key].text = _settings.text(key)
