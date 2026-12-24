extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	# Comparing unrelated types with == is a runtime error, so check types first.
	var comparable := typeof(actual) == typeof(expected)
	if not comparable or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_even_frames() -> void:
	var stats := Bench.frame_stats(PackedFloat64Array([0.25, 0.25, 0.25, 0.25]))
	eq(stats["avg_fps"], 4.0, "avg")
	eq(stats["low1_fps"], 4.0, "at least one slow frame")
	eq(Bench.frame_stats(PackedFloat64Array())["avg_fps"], 0.0, "empty")


func test_slowest_one_percent() -> void:
	var times := PackedFloat64Array()
	times.resize(200)
	times.fill(0.015625)
	times[0] = 0.125
	times[1] = 0.125
	eq(Bench.frame_stats(times)["low1_fps"], 8.0, "two slowest of 200")
	eq(times[0], 0.125, "input not reordered")
