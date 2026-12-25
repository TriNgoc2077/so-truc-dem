extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func _run_at(night: int) -> RunState:
	var run := RunState.new()
	run.night = night
	return run


func test_continue_says_which_night() -> void:
	eq(GameMenu.continue_text(_run_at(0)), "Chơi tiếp (Ca làm quen)", "training")
	eq(GameMenu.continue_text(_run_at(3)), "Chơi tiếp (Đêm 3)", "night")
	eq(GameMenu.continue_text(_run_at(RunState.LAST_NIGHT)), "Chơi tiếp (Đêm 5)", "last")
	eq(GameMenu.continue_text(_run_at(RunState.LAST_NIGHT + 1)), "Chơi tiếp (Sau đêm cuối)", "over")


func test_question_says_what_happens_to_the_save() -> void:
	var replaced := GameMenu.question_text(_run_at(2), true)
	eq(replaced.contains("Đêm 2") and replaced.contains("bị thay"), true, "replaced")
	var kept := GameMenu.question_text(_run_at(2), false)
	eq(kept.contains("giữ nguyên") and kept.contains("không được lưu"), true, "kept")
	eq(replaced.contains("ca này sẽ mất"), false, "between shifts")
	eq(GameMenu.question_text(_run_at(2), true, true).contains("Ảnh chụp trong ca này sẽ mất."), true, "mid shift")
