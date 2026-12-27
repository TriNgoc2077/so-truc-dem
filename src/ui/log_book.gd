class_name LogBook
extends Control
## Sổ trực: ảnh đã chụp, ảnh lúc bình thường, album, xác nhận chốt sổ và trang kết quả.
## Chỉ lo giao diện; chuột, điều khiển và chuyển đêm do cảnh chính lo, kể cả
## phím Tab và Esc.

## Người chơi đã xác nhận chốt sổ.
signal submitted
signal closed
signal marked
signal reread(paper: Dictionary)

enum Page {PHOTOS, NORMAL, NOTE, ALBUM, PAPERS}

const VERDICT_TEXT := {
	PhotoRecord.Verdict.PENDING: "Chưa phân loại",
	PhotoRecord.Verdict.REPORT: "Sai lệch",
	PhotoRecord.Verdict.ALBUM: "Album",
}
const THUMB_SIZE := Vector2(320.0, 180.0)
const NEXT_NIGHT := "Đêm tiếp theo"

var _log: NightLog
var _can_submit := false
var _news := ""
## Đã hết các ca: chỉ còn đọc lại ghi chú, ảnh lúc bình thường và album.
var finished := false
## id ảnh -> ImageTexture, chỉ giữ trong lúc sổ đang mở.
var _textures := {}
## id ảnh -> {"card": Control, "thumb": Button, "status": Label}
var _cards := {}
var _selected := 0
## Khu đang mở: trang ảnh lúc bình thường chỉ hiện ảnh của các khu này.
var _open_areas: Array[StringName] = []
## Mỗi mục ứng với một mục của ReferencePhotos.LIST: {"box": Control, "area": StringName}
var _references: Array[Dictionary] = []
var _zoomed := false
## Chỗ đang cuộn tới trước khi phóng to một ảnh.
var _reference_scroll := 0

@onready var _tabs: Control = $Trang/Cot/DauTrang/CacTrang
@onready var _photos_tab: Button = $Trang/Cot/DauTrang/CacTrang/TabAnh
@onready var _normal_tab: Button = $Trang/Cot/DauTrang/CacTrang/TabThuong
@onready var _note_tab: Button = $Trang/Cot/DauTrang/CacTrang/TabGhiChu
@onready var _paper_tab: Button = $Trang/Cot/DauTrang/CacTrang/TabGiay
@onready var _papers: Control = $Trang/Cot/TrangGiay
@onready var _list: GridContainer = $Trang/Cot/TrangGiay/DanhSach
@onready var _album_tab: Button = $Trang/Cot/DauTrang/CacTrang/TabAlbum
@onready var _album: AlbumPage = $Trang/Cot/TrangAlbum
@onready var _clock: Label = $Trang/Cot/DauTrang/DongHo
@onready var _note_page: Control = $Trang/Cot/TrangGhiChu
@onready var _note_label: Label = $Trang/Cot/TrangGhiChu/NoiDung
@onready var _aside_label: Label = $Trang/Cot/TrangGhiChu/LoiThem
@onready var _close_button: Button = $Trang/Cot/DauTrang/Dong
@onready var _photos_page: Control = $Trang/Cot/TrangAnh
@onready var _empty: Label = $Trang/Cot/TrangAnh/Trai/Trong
@onready var _scroll: ScrollContainer = $Trang/Cot/TrangAnh/Trai/Cuon
@onready var _grid: GridContainer = $Trang/Cot/TrangAnh/Trai/Cuon/Luoi
@onready var _big: TextureRect = $Trang/Cot/TrangAnh/Phai/AnhLon
@onready var _big_status: Label = $Trang/Cot/TrangAnh/Phai/TrangThai
@onready var _normal_page: ScrollContainer = $Trang/Cot/TrangThuong
@onready var _normal_grid: GridContainer = $Trang/Cot/TrangThuong/Luoi
@onready var _footer: Control = $Trang/Cot/ChanTrang
@onready var _note: Label = $Trang/Cot/ChanTrang/GhiChu
@onready var _submit_button: Button = $Trang/Cot/ChanTrang/ChotSo
@onready var _confirm_panel: Control = $Trang/Cot/XacNhan
@onready var _confirm_label: Label = $Trang/Cot/XacNhan/CauHoi
@onready var _confirm_button: Button = $Trang/Cot/XacNhan/Nut/Chot
@onready var _back_button: Button = $Trang/Cot/XacNhan/Nut/XemLai
@onready var _result_page: Control = $Trang/Cot/TrangKetQua
@onready var _result_label: Label = $Trang/Cot/TrangKetQua/TomTat
@onready var _wrong_grid: Control = $Trang/Cot/TrangKetQua/CuonSai/AnhSai
@onready var _next_button: Button = $Trang/Cot/TrangKetQua/DemTiep


