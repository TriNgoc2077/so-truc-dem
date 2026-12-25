extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	# Comparing unrelated types with == is a runtime error, so check types first.
	var nullable := [TYPE_NIL, TYPE_OBJECT]
	var comparable := typeof(actual) == typeof(expected) \
			or (typeof(actual) in nullable and typeof(expected) in nullable)
	if not comparable or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_counts():
	eq(PhoneCamera.counts(true, 3.0, 5.0, false), true, "clear shot")
	eq(PhoneCamera.counts(true, 5.1, 5.0, false), false, "too far")
	eq(PhoneCamera.counts(true, 3.0, 5.0, true), false, "through wall")
	eq(PhoneCamera.counts(false, 3.0, 5.0, false), false, "out of frame")


func test_photo_area() -> void:
	var wide := Vector2(1920, 1080)
	eq(PhoneCamera.photo_rect(wide), Rect2(0, 0, 1920, 1080), "16:9 keeps all")
	eq(PhoneCamera.photo_rect(Vector2(2000, 900)), Rect2(200, 0, 1600, 900), "wide window")
	eq(PhoneCamera.photo_rect(Vector2(1600, 1200)), Rect2(0, 150, 1600, 900), "tall window")
	eq(PhoneCamera.in_photo(Vector2(960, 540), wide), true, "centre")
	eq(PhoneCamera.in_photo(Vector2(90, 540), wide), false, "left margin")
	eq(PhoneCamera.in_photo(Vector2(960, 1040), wide), false, "bottom margin")


func test_set_odd() -> void:
	var anomaly := Anomaly.new()
	var normal := Node3D.new()
	var odd := Node3D.new()
	anomaly.add_child(normal)
	anomaly.add_child(odd)
	anomaly.normal_node = normal
	anomaly.odd_node = odd
	anomaly.set_odd(true)
	eq([anomaly.is_odd, normal.visible, odd.visible], [true, false, true], "odd")
	anomaly.set_odd(false)
	eq([anomaly.is_odd, normal.visible, odd.visible], [false, true, false], "normal")
	anomaly.normal_node = null
	anomaly.set_odd(true)
	eq(odd.visible, true, "one state only")
	anomaly.free()


func test_aim_points() -> void:
	var anomaly := Anomaly.new()
	eq(anomaly.aim_points().size(), 0, "none")
	var extra := Marker3D.new()
	var target := Marker3D.new()
	var odd := Node3D.new()
	var inside := Marker3D.new()
	anomaly.add_child(extra)
	anomaly.add_child(target)
	anomaly.add_child(odd)
	odd.add_child(inside)
	anomaly.target = target
	var points := anomaly.aim_points()
	eq(points.size(), 2, "direct markers only, target once")
	eq(points[0], target, "target first")
	eq(points[1], extra, "then the extra one")
	anomaly.free()
