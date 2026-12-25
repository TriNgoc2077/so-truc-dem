extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


# Chạy ngoài cây node nên chỉ thử trạng thái; hình và va chạm xem ở checklist.
func test_starts_closed_and_remembers() -> void:
	var gate: AreaGate = load("res://src/world/area_gate.tscn").instantiate()
	eq(gate.is_open, false, "closed by default")
	eq(gate.is_in_group("area_gate"), true, "group")
	gate.set_open(true)
	eq(gate.is_open, true, "opened")
	gate.set_open(true)
	eq(gate.is_open, true, "opened twice")
	gate.set_open(false)
	eq(gate.is_open, false, "closed again")
	gate.free()


func test_blocks_the_player_but_not_the_photo_ray() -> void:
	var gate: AreaGate = load("res://src/world/area_gate.tscn").instantiate()
	var body: StaticBody3D = gate.get_node("Than")
	eq(body.collision_layer, 2, "layer")
	eq(body.collision_layer & PhoneCamera.BLOCK_MASK, 0, "photo ray")
	eq((gate.get_node("Than/Chan") as CollisionShape3D).disabled, false, "solid while closed")
	gate.free()


# Chơi tiếp từ đêm 5: chỉ cổng hẻm kêu, các cổng mở từ đêm trước mở im lặng.
func test_night_5_only_the_new_gate_sounds() -> void:
	var db := AnomalyDB.load_file()
	var loud: Array[StringName] = []
	for area: StringName in [&"nha_xe", &"tang3", &"tang4", &"tang5", &"san_thuong", &"hem"]:
		var state := AreaGate.night_state(db.opens(area), 5)
		eq(state["open"], true, "%s open on night 5" % area)
		if not state["quiet"]:
			loud.append(area)
	eq(loud, [&"hem"], "night 5")
	eq(AreaGate.night_state(db.opens(&"hem"), 4)["open"], false, "alley closed on night 4")
	eq(AreaGate.chimes(0, 0), false, "training shift is silent")
