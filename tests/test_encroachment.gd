extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	# Comparing unrelated types with == is a runtime error, so check types first.
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_tables_cover_every_level() -> void:
	var top := RunState.LEVELS.size()
	eq(Encroachment.TOP, top, "top level")
	for table: Array[float] in [Encroachment.EXPOSURE, Encroachment.SATURATION, Encroachment.FOG,
			Encroachment.LAMP_FLOOR_2, Encroachment.LAMP_GARAGE]:
		eq(table.size(), top + 1, "one value per level")


func test_sounds_are_sparse() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var good := true
	for i in 200:
		var wait := Encroachment.next_wait(rng)
		good = good and wait >= Encroachment.QUIET_MIN and wait <= Encroachment.QUIET_MAX
	eq(good, true, "waits in range")


func test_extension_space() -> void:
	eq(Encroachment.in_extension(Vector3(9.0, 10.2, -5.0)), true, "inside")
	eq(Encroachment.in_extension(Vector3(5.0, 10.2, -5.0)), false, "old corridor")
	eq(Encroachment.in_extension(Vector3(9.0, 6.8, -5.0)), false, "floor below")
	eq(Encroachment.in_extension(Vector3(9.0, 10.2, 0.0)), false, "stairs")


func test_level_line_goes_before_the_signature() -> void:
	eq(ShiftNotes.with_line("Đêm nay yên. Bảy.", "Khỏi chụp."), "Đêm nay yên. Khỏi chụp. Bảy.", "signed")
	eq(ShiftNotes.with_line("Đêm nay yên. Bảy.", ""), "Đêm nay yên. Bảy.", "level 0")
	eq(ShiftNotes.with_line("", "Khỏi chụp."), "Khỏi chụp.", "no note")


func test_every_level_above_zero_has_a_line() -> void:
	eq(ShiftNotes.level_line(0), "", "level 0")
	for level in range(1, Encroachment.TOP + 1):
		eq(ShiftNotes.level_line(level).contains("khỏi chụp"), true, "level %d" % level)
