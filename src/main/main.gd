extends Node3D
## Cảnh chính: ghép người chơi, sổ trực và chuyển đêm; hoặc chạy công cụ khi có
## `-- --bench` hay `-- --capture-reference`.
##
## `_sync_input()` là chỗ duy nhất quyết định chế độ chuột, `input_enabled` và
## điện thoại. Đang chơi nghĩa là: không phải công cụ, sổ đóng, chuột chưa bị nhả
## (bằng Esc hoặc do cửa sổ mất tiêu điểm).

const MESSAGE_SECONDS := 3.0
## Tin lúc vào đêm dài hơn nên để lâu hơn.
const NIGHT_MESSAGE_SECONDS := 8.0
const RESUME_TEXT := "Bấm chuột trái để chơi tiếp"
const QUIT_WARNING := "Thoát giữa ca thì lần sau chơi lại từ đầu ca này, ảnh đang chụp sẽ mất."
const ALBUM_FULL_NOTICE := "Album đã đủ 200 ảnh nên ảnh mới không được cất thêm."
const ALBUM_FAILED_NOTICE := "Không ghi được ảnh vào album."
## Khu có chỗ xuất phát (phòng bảo vệ): nhận ca là đã ở đó.
const START_AREA := &"san"

var _tool_mode := false
var _released := false
var _at_desk := false
var _result_shown := false
var _db: AnomalyDB
var _placed: Array[StringName] = []
var _flow: NightFlow
## Lượt đang chơi, cũng là thứ được ghi vào file lưu: số đêm chỉ tăng lúc chốt sổ, nên giữa đêm
## đây vẫn là trạng thái đầu đêm.
var _run: RunState
## Lời báo về file lưu, nói một lần ở đầu đêm đầu tiên.
var _load_notice := ""
## Khác "" thì lần chơi này không ghi file lưu, và đây là câu giải thích.
var _save_block := ""
var _log: NightLog
var _clock: ShiftClock
var _note := ""
## Lời ghi thêm dưới ghi chú đêm nay, thường là rỗng.
var _aside := ""
## Đã mở ghi chú của đêm nay ở bàn trực.
var _note_shown := false
## Dòng "Đêm nay mở thêm: ...", hiện lúc vào đêm và ở chân sổ trực.
var _news := ""
var _message_left := 0.0

@onready var _player: Player = $Player
@onready var _phone: PhoneCamera = $Player/PhoneCamera
@onready var _bench: Bench = $Bench
@onready var _reference: CaptureReference = $ChupDoiChieu
@onready var _desk: Area3D = $KhuNha/San/BanTruc/Vung
@onready var _ui: CanvasLayer = $GiaoDien
@onready var _cull: AreaCull = $AnKhu
@onready var _encroachment: Encroachment = $DoLan
@onready var _desk_note: Label3D = $KhuNha/San/BanTruc/GhiChu/Chu
@onready var _time: Label = $GiaoDien/DongHo
@onready var _count: Label = $GiaoDien/DemAnh
@onready var _prompt: Label = $GiaoDien/GoiY
@onready var _resume_hint: Label = $GiaoDien/ChoiTiep
@onready var _message: Label = $GiaoDien/ThongBao
@onready var _book: LogBook = $GiaoDien/LogBook


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_tool_mode = args.has("--bench") or args.has("--capture-reference")
	if _tool_mode:
		get_tree().call_group("area_gate", "set_open", true)
		_ui.visible = false
		_sync_input()
		var flashlight: SpotLight3D = $Player/Head/Flashlight
		if args.has("--bench"):
			_bench.start(flashlight)
		else:
			_reference.start(flashlight)
		return
	_phone.photo_taken.connect(_on_photo_taken)
	_book.submitted.connect(_on_submitted)
	_book.closed.connect(_on_book_closed)
	_desk.body_entered.connect(_on_desk.bind(true))
	_desk.body_exited.connect(_on_desk.bind(false))
	for zone: Area3D in get_tree().get_nodes_in_group("area_zone"):
		zone.body_entered.connect(_on_area.bind(zone.name))
	_db = AnomalyDB.load_file()
	for anomaly: Anomaly in get_tree().get_nodes_in_group("anomaly"):
		_placed.append(anomaly.id)
	_resume_hint.text = RESUME_TEXT + "\n" + QUIT_WARNING
	_load_run()
	_start_night()
	_sync_input()


