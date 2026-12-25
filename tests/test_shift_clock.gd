extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_starts_at_22_with_the_start_area_visited() -> void:
	var clock := ShiftClock.new(&"san")
	eq(clock.text(), "22:00", "start")
	clock.on_area(&"san")
	eq(clock.text(), "22:00", "already there")


func test_first_visit_and_photo_move_it() -> void:
	var clock := ShiftClock.new(&"san")
	clock.on_area(&"tret")
	eq(clock.text(), "22:25", "new area")
	clock.on_area(&"tret")
	eq(clock.text(), "22:25", "same area again")
	clock.on_photo()
	eq(clock.text(), "22:32", "photo")
	for area: StringName in [&"tang2", &"nha_xe", &"tang3"]:
		clock.on_area(area)
	eq(clock.text(), "23:47", "three more")
	clock.on_area(&"tang4")
	eq(clock.text(), "00:12", "past midnight")


func test_stops_at_04_50() -> void:
	var clock := ShiftClock.new()
	for area: StringName in [&"san", &"tret", &"tang2", &"nha_xe", &"tang3", &"tang4", &"tang5",
			&"san_thuong", &"hem"]:
		clock.on_area(area)
	for i in 40:
		clock.on_photo()
	eq(clock.text(), "04:50", "capped")
