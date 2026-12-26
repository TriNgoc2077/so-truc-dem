extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_destinations() -> void:
	var db := AnomalyDB.load_file()
	for night in 7:
		for current in range(1, 6):
			var expected: Array[int] = []
			for number in range(1, [2, 2, 3, 4, 5, 5, 5][night] + 1):
				if number != current:
					expected.append(number)
			eq(Elevator.destinations(db, night, current), expected, "đêm %d tầng %d" % [night, current])


func test_prompt() -> void:
	eq(Elevator.prompt([1, 2, 3]), "Thang máy: bấm phím 1, 2, 3 để chọn tầng", "tầng 4")
	eq(Elevator.prompt([2]), "Thang máy: bấm phím 2 để chọn tầng", "ca đầu")
	eq(Elevator.locked(4), "Tầng 4 chưa mở.", "chưa mở")


func test_keys() -> void:
	for i in 5:
		eq(Elevator.floor_key(KEY_1 + i), i + 1, "hàng trên")
		eq(Elevator.floor_key(KEY_KP_1 + i), i + 1, "bàn phím số")
	for key: Key in [KEY_6, KEY_KP_6, KEY_0, KEY_KP_0, KEY_F5]:
		eq(Elevator.floor_key(key), 0, "bỏ qua")


func test_tutorial() -> void:
	var steps := TutorialSteps.new()
	for step: TutorialSteps.Step in [TutorialSteps.Step.NOTE, TutorialSteps.Step.PHOTO,
			TutorialSteps.Step.CROUCH, TutorialSteps.Step.MARK, TutorialSteps.Step.SUBMIT]:
		eq(steps.hint(), TutorialSteps.HINTS[step], "đúng thứ tự")
		steps.finish(step)
	eq(steps.hint(), "", "xong")


func test_tutorial_out_of_order() -> void:
	var steps := TutorialSteps.new()
	steps.finish(TutorialSteps.Step.CROUCH)
	steps.finish(TutorialSteps.Step.MARK)
	steps.finish(TutorialSteps.Step.PHOTO)
	steps.finish(TutorialSteps.Step.CROUCH)
	eq(steps.hint(), TutorialSteps.HINTS[0], "còn ghi chú")
	steps.finish(TutorialSteps.Step.NOTE)
	eq(steps.hint(), TutorialSteps.HINTS[4], "chỉ còn chốt sổ")


func test_crouch_speed() -> void:
	eq(Player.speed(true, true), 1.1, "ngồi giữ Shift")
	eq(Player.speed(true, false), 1.1, "ngồi")
	eq(Player.speed(false, true), 3.8, "chạy")
	eq(Player.speed(false, false), 2.2, "đi")
	var key: InputEventKey = InputMap.action_get_events("crouch")[0]
	eq(key.physical_keycode, KEY_CTRL, "Ctrl")
	eq(key.location, KEY_LOCATION_LEFT, "bên trái")


func test_crouch_height_and_pause() -> void:
	var player: Player = load("res://src/player/player.tscn").instantiate()
	var head: Node3D = player.get_node("Head")
	var body: CollisionShape3D = player.get_node("Body")
	var shape := body.shape as CapsuleShape3D
	player._head_rest = head.position
	Input.action_press("crouch")
	player._advance_crouch(0.075)
	eq(is_equal_approx(player._eye().y, 1.25), true, "nửa chừng")
	player.input_enabled = false
	player._advance_crouch(0.2)
	eq(is_equal_approx(player._eye().y, 1.25), true, "giữ tư thế")
	player.input_enabled = true
	player._advance_crouch(0.075)
	eq(is_equal_approx(player._eye().y, 0.9), true, "ngồi")
	eq(shape.height, 1.75, "khối va chạm")
	eq(body.position.y, 0.875, "tâm khối")
	Input.action_release("crouch")
	player._advance_crouch(0.15)
	eq(is_equal_approx(player._eye().y, 1.6), true, "đứng")
	player.free()
