extends RefCounted
# File lưu. Mỗi test dùng một thư mục riêng trong user://, không bao giờ đụng file lưu thật,
# và chỉ xoá những gì nằm trong thư mục đó.

var fails: Array[String] = []
var checks := 0

var _dir := ""


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func _start() -> String:
	_dir = "user://thu_luu_%d_%d" % [Time.get_ticks_usec(), randi()]
	DirAccess.make_dir_recursive_absolute(_dir)
	return _dir.path_join("luu.json")


func _finish() -> void:
	for file in DirAccess.get_files_at(_dir):
		DirAccess.remove_absolute(_dir.path_join(file))
	for sub in DirAccess.get_directories_at(_dir):
		DirAccess.remove_absolute(_dir.path_join(sub))
	DirAccess.remove_absolute(_dir)


func _run_at(night: int, encroachment := 0) -> RunState:
	var run := RunState.new()
	run.night = night
	run.encroachment = encroachment
	return run


func _put(path: String, text: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(text)
	file.close()


func _set_aside() -> Array[String]:
	var texts: Array[String] = []
	for file in DirAccess.get_files_at(_dir):
		if file.begins_with("luu-hong-") and file.ends_with(".json"):
			texts.append(FileAccess.get_file_as_string(_dir.path_join(file)))
	texts.sort()
	return texts


func _night_of(path: String) -> int:
	var loaded := SaveFile.read(path)
	return -1 if loaded["state"] == null else (loaded["state"] as RunState).night


func test_round_trip() -> void:
	var path := _start()
	var run := _run_at(3, 5)
	run.found.assign([&"a", &"b"])
	eq(SaveFile.write(run, path), OK, "write")
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"ok", "status")
	eq(loaded["from_backup"], false, "main file")
	var back: RunState = loaded["state"]
	eq(back.to_dict(), run.to_dict(), "state")
	eq(FileAccess.file_exists(path + ".tmp"), false, "no tmp left")
	eq(SaveFile.notice(loaded), "", "nothing to say")
	_finish()


func test_writing_the_same_state_keeps_the_older_bak() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path)
	SaveFile.write(_run_at(2), path)
	eq(SaveFile.write(_run_at(2), path), OK, "nothing to do")
	eq(_night_of(path), 2, "main")
	eq(_night_of(path + ".bak"), 1, "bak still the previous night")
	_finish()


# Thư mục đặt đúng chỗ của file là cách duy nhất làm "không mở được" mà Windows cũng chạy.
func test_unreadable_main_is_left_alone() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path + ".bak")
	DirAccess.make_dir_recursive_absolute(path)
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"unreadable", "status")
	eq(loaded["state"] == null, true, "no fallback to bak")
	eq(SaveFile.notice(loaded), SaveFile.UNREADABLE_NOTICE, "told")
	eq(SaveFile.blocks_saving(loaded), true, "no saving this time")
	eq(SaveFile.write(_run_at(2), path), ERR_LOCKED, "write refuses")
	eq(DirAccess.dir_exists_absolute(path), true, "still there")
	eq(_night_of(path + ".bak"), 1, "bak untouched")
	eq(_set_aside(), [], "nothing set aside")
	_finish()


func test_unreadable_bak_keeps_the_good_main() -> void:
	var path := _start()
	SaveFile.write(_run_at(2), path)
	var before := FileAccess.get_file_as_bytes(path)
	DirAccess.make_dir_recursive_absolute(path + ".bak")
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"unreadable", "status")
	eq((loaded["state"] as RunState).night, 2, "plays on from main")
	eq(SaveFile.write(_run_at(3), path), ERR_LOCKED, "write refuses")
	eq(FileAccess.get_file_as_bytes(path), before, "main untouched")
	_finish()


func test_newer_bak_beside_a_good_main() -> void:
	var path := _start()
	SaveFile.write(_run_at(2), path)
	_put(path + ".bak", "{\"version\":2}")
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"newer", "read agrees with write")
	eq((loaded["state"] as RunState).night, 2, "plays on from main")
	eq(SaveFile.blocks_saving(loaded), true, "no saving this time")
	eq(SaveFile.write(_run_at(3), path), ERR_UNAVAILABLE, "write refuses")
	eq(FileAccess.get_file_as_string(path + ".bak"), "{\"version\":2}", "untouched")
	_finish()


