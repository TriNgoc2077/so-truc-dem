extends Node3D
## Cảnh chính: ghép người chơi, sổ trực và chuyển đêm; hoặc chạy công cụ khi có
## `-- --bench`, `-- --capture-reference` hay `-- --check-photos`. `-- --choi` thì vào thẳng game, bỏ qua menu đầu.
##
## `_sync_input()` là chỗ duy nhất quyết định chế độ chuột, `input_enabled` và
## điện thoại. Đang chơi nghĩa là: không phải công cụ, sổ và menu đóng, chuột chưa
## bị nhả (do cửa sổ mất tiêu điểm), chưa tới màn hình cuối.

const CheckPhotos := preload("res://src/debug/check_photos.gd")
const MESSAGE_SECONDS := 3.0
## Tin lúc vào đêm dài hơn nên để lâu hơn.
const NIGHT_MESSAGE_SECONDS := 8.0
const BOOK_FULL := "Sổ đã đầy, bỏ bớt ảnh cũ"
const RESUME_TEXT := "Bấm chuột trái để chơi tiếp"
const QUIT_WARNING := "Thoát giữa ca thì lần sau chơi lại từ đầu ca này, ảnh đang chụp sẽ mất."
const ALBUM_FULL_NOTICE := "Album đã đủ 200 ảnh nên ảnh mới không được cất thêm."
const ALBUM_FAILED_NOTICE := "Không ghi được ảnh vào album."
## Nút ở trang kết quả của đêm cuối: sau nó không còn đêm nào.
const TO_ENDING := "Đợi trời sáng"
const DAWN_TEXT := "Trời sáng dần. Hết ca rồi, điện thoại đã cất đi."
const BOOK_PROMPT := "E: mở sổ trực"
const STAND_PROMPT := "Bấm phím đi để đứng dậy"
const SEAT_PROMPT := "E: ngồi vào ghế trực"
## Khu có chỗ xuất phát (phòng bảo vệ): nhận ca là đã ở đó.
const START_AREA := &"san"

var _tool_mode := false
var _released := false
var _at_desk := false
var _result_shown := false
var _db: AnomalyDB
var _placed: Array[StringName] = []
var _flow: NightFlow
@onready var _glimpses := GlimpseDirector.new()
@onready var _watchers := Watchers.new()
## Lượt đang chơi, cũng là thứ được ghi vào file lưu: số đêm chỉ tăng lúc chốt sổ, nên giữa đêm
## đây vẫn là trạng thái đầu đêm.
var _run: RunState
## Lời báo về file lưu, nói một lần ở đầu đêm đầu tiên.
var _load_notice := ""
## Khác "" thì lần chơi này không ghi file lưu, và đây là câu giải thích.
var _save_block := ""
## Lời báo của lần ghi file lưu gần nhất, "" nếu ghi được.
var _save_error := ""
var _log: NightLog
var _views := Viewpoints.load_file()
# Vào thẳng màn hình cuối thì chưa có đêm nào, mà vùng khu vẫn báo.
var _clock := ShiftClock.new(START_AREA)
var _papers := ShiftNotes.papers()
var _journal: MeshInstance3D
var _note := ""
## Lời ghi thêm dưới ghi chú đêm nay, thường là rỗng.
var _aside := ""
## Đã mở ghi chú của đêm nay ở bàn trực.
var _note_shown := false
## Dòng "Đêm nay mở thêm: ...", hiện lúc vào đêm và ở chân sổ trực.
var _news := ""
var _message_left := 0.0
var _tutorial: TutorialSteps
var _film: LossFilm
var _preview := false
@onready var _lift: ElevatorMotion = $Thang
@onready var _rooms: Array[OpenRoom] = [$Phong207, $Phong307, $Phong407, $Phong507]
@onready var _guard_room: Area3D = $KhuNha/San/TrongNha

