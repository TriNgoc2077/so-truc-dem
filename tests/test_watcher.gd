extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_run_ends_in_the_far_wall() -> void:
	eq(Watcher.along(0), Watcher.PLACE, "đứng yên")
	eq(Watcher.along(0.5).is_equal_approx(Watcher.WALL), true, "nửa giây là tới tường")
	eq(Watcher.along(9).is_equal_approx(Watcher.WALL), true, "không chạy quá")
	eq(Watcher.WALL.x < -7.4, true, "khuất sau mặt tường tây")
	var before := Watcher.PLACE.x
	for i in range(1, 11):
		var at := Watcher.along(i * 0.05)
		eq(at.x < before, true, "luôn sang trái")
		eq(at.z > -5.2 and at.z < -4.3, true, "trong hành lang bắc")
		before = at.x


func test_seen_through_the_door() -> void:
	# Đứng giữa căn 407 nhìn qua ô cửa rộng 0,9 m.
	var eye := Vector3(4, 0, 7.4)
	var x := lerpf(eye.x, Watcher.PLACE.x, (6.0 - eye.z) / (Watcher.PLACE.z - eye.z))
	eq(absf(x - 4) < 0.42, true, "lọt khung cửa")
	eq(OpenRoom.holds(eye), true, "trong phòng")
	eq(OpenRoom.holds(Vector3(4, 0, 5.5)), false, "ngoài hành lang")
	eq(OpenRoom.holds(Vector3(4, 3.4, 7.4)), false, "tầng trên")
