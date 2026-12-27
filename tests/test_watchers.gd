extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_run_ends_in_the_wall() -> void:
	for start in Watchers.PLACES:
		eq(Watchers.along(start, 0), start, "đứng yên")
		eq(Watchers.along(start, start.distance_to(Watchers.TURN)).is_equal_approx(Watchers.TURN), true, "tới chỗ quay")
		eq(Watchers.along(start, 99), Watchers.WALL, "khuất sau tường")
		eq(start.z > -6 and start.z < -4, true, "đứng trong hành lang bắc")
	eq(Watchers.WALL.z < -6.5, true, "tường dày 20 cm che hết người")
	eq(Watchers.gone_at(Watchers.PLACES.size() - 1) < 1.6, true, "chạy nhanh")


func test_seen_through_the_door() -> void:
	# Đứng giữa căn 407 nhìn qua ô cửa rộng 0,9 m thì thấy cả bốn.
	var eye := Vector3(4, 0, 7.4)
	for place in Watchers.PLACES:
		var x := lerpf(eye.x, place.x, (6.0 - eye.z) / (place.z - eye.z))
		eq(absf(x - 4) < 0.42, true, "lọt khung cửa %s" % place)
	eq(OpenRoom.holds(eye), true, "trong phòng")
	eq(OpenRoom.holds(Vector3(4, 0, 5.5)), false, "ngoài hành lang")
	eq(OpenRoom.holds(Vector3(4, 3.4, 7.4)), false, "tầng trên")