func _process(delta: float) -> void:
	# Chỉ bật tắt từng nhãn: lúc chụp, điện thoại ẩn cả lớp GiaoDien.
	var playing := _is_playing()
	_count.visible = playing and _phone.is_raised
	_time.visible = _count.visible
	if _count.visible:
		_count.text = "Ảnh: %d/%d" % [_log.photos.size(), NightLog.MAX_PHOTOS]
		_time.text = _clock.text()
	_prompt.visible = playing and _at_desk
	_resume_hint.visible = _released and not _book.visible
	if _message_left > 0.0:
		_message_left -= delta
		if _message_left <= 0.0:
			_message.visible = false


# Tab và Esc xử lý ở đây, trước giao diện: Tab không bị dùng để chuyển tiêu điểm,
# và một lần bấm Esc chỉ làm một việc. Đang ở trang kết quả thì cả hai phím bị nuốt
# và không làm gì: sổ đã chốt chỉ đóng bằng nút "Đêm tiếp theo".
func _input(event: InputEvent) -> void:
	if _tool_mode:
		return
	if event.is_action("log_book"):
		if event is InputEventKey and event.alt_pressed:
			return
		get_viewport().set_input_as_handled()
		if event.is_action_pressed("log_book") and not _result_shown \
				and not _phone.is_capturing():
			if _book.visible:
				_book.close()
			else:
				_open_book(_at_desk)
	elif event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		if _result_shown:
			return
		if _book.visible:
			_book.close()
		else:
			_released = true
			_sync_input()


func _unhandled_input(event: InputEvent) -> void:
	if _tool_mode or _book.visible:
		return
	if _released and event is InputEventMouseButton and event.pressed \
			and event.button_index == MOUSE_BUTTON_LEFT:
		get_viewport().set_input_as_handled()
		_released = false
		_sync_input()
	elif event.is_action_pressed("interact") and _is_playing() and _at_desk \
			and not _phone.is_capturing():
		_open_book(true)


# Mất tiêu điểm thì nhả chuột như bấm Esc: quay lại phải bấm chuột trái.
func _notification(what: int) -> void:
	# Đóng cửa sổ, kể cả Alt+F4: game tự thoát ngay sau đây nên ghi luôn tại chỗ.
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		_save_on_quit()
	if not is_node_ready():
		return
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_released = true
		_sync_input()
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_sync_input()


func _sync_input() -> void:
	var playing := _is_playing()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if playing else Input.MOUSE_MODE_VISIBLE
	_player.input_enabled = playing
	if not playing:
		_phone.set_raised(false)


func _is_playing() -> bool:
	return not (_tool_mode or _released or _book.visible)


## Chơi tiếp lượt trong file lưu; chưa có, hỏng, hoặc đã xong thì lượt mới.
func _load_run() -> void:
	var loaded := SaveFile.read()
	_load_notice = SaveFile.notice(loaded)
	if SaveFile.blocks_saving(loaded):
		_save_block = _load_notice
	var state: RunState = loaded["state"]
	if state == null or state.is_over():
		_start_new_run()
	else:
		_continue_run(state)


## Lượt mới từ ca làm quen. Chưa có kết thúc nên lượt đã xong cũng về đây.
func _start_new_run() -> void:
	_continue_run(RunState.new())


func _continue_run(state: RunState) -> void:
	_run = state
	_flow = NightFlow.new(_db, _placed, _run)


# Công cụ (--bench, --capture-reference) không có lượt nào nên không ghi gì.
func _save_on_quit() -> void:
	if _tool_mode or _run == null or _save_block != "":
		return
	var error := SaveFile.write(_run)
	if error != OK:
		push_warning("Không ghi được file lưu: %s" % error_string(error))


