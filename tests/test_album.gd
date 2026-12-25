extends RefCounted
# Ảnh trong album trên đĩa. Mỗi test dùng một thư mục riêng trong user:// và chỉ xoá trong đó.

var fails: Array[String] = []
var checks := 0

var _dir := ""


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func _start() -> String:
	_dir = "user://thu_album_%d_%d" % [Time.get_ticks_usec(), randi()]
	return _dir


func _finish() -> void:
	if not DirAccess.dir_exists_absolute(_dir):
		return
	for file in DirAccess.get_files_at(_dir):
		DirAccess.remove_absolute(_dir.path_join(file))
	DirAccess.remove_absolute(_dir)


func _photos(verdicts: Array) -> Array[PhotoRecord]:
	var photos: Array[PhotoRecord] = []
	for verdict: PhotoRecord.Verdict in verdicts:
		var photo := PhotoRecord.new()
		photo.id = photos.size() + 1
		photo.image = Image.create_empty(16, 9, false, Image.FORMAT_RGB8)
		photo.verdict = verdict
		photos.append(photo)
	return photos


func _names(dir: String) -> Array:
	return AlbumFiles.list(dir).map(func(path: String) -> String: return path.get_file())


func _touch(name: String) -> void:
	DirAccess.make_dir_recursive_absolute(_dir)
	var file := FileAccess.open(_dir.path_join(name), FileAccess.WRITE)
	file.store_string("x")
	file.close()


func test_saves_only_album_photos() -> void:
	var dir := _start()
	eq(_names(dir), [], "no folder yet")
	var outcome := AlbumFiles.save(_photos([PhotoRecord.Verdict.ALBUM, PhotoRecord.Verdict.REPORT,
			PhotoRecord.Verdict.PENDING, PhotoRecord.Verdict.ALBUM]), 2, dir)
	eq(outcome, {"saved": 2, "full": false, "failed": false}, "outcome")
	eq(_names(dir), ["dem2_1.jpg", "dem2_2.jpg"], "files")
	_finish()


func test_one_automatic_photo_per_viewpoint_after_the_marked_ones() -> void:
	var dir := _start()
	var photos := _photos([PhotoRecord.Verdict.PENDING, PhotoRecord.Verdict.PENDING,
			PhotoRecord.Verdict.ALBUM])
	photos[0].viewpoint = &"hop_thu"
	photos[1].viewpoint = &"hop_thu"
	eq(AlbumFiles.save(photos, 1, dir)["saved"], 2, "marked one and one view")
	eq(_names(dir), ["dem1_1.jpg", "dem1_2_hop_thu.jpg"], "marked first")
	eq(AlbumFiles.save(photos.slice(0, 2), 2, dir)["saved"], 0, "view already in the album")
	_finish()


func test_view_photos_never_push_out_marked_ones() -> void:
	var dir := _start()
	for i in AlbumFiles.MAX_PHOTOS - 1:
		_touch("dem1_%d.jpg" % (i + 1))
	var photos := _photos([PhotoRecord.Verdict.PENDING, PhotoRecord.Verdict.ALBUM])
	photos[0].viewpoint = &"hop_thu"
	eq(AlbumFiles.save(photos, 2, dir), {"saved": 1, "full": true, "failed": false}, "one fits")
	eq(_names(dir).has("dem2_1.jpg"), true, "the marked one")
	_finish()


func test_numbering_continues_and_never_overwrites() -> void:
	var dir := _start()
	_touch("dem1_2.jpg")
	_touch("dem1_10.jpg")
	_touch("dem0_7.jpg")
	_touch("ghi_chu.txt")
	AlbumFiles.save(_photos([PhotoRecord.Verdict.ALBUM]), 1, dir)
	eq(_names(dir), ["dem0_7.jpg", "dem1_2.jpg", "dem1_10.jpg", "dem1_11.jpg"], "by night, number")
	eq(FileAccess.get_file_as_string(dir.path_join("dem1_10.jpg")), "x", "old photo untouched")
	_finish()


func test_cap_keeps_the_old_photos() -> void:
	var dir := _start()
	for i in AlbumFiles.MAX_PHOTOS - 1:
		_touch("dem1_%d.jpg" % (i + 1))
	var photos := _photos([PhotoRecord.Verdict.ALBUM, PhotoRecord.Verdict.ALBUM])
	eq(AlbumFiles.save(photos, 2, dir), {"saved": 1, "full": true, "failed": false}, "one fits")
	eq(AlbumFiles.save(photos, 3, dir), {"saved": 0, "full": true, "failed": false}, "none fits")
	eq(AlbumFiles.list(dir).size(), AlbumFiles.MAX_PHOTOS, "size")
	eq(FileAccess.get_file_as_string(dir.path_join("dem1_1.jpg")), "x", "oldest kept")
	_finish()


func test_unwritable_folder_is_reported() -> void:
	var dir := _start()
	_touch("chan")
	# Chỗ của thư mục đã là một file thường nên không ghi được gì vào đó.
	var outcome := AlbumFiles.save(_photos([PhotoRecord.Verdict.ALBUM]), 1, dir.path_join("chan"))
	eq(outcome, {"saved": 0, "full": false, "failed": true}, "outcome")
	_finish()


func test_page_and_caption() -> void:
	eq(AlbumPage.page_count(0), 1, "empty")
	eq(AlbumPage.page_count(12), 1, "one page")
	eq(AlbumPage.page_count(13), 2, "two pages")
	eq(AlbumPage.caption_text(0, 3), "Ca làm quen, tấm 3", "training shift")
	eq(AlbumPage.caption_text(4, 1), "Đêm 4, tấm 1", "night")