@onready var _player: Player = $Player
@onready var _phone: PhoneCamera = $Player/PhoneCamera
@onready var _bench: Bench = $Bench
@onready var _reference: CaptureReference = $ChupDoiChieu
@onready var _check_photos: CheckPhotos = $KiemTraAnh
@onready var _desk: Area3D = $KhuNha/San/BanTruc/Vung
@onready var _ui: CanvasLayer = $GiaoDien
@onready var _cull: AreaCull = $AnKhu
@onready var _encroachment: Encroachment = $DoLan
@onready var _desk_note: Label3D = $KhuNha/San/BanTruc/GhiChu/Chu
@onready var _time: Label = $GiaoDien/DongHo
@onready var _count: Label = $GiaoDien/DemAnh
@onready var _fps: Label = $GiaoDien/FPS
@onready var _paper: ColorRect = $GiaoDien/Giay
@onready var _camera: CameraShake = $Player/Head/Camera3D
@onready var _prompt: Label = $GiaoDien/GoiY
@onready var _resume_hint: Label = $GiaoDien/ChoiTiep
@onready var _message: Label = $GiaoDien/ThongBao
@onready var _help: Label = $GiaoDien/HuongDan
@onready var _book: LogBook = $GiaoDien/LogBook
@onready var _ending: Ending = $KetThuc
@onready var _end_screen: EndScreen = $GiaoDien/ManHinhCuoi
@onready var _menu: GameMenu = $GiaoDien/GameMenu


func _ready() -> void:
	_glimpses.name = "GlimpseDirector"
	add_child(_glimpses)
	_glimpses.setup($VungKhu/ThangMay)
	_lift.setup($KhuNha, _player, _camera)
	for room in _rooms:
		room.setup(_player, get_node("KhuNha/Tang%d" % (room.number / 100)), $Hem)
	_watchers.setup($Phong407)
	add_child(_watchers)
	var args := OS.get_cmdline_user_args()
	_tool_mode = args.has("--bench") or args.has("--capture-reference") or args.has("--check-photos")
	if _tool_mode:
		get_tree().call_group("area_gate", "set_open", true)
		_ui.visible = false
		_sync_input()
		var flashlight: SpotLight3D = $Player/Head/Flashlight
		if args.has("--bench"):
			_bench.start(flashlight)
		elif args.has("--check-photos"):
			_check_photos.start(_player, _phone, _cull)
		else:
			_reference.start(flashlight)
		return
	for item: Interactable in get_tree().get_nodes_in_group("interactable"):
		item.read_paper.connect(_read_paper)
		item.read_story.connect(_read_story)
		if item.kind == &"journal":
			_journal = item.get_node(item.source)
	_book.reread.connect(_show_story)
	_book.marked.connect(_finish_step.bind(TutorialSteps.Step.MARK))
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
	_ending.finished.connect(_on_ending_finished)
	_ending.hinted.connect(_show_message.bind(NIGHT_MESSAGE_SECONDS))
	_end_screen.new_run.connect(_on_new_run)
	_end_screen.quit.connect(_on_quit)
	_end_screen.settings.connect(_on_end_settings)
	_menu.resumed.connect(_on_menu_resumed)
	_menu.new_run.connect(_on_new_run)
	_menu.quit.connect(_on_quit)
	_menu.settings_closed.connect(_end_screen.return_from_settings)
	var settings := SettingsApply.new(_player, _phone, ($MoiTruong as WorldEnvironment).environment, _fps)
	settings.glimpses_changed.connect(_glimpses.set_enabled)
	settings.glimpses_changed.connect(_watchers.set_enabled)
	_menu.setup(settings)
	if args.has("--phim-thua"):
		preview_loss_film()
		return
	var has_save := _load_run()
	# Lượt đã xong thì màn hình cuối đã là menu của nó.
	if args.has("--choi") or _run.phase() == &"het":
		_enter_phase()
	else:
		_menu.open_start(_run if has_save else null, _load_notice, _save_block == "")
		# Đã nói ở menu; chọn ca mới rồi thì câu đó cũng không còn đúng.
		_load_notice = ""
	_sync_input()