func _ready() -> void:
	visible = false
	_photos_tab.pressed.connect(_show_page.bind(Page.PHOTOS))
	_normal_tab.pressed.connect(_show_page.bind(Page.NORMAL))
	_note_tab.pressed.connect(_show_page.bind(Page.NOTE))
	_paper_tab.pressed.connect(_show_page.bind(Page.PAPERS))
	_album_tab.pressed.connect(_show_page.bind(Page.ALBUM))
	_close_button.pressed.connect(close)
	_submit_button.pressed.connect(_ask_confirm)
	_confirm_button.pressed.connect(submitted.emit)
	_back_button.pressed.connect(_show_page.bind(Page.PHOTOS))
	_next_button.pressed.connect(close)
	_build_reference_page()
	_zoom_reference(null)


## Gọi đầu mỗi đêm. Khu mới mở thì ảnh của nó hiện thêm.
func set_open_areas(areas: Array[StringName]) -> void:
	_open_areas = areas
	_zoom_reference(null)


## `can_submit` chỉ true khi mở tại bàn trực. `news` là dòng tin của đêm nay, có thể rỗng.
## `note` là ghi chú nhận ca, `aside` là lời ghi thêm dưới nó (có thể rỗng), `clock` là giờ lúc
## mở; `on_note` thì mở ngay trang ghi chú.
func open(night_log: NightLog, can_submit: bool, news := "", note := "", clock := "",
		on_note := false, aside := "") -> void:
	_log = night_log
	_can_submit = can_submit
	_news = news
	_note_label.text = note
	_aside_label.text = aside
	_aside_label.visible = aside != ""
	_clock.text = clock
	visible = true
	_tabs.visible = true
	_close_button.visible = true
	_result_page.visible = false
	_build_cards()
	_show_page(Page.NOTE if on_note or finished else Page.PHOTOS)
	# Cuộn tới ảnh đang chọn sau khi các thẻ đã được xếp chỗ. Việc xếp chạy lúc xả
	# hàng đợi hoãn, mà process_frame phát TRƯỚC lần xả đó trong cùng khung: chỉ lần
	# phát thứ hai mới chắc chắn nằm sau một lần xả.
	await get_tree().process_frame
	await get_tree().process_frame
	if visible and _cards.has(_selected):
		_scroll.ensure_control_visible(_cards[_selected]["card"])


## Gọi lúc sổ đã đóng thì không làm gì.
func close() -> void:
	if not visible:
		return
	visible = false
	_clear_cards()
	_clear_children(_wrong_grid)
	_album.release()
	# Không giữ sổ của đêm đã qua (cùng ảnh của nó); `open` đưa sổ vào lại.
	_log = null
	closed.emit()


## Gọi sau `open`: ảnh báo nhầm lấy từ sổ đã mở. `notice` là lời báo lỗi ghi file, nếu có.
## `next_text` là chữ trên nút đi tiếp.
func show_result(result: NightResult, db: AnomalyDB, notice := "",
		next_text := NEXT_NIGHT) -> void:
	_clear_cards()
	_clear_children(_wrong_grid)
	_tabs.visible = false
	_close_button.visible = false
	_photos_page.visible = false
	_normal_page.visible = false
	_note_page.visible = false
	_papers.hide()
	_album.release()
	_footer.visible = false
	_confirm_panel.visible = false
	_result_page.visible = true
	_result_label.text = result_text(result, db)
	if notice != "":
		_result_label.text += "\n\n" + notice
	for photo in _log.photos:
		if photo.id in result.wrong_photo_ids:
			_wrong_grid.add_child(_picture(_texture_of(photo)))
	_next_button.text = next_text
	_next_button.grab_focus()


static func footer_text(can_submit: bool, news: String, over := false) -> String:
	var lines: Array[String] = []
	if news != "":
		lines.append(news)
	if not can_submit and not over:
		lines.append("Về bàn trực để chốt sổ")
	return "\n".join(lines)


## "" nếu đêm nay không mở thêm khu nào.
static func opening_text(areas: Array[String]) -> String:
	return "" if areas.is_empty() else "Đêm nay mở thêm: " + ", ".join(areas)


