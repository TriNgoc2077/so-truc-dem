extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_schedule() -> void:
	eq(GlimpseDirector.FIRST, 90.0, "đầu đêm")
	eq(GlimpseDirector.GAP, 180.0, "khoảng nghỉ")
	var used: Array[StringName] = []
	eq(GlimpseDirector.due(0.01, used, &"san", &""), false, "chưa tới")
	eq(GlimpseDirector.due(0.0, used, &"san", &""), true, "vừa đủ")
	used.append(&"san")
	eq(GlimpseDirector.due(-5, used, &"san", &""), false, "không lặp")
	used.append(&"nup")
	eq(GlimpseDirector.due(-5, used, &"chay", &""), false, "đủ hai lần")
	eq(GlimpseDirector.due(90, used, &"chay", &"chay"), true, "thử riêng")


func test_open_areas() -> void:
	var view := {"night": 1, "from": "tang2", "to": "tang3", "id": "gieng"}
	var db := AnomalyDB.load_file()
	for night in range(6):
		eq(GlimpseDirector.eligible(view, night, db.open_areas(night)), night in [2, 3, 4], str(night))
	eq(GlimpseDirector.eligible(view, 3, [&"tang3"]), false, "khóa chỗ nhìn")


func test_visibility() -> void:
	eq(Glimpse.can_start(8, 80, true), true, "ngoài khung")
	eq(Glimpse.can_start(7.99, 90, true), false, "quá gần")
	eq(Glimpse.can_start(9, 79, true), false, "mép màn hình rộng")
	eq(Glimpse.can_start(9, 90, false), false, "bị che")
	eq(Glimpse.watched(0.29, 0.1, false, true), 0.0, "quay đi")
	eq(Glimpse.watched(0.29, 0.1, true, false), 0.0, "khuất")
	eq(Glimpse.watched(0.2, 0.1, true, true) >= 0.3, true, "đã thấy")
	eq(Glimpse.expired(false, 25.01, true), true, "hết giờ")
	eq(Glimpse.expired(false, 3, false), true, "rời vùng")
	eq(Glimpse.expired(true, 26, false), false, "đã thấy thì chờ quay đi")
	var head := Vector3(0, 1.58, 0)
	eq(Glimpse.past_rail(Vector3(-5.4, 8.4, 0.5), head, 6.8), false, "tay vịn che")
	eq(Glimpse.past_rail(Vector3(-5.5, 8.4, 0.5), head, 6.8), true, "qua khe")