func _process(delta: float) -> void:
	if _fps.visible:
		_fps.text = "%d FPS" % Engine.get_frames_per_second()
	# Chỉ bật tắt từng nhãn: lúc chụp, điện thoại ẩn cả lớp GiaoDien.
	var playing := _is_playing()
	for room in _rooms:
		room.tick(delta, playing)
	if playing:
		var riding := _lift.rules.riding()
		_lift.tick(delta)
		if riding != _lift.rules.riding():
			_sync_input()
	_glimpses.tick(delta, playing and not _lift.rules.riding(), _camera, _player.global_position, _phone)
	_watchers.tick(delta, playing, _camera, _player.global_position, _phone)
	_count.visible = playing and _phone.is_raised
	_time.visible = _count.visible
	if _count.visible:
		_count.text = "Ảnh: %d/%d" % [_log.photos.size(), NightLog.MAX_PHOTOS]
		_time.text = _clock.text()
	if playing:
		_ending.tick(delta)
	_help.visible = playing and _tutorial != null
	if _help.visible:
		if Input.is_action_pressed("crouch"):
			_finish_step(TutorialSteps.Step.CROUCH)
		_help.text = _tutorial.hint()
	_prompt.text = _hint() if _can_interact() else ""
	if playing and _player.seated and not _phone.is_raised:
		_prompt.text = STAND_PROMPT
	if playing and _lift.rules.state == Elevator.State.SEALED:
		_prompt.text = "E: mở cửa thang"
	_prompt.visible = _prompt.text != ""
	_resume_hint.visible = _released and not (_book.visible or _end_screen.visible or _menu.visible)
	# Sổ và menu che mất tin nên tin đợi.
	if _message_left > 0.0 and not (_menu.visible or _book.visible):
		_message_left -= delta
		if _message_left <= 0.0:
			_message.visible = false


# Tab và Esc xử lý ở đây, trước giao diện: Tab không bị dùng để chuyển tiêu điểm,
# và một lần bấm Esc chỉ làm một việc. Đang ở trang kết quả thì cả hai phím bị nuốt
# và không làm gì: sổ đã chốt chỉ đóng bằng nút đi tiếp. Ở màn hình cuối thì Tab chuyển
# tiêu điểm như thường, Esc không làm gì. Ở menu cũng vậy, nhưng Esc lùi một trang.
func _input(event: InputEvent) -> void:
	if _paper.visible:
		var key: bool = event is InputEventKey and event.pressed and not event.echo \
				and event.physical_keycode in [KEY_E, KEY_ESCAPE]
		var click: bool = event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT
		if key or click:
			_paper.hide()
			_sync_input()
		get_viewport().set_input_as_handled()
		return
	if _lift.rules.riding() and event.is_action("log_book") and not _menu.visible:
		get_viewport().set_input_as_handled()
		return
	if _tool_mode or _end_screen.visible:
		return
	if _menu.visible:
		if event.is_action_pressed("ui_cancel"):
			get_viewport().set_input_as_handled()
			_menu.back()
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
			_message.visible = false
			_menu.open_pause(_run, _save_problem() if _ending.running else _quit_warning(),
					_save_block == "")
			_sync_input()


func _unhandled_input(event: InputEvent) -> void:
	if _tool_mode or _book.visible or _end_screen.visible or _menu.visible:
		return
	if _released and event is InputEventMouseButton and event.pressed \
			and event.button_index == MOUSE_BUTTON_LEFT:
		get_viewport().set_input_as_handled()
		_released = false
		_sync_input()
	elif event is InputEventKey and event.pressed and not event.echo and _is_playing():
		if _lift.rules.riding() and event.is_action_pressed("interact") and _lift.reopen():
			_sync_input()
			return
		if not _can_interact():
			return
		if event.is_action_pressed("interact"):
			# Vật đang nhìn thẳng vào đi trước: quạt nằm trong tầm bàn trực.
			var item := Interactable.aimed(_camera)
			if item:
				item.use(_player)
			elif _at_desk:
				if _can_sit():
					_ending.progress.sit()
				else:
					_open_book(true)
			else:
				_lift.summon()
		else:
			var number := Elevator.floor_key(event.physical_keycode)
			var notice := _lift.choose(number, _db, _flow.night)
			if notice != "":
				_show_message(notice)
			elif _lift.rules.riding():
				_glimpses.cancel()
				_sync_input()


func _can_interact() -> bool:
	return _is_playing() and not _lift.rules.riding() and not (_phone.is_raised or _phone.is_capturing() or _player.seated)


func _hint() -> String:
	var item := Interactable.aimed(_camera)
	if item:
		return item.prompt()
	if _at_desk:
		return SEAT_PROMPT if _can_sit() else BOOK_PROMPT
	return _lift.hint(_db, _flow.night)


func _refresh_papers() -> void:
	for item: Interactable in get_tree().get_nodes_in_group("interactable"):
		var place := item.paper_place()
		if place == "":
			continue
		var paper := ShiftNotes.next_paper(_papers, place, _run.night, _run.papers)
		if place == "503":
			# Sổ luôn nằm trên bàn, chỉ bật vùng đọc khi căn đã mở.
			item.visible = not paper.is_empty()
			continue
		item.get_parent().visible = not paper.is_empty()
		if item.has_node("../Moi"):
			item.get_node("../Moi").visible = not paper.is_empty() and not paper.id in _run.papers


