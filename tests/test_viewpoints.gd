extends RefCounted
# Góc ngắm đẹp: hàm nhận ra góc từ vị trí, hướng máy, góc nhìn và đêm.

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func _one() -> Viewpoints:
	var made := Viewpoints.new()
	made.views.append({"id": &"a", "name": "Góc A", "eye": Vector3(0.0, 1.6, 0.0),
			"target": Vector3(0.0, 1.6, -10.0), "radius": 1.0, "angle": 18.0, "night": 2})
	return made


func _from(spot: Vector3, at: Vector3) -> Transform3D:
	return Transform3D(Basis.IDENTITY, spot).looking_at(at, Vector3.UP)


func test_an_ordinary_photo_counts() -> void:
	var views := _one()
	var target := Vector3(0.0, 1.6, -10.0)
	var eye := Vector3(0.0, 1.6, 0.0)
	eq(views.identify(_from(eye, target), 50.0, 2), &"a", "dead on")
	eq(views.identify(_from(eye + Vector3(0.7, 0.2, 0.5), target + Vector3(2.0, 1.0, 0.0)), 50.0, 5),
			&"a", "a bit off")
	eq(views.name_of(&"a"), "Góc A", "name")
	eq(views.name_of(&"b"), "", "unknown")


func test_what_does_not_count() -> void:
	var views := _one()
	var target := Vector3(0.0, 1.6, -10.0)
	var eye := Vector3(0.0, 1.6, 0.0)
	eq(views.identify(_from(eye, target), 50.0, 1), &"", "area still shut")
	eq(views.identify(_from(eye + Vector3(1.5, 0.0, 0.0), target), 50.0, 2), &"", "too far aside")
	eq(views.identify(_from(eye + Vector3(0.0, 3.4, 0.0), target), 50.0, 2), &"", "another floor")
	eq(views.identify(_from(eye, Vector3(6.0, 1.6, -10.0)), 50.0, 2), &"", "aimed away")
	eq(views.identify(_from(eye, Vector3(2.5, 1.6, -10.0)), 20.0, 2), &"", "outside a narrow frame")


func test_the_eight_views_are_found_from_their_stands() -> void:
	var views := Viewpoints.load_file()
	eq(views.views.size(), 8, "views")
	for view in views.views:
		var camera := _from(view["eye"], view["target"])
		eq(views.identify(camera, PhoneCamera.PHONE_FOV, int(view["night"])), view["id"], str(view["id"]))