static func confirm_text(photos: Array[PhotoRecord]) -> String:
	if photos.is_empty():
		return "Chưa có ảnh nào. Chốt sổ trống?"
	var report := 0
	var pending := 0
	for photo in photos:
		if photo.verdict == PhotoRecord.Verdict.REPORT:
			report += 1
		elif photo.verdict == PhotoRecord.Verdict.PENDING:
			pending += 1
	return "Báo %d ảnh sai lệch. %d ảnh chưa phân loại sẽ không được tính. Chốt sổ?" % [report, pending]


## Đêm không có sai lệch nào (ca làm quen) thì `found` và `missed` đều rỗng.
static func result_text(result: NightResult, db: AnomalyDB) -> String:
	var lines: Array[String] = []
	if result.found.is_empty() and result.missed.is_empty():
		lines.append("Đêm nay không có gì sai lệch.")
	else:
		lines.append("Tìm thấy %d sai lệch%s" % [result.found.size(), _names(result.found, db)])
		if result.missed.is_empty():
			lines.append("Không bỏ sót gì.")
		else:
			lines.append("Bỏ sót%s" % _names(result.missed, db))
	if result.wrong_photo_ids.is_empty():
		lines.append("Không có ảnh báo nhầm.")
	else:
		lines.append("Ảnh báo nhầm: %d" % result.wrong_photo_ids.size())
	return "\n\n".join(lines)


static func _names(ids: Array[StringName], db: AnomalyDB) -> String:
	if ids.is_empty():
		return "."
	var text := ":"
	for id in ids:
		text += "\n  - " + db.name_of(id)
	return text


func _show_page(page: Page) -> void:
	_photos_page.visible = page == Page.PHOTOS
	_normal_page.visible = page == Page.NORMAL
	_note_page.visible = page == Page.NOTE
	_papers.visible = page == Page.PAPERS
	_footer.visible = true
	_confirm_panel.visible = false
	_tabs.visible = true
	_photos_tab.visible = not finished
	_submit_button.visible = _can_submit
	_zoom_reference(null)
	if page == Page.ALBUM:
		_album.show_album()
	else:
		_album.release()
	_note.text = footer_text(_can_submit, _news, finished)
	if page == Page.NORMAL:
		_normal_tab.grab_focus()
	elif page == Page.NOTE:
		_note_tab.grab_focus()
	elif page == Page.ALBUM:
		_album_tab.grab_focus()
	elif page == Page.PAPERS:
		_paper_tab.grab_focus()
	elif _cards.has(_selected):
		_cards[_selected]["thumb"].grab_focus()
	else:
		_photos_tab.grab_focus()


func _ask_confirm() -> void:
	_photos_page.visible = false
	_normal_page.visible = false
	_note_page.visible = false
	_papers.hide()
	_album.release()
	_footer.visible = false
	_tabs.visible = false
	_confirm_panel.visible = true
	_confirm_label.text = confirm_text(_log.photos)
	_back_button.grab_focus()


func _build_cards() -> void:
	_clear_cards()
	for photo in _log.photos:
		_add_card(photo)
	_refresh_empty()
	if not _log.photos.is_empty():
		_select(_log.photos.back().id)


func _add_card(photo: PhotoRecord) -> void:
	var card := VBoxContainer.new()

	var thumb := Button.new()
	thumb.custom_minimum_size = THUMB_SIZE
	thumb.icon = _texture_of(photo)
	thumb.expand_icon = true
	thumb.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	thumb.pressed.connect(_select.bind(photo.id))
	thumb.focus_entered.connect(_select.bind(photo.id))
	card.add_child(thumb)

	var status := Label.new()
	status.text = VERDICT_TEXT[photo.verdict]
	status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	card.add_child(status)

	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	_add_button(row, "Sai lệch", _set_verdict.bind(photo.id, PhotoRecord.Verdict.REPORT))
	_add_button(row, "Album", _set_verdict.bind(photo.id, PhotoRecord.Verdict.ALBUM))
	_add_button(row, "Bỏ", _remove.bind(photo.id))
	card.add_child(row)

	_grid.add_child(card)
	_cards[photo.id] = {"card": card, "thumb": thumb, "status": status}


func _add_button(row: Control, text: String, action: Callable) -> void:
	var button := Button.new()
	button.text = text
	button.pressed.connect(action)
	row.add_child(button)


func _select(photo_id: int) -> void:
	_selected = photo_id
	for photo in _log.photos:
		if photo.id == photo_id:
			_big.texture = _texture_of(photo)
			_big_status.text = VERDICT_TEXT[photo.verdict]
			return


func _set_verdict(photo_id: int, verdict: PhotoRecord.Verdict) -> void:
	_log.set_verdict(photo_id, verdict)
	marked.emit()
	_cards[photo_id]["status"].text = VERDICT_TEXT[verdict]
	_select(photo_id)


