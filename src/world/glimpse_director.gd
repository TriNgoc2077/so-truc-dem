class_name GlimpseDirector
extends Node
## Đồng hồ chỉ chạy khi đang chơi. Không dò tia trong thời gian nghỉ.

const FIRST := 0.0
const GAP := 15.0

var _views: Array = JSON.parse_string(FileAccess.get_file_as_string("res://data/glimpses.json"))
var _night := 0
var _open: Array[StringName]
var _used: Array[StringName]
var _enabled := true
var _forced := &""
var _wait := 0.0
var _poll := 0.0
var _current: Glimpse
var stalker := Stalker.new()


func setup(stops: Node) -> void:
	add_child(stalker)
	stalker.setup(stops)


static func eligible(view: Dictionary, night: int, areas: Array[StringName]) -> bool:
	# Đêm cuối chỉ nhìn từ sâu trong hẻm, khuất phòng bảo vệ.
	return night > 0 and night >= view.night and (night != 5 or view.id == "mai") \
			and StringName(view.from) in areas and StringName(view.to) in areas


static func due(wait: float, used: Array[StringName], id: StringName, forced: StringName) -> bool:
	if forced != &"":
		return id == forced
	return wait <= 0 and used.size() < 2 and id not in used


func start(night: int, areas: Array[StringName]) -> void:
	stop()
	_night = night
	stalker.start()
	_open = areas
	_used.clear()
	_wait = FIRST
	_poll = 0.0


func stop() -> void:
	cancel()
	_night = 0


func cancel() -> void:
	stalker.cancel()
	_forced = &""
	_discard()


func _discard() -> void:
	if _current:
		_current.hide()
		_current.queue_free()
		_current = null


func set_enabled(on: bool) -> void:
	_enabled = on
	if not on:
		cancel()


func force(id: StringName) -> void:
	if id == &"duoi" and _enabled and _night > 0:
		stalker.force()
		return
	for view: Dictionary in _views:
		if _enabled and view.id == id and eligible(view, _night, _open):
			_discard()
			_forced = id
			_poll = 0.0
			return


func tick(delta: float, playing: bool, camera: CameraShake, feet: Vector3, phone: PhoneCamera) -> void:
	if _night == 0:
		return
	if phone.is_capturing():
		_discard()
	if not playing:
		stalker.cancel()
		return
	_wait -= delta
	if not _enabled:
		return
	if phone.is_raised or phone.is_capturing():
		stalker.cancel(delta)
	elif stalker.tick(delta, camera, feet, _current != null and _current.engaged()):
		_discard()
		return
	if _current:
		var before := _current.seen
		var done := _current.advance(delta, camera, feet, phone.is_raised)
		if not before and _current.seen:
			_used.append(_current.id)
			_wait = GAP
		if done:
			_discard()
			_poll = 5.0
		return
	_poll -= delta
	if _forced == &"" and (_wait > 0 or _used.size() >= 2):
		return
	if phone.is_raised or phone.is_capturing() or _poll > 0:
		return
	_poll = randf_range(0.5, 1.0)
	_views.shuffle()
	for view: Dictionary in _views:
		if not due(_wait, _used, view.id, _forced) or not eligible(view, _night, _open):
			continue
		if not Glimpse.inside(view, feet):
			continue
		if Glimpse.hidden(camera, view):
			_forced = &""
			_current = Glimpse.new()
			add_child(_current)
			_current.setup(view)
			break
