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


func test_night_0_has_no_anomalies() -> void:
	var flow := NightFlow.new(AnomalyDB.load_file(), PLACED, 1)
	eq(flow.night, 0, "starts at 0")
	eq(flow.active_ids(), [], "no anomalies")


func test_only_placed_ids() -> void:
	var db := AnomalyDB.load_file()
	var flow := NightFlow.new(db, PLACED, 1)
	eq(flow.advance(), true, "to night 1")
	eq(flow.night, 1, "night 1")
	eq(&"xe_tren_tran" in db.ids_for_night(1), true, "data has an unplaced one")
	eq(flow.active_ids(), PLACED, "placed only")


func test_stops_after_last_night() -> void:
	var flow := NightFlow.new(AnomalyDB.load_file(), PLACED, 1)
	flow.advance()
	eq(flow.advance(), false, "past last")
	eq(flow.night, 1, "night unchanged")


func test_confirm_text_counts() -> void:
	var n := NightLog.new([])
	n.set_verdict(n.add_photo(null, []).id, PhotoRecord.Verdict.REPORT)
	n.set_verdict(n.add_photo(null, []).id, PhotoRecord.Verdict.ALBUM)
	n.add_photo(null, [])
	n.add_photo(null, [])
	eq(LogBook.confirm_text(n.photos),
			"Báo 1 ảnh sai lệch. 2 ảnh chưa phân loại sẽ bị bỏ. Chốt sổ?", "counts")


func test_confirm_text_no_photos() -> void:
	eq(LogBook.confirm_text(NightLog.new([]).photos),
			"Báo 0 ảnh sai lệch. 0 ảnh chưa phân loại sẽ bị bỏ. Chốt sổ?", "empty")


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
	var slugs: Array[String] = []
	for entry in ReferencePhotos.LIST:
		slugs.append(entry["slug"])
	eq(slugs, ["hanh_lang_bac", "hanh_lang_nam", "can_203", "gieng_troi"], "slugs")