# Mất điện sau khi main đã đổi thành .bak, trước khi file tạm đổi thành main.
func test_complete_tmp_is_used_when_main_is_missing() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path + ".bak")
	SaveFile.write(_run_at(2), path + ".tmp")
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"ok", "status")
	eq((loaded["state"] as RunState).night, 2, "newest save")
	eq(loaded["from_backup"], false, "not from bak")
	eq(FileAccess.file_exists(path + ".tmp"), false, "tmp became main")
	eq(_night_of(path), 2, "main")
	eq(_night_of(path + ".bak"), 1, "bak untouched")
	_finish()


func test_complete_tmp_is_used_when_main_is_broken() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path + ".bak")
	SaveFile.write(_run_at(2), path + ".tmp")
	_put(path, "rác")
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"ok", "status")
	eq((loaded["state"] as RunState).night, 2, "newest save")
	eq(loaded["from_backup"], false, "not from bak")
	eq(_set_aside(), ["rác"], "broken file kept")
	eq(FileAccess.file_exists(path + ".tmp"), false, "tmp became main")
	eq(_night_of(path), 2, "main")
	eq(_night_of(path + ".bak"), 1, "bak untouched")
	_finish()


func test_write_keeps_a_complete_tmp_when_main_is_missing() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path + ".bak")
	SaveFile.write(_run_at(2), path + ".tmp")
	eq(SaveFile.write(_run_at(3), path), OK, "write")
	eq(_night_of(path), 3, "new save")
	eq(_night_of(path + ".bak"), 2, "tmp became the previous save")
	_finish()


func test_write_keeps_a_complete_tmp_when_main_is_broken() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path + ".bak")
	SaveFile.write(_run_at(2), path + ".tmp")
	_put(path, "rác")
	eq(SaveFile.write(_run_at(3), path), OK, "write")
	eq(_night_of(path), 3, "new save")
	eq(_night_of(path + ".bak"), 2, "tmp became the previous save")
	eq(_set_aside(), ["rác"], "broken file kept")
	_finish()


func test_write_notices_and_blocking() -> void:
	eq(SaveFile.write_notice(OK), "", "saved")
	eq(SaveFile.write_notice(ERR_UNAVAILABLE), SaveFile.NEWER_NOTICE, "newer")
	eq(SaveFile.write_notice(ERR_LOCKED), SaveFile.FAILED_NOTICE, "locked during the run")
	eq(SaveFile.write_notice(ERR_FILE_CANT_WRITE), SaveFile.FAILED_NOTICE, "disk full")
	for status: StringName in [&"ok", &"none", &"broken"]:
		eq(SaveFile.blocks_saving({"status": status}), false, status)


func test_nothing_saved_yet() -> void:
	var path := _start()
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"none", "status")
	eq(loaded["state"] == null, true, "no state")
	eq(SaveFile.notice(loaded), "", "nothing to say")
	_finish()


func test_previous_save_is_kept_as_bak() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path)
	SaveFile.write(_run_at(2), path)
	SaveFile.write(_run_at(3), path)
	eq(_night_of(path), 3, "main")
	eq(_night_of(path + ".bak"), 2, "bak")
	_finish()


# Mất điện giữa hai lần đổi tên: chỉ còn .bak và file tạm.
func test_only_bak_left() -> void:
	var path := _start()
	SaveFile.write(_run_at(2), path)
	DirAccess.rename_absolute(path, path + ".bak")
	_put(path + ".tmp", "{\"version\":1,\"nig")
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"ok", "status")
	eq(loaded["from_backup"], true, "from bak")
	eq(SaveFile.notice(loaded), SaveFile.BACKUP_NOTICE, "told")
	eq(SaveFile.write(_run_at(3), path), OK, "write over a stale tmp")
	eq(_night_of(path), 3, "new save")
	eq(_night_of(path + ".bak"), 2, "bak untouched")
	_finish()


func test_cut_main_falls_back_to_bak_and_keeps_both() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path)
	SaveFile.write(_run_at(2), path)
	var cut := "{\"version\":1,\"night\":2,\"encro"
	_put(path, cut)
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"ok", "status")
	eq((loaded["state"] as RunState).night, 1, "previous save")
	eq(loaded["from_backup"], true, "from bak")
	eq(_set_aside(), [cut], "broken file kept")
	_finish()