func _remove(photo_id: int) -> void:
	var index := _cards.keys().find(photo_id)
	_log.remove_photo(photo_id)
	var card: Control = _cards[photo_id]["card"]
	_grid.remove_child(card)
	card.queue_free()
	_cards.erase(photo_id)
	_textures.erase(photo_id)
	_refresh_empty()
	# Nút vừa bấm mất theo thẻ: chuyển tiêu điểm sang ảnh bên cạnh.
	if _cards.is_empty():
		_selected = 0
		_big.texture = null
		_big_status.text = ""
		_photos_tab.grab_focus()
	else:
		var neighbor: int = _cards.keys()[mini(index, _cards.size() - 1)]
		_cards[neighbor]["thumb"].grab_focus()
		_select(neighbor)


func _refresh_empty() -> void:
	_empty.visible = _log.photos.is_empty()
	_scroll.visible = not _log.photos.is_empty()


func _clear_cards() -> void:
	_clear_children(_grid)
	_cards.clear()
	_textures.clear()
	_selected = 0
	_big.texture = null
	_big_status.text = ""


func _clear_children(parent: Node) -> void:
	for child in parent.get_children():
		parent.remove_child(child)
		child.queue_free()


# null nếu ảnh không có hình.
func _texture_of(photo: PhotoRecord) -> ImageTexture:
	if photo.image == null:
		return null
	if not _textures.has(photo.id):
		_textures[photo.id] = ImageTexture.create_from_image(photo.image)
	return _textures[photo.id]


func _picture(texture: Texture2D) -> TextureRect:
	var picture := TextureRect.new()
	picture.custom_minimum_size = THUMB_SIZE
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.texture = texture
	return picture


func _build_reference_page() -> void:
	for entry in ReferencePhotos.LIST:
		var box := VBoxContainer.new()
		box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		box.size_flags_vertical = Control.SIZE_EXPAND_FILL
		var texture := ReferencePhotos.load_texture(entry["slug"])
		if texture == null:
			var missing := Label.new()
			missing.text = "Chưa có ảnh khu này"
			missing.custom_minimum_size = THUMB_SIZE
			missing.size_flags_vertical = Control.SIZE_EXPAND_FILL
			missing.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			missing.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			box.add_child(missing)
		else:
			var picture := Button.new()
			picture.custom_minimum_size = THUMB_SIZE
			picture.icon = texture
			picture.expand_icon = true
			picture.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
			picture.size_flags_vertical = Control.SIZE_EXPAND_FILL
			picture.pressed.connect(_toggle_reference.bind(box))
			box.add_child(picture)
		var caption := Label.new()
		caption.text = entry["caption"]
		caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		box.add_child(caption)
		_normal_grid.add_child(box)
		_references.append({"box": box, "area": entry["area"]})


# Bấm ảnh đối chiếu để xem to cả trang, bấm lần nữa để trở lại đúng chỗ đang cuộn.
func _toggle_reference(box: Control) -> void:
	if _zoomed:
		_zoom_reference(null)
		# Lưới dài ra ở lần xếp chỗ sau, trước đó thì cuộn không tới (xem `open`).
		await get_tree().process_frame
		await get_tree().process_frame
		if not _zoomed:
			_normal_page.scroll_vertical = _reference_scroll
	else:
		_reference_scroll = _normal_page.scroll_vertical
		_zoom_reference(box)


## null: hiện lại mọi ảnh của các khu đang mở.
func _zoom_reference(only: Control) -> void:
	_zoomed = only != null
	var shown := 0
	for entry in _references:
		var box: Control = entry["box"]
		box.visible = box == only if _zoomed else entry["area"] in _open_areas
		shown += int(box.visible)
	# GridContainer vẫn chia chỗ cho cột trống, nên phải đổi cả số cột.
	_normal_grid.columns = reference_columns(shown)


## Bốn ảnh trở xuống thì vừa một trang hai cột; nhiều hơn thì ba cột và cuộn.
static func reference_columns(count: int) -> int:
	return 1 if count <= 1 else 2 if count <= 4 else 3


func set_papers(all: Array, read_ids: Array) -> void:
	_clear_children(_list)
	for paper: Dictionary in all:
		if paper.id in read_ids:
			var button := Button.new()
			button.text = paper.title
			button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			button.pressed.connect(reread.emit.bind(paper))
			_list.add_child(button)
	$Trang/Cot/TrangGiay/Dem.text = "Đã tìm được %d trên %d tờ" % [_list.get_child_count(), all.size()]
