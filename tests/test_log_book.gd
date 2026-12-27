extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_opening_line() -> void:
	var db := AnomalyDB.load_file()
	eq(LogBook.opening_text(db.opening_on(0)), "", "tutorial night")
	eq(LogBook.opening_text(db.opening_on(1)), "Đêm nay mở thêm: Nhà xe", "night 1")
	eq(LogBook.opening_text(db.opening_on(4)), "Đêm nay mở thêm: Tầng 5, Sân thượng", "night 4")


func test_footer() -> void:
	eq(LogBook.footer_text(true, ""), "", "at the desk, no news")
	eq(LogBook.footer_text(false, ""), "Về bàn trực để chốt sổ", "away")
	eq(LogBook.footer_text(false, "Tin"), "Tin\nVề bàn trực để chốt sổ", "away with news")
	eq(LogBook.footer_text(true, "Tin"), "Tin", "news only")


func test_shift_notes() -> void:
	eq(ShiftNotes.text(0), "Đêm nay yên. Đi một vòng cho quen, nhìn kỹ mọi thứ lúc còn bình thường. Bảy.",
			"training shift")
	for night in range(1, RunState.LAST_NIGHT + 1):
		eq(ShiftNotes.text(night).ends_with("Bảy."), true, "night %d" % night)
		eq(ShiftNotes.aside(night),
				"Nét chữ đêm này giống chữ của bạn." if night == 5 else "", "aside %d" % night)


func test_reference_columns() -> void:
	eq(LogBook.reference_columns(1), 1, "one zoomed photo fills the page")
	eq(LogBook.reference_columns(4), 2, "four fit on one page")
	eq(LogBook.reference_columns(15), 3, "many scroll")


func test_story_papers() -> void:
	var all := ShiftNotes.papers()
	eq(all.size(), 14, "đủ giấy")
	var ids := []
	for night in range(1, 6):
		for place: String in ["ban_truc", "hop_thu", str(103 + night * 100)]:
			var id := ("ban_" if place == "ban_truc" else "thu_") + str(night)
			if place.is_valid_int():
				if night == 5:
					continue
				id = "can_" + place
			eq(ShiftNotes.next_paper(all, place, night - 1, ids).get("id") == id, false, id)
			var page := ShiftNotes.next_paper(all, place, 5, ids)
			eq(page.get("id"), id, "cũ nhất chưa đọc")
			eq(int(page.night), night, id)
			ids.append(id)
			eq(ShiftNotes.next_paper(all, place, night, ids).id, id, "đọc hết")
	eq(all.map(func(p: Dictionary) -> String: return p.id), ids, "thứ tự trong sổ")


func test_papers_fit_720p() -> void:
	# canvas_items thu cả trang từ 1920×1080 xuống 1280×720.
	var game: Node = load("res://src/main/main.tscn").instantiate()
	var frame: Control = game.get_node("GiaoDien/Giay/Nen")
	var scale := 720.0 / float(ProjectSettings.get_setting("display/window/size/viewport_height", 1080))
	var width := 1280.0 * (frame.anchor_right - frame.anchor_left) / scale
	var height := 720.0 * (frame.anchor_bottom - frame.anchor_top) / scale
	for paper: Dictionary in ShiftNotes.papers():
		game._fill_story(paper, "Đã cất vào mục Giấy tờ (Tab).")
		for key: String in ["Ten", "Truyen", "Bao", "Dong"]:
			var label: Label = frame.get_node(key)
			label.offset_right += width * (label.anchor_right - label.anchor_left) - label.size.x
			eq(label.text.is_empty(), false, paper.id + " " + key)
			var available := height * (label.anchor_bottom - label.anchor_top)
			eq(label.get_minimum_size().y <= available, true, paper.id + " " + key)
	game.free()
