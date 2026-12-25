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


func test_a_view_photo_is_never_a_wrong_one() -> void:
	var active: Array[StringName] = [&"x"]
	var none: Array[StringName] = []
	var night_log := NightLog.new(active, 1)
	var scenic := night_log.add_photo(null, none, &"hop_thu")
	var plain := night_log.add_photo(null, none)
	var odd := night_log.add_photo(null, active, &"hop_thu")
	for photo in [scenic, plain, odd]:
		night_log.set_verdict(photo.id, PhotoRecord.Verdict.REPORT)
	var result := night_log.submit()
	eq(result.wrong_photo_ids.size(), 1, "only the plain one")
	eq(result.wrong_photo_ids.has(plain.id), true, "plain is wrong")
	eq(result.found.has(&"x"), true, "anomaly still counts")


func test_album_name_keeps_the_view() -> void:
	eq(AlbumFiles.parse("user://album/dem2_3_hop_thu.jpg")["viewpoint"], &"hop_thu", "view")
	eq(AlbumFiles.parse("user://album/dem2_3.jpg")["viewpoint"], &"", "old name")
	eq(AlbumFiles.parse("user://album/dem2_3_hop_thu.jpg")["number"], 3, "number")
	eq(AlbumPage.caption_text(1, 2, "Góc A"), "Đêm 1, tấm 2\nGóc A", "caption")


func test_save_keeps_views() -> void:
	var run := RunState.new()
	run.views.append(&"hop_thu")
	var back := RunState.from_dict(run.to_dict())
	eq(back.views, run.views, "round trip")
	var old := run.to_dict()
	old.erase("views")
	eq(RunState.from_dict(old).views.size(), 0, "old save loads")
	var spoiled := run.to_dict()
	spoiled["views"] = [3, "", "hop_thu", "hop_thu"]
	eq(RunState.from_dict(spoiled).views, run.views, "bad entries are skipped")
	spoiled["views"] = "hop_thu"
	eq(RunState.from_dict(spoiled).views.size(), 0, "not a list")
