extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func _emitter(seed_value: int) -> OccasionalSound:
	var sound := OccasionalSound.new()
	sound.rng = RandomNumberGenerator.new()
	sound.rng.seed = seed_value
	sound.points = PackedVector3Array([Vector3.ZERO, Vector3.ONE, Vector3.UP])
	sound.min_wait = 10.0
	sound.max_wait = 20.0
	return sound


# Số giây (bước 0,5) giữa các lần phát và chỗ phát.
func _run(sound: OccasionalSound, steps: int) -> Array[Vector2]:
	var made: Array[Vector2] = []
	var last := 0
	for step in range(1, steps + 1):
		var index := sound.advance(0.5)
		if index >= 0:
			made.append(Vector2((step - last) * 0.5, index))
			last = step
	return made


func test_waits_stay_in_range_and_points_exist() -> void:
	var sound := _emitter(7)
	var made := _run(sound, 4000)
	eq(made.size() > 90, true, "keeps playing")
	for one: Vector2 in made:
		eq(one.x >= 10.0 and one.x <= 20.5, true, "wait %s" % one.x)
		eq(one.y >= 0.0 and one.y < 3.0, true, "point %s" % one.y)
	sound.free()


func test_same_seed_same_night() -> void:
	var first := _emitter(3)
	var second := _emitter(3)
	eq(_run(first, 500), _run(second, 500), "seeded")
	first.free()
	second.free()


func test_no_points_no_sound() -> void:
	var sound := _emitter(1)
	sound.points = PackedVector3Array()
	eq(sound.advance(1000.0), -1, "silent")
	sound.free()
