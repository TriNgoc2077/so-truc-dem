extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	# Comparing unrelated types with == is a runtime error, so check types first.
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


## Người nhạy cảm ánh sáng: không quá ba lần chớp trong một giây bất kỳ.
func test_flashes_are_slow_and_bursts_are_short() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var dips: Array[float] = []
	var now := 0.0
	var calm := true
	for i in 200:
		var plan := Flicker.make_plan(rng)
		for step in plan:
			if step.x < 0.6:
				dips.append(now)
			now += step.y
		calm = calm and plan[-1].x == 1.0 and plan[-1].y >= 5.0
	eq(calm, true, "every burst ends in a calm stretch")
	var worst := 0
	for i in dips.size():
		var count := 0
		for j in range(i, dips.size()):
			if dips[j] - dips[i] < 1.0:
				count += 1
		worst = maxi(worst, count)
	eq(worst <= 3, true, "flashes per second, worst %d" % worst)


func test_levels_and_times_stay_in_range() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var good := true
	for i in 200:
		for step in Flicker.make_plan(rng):
			good = good and step.x >= 0.0 and step.x <= 1.0 and step.y > 0.0
	eq(good, true, "level 0..1, time > 0")
