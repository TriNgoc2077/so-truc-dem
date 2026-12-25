class_name AlbumPage
extends VBoxContainer
## Trang "Album" trong sổ trực: ảnh đã cất từ các đêm, xem theo từng trang.
##
## Ảnh chỉ được nạp khi trang đang hiện: mỗi khung hình một ảnh nhỏ, cộng một ảnh lớn đang xem.
## `release()` thả hết.

const PAGE_SIZE := 12
const THUMB_SIZE := Vector2i(240, 135)

var _paths: Array[String] = []
var _views := Viewpoints.load_file()
var _page := 0
## Tăng mỗi lần đổi trang hay thả ảnh, để lượt nạp dở dang tự bỏ.
var _load := 0

@onready var _empty: Label = $Trong
@onready var _body: Control = $Than
@onready var _grid: GridContainer = $Than/Luoi
@onready var _big: TextureRect = $Than/Phai/AnhLon
@onready var _caption: Label = $Than/Phai/ChuThich
@onready var _pager: Control = $Chuyen
@onready var _previous: Button = $Chuyen/Truoc
@onready var _position: Label = $Chuyen/ViTri
@onready var _next: Button = $Chuyen/Sau


func _ready() -> void:
	_previous.pressed.connect(_turn.bind(-1))
	_next.pressed.connect(_turn.bind(1))


## Đọc lại thư mục và hiện trang đầu.
func show_album(dir := AlbumFiles.DIR) -> void:
	_paths = AlbumFiles.list(dir)
	_page = 0
	visible = true
	_empty.visible = _paths.is_empty()
	_body.visible = not _paths.is_empty()
	_pager.visible = not _paths.is_empty()
	_build()


## Ẩn trang và thả mọi ảnh. Gọi nhiều lần không sao.
func release() -> void:
	visible = false
	_clear()
	_paths.clear()


static func page_count(photos: int) -> int:
	return maxi(1, ceili(float(photos) / PAGE_SIZE))


static func caption_text(night: int, number: int, view_name := "") -> String:
	var shift := "Ca làm quen" if night == 0 else "Đêm %d" % night
	var text := "%s, tấm %d" % [shift, number]
	return text if view_name == "" else text + "\n" + view_name


func _turn(step: int) -> void:
	_page = clampi(_page + step, 0, page_count(_paths.size()) - 1)
	_build()
	# Nút vừa bấm có thể đã tắt ở trang đầu hoặc cuối: đưa tiêu điểm sang nút còn lại.
	var used := _previous if step < 0 else _next
	var other := _next if step < 0 else _previous
	(other if used.disabled else used).grab_focus()


func _build() -> void:
	_clear()
	_position.text = "Trang %d/%d · %d/%d ảnh" % [_page + 1, page_count(_paths.size()),
			_paths.size(), AlbumFiles.MAX_PHOTOS]
	_previous.disabled = _page == 0
	_next.disabled = _page >= page_count(_paths.size()) - 1
	var shown: Array[String] = _paths.slice(_page * PAGE_SIZE, (_page + 1) * PAGE_SIZE)
	var buttons: Array[Button] = []
	for path in shown:
		var button := Button.new()
		button.custom_minimum_size = Vector2(THUMB_SIZE)
		button.expand_icon = true
		button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		button.pressed.connect(_select.bind(path))
		button.focus_entered.connect(_select.bind(path))
		_grid.add_child(button)
		buttons.append(button)
	if not shown.is_empty():
		_select(shown[0])
		_fill(shown, buttons, _load)


# Nạp ảnh nhỏ từng khung một để mở trang không khựng.
func _fill(paths: Array[String], buttons: Array[Button], load_id: int) -> void:
	for i in paths.size():
		await get_tree().process_frame
		if load_id != _load:
			return
		var image := _read(paths[i])
		if image == null:
			buttons[i].text = "Ảnh hỏng"
			continue
		image.resize(THUMB_SIZE.x, THUMB_SIZE.y)
		buttons[i].icon = ImageTexture.create_from_image(image)


func _select(path: String) -> void:
	var image := _read(path)
	_big.texture = null if image == null else ImageTexture.create_from_image(image)
	var at := AlbumFiles.parse(path)
	_caption.text = caption_text(at["night"], at["number"], _views.name_of(at["viewpoint"]))


# null nếu file không đọc được.
func _read(path: String) -> Image:
	var bytes := FileAccess.get_file_as_bytes(path)
	var image := Image.new()
	if bytes.is_empty() or image.load_jpg_from_buffer(bytes) != OK:
		return null
	return image


func _clear() -> void:
	_load += 1
	for child in _grid.get_children():
		_grid.remove_child(child)
		child.queue_free()
	_big.texture = null
	_caption.text = ""
