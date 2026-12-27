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
	eq(Elevator.prompt([1, 2, 3]), "Bấm phím 1, 2, 3 để chọn tầng", "tầng 4")
	eq(Elevator.prompt([2]), "Bấm phím 2 để chọn tầng", "ca đầu")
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


func test_trip() -> void:
	var lift := Elevator.new()
	var at := Vector3(0.1, 0, -0.9)
	lift.summon(2)
	eq(lift.select(5, [5], at), false, "chờ mở hết")
	lift.tick(Elevator.DOOR_TIME, at)
	eq(lift.select(4, [1, 5], at), false, "tầng khóa")
	eq(lift.select(5, [5], Vector3(0, 0, -0.49)), false, "chưa qua ngưỡng")
	eq(lift.select(5, [5], at), true, "đi lên")
	lift.tick(Elevator.DOOR_TIME, at)
	eq(lift.state, Elevator.State.SEALED, "kín cửa")
	eq(lift.reopen(), true, "E từ bên trong")
	lift.tick(1, at)
	eq(lift.riding(), false, "hủy chuyến")
	eq(lift.select(5, [5], at), true, "chọn lại")
	lift.tick(Elevator.DOOR_TIME, at)
	lift.tick(Elevator.BRAKE_TIME, at)
	eq(lift.reopen(), false, "máy đang kéo")
	lift.tick(0.99, at)
	eq(lift.display_floor(), 2, "chưa đủ giây")
	lift.tick(0.01, at)
	eq(lift.display_floor(), 3, "qua tầng")
	lift.tick(1.99, at)
	eq(lift.display_floor(), 4, "chưa tới")
	lift.tick(0.02, at)
	eq(lift.current, 5, "đến nơi")
	eq(lift.riding(), true, "đang mở")
	lift.tick(1, at)
	eq(lift.riding(), false, "tự ra")
	eq(lift.select(1, [1], at), true, "đi xuống")
	lift.tick(1, at)
	lift.tick(Elevator.BRAKE_TIME, at)
	lift.tick(2.5, at)
	eq(lift.display_floor(), 3, "số giảm")
	lift.tick(1.5, at)
	eq(lift.current, 1, "đến trệt")


func test_close_clearance() -> void:
	var lift := Elevator.new()
	var far := Vector3(2.1, 0, 0)
	lift.summon(3)
	lift.tick(1, far)
	lift.tick(1.4, far)
	lift.tick(2, Vector3(0, 0, 2))
	lift.tick(1.4, far)
	eq(lift.state, Elevator.State.OPEN, "phải ở xa liên tục")
	lift.tick(0.11, far)
	eq(lift.state, Elevator.State.CLOSING, "tự đóng")
	lift.tick(0.4, far)
	lift.tick(0.1, Vector3.ZERO)
	eq(lift.state, Elevator.State.OPENING, "quay lại")
	lift.tick(1, far)
	lift.tick(1.5, far)
	lift.tick(1, far)
	eq(lift.state, Elevator.State.CLOSED, "đóng hẳn")


func test_room_clearance() -> void:
	eq(OpenRoom.clear_to_swing(Vector3(4, 0, 5.4)), true, "ngoài cửa")
	eq(OpenRoom.clear_to_swing(Vector3(4, 0, 6.12)), false, "giữa cửa")
	eq(OpenRoom.clear_to_swing(Vector3(4.1, 0, 6.9)), false, "cánh quét qua")
	eq(OpenRoom.clear_to_swing(Vector3(4, 0, 7.6)), true, "trong phòng")
	for at: Vector3 in [Vector3(4, 0, 6.12), Vector3(4, 0, 5.8), Vector3(3.95, 0, 6.25), Vector3(4, 0, 6.5), Vector3(4.9, 0, 6.8)]:
		eq(OpenRoom.clear_to_swing(OpenRoom.aside(at)), true, "tránh xong thì cửa quay được")


func test_shake() -> void:
	var camera := CameraShake.new()
	camera.rotation.y = 0.73
	var start := camera.transform
	camera.shake(0.01, 0.2, true)
	camera._process(0.06)
	eq(camera.v_offset < 0, true, "trĩu xuống")
	camera.shake(0.02, 0.1)
	camera._process(0.2)
	eq(camera.h_offset, 0.0, "hết rung ngang")
	eq(camera.v_offset, 0.0, "hết rung dọc")
	eq(camera.transform, start, "giữ hướng và vị trí")
	camera.free()
