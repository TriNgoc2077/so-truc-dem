extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	# Comparing unrelated types with == is a runtime error, so check types first.
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func _wait(progress: EndingProgress, seconds: float, outside := false, on_box := false) -> void:
	for i in roundi(seconds * 10.0):
		progress.tick(0.1, outside, on_box)


func test_leave_ends_outside_in_daylight() -> void:
	var progress := EndingProgress.new(EndingProgress.LEAVE)
	_wait(progress, EndingProgress.DAWN_SECONDS + 1.0)
	eq(progress.dawn, 1.0, "full dawn")
	eq(progress.is_done(), false, "still inside")
	_wait(progress, 0.1, true)
	eq(progress.is_done(), true, "walked out")


func test_leaving_early_waits_only_a_moment() -> void:
	var progress := EndingProgress.new(EndingProgress.LEAVE)
	_wait(progress, 0.5, true)
	eq(progress.is_done(), false, "still dark")
	_wait(progress, 0.5)
	eq(progress.is_done(), false, "stepped back in")
	_wait(progress, EndingProgress.HURRY_SECONDS, true)
	eq(progress.is_done(), true, "dawn hurried")


func test_stay_needs_note_box_and_seat() -> void:
	var progress := EndingProgress.new(EndingProgress.STAY)
	progress.sit()
	eq(progress.is_done(), false, "nothing seen")
	progress.read_note()
	progress.sit()
	eq(progress.is_done(), false, "note only")
	_wait(progress, EndingProgress.LOOK_SECONDS / 2.0, false, true)
	_wait(progress, 0.1)
	_wait(progress, EndingProgress.LOOK_SECONDS / 2.0, false, true)
	eq(progress.can_sit(), false, "a glance is not enough")
	_wait(progress, EndingProgress.LOOK_SECONDS + 0.2, false, true)
	eq(progress.can_sit(), true, "both seen")
	eq(progress.is_done(), false, "not seated")
	progress.sit()
	eq(progress.is_done(), true, "seated")


func test_stay_in_the_other_order() -> void:
	var progress := EndingProgress.new(EndingProgress.STAY)
	_wait(progress, EndingProgress.LOOK_SECONDS + 0.2, false, true)
	eq(progress.can_sit(), false, "box only")
	progress.read_note()
	eq(progress.can_sit(), true, "then note")


func test_stay_never_ends_at_the_gate() -> void:
	var progress := EndingProgress.new(EndingProgress.STAY)
	_wait(progress, 1.0, true)
	eq(progress.is_done(), false, "outside")
	eq(progress.take_hint(), EndingProgress.HINT_NOTE, "hint at once")
	_wait(progress, 1.0, true)
	eq(progress.take_hint(), "", "not every frame")


func test_hints_come_slowly_and_name_what_is_left() -> void:
	var progress := EndingProgress.new(EndingProgress.STAY)
	_wait(progress, EndingProgress.HINT_SECONDS - 1.0)
	eq(progress.take_hint(), "", "too early")
	_wait(progress, 1.5)
	eq(progress.take_hint(), EndingProgress.HINT_NOTE, "note first")
	eq(progress.take_hint(), "", "once")
	progress.read_note()
	eq(progress.hint(), EndingProgress.HINT_BOX, "then the box")
	_wait(progress, EndingProgress.LOOK_SECONDS + 0.2, false, true)
	eq(progress.hint(), EndingProgress.HINT_SEAT, "then the seat")
	var leave := EndingProgress.new(EndingProgress.LEAVE)
	_wait(leave, EndingProgress.HINT_SECONDS + 1.0)
	eq(leave.take_hint(), EndingProgress.HINT_LEAVE, "leave")


func test_looks_at() -> void:
	var eye := Vector3(-3.8, 1.6, -4.6)
	var at := Vector3(-3.82, 1.545, -5.841)
	eq(EndingProgress.looks_at(eye, Vector3.FORWARD, at), true, "in front")
	eq(EndingProgress.looks_at(eye, Vector3.BACK, at), false, "behind")
	eq(EndingProgress.looks_at(eye, Vector3.RIGHT, at), false, "aside")
	eq(EndingProgress.looks_at(eye + Vector3(0.0, 0.0, 2.0), Vector3.FORWARD, at), false, "too far")


func test_texts() -> void:
	for kind: StringName in [EndingProgress.LEAVE, EndingProgress.STAY]:
		eq(ShiftNotes.ending_text(kind, "note") != "", true, "note %s" % kind)
	eq(ShiftNotes.ending_text(EndingProgress.LEAVE, "aside"), "", "Bảy signs himself")
	eq(ShiftNotes.ending_text(EndingProgress.STAY, "aside") != "", true, "whose hand")
	eq(EndScreen.count_text(7), "Đã tìm được 7 trên 20 sai lệch", "count")
	eq(LogBook.footer_text(false, "", true), "", "nothing left to submit")


func test_kinds_match_the_run() -> void:
	var run := RunState.new()
	eq(run.ending(), EndingProgress.LEAVE, "leave")
	run.encroachment = RunState.LEAVE_MAX + 1
	eq(run.ending(), EndingProgress.STAY, "stay")


func test_film_cuts() -> void:
	var at := [0.0, 3.0, 6.0, 9.0, 12.0, 15.5, 17.0, 21.0, 21.8, 29.0]
	for i in at.size():
		eq(LossFilm.shot_at(at[i]), i, "đầu đoạn")
		eq(LossFilm.shot_at(at[i] - 0.001), maxi(0, i - 1), "trước khi cắt")


func test_film_text_and_skip() -> void:
	eq(LossFilm.obituary(0), "", "chưa gõ")
	eq(LossFilm.obituary(1.9), "Cáo phó đã điền tên.", "dòng đầu")
	eq(LossFilm.obituary(7), "Cáo phó đã điền tên.\nNgười trực ca đêm: bạn.\n3 giờ 40 sáng.", "hết")
	eq(LossFilm.hold(0.9, false, 0.2), 0.0, "nhả phím")
	eq(LossFilm.hold(0.9, true, 0.1), 1.0, "giữ đủ")
