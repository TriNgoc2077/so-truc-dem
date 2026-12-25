class_name SaveFile
extends RefCounted
## File lưu lượt chơi: ghi, đọc và xử lý file hỏng. Không đụng gì tới cảnh.
##
## Lúc nào trên đĩa cũng có `luu.json` hoặc `luu.json.bak` là một bản lưu đầy đủ: bản mới được
## ghi ra `luu.json.tmp`, đóng và đọc lại cho đúng rồi mới đụng tới bản cũ. File hỏng chỉ được
## đổi tên thành `luu-hong-<thời điểm>.json`, không bao giờ xóa hay ghi đè.

const PATH := "user://luu.json"
const VERSION := 1

const NEWER_NOTICE := "File lưu là của bản game mới hơn nên được giữ nguyên, lượt chơi này sẽ không được lưu."
const BROKEN_NOTICE := "File lưu bị hỏng nên phải chơi lại từ đầu, file cũ vẫn được giữ với tên \"luu-hong\"."
const BACKUP_NOTICE := "File lưu mới nhất bị lỗi, đang chơi tiếp từ bản lưu trước."
const FAILED_NOTICE := "Không ghi được file lưu, thoát game bây giờ có thể mất đêm vừa chơi."


## ERR_UNAVAILABLE nếu trên đĩa là file của bản game mới hơn: khi đó không đụng gì.
## Lỗi ở bất cứ bước nào thì bản lưu cũ còn nguyên.
static func write(state: RunState, path := PATH) -> Error:
	var bak := path + ".bak"
	var old: StringName = _inspect(path)["kind"]
	var spare: StringName = _inspect(bak)["kind"]
	if old == &"newer" or spare == &"newer":
		return ERR_UNAVAILABLE
	var data := state.to_dict()
	data["version"] = VERSION
	var tmp := path + ".tmp"
	var error := write_checked(tmp, JSON.stringify(data).to_utf8_buffer())
	if error != OK:
		return error
	if _inspect(tmp)["kind"] != &"ok":
		return ERR_INVALID_DATA
	# Chỉ bản đọc được mới đáng giữ làm .bak: đưa file hỏng vào đó là mất bản tốt duy nhất.
	if old == &"ok":
		# .bak hỏng cũng không được ghi đè.
		if spare == &"broken" and not _set_aside(bak, path):
			return ERR_FILE_CANT_WRITE
		error = DirAccess.rename_absolute(path, bak)
		if error != OK:
			return error
	elif old == &"broken" and not _set_aside(path, path):
		return ERR_FILE_CANT_WRITE
	return DirAccess.rename_absolute(tmp, path)


## {"status": &"ok" | &"none" | &"broken" | &"newer", "state": RunState (null nếu không ok),
## "from_backup": true nếu phải lấy bản .bak}.
static func read(path := PATH) -> Dictionary:
	var bak := path + ".bak"
	var main := _inspect(path)
	if main["kind"] == &"ok":
		return _answer(&"ok", main["state"])
	if main["kind"] == &"newer":
		return _answer(&"newer")
	var spare := _inspect(bak)
	if spare["kind"] == &"newer":
		return _answer(&"newer")
	if main["kind"] == &"broken":
		_set_aside(path, path)
	if spare["kind"] == &"ok":
		return _answer(&"ok", spare["state"], true)
	if spare["kind"] == &"broken":
		_set_aside(bak, path)
	if main["kind"] == &"missing" and spare["kind"] == &"missing":
		return _answer(&"none")
	return _answer(&"broken")


## Câu cần nói với người chơi sau khi đọc file lưu; "" nếu không có gì.
static func notice(loaded: Dictionary) -> String:
	match loaded["status"]:
		&"newer":
			return NEWER_NOTICE
		&"broken":
			return BROKEN_NOTICE
	return BACKUP_NOTICE if loaded["from_backup"] else ""


## Ghi cả file, đẩy xuống, đóng rồi đọc lại so từng byte. Dùng cho cả ảnh trong album.
static func write_checked(path: String, bytes: PackedByteArray) -> Error:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	var stored := file.store_buffer(bytes)
	file.flush()
	var error := file.get_error()
	file.close()
	if not stored or error != OK or FileAccess.get_file_as_bytes(path) != bytes:
		return ERR_FILE_CANT_WRITE
	return OK


static func _answer(status: StringName, state: RunState = null, from_backup := false) -> Dictionary:
	return {"status": status, "state": state, "from_backup": from_backup}


## {"kind": &"missing" | &"ok" | &"broken" | &"newer", "state": RunState hoặc null}
static func _inspect(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {"kind": &"missing", "state": null}
	var broken := {"kind": &"broken", "state": null}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return broken
	var text := file.get_buffer(file.get_length()).get_string_from_utf8()
	file.close()
	# JSON.parse_string báo lỗi ra console khi file cụt; cách này thì không.
	var json := JSON.new()
	if json.parse(text) != OK or not json.data is Dictionary:
		return broken
	var data: Dictionary = json.data
	var version: Variant = data.get("version")
	if not typeof(version) in [TYPE_INT, TYPE_FLOAT] or float(version) < VERSION:
		return broken
	if float(version) > VERSION:
		return {"kind": &"newer", "state": null}
	var state := RunState.from_dict(data)
	return broken if state == null else {"kind": &"ok", "state": state}


## Đổi tên file hỏng thành một tên chưa ai dùng, cạnh `main_path`. false nếu không đổi được.
static func _set_aside(file: String, main_path: String) -> bool:
	# Windows không cho dấu ":" trong tên file.
	var stamp := Time.get_datetime_string_from_system().replace(":", "").replace("T", "-")
	var base := "%s-hong-%s" % [main_path.get_basename(), stamp]
	var target := base + ".json"
	var number := 1
	while FileAccess.file_exists(target) or DirAccess.dir_exists_absolute(target):
		number += 1
		target = "%s-%d.json" % [base, number]
	return DirAccess.rename_absolute(file, target) == OK