func _read_story(place: String) -> void:
	var paper := ShiftNotes.next_paper(_papers, place, _run.night, _run.papers)
	if paper.is_empty():
		return
	var notice := ""
	if not paper.id in _run.papers:
		_run.papers.append(paper.id)
		_refresh_papers()
		notice = "Đã cất vào mục Giấy tờ (Tab)."
		var problem := _save_run()
		if problem != "":
			notice += "\n" + problem
	_show_story(paper, notice)


func _show_story(paper: Dictionary, notice := "") -> void:
	_fill_story(paper, notice)
	if paper.place == "503":
		$GiaoDien/Giay/Nen/So/Trang/SoBay.mesh = _journal.mesh
		$GiaoDien/Giay/Nen/So/Trang/SoBay.transform = _journal.transform
	_paper.show()
	_sync_input()


func _fill_story(paper: Dictionary, notice: String) -> void:
	var journal: bool = paper.place == "503"
	$GiaoDien/Giay/Nen/Chu.hide()
	$GiaoDien/Giay/Nen/So.visible = journal
	$GiaoDien/Giay/Nen/Ten.text = paper.title
	$GiaoDien/Giay/Nen/Truyen.anchor_right = 0.65 if journal else 0.94
	$GiaoDien/Giay/Nen/Truyen.text = paper.text
	$GiaoDien/Giay/Nen/Bao.text = notice
	$GiaoDien/Giay/Nen/Ten.show()
	$GiaoDien/Giay/Nen/Truyen.show()
	$GiaoDien/Giay/Nen/Bao.show()


func _read_paper(text: String) -> void:
	$GiaoDien/Giay/Nen/Chu.text = text
	$GiaoDien/Giay/Nen/Chu.show()
	$GiaoDien/Giay/Nen/So.hide()
	$GiaoDien/Giay/Nen/Ten.hide()
	$GiaoDien/Giay/Nen/Truyen.hide()
	$GiaoDien/Giay/Nen/Bao.hide()
	_paper.show()
	_sync_input()


func _reset_interactions() -> void:
	_glimpses.stop()
	_lift.reset()
	for room in _rooms:
		room.reset()
	_watchers.stop()
	_paper.hide()
	_prompt.hide()
	get_tree().call_group("interactable", "reset")


# Mất tiêu điểm thì nhả chuột: quay lại phải bấm chuột trái.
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
	_lift.pause(not playing)
	_phone.enabled = not _film and not _ending.running and not _lift.rules.riding()
	if not playing:
		_phone.set_raised(false)


func _is_playing() -> bool:
	return not (_film or _paper.visible or _tool_mode or _released or _book.visible or _end_screen.visible or _menu.visible)


## Lấy lại lượt trong file lưu, kể cả lượt đã xong; chưa có hoặc hỏng thì lượt mới.
## true nếu có lượt để chơi tiếp.
func _load_run() -> bool:
	var loaded := SaveFile.read()
	_load_notice = SaveFile.notice(loaded)
	if SaveFile.blocks_saving(loaded):
		_save_block = _load_notice
	var state: RunState = loaded["state"]
	if state == null:
		_start_new_run()
	else:
		_continue_run(state)
	return state != null


## Lượt mới từ ca làm quen.
func _start_new_run() -> void:
	_save_error = ""
	_continue_run(RunState.new())


func _continue_run(state: RunState) -> void:
	_run = state
	_flow = NightFlow.new(_db, _placed, _run)


## Vào chỗ lượt chơi đang ở: một đêm, kết thúc, hoặc màn hình cuối.
func _enter_phase() -> void:
	match _run.phase():
		&"dem":
			_start_night()
		&"ket_thuc":
			_start_ending()
		_:
			_show_end_screen(_load_notice)


# Công cụ (--bench, --capture-reference, --check-photos) không có lượt nào nên không ghi gì. Còn ở menu đầu
# (chưa có sổ) cũng vậy: chưa chơi gì thì không tạo file lưu.
func _save_on_quit() -> void:
	if _preview or _tool_mode or _run == null or _log == null or _save_block != "":
		return
	var error := SaveFile.write(_run)
	if error != OK:
		push_warning("Không ghi được file lưu: %s" % error_string(error))


