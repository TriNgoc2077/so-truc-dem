extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_door_reply() -> void:
	var seen := {}
	for night in 7:
		var quiet := 0
		for floor_number in range(1, 6):
			for index in ([1, 2, 3, 4, 5, 6] if floor_number == 1 else [1, 2, 4, 5, 6, 7]):
				var room: int = 100 * floor_number + index
				var answer := Interactable.reply(night, room)
				eq(Interactable.reply(night, room), answer, "gõ lại")
				seen[answer] = true
				if answer == 0:
					quiet += 1
		eq(quiet == 30 if night == 0 else quiet > 15 and quiet < 30, true, "đêm %d" % night)
	eq(seen.size(), 4, "đủ bốn kiểu")
	var answers := {}
	for night in range(1, 7):
		answers[Interactable.reply(night, 304)] = true
	eq(answers.size() > 1, true, "304 đổi theo đêm")


func test_fan_coasts() -> void:
	var spin := preload("res://src/fx/spin.gd")
	var half := spin.next_rate(1.0, false, 0.75)
	eq(half, 0.5, "chậm dần")
	eq(spin.next_rate(half, false, 2.0), 0.0, "dừng")
	eq(spin.next_rate(half, true, 0.375), 0.75, "bật giữa chừng")
	eq(spin.next_rate(0.0, true, 2.0), 1.0, "đủ tốc độ")
