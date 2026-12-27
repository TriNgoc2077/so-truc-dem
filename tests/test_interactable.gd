extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_fan_coasts() -> void:
	var spin := preload("res://src/fx/spin.gd")
	var half := spin.next_rate(1.0, false, 0.75)
	eq(half, 0.5, "chậm dần")
	eq(spin.next_rate(half, false, 2.0), 0.0, "dừng")
	eq(spin.next_rate(half, true, 0.375), 0.75, "bật giữa chừng")
	eq(spin.next_rate(0.0, true, 2.0), 1.0, "đủ tốc độ")
