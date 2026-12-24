extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_only_two_places_have_it() -> void:
	eq(RainFollow.place_at(Vector3(-6.4, 18.6, 0)), 0, "roof")
	eq(RainFollow.place_at(Vector3(9, 18.6, 0)), 0, "stair hut, looking out")
	eq(RainFollow.place_at(Vector3(0, 1.6, 30)), 1, "alley")
	eq(RainFollow.place_at(Vector3(0, 1.6, 5)), 1, "behind the gate")
	eq(RainFollow.place_at(Vector3(0, 1.6, -5)), 1, "far side of the yard")
	eq(RainFollow.place_at(Vector3(0, 5.0, 5)), -1, "second floor")
	eq(RainFollow.place_at(Vector3(-12, 1.6, 0)), -1, "garage")
	eq(RainFollow.place_at(Vector3(6, 15.2, 0)), -1, "fifth floor")


func test_no_step_in_loudness_across_the_yard() -> void:
	var last := RainFollow.loudness(Vector3(0, 1.6, -5.9))
	var biggest := 0.0
	for i in 160:
		var now := RainFollow.loudness(Vector3(0, 1.6, -5.9 + 0.1 * i))
		biggest = maxf(biggest, absf(now - last))
		last = now
	eq(biggest < 1.0, true, "biggest step %.1f dB" % biggest)
	eq(last, RainFollow.LOUD_DB, "full in the alley")
	eq(RainFollow.loudness(Vector3(0, 1.6, -5.9)) < -55.0, true, "silent at the north wall")
	eq(RainFollow.loudness(Vector3(-6.4, 18.6, 0)), RainFollow.LOUD_DB, "full on the roof")


func test_roof_over_503_joins_the_main_roof() -> void:
	eq(RainFollow.place_at(Vector3(0, 18.6, -10)), 0, "over 503")
	eq(RainFollow.place_at(Vector3(0, 18.6, -5)), 0, "main roof")
	eq(RainFollow.loudness(Vector3(0, 18.6, -10)), RainFollow.LOUD_DB, "as loud there")


func test_rain_stays_in_the_open() -> void:
	for eye: Vector3 in [Vector3(9, 18.6, 0), Vector3(-6.9, 18.6, -5.9), Vector3(0, 1.6, 3), Vector3(2.2, 1.6, 45)]:
		var place: Dictionary = RainFollow.PLACES[RainFollow.place_at(eye)]
		var sky: Rect2 = place.sky
		eq(sky.grow(0.001).encloses(RainFollow.clip(sky, eye, RainFollow.HALF)), true, "sky %s" % eye)
		var area: Rect2 = place.floors[RainFollow.nearest(place.floors, eye)]
		eq(area.grow(0.001).encloses(RainFollow.clip(area, eye, RainFollow.RING_HALF)), true, "rings %s" % eye)


func test_box_follows_the_camera() -> void:
	var area := RainFollow.clip(Rect2(-50, -50, 100, 100), Vector3(3, 1, -7), 6.0)
	eq(area.get_center().is_equal_approx(Vector2(3, -7)), true, "center")
	eq(area.size.is_equal_approx(Vector2(12, 12)), true, "size")


func test_nearest_floor() -> void:
	var floors: Array = RainFollow.PLACES[0].floors
	eq(RainFollow.nearest(floors, Vector3(-6, 18.6, 0)), 0, "west")
	eq(RainFollow.nearest(floors, Vector3(6, 18.6, 0)), 1, "east")
	eq(RainFollow.nearest(floors, Vector3(0, 18.6, -10)), 4, "flat 503")