func _start_night() -> void:
	_refresh_papers()
	_reset_interactions()
	_ending.stop()
	_phone.enabled = true
	_book.finished = false
	_resume_hint.text = RESUME_TEXT + "\n" + _quit_warning()
	var ids := _flow.active_ids()
	_log = _flow.start_night()
	_glimpses.start(_flow.night, _db.open_areas(_flow.night))
	_watchers.start(_flow.night)
	_clock = ShiftClock.new(START_AREA)
	var level := _run.level()
	_note = ShiftNotes.with_line(ShiftNotes.text(_flow.night), ShiftNotes.level_line(level))
	_note_shown = false
	_tutorial = TutorialSteps.new() if _flow.night == 0 else null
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
	for line: String in [_news, _load_notice, _quit_warning()]:
		# Vào thẳng game mà file lưu bị khóa thì hai câu cuối là một.
		if line != "" and not line in lines:
			lines.append(line)
	_load_notice = ""
	_show_message("\n".join(lines), NIGHT_MESSAGE_SECONDS)


## Sau đêm cuối. Không còn gì để chốt nên không gì ở đây đổi được điểm; mỗi lần mở lại game thì
## trời sáng lại từ đầu.
func _start_ending() -> void:
	_refresh_papers()
	_reset_interactions()
	_phone.enabled = false
	var kind := _run.ending()
	_book.finished = true
	var problem := _save_problem()
	_resume_hint.text = RESUME_TEXT if problem == "" else RESUME_TEXT + "\n" + problem
	_log = NightLog.new([])
	_clock = ShiftClock.new(START_AREA)
	_note = ShiftNotes.ending_text(kind, "note")
	_aside = ShiftNotes.ending_text(kind, "aside")
	_news = ""
	_desk_note.text = _note if _aside == "" else _note + "\n\n" + _aside
	_cull.show_all()
	get_tree().call_group("anomaly", "set_odd", false)
	_player.respawn()
	_ending.start(kind, _run.level())
	_at_desk = false
	_book.set_open_areas(_db.open_areas(RunState.LAST_NIGHT))
	_show_message(DAWN_TEXT if _load_notice == "" else DAWN_TEXT + "\n" + _load_notice,
			NIGHT_MESSAGE_SECONDS)
	_load_notice = ""


## Vì sao lượt chơi chưa nằm trong file lưu, "" nếu không có gì.
func _save_problem() -> String:
	return _save_block if _save_block != "" else _save_error


## Thoát giữa ca thì sao: chơi lại từ đầu ca, hoặc mất nhiều hơn nếu không ghi được file lưu.
func _quit_warning() -> String:
	var problem := _save_problem()
	return QUIT_WARNING if problem == "" else problem


func _can_sit() -> bool:
	return _ending.running and _ending.progress.can_sit()


## Chạy từ lúc khởi động, không ghi đè lượt thật.
func preview_loss_film() -> void:
	_preview = true
	_run = RunState.new()
	_run.night = RunState.LAST_NIGHT + 1
	_run.encroachment = RunState.LEAVE_MAX + 1
	_start_ending()
	_play_loss_film("")


# Ghi trước cả khung đầu, mở lại đi thẳng tới màn hình cuối.
func _on_ending_finished() -> void:
	_run.ended = true
	if _run.ending() == EndingProgress.STAY:
		_play_loss_film(_save_run())
	else:
		_show_end_screen(_save_run())


func _play_loss_film(notice: String) -> void:
	_film = LossFilm.new()
	_film.finished.connect(_finish_film.bind(notice))
	_sync_input()
	_player.hide()
	_ui.hide()
	add_child(_film)


func _finish_film(notice: String) -> void:
	_film.queue_free()
	_film = null
	_camera.make_current()
	_cull.refresh()
	_player.show()
	_ui.show()
	_resume_hint.hide()
	_show_end_screen(notice)


## `notice` là lời báo về file lưu, "" nếu không có gì.
func _show_end_screen(notice: String) -> void:
	_reset_interactions()
	_message.visible = false
	_message_left = 0.0
	_end_screen.set_result(_run.ending())
	_end_screen.open(_run.found.size(), notice)
	_load_notice = ""
	_sync_input()


# Menu mở lúc đầu game thì tới đây mới vào đêm, để tin đầu đêm không trôi mất sau menu.
func _on_menu_resumed() -> void:
	if _log == null:
		_enter_phase()
	_message.visible = _message_left > 0.0
	_released = false
	_sync_input()