func _start_night() -> void:
	var ids := _flow.active_ids()
	_log = _flow.start_night()
	_clock = ShiftClock.new(START_AREA)
	var level := _run.level()
	_note = ShiftNotes.with_line(ShiftNotes.text(_flow.night), ShiftNotes.level_line(level))
	_note_shown = false
	_aside = ShiftNotes.aside(_flow.night)
	_desk_note.text = _note if _aside == "" else _note + "\n\n" + _aside
	_cull.show_all()
	for anomaly: Anomaly in get_tree().get_nodes_in_group("anomaly"):
		anomaly.set_odd(anomaly.id in ids)
	# Về chỗ xuất phát trước rồi mới đóng mở cổng: không ai đứng trong ô cổng đang đóng.
	_player.respawn()
	# Cũng sau khi đưa người về: đoạn hành lang dài thêm không đóng lại quanh ai.
	_encroachment.set_level(level)
	for gate: AreaGate in get_tree().get_nodes_in_group("area_gate"):
		var state := AreaGate.night_state(_db.opens(gate.area), _flow.night)
		gate.set_open(state["open"], state["quiet"])
	# Đã rời bàn trực; body_exited chỉ tới ở bước vật lý sau.
	_at_desk = false
	_book.set_open_areas(_db.open_areas(_flow.night))
	_news = LogBook.opening_text(_db.opening_on(_flow.night))
	var title := "Ca làm quen" if _flow.night == 0 else "Đêm %d" % _flow.night
	var lines: Array[String] = [title]
	for line: String in [_news, _load_notice, QUIT_WARNING]:
		if line != "":
			lines.append(line)
	_load_notice = ""
	_show_message("\n".join(lines), NIGHT_MESSAGE_SECONDS)


func _open_book(can_submit: bool) -> void:
	# Lần đầu tới bàn trong đêm, chưa chụp gì: mở ngay ghi chú nhận ca.
	var on_note := can_submit and not _note_shown and _log.photos.is_empty()
	_note_shown = _note_shown or can_submit
	_book.open(_log, can_submit, _news, _note, _clock.text(), on_note, _aside)
	_sync_input()


# Kết quả được ghi vào lượt chơi và sang đêm ngay lúc nộp, không đợi đóng trang kết quả:
# thoát game ở trang đó thì không chơi lại, cũng không tính hai lần. Cảnh, đồng hồ và sổ
# vẫn là của đêm vừa nộp cho tới khi đóng trang.
func _on_submitted() -> void:
	var result := _flow.submit(_log)
	if result == null:
		return
	_result_shown = true
	_book.show_result(result, _db, _keep(result))


# Ghi file lưu trước, album sau: mất điện giữa chừng thì mất ảnh chứ không mất đêm.
# Trả về lời cần nói ở trang kết quả, "" nếu mọi thứ ổn.
func _keep(result: NightResult) -> String:
	var lines: Array[String] = []
	var problem := _save_block if _save_block != "" else SaveFile.write_notice(SaveFile.write(_run))
	if problem != "":
		lines.append(problem)
	var album := AlbumFiles.save(_log.photos, result.night)
	if album["full"]:
		lines.append(ALBUM_FULL_NOTICE)
	if album["failed"]:
		lines.append(ALBUM_FAILED_NOTICE)
	return "\n".join(lines)


# Sổ đóng khi đang ở trang kết quả nghĩa là đã bấm "Đêm tiếp theo" (Tab và Esc bị
# chặn ở _input). Sổ đã chốt không mở lại.
func _on_book_closed() -> void:
	if _result_shown:
		_result_shown = false
		if _flow.is_over():
			_start_new_run()
		_start_night()
	_released = false
	_sync_input()


func _on_photo_taken(image: Image, ids: Array[StringName]) -> void:
	if _log.add_photo(image, ids) == null:
		_show_message("Sổ đã đầy, bỏ bớt ảnh cũ")
	else:
		_clock.on_photo()
		_phone.confirm_shot()


func _on_desk(body: Node3D, inside: bool) -> void:
	if body == _player:
		_at_desk = inside


func _on_area(body: Node3D, area: StringName) -> void:
	if body == _player:
		_clock.on_area(area)


func _show_message(text: String, seconds := MESSAGE_SECONDS) -> void:
	_message.text = text
	_message.visible = true
	_message_left = seconds
