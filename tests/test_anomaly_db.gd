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


func test_night_1():
	var db := AnomalyDB.load_file()
	eq(db.ids_for_night(1), [&"so_phong_trung", &"dep_quay_ra", &"di_anh_nhin", &"xe_tren_tran"], "night 1")
	eq(db.ids_for_night(0).size(), 0, "tutorial night")
	eq(db.name_of(&"dep_quay_ra"), "Đôi dép quay ra ngoài", "name")


func test_lookup() -> void:
	var db := AnomalyDB.load_file()
	eq(db.max_distance(&"di_anh_nhin"), 4.0, "distance")
	eq(db.area_of(&"xe_tren_tran"), &"nha_xe", "area")
	eq(db.name_of(&"khong_co"), "", "unknown name")
	eq(db.max_distance(&"khong_co"), 0.0, "unknown distance")
	eq(db.area_of(&"khong_co"), &"", "unknown area")


func test_open_areas_add_up() -> void:
	var db := AnomalyDB.load_file()
	eq(db.open_areas(0), [&"san", &"tret", &"tang2"] as Array[StringName], "night 0")
	eq(db.open_areas(1).has(&"nha_xe"), true, "garage on night 1")
	eq(db.open_areas(2).has(&"tang4"), false, "floor 4 is still shut on night 2")
	eq(db.open_areas(5).size(), 9, "everything on night 5")


func test_areas_open_by_night() -> void:
	var db := AnomalyDB.load_file()
	eq(db.opens(&"san"), 0, "yard")
	eq(db.opens(&"nha_xe"), 1, "garage")
	eq(db.opens(&"hem"), 5, "alley")
	eq(db.opens(&"khong_co"), AnomalyDB.NEVER, "unknown area never opens")
	eq(db.opening_on(0).size(), 0, "nothing new on night 0")
	eq(db.opening_on(1), ["Nhà xe"] as Array[String], "night 1")