func test_write_never_moves_a_broken_file_onto_bak() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path)
	SaveFile.write(_run_at(2), path)
	_put(path, "rác")
	eq(SaveFile.write(_run_at(3), path), OK, "write")
	eq(_night_of(path), 3, "new save")
	eq(_night_of(path + ".bak"), 1, "good bak survives")
	eq(_set_aside(), ["rác"], "broken file kept")
	_finish()


func test_write_never_overwrites_a_broken_bak() -> void:
	var path := _start()
	SaveFile.write(_run_at(1), path)
	_put(path + ".bak", "rác")
	eq(SaveFile.write(_run_at(2), path), OK, "write")
	eq(_night_of(path), 2, "new save")
	eq(_night_of(path + ".bak"), 1, "previous save")
	eq(_set_aside(), ["rác"], "broken bak kept")
	_finish()


func test_both_broken() -> void:
	var path := _start()
	# Bản đúng JSON nhưng sai dữ liệu cũng là hỏng.
	_put(path, "")
	_put(path + ".bak", "{\"version\":1,\"night\":99,\"encroachment\":0,\"found\":[]}")
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"broken", "status")
	eq(loaded["state"] == null, true, "no state")
	eq(SaveFile.notice(loaded), SaveFile.BROKEN_NOTICE, "told")
	eq(_set_aside().size(), 2, "two files, neither overwritten")
	eq(FileAccess.file_exists(path), false, "main moved")
	eq(FileAccess.file_exists(path + ".bak"), false, "bak moved")
	eq(SaveFile.read(path)["status"], &"none", "next start is a fresh one")
	eq(SaveFile.write(_run_at(0), path), OK, "can save again")
	_finish()


func test_broken_without_version() -> void:
	for text: String in ["[1]", "{\"night\":1,\"encroachment\":0,\"found\":[]}",
			"{\"version\":\"1\",\"night\":1,\"encroachment\":0,\"found\":[]}",
			"{\"version\":0,\"night\":1,\"encroachment\":0,\"found\":[]}"]:
		var path := _start()
		_put(path, text)
		eq(SaveFile.read(path)["status"], &"broken", text)
		_finish()


func test_newer_version_is_left_alone() -> void:
	var path := _start()
	var newer := "{\"version\":2,\"something\":true}"
	SaveFile.write(_run_at(1), path + ".bak")
	_put(path, newer)
	var loaded := SaveFile.read(path)
	eq(loaded["status"], &"newer", "status")
	eq(loaded["state"] == null, true, "no fallback to bak")
	eq(SaveFile.notice(loaded), SaveFile.NEWER_NOTICE, "told")
	eq(SaveFile.write(_run_at(2), path), ERR_UNAVAILABLE, "write refuses")
	eq(FileAccess.get_file_as_string(path), newer, "untouched")
	eq(_set_aside(), [], "not treated as broken")
	_finish()


# Một thư mục chiếm chỗ file tạm làm lần ghi thất bại.
func test_failed_write_keeps_the_old_save() -> void:
	var path := _start()
	SaveFile.write(_run_at(2), path)
	var before := FileAccess.get_file_as_bytes(path)
	DirAccess.make_dir_recursive_absolute(path + ".tmp")
	eq(SaveFile.write(_run_at(3), path) != OK, true, "error reported")
	eq(FileAccess.get_file_as_bytes(path), before, "old save untouched")
	eq(FileAccess.file_exists(path + ".bak"), false, "nothing rotated")
	_finish()


func test_papers_mid_shift() -> void:
	var path := _start()
	_put(path, '{"version":1,"night":3,"encroachment":5,"found":["a"]}')
	var run: RunState = SaveFile.read(path)["state"]
	eq(run.papers, [], "file cũ")
	run.papers.append("thu_1")
	eq(SaveFile.write(run, path), OK, "lưu giữa đêm")
	var back: RunState = SaveFile.read(path)["state"]
	eq(back.papers, ["thu_1"], "đã đọc")
	eq(back.night, 3, "không sang đêm")
	eq(back.encroachment, 5, "không cộng lấn")
	eq(back.found, [&"a"], "giữ sai lệch")
	eq(RunState.new().papers, [], "ca mới")
	_finish()
