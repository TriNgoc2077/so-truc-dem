extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_schedule() -> void:
	eq(GlimpseDirector.FIRST, 0.0, "đầu đêm")
	eq(GlimpseDirector.GAP, 15.0, "khoảng nghỉ")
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
	eq(Glimpse.can_start(8, false, true), true, "ngoài khung")
	eq(Glimpse.can_start(7.99, false, true), false, "quá gần")
	eq(Glimpse.can_start(9, true, true), false, "mép màn hình rộng")
	eq(Glimpse.can_start(9, true, false), true, "bị che")
	eq(Glimpse.watched(0.29, 0.1, false, true), 0.0, "quay đi")
	eq(Glimpse.watched(0.29, 0.1, true, false), 0.0, "khuất")
	eq(Glimpse.watched(0.2, 0.1, true, true) >= 0.3, true, "đã thấy")
	var view := {"floor": 3.4, "zone": [0, 0, 1, 1]}
	eq(Glimpse.inside(view, Vector3(-5, 3.4, 2)), true, "cùng tầng dù ngoài vùng")
	eq(Glimpse.inside(view, Vector3.ZERO), false, "rời tầng")
	var head := Vector3(0, 1.58, 0)
	eq(Glimpse.past_rail(Vector3(-5.4, 8.4, 0.5), head, 6.8), false, "tay vịn che")
	eq(Glimpse.past_rail(Vector3(-5.5, 8.4, 0.5), head, 6.8), true, "qua khe")


func test_stalker_trail() -> void:
	for i in 5:
		eq(Stalker.corridor(Vector3(6, i * 3.4, 1)), true, "hành lang")
	for p in [Vector3.ZERO, Vector3(6, 17, 1), Vector3(0, 3.4, -7), Vector3(8, 1, 0.8)]:
		eq(Stalker.corridor(p), false, "ngoài hành lang")
	var corner: Array[Vector3] = [Vector3(4, 0, 5), Vector3(6, 0, 5)]
	eq(Stalker.behind_on_trail(corner, Vector3(6, 0, 3), 3), Vector3(5, 0, 5), "loa theo góc rẽ")
	var trail: Array[Vector3] = []
	for x in [4.1, 4, 3, 2.5, 2.4]:
		trail.append(Vector3(x, 0, 5))
	var choices := Stalker.stands(trail, Vector3(0, 0, 5))
	eq(choices.size(), 3, "từ 2,5 tới 4 m")
	eq(choices.front(), Vector3(3, 0, 5), "gần 3 m nhất")
	eq(Stalker.stands(trail, Vector3(0, 3.4, 5)).is_empty(), true, "khác tầng")


func test_escape() -> void:
	var p := Vector3(-2, 0, 0)
	var end := Vector3(1, 0, 0)
	eq(Stalker.safe(p, end, Vector3(0, 0, 0.8)), false, "sát người")
	eq(Stalker.safe(p, end, Vector3(0, 0, 0.81)), true, "đủ xa")
	eq(Stalker.nearest(p, [end, p + Vector3.UP], Vector3.ZERO), Vector3.INF, "hoãn")
	var side := Vector3(-2, 0, 4)
	eq(Stalker.nearest(p, [end, side * 2, side], Vector3.ZERO), side, "gần nhất không xuyên người")


func test_approach() -> void:
	eq(Stalker.volume(0) < -20, true, "xa")
	eq(Stalker.volume(4.5) > 0, true, "sát lưng")
	for i in 9:
		var t := i * 0.5
		eq(Stalker.volume(t) < Stalker.volume(t + 0.5), true, "to dần")
		eq(Stalker.interval(t) > Stalker.interval(t + 0.5), true, "nhanh dần")
