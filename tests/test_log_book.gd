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
