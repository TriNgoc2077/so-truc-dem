extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	# Comparing unrelated types with == is a runtime error, so check types first.
	var nullable := [TYPE_NIL, TYPE_OBJECT]
	var comparable := typeof(actual) == typeof(expected) \
			or (typeof(actual) in nullable and typeof(expected) in nullable)
	if not comparable or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


const PLACED: Array[StringName] = [&"so_phong_trung", &"dep_quay_ra", &"di_anh_nhin"]


func _flow(run := RunState.new()) -> NightFlow:
	return NightFlow.new(AnomalyDB.load_file(), PLACED, run)


func test_night_0_has_no_anomalies() -> void:
	var flow := _flow()
	eq(flow.night, 0, "starts at 0")
	eq(flow.active_ids(), [], "no anomalies")


func test_only_placed_ids() -> void:
	var run := RunState.new()
	run.night = 1
	var flow := _flow(run)
	eq(flow.night, 1, "night read from the run")
	eq(&"xe_tren_tran" in AnomalyDB.load_file().ids_for_night(1), true, "data has an unplaced one")
	eq(flow.active_ids(), PLACED, "placed only")


func test_unplaced_anomalies_are_not_missed() -> void:
	var run := RunState.new()
	run.night = 2
	var flow := _flow(run)
	eq(flow.submit(flow.start_night()).missed, [], "nothing placed on night 2")
	eq(run.encroachment, 0, "nothing added")


func test_submit_applies_and_advances_once() -> void:
	var run := RunState.new()
	run.night = 1
	var flow := _flow(run)
	var night_log := flow.start_night()
	var result := flow.submit(night_log)
	eq(result.night, 1, "result keeps the submitted night")
	eq(flow.night, 2, "already on the next night")
	eq(run.encroachment, 3, "three missed")
	eq(flow.submit(night_log), null, "second submit")
	eq(run.encroachment, 3, "not counted twice")
	eq(flow.night, 2, "not advanced twice")


func test_over_after_the_last_night() -> void:
	var run := RunState.new()
	run.night = RunState.LAST_NIGHT
	var flow := _flow(run)
	eq(flow.is_over(), false, "last night still to play")
	flow.submit(flow.start_night())
	eq(flow.is_over(), true, "over")


func test_confirm_text_counts() -> void:
	var n := NightLog.new([])
	n.set_verdict(n.add_photo(null, []).id, PhotoRecord.Verdict.REPORT)
	n.set_verdict(n.add_photo(null, []).id, PhotoRecord.Verdict.ALBUM)
	n.add_photo(null, [])
	n.add_photo(null, [])
	eq(LogBook.confirm_text(n.photos),
			"Báo 1 ảnh sai lệch. 2 ảnh chưa phân loại sẽ không được tính. Chốt sổ?", "counts")


func test_confirm_text_no_photos() -> void:
	eq(LogBook.confirm_text(NightLog.new([]).photos),
			"Chưa có ảnh nào. Chốt sổ trống?", "empty")
	var n := NightLog.new([])
	n.set_verdict(n.add_photo(null, []).id, PhotoRecord.Verdict.ALBUM)
	eq(LogBook.confirm_text(n.photos),
			"Báo 0 ảnh sai lệch. 0 ảnh chưa phân loại sẽ không được tính. Chốt sổ?", "album only")


func test_result_text_without_anomalies() -> void:
	var db := AnomalyDB.load_file()
	var n := NightLog.new([])
	eq(LogBook.result_text(n.submit(), db),
			"Đêm nay không có gì sai lệch.\n\nKhông có ảnh báo nhầm.", "clean")
	n.set_verdict(n.add_photo(null, []).id, PhotoRecord.Verdict.REPORT)
	eq(LogBook.result_text(n.submit(), db),
			"Đêm nay không có gì sai lệch.\n\nẢnh báo nhầm: 1", "wrong photo")


func test_result_text_names() -> void:
	var db := AnomalyDB.load_file()
	var n := NightLog.new([&"dep_quay_ra", &"di_anh_nhin"])
	n.set_verdict(n.add_photo(null, [&"dep_quay_ra"]).id, PhotoRecord.Verdict.REPORT)
	var text := LogBook.result_text(n.submit(), db)
	eq(text.contains("Tìm thấy 1 sai lệch:\n  - Đôi dép quay ra ngoài"), true, "found")
	eq(text.contains("Bỏ sót:\n  - Di ảnh nhìn ra cửa"), true, "missed")


func test_reference_list() -> void:
	var db := AnomalyDB.load_file()
	var slugs: Array[String] = []
	var by_night: Array[int] = [0, 0, 0, 0, 0, 0]
	for entry in ReferencePhotos.LIST:
		slugs.append(entry["slug"])
		for night in 6:
			by_night[night] += int(entry["area"] in db.open_areas(night))
	eq(slugs, ["hanh_lang_bac", "hanh_lang_nam", "can_203", "gieng_troi", "mieu", "thang_may", "nha_xe",
			"tang3_bac", "tang3_nam", "tang4_bac", "can_403", "can_403_tivi", "can_503", "san_thuong",
			"hem"] as Array[String], "slugs")
	eq(by_night, [6, 7, 9, 12, 14, 15] as Array[int], "photos of open areas each night")


func test_all_twenty_come_four_a_night_and_leave() -> void:
	var db := AnomalyDB.load_file()
	var placed: Array[StringName] = []
	for night in range(1, RunState.LAST_NIGHT + 1):
		placed.append_array(db.ids_for_night(night))
	eq(placed.size(), 20, "twenty")
	var flow := NightFlow.new(db, placed, RunState.new())
	flow.submit(flow.start_night())
	var before: Array[StringName] = []
	for night in range(1, RunState.LAST_NIGHT + 1):
		var now := flow.active_ids()
		eq(now.size(), 4, "four on night %d" % night)
		for ident in now:
			eq(ident in before, false, "%s left over" % ident)
		before.append_array(now)
		flow.submit(flow.start_night())