# Ẩn màn hình cuối đi để phím mũi tên không nhảy sang nút của nó.
func _on_end_settings() -> void:
	_end_screen.visible = false
	_menu.open_settings()


func _on_new_run() -> void:
	_preview = false
	_end_screen.close()
	_start_new_run()
	_start_night()
	_released = false
	_sync_input()


# quit() không phát NOTIFICATION_WM_CLOSE_REQUEST nên phải tự ghi.
func _on_quit() -> void:
	_save_on_quit()
	get_tree().quit()


func _open_book(can_submit: bool) -> void:
	_book.set_papers(_papers, _run.papers)
	# Mở sổ là đã làm theo hai lời nhắc này: đóng sổ thì không hiện lại.
	if _message.text == BOOK_FULL or (can_submit and _message.text == EndingProgress.HINT_NOTE):
		_message.visible = false
		_message_left = 0.0
	if _ending.running:
		# Mở bằng Tab ở xa thì vẫn đọc lại được, nhưng chỉ ở bàn trực mới tính là đã thấy tờ ghi chú.
		if can_submit:
			_ending.progress.read_note()
		_book.open(_log, false, _news, _note, ShiftClock.END_TEXT, true, _aside)
		_sync_input()
		return
	# Lần đầu tới bàn trong đêm, chưa chụp gì: mở ngay ghi chú nhận ca.
	var on_note := can_submit and not _note_shown and (_tutorial != null or _log.photos.is_empty())
	if on_note:
		_finish_step(TutorialSteps.Step.NOTE)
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
	_finish_step(TutorialSteps.Step.SUBMIT)
	_glimpses.stop()
	_result_shown = true
	_book.show_result(result, _db, _keep(result),
			TO_ENDING if _run.is_over() else LogBook.NEXT_NIGHT)


# Trả về lời cần nói với người chơi, "" nếu ghi được.
func _save_run() -> String:
	if _save_block == "":
		_save_error = SaveFile.write_notice(SaveFile.write(_run))
	return _save_problem()


# Ghi file lưu trước, album sau: mất điện giữa chừng thì mất ảnh chứ không mất đêm.
# Trả về lời cần nói ở trang kết quả, "" nếu mọi thứ ổn.
func _keep(result: NightResult) -> String:
	var lines: Array[String] = []
	for photo in _log.photos:
		if photo.viewpoint != &"" and not photo.viewpoint in _run.views:
			_run.views.append(photo.viewpoint)
	var problem := _save_run()
	if problem != "":
		lines.append(problem)
	var album := AlbumFiles.save(_log.photos, result.night)
	if album["full"]:
		lines.append(ALBUM_FULL_NOTICE)
	if album["failed"]:
		lines.append(ALBUM_FAILED_NOTICE)
	return "\n".join(lines)


# Sổ đóng khi đang ở trang kết quả nghĩa là đã bấm nút đi tiếp (Tab và Esc bị
# chặn ở _input). Sổ đã chốt không mở lại.
func _on_book_closed() -> void:
	if _result_shown:
		_result_shown = false
		_enter_phase()
	_released = false
	_sync_input()


func _on_photo_taken(image: Image, ids: Array[StringName]) -> void:
	var view := _views.identify(_camera.global_transform, _camera.fov, _flow.night)
	if _log.add_photo(image, ids, view) == null:
		_show_message(BOOK_FULL)
	else:
		if not _guard_room.overlaps_body(_player):
			_finish_step(TutorialSteps.Step.PHOTO)
		_clock.on_photo()
		_phone.confirm_shot()
		if view != &"":
			_add_message(_views.name_of(view))


func _on_desk(body: Node3D, inside: bool) -> void:
	if body == _player:
		_at_desk = inside


func _on_area(body: Node3D, area: StringName) -> void:
	if body == _player:
		_clock.on_area(area)


# Tin đang hiện còn lâu (lời đầu đêm) thì nối thêm một dòng, không cắt ngang nó.
func _add_message(line: String) -> void:
	if _message_left <= MESSAGE_SECONDS:
		_show_message(line)
	elif not _message.text.ends_with(line):
		_show_message(_message.text + "\n" + line, _message_left)


func _show_message(text: String, seconds := MESSAGE_SECONDS) -> void:
	_message.text = text
	# Đang mở menu thì đợi đóng menu mới hiện.
	_message.visible = not _menu.visible
	_message_left = seconds


func _finish_step(step: TutorialSteps.Step) -> void:
	if _tutorial != null:
		_tutorial.finish(step)
