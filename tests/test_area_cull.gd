extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_garage_and_alley() -> void:
	eq(AreaCull.can_see(&"nha_xe", Vector3(0, 1.6, 0)), true, "garage from the yard")
	eq(AreaCull.can_see(&"nha_xe", Vector3(6, 11.8, 0)), true, "garage floor from floor 4")
	eq(AreaCull.can_see(&"nha_xe", Vector3(6, 18.6, 0)), false, "garage from the roof")
	eq(AreaCull.can_see(&"hem", Vector3(0, 1.6, 0)), true, "alley from the yard")
	eq(AreaCull.can_see(&"hem", Vector3(6, 15.2, 0)), false, "alley from floor 5")
	eq(AreaCull.can_see(&"hem", Vector3(0, 18.6, 5)), true, "alley from the roof")


func test_upper_floors_from_the_alley() -> void:
	for area: StringName in [&"tang3", &"tang4"]:
		eq(AreaCull.can_see(area, Vector3(0, 1.6, 30)), false, "%s from far down the alley" % area)
		eq(AreaCull.can_see(area, Vector3(0, 1.6, 7)), true, "%s from the gate" % area)
		eq(AreaCull.can_see(area, Vector3(0, 18.6, 0)), true, "%s from the roof" % area)


func test_unknown_area_is_shown() -> void:
	eq(AreaCull.can_see(&"tret", Vector3(0, 18.6, 0)), true, "not listed")


func test_shows_everything_at_the_start_of_a_night() -> void:
	var cull := AreaCull.new()
	var eye := Vector3(0.0, 18.0, 0.0)
	# Bộ đếm có sẵn giá trị lúc tạo, nên phải xoá trước mới thử được show_all().
	cull._hold = 0
	eq(cull.shows(&"nha_xe", eye), false, "hidden once the hold is over")
	cull.show_all()
	eq(cull.shows(&"nha_xe", eye), true, "held")
	cull.free()
