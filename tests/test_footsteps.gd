extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	# Comparing unrelated types with == is a runtime error, so check types first.
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


## Số bước khi đi `metres` mét với vận tốc `speed`, mỗi lần gọi là 1/60 giây.
func _walk(steps: Footsteps, metres: float, speed: float) -> int:
	var count := 0
	for i in roundi(metres / speed * 60.0):
		if steps.advance(speed / 60.0, 1.0 / 60.0, true):
			count += 1
	return count


func test_step_length() -> void:
	var steps := Footsteps.new()
	eq(_walk(steps, 7.6, 2.2), 10, "walk 7.6 m")
	steps.reset()
	eq(_walk(steps, 10.1, 3.8), 10, "run 10.1 m")
	# Chạy trên dốc cầu thang: phần ngang chỉ còn khoảng 3.25 m/s, vẫn là chạy.
	steps.reset()
	eq(_walk(steps, 10.1, 3.25), 10, "run up the stairs")
	steps.free()


func test_no_step_without_real_movement() -> void:
	var steps := Footsteps.new()
	eq(_walk(steps, 1.0, 0.1), 0, "jitter against a wall")
	var count := 0
	for i in 600:
		if steps.advance(0.0, 1.0 / 60.0, true):
			count += 1
	eq(count, 0, "standing")
	for i in 600:
		if steps.advance(2.2 / 60.0, 1.0 / 60.0, false):
			count += 1
	eq(count, 0, "in the air")
	eq(steps.advance(5.0, 0.0, true), false, "no time passed")
	steps.free()


func test_reset_forgets_distance() -> void:
	var steps := Footsteps.new()
	eq(_walk(steps, 0.7, 2.2), 0, "just before a step")
	steps.reset()
	eq(_walk(steps, 0.7, 2.2), 0, "after reset")
	eq(_walk(steps, 0.1, 2.2), 1, "then the step comes")
	steps.free()


func test_surface() -> void:
	eq(Footsteps.surface_of("xi_mang"), &"xi_mang", "concrete")
	eq(Footsteps.surface_of("xi_mang_uot"), &"xi_mang", "wet concrete")
	eq(Footsteps.surface_of("gach_bong"), &"gach", "tile")
	eq(Footsteps.surface_of("go_cua"), &"gach", "no sound of its own")
	eq(Footsteps.surface_of(""), &"gach", "no metadata")
	for surface: StringName in Footsteps.CLIPS:
		eq(Footsteps.CLIPS[surface].size(), 4, "clips for %s" % surface)


func test_never_same_clip_twice() -> void:
	for last in 4:
		var seen: Array[int] = []
		for roll in 3:
			var clip := Footsteps.next_clip(4, last, roll)
			eq(clip != last and clip >= 0 and clip < 4, true, "last %d roll %d" % [last, roll])
			seen.append(clip)
		seen.sort()
		eq(seen[0] != seen[1] and seen[1] != seen[2], true, "all others reachable")
	eq(Footsteps.next_clip(4, -1, 3), 3, "first step may use any clip")


func test_gain() -> void:
	eq(Footsteps.gain(false, false), 9.0, "đi")
	eq(Footsteps.gain(true, false), 11.0, "chạy")
	eq(Footsteps.gain(true, true) < 0, true, "ngồi")
	eq(Footsteps.gain(true, false) + Footsteps.VOLUME_SPREAD < 12, true, "đỉnh dưới 0 dB")
