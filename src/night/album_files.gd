class_name AlbumFiles
extends RefCounted
## Ảnh trong album trên đĩa: `dem<đêm>_<số thứ tự>.jpg`. Không đụng gì tới cảnh.
##
## Số thứ tự của một đêm nối tiếp số lớn nhất đang có, nên lượt chơi mới không ghi đè ảnh cũ.

const DIR := "user://album"
const MAX_PHOTOS := 200
const QUALITY := 0.92
const NAME_PATTERN := "^dem(\\d+)_(\\d+)\\.jpg$"


## Đường dẫn các ảnh, theo đêm rồi theo số thứ tự. Rỗng nếu chưa có thư mục.
static func list(dir := DIR) -> Array[String]:
	var found: Array[Dictionary] = []
	if DirAccess.dir_exists_absolute(dir):
		var pattern := RegEx.create_from_string(NAME_PATTERN)
		for file in DirAccess.get_files_at(dir):
			var parts := pattern.search(file)
			if parts != null:
				found.append({"night": int(parts.get_string(1)), "number": int(parts.get_string(2)),
						"path": dir.path_join(file)})
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return a["number"] < b["number"] if a["night"] == b["night"] else a["night"] < b["night"])
	var paths: Array[String] = []
	for entry in found:
		paths.append(entry["path"])
	return paths


## {"night": int, "number": int} của một đường dẫn do `list` trả về.
static func parse(path: String) -> Dictionary:
	var parts := RegEx.create_from_string(NAME_PATTERN).search(path.get_file())
	if parts == null:
		return {"night": 0, "number": 0}
	return {"night": int(parts.get_string(1)), "number": int(parts.get_string(2))}


## Cất các ảnh chốt "Album" của đêm `night`. Trả {"saved": int, "full": true nếu có ảnh bị bỏ
## lại vì album đã đủ, "failed": true nếu có ảnh không ghi được}. Ảnh cũ không bao giờ bị xóa.
static func save(photos: Array[PhotoRecord], night: int, dir := DIR) -> Dictionary:
	var outcome := {"saved": 0, "full": false, "failed": false}
	var kept: Array[PhotoRecord] = []
	for photo in photos:
		if photo.verdict == PhotoRecord.Verdict.ALBUM and photo.image != null:
			kept.append(photo)
	if kept.is_empty():
		return outcome
	if DirAccess.make_dir_recursive_absolute(dir) != OK:
		outcome["failed"] = true
		return outcome
	var existing := list(dir)
	var count := existing.size()
	var number := 0
	for path in existing:
		var at := parse(path)
		if at["night"] == night:
			number = maxi(number, at["number"])
	for photo in kept:
		if count >= MAX_PHOTOS:
			outcome["full"] = true
			break
		number += 1
		var target := dir.path_join("dem%d_%d.jpg" % [night, number])
		if not _put(target, photo.image.save_jpg_to_buffer(QUALITY)):
			outcome["failed"] = true
			break
		count += 1
		outcome["saved"] += 1
	return outcome


# Ghi ra file tạm rồi đổi tên, để đĩa đầy không để lại ảnh cụt.
static func _put(target: String, bytes: PackedByteArray) -> bool:
	if bytes.is_empty():
		return false
	var tmp := target + ".tmp"
	if SaveFile.write_checked(tmp, bytes) == OK and DirAccess.rename_absolute(tmp, target) == OK:
		return true
	if FileAccess.file_exists(tmp):
		DirAccess.remove_absolute(tmp)
	return false
