class_name SaveFile
extends RefCounted
## File lưu lượt chơi: ghi, đọc và xử lý file hỏng. Không đụng gì tới cảnh.
##
## Lúc nào trên đĩa cũng có `luu.json` hoặc `luu.json.bak` là một bản lưu đầy đủ: bản mới được
## ghi ra `luu.json.tmp`, đóng và đọc lại cho đúng rồi mới đụng tới bản cũ. File hỏng chỉ được
## đổi tên thành `luu-hong-<thời điểm>.json`, không bao giờ xóa hay ghi đè. `luu.json` thiếu hay hỏng mà
## file tạm còn đầy đủ thì file tạm là bản mới nhất: nó được đưa lên thay trước khi làm gì khác.

const PATH := "user://luu.json"
const VERSION := 1

const NEWER_NOTICE := "File lưu là của bản game mới hơn nên được giữ nguyên, lượt chơi này sẽ không được lưu."
const BROKEN_NOTICE := "File lưu bị hỏng nên phải chơi lại từ đầu, file cũ vẫn được giữ với tên \"luu-hong\"."
const BACKUP_NOTICE := "File lưu mới nhất bị lỗi, đang chơi tiếp từ bản lưu trước."
const UNREADABLE_NOTICE := "Không mở được file lưu nên file được giữ nguyên, lượt chơi này sẽ không được lưu."
const FAILED_NOTICE := "Không ghi được file lưu, thoát game bây giờ có thể mất đêm vừa chơi."


## ERR_UNAVAILABLE nếu trên đĩa là file của bản game mới hơn, ERR_LOCKED nếu có file không mở
## được: khi đó không đụng gì. File đang chứa đúng nội dung này thì cũng không đụng, để .bak
## còn là bản của lần trước. Lỗi ở bất cứ bước nào thì bản lưu cũ còn nguyên.
static func write(state: RunState, path := PATH) -> Error:
	var bak := path + ".bak"
	var old: StringName = _inspect(path)["kind"]
	var spare: StringName = _inspect(bak)["kind"]
	if old == &"newer" or spare == &"newer":
		return ERR_UNAVAILABLE
	if old == &"unreadable" or spare == &"unreadable":
		return ERR_LOCKED
	var tmp := path + ".tmp"
	var error := OK
	# File tạm còn đầy đủ mà không có bản chính tốt: đưa nó lên trước, đừng ghi đè bản mới nhất.
	if old != &"ok" and _inspect(tmp)["kind"] == &"ok":
		error = _promote(tmp, path, old == &"broken")
		if error != OK:
			return error
		old = &"ok"
	var data := state.to_dict()
	data["version"] = VERSION
	var bytes := JSON.stringify(data).to_utf8_buffer()
	if old == &"ok" and FileAccess.get_file_as_bytes(path) == bytes:
		return OK
	error = write_checked(tmp, bytes)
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


## {"status": &"ok" | &"none" | &"broken" | &"newer" | &"unreadable", "state": RunState hoặc null,
## "from_backup": true nếu phải lấy bản .bak}. `state` luôn có khi "ok", và có khi "newer" hay
## "unreadable" mà file chính vẫn tốt (chỉ .bak có vấn đề).
static func read(path := PATH) -> Dictionary:
	var bak := path + ".bak"
	var main := _inspect(path)
	var spare := _inspect(bak)
	# Giống `write`: một trong hai file không được đụng tới thì không đụng gì cả.
	for status: StringName in [&"newer", &"unreadable"]:
		if main["kind"] == status or spare["kind"] == status:
			return _answer(status, main["state"])
	if main["kind"] == &"ok":
		return _answer(&"ok", main["state"])
	# Mất điện giữa hai lần đổi tên: file tạm đã đầy đủ là bản mới nhất. Chưa đưa lên được thì nó vẫn
	# nằm đó, và `write` sẽ thử lại.
	var tmp := path + ".tmp"
	var unfinished := _inspect(tmp)
	if unfinished["kind"] == &"ok":
		var error := _promote(tmp, path, main["kind"] == &"broken")
		if error != OK:
			push_warning("Không đưa được file lưu tạm lên: %s" % error_string(error))
		return _answer(&"ok", unfinished["state"])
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
		&"unreadable":
			return UNREADABLE_NOTICE
		&"broken":
			return BROKEN_NOTICE
	return BACKUP_NOTICE if loaded["from_backup"] else ""


## true nếu cả lần chơi này không được ghi file lưu: file không mở được lúc đầu có thể mở lại
## được sau đó, và lượt mới không được đè lên nó.
static func blocks_saving(loaded: Dictionary) -> bool:
	return loaded["status"] in [&"newer", &"unreadable"]


## Câu cần nói sau một lần ghi trả về `error`; "" nếu ghi được.
static func write_notice(error: Error) -> String:
	if error == OK:
		return ""
	return NEWER_NOTICE if error == ERR_UNAVAILABLE else FAILED_NOTICE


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


## {"kind": &"missing" | &"ok" | &"broken" | &"newer" | &"unreadable", "state": RunState hoặc null}
static func _inspect(path: String) -> Dictionary:
	var unreadable := {"kind": &"unreadable", "state": null}
	# Thư mục nằm đúng chỗ của file cũng là thứ không mở được.
	if DirAccess.dir_exists_absolute(path):
		return unreadable
	if not FileAccess.file_exists(path):
		return {"kind": &"missing", "state": null}
	var broken := {"kind": &"broken", "state": null}
	var file := FileAccess.open(path, FileAccess.READ)
	# Không mở hay không đọc hết được thì chưa biết nó có hỏng không.
	if file == null:
		return unreadable
	var length := file.get_length()
	var bytes := file.get_buffer(length)
	file.close()
	if bytes.size() != length:
		return unreadable
	var text := bytes.get_string_from_utf8()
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


## Đưa file tạm đầy đủ lên làm bản chính. Bản chính hỏng thì cất đi trước; cất không được thì không đụng gì.
static func _promote(tmp: String, path: String, main_broken: bool) -> Error:
	if main_broken and not _set_aside(path, path):
		return ERR_FILE_CANT_WRITE
	return DirAccess.rename_absolute(tmp, path)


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
