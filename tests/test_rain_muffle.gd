extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_one_zone() -> void:
	var owner := RainMuffle.new()
	var room := RefCounted.new()
	eq(owner.mark(room, true), 1.0, "in")
	eq(owner.mark(room, false), 0.0, "out")
	owner.free()


# Bị đưa thẳng từ căn 303 về phòng bảo vệ: tin vào phòng mới tới trước tin ra phòng cũ.
func test_entering_before_leaving_stays_muffled() -> void:
	var owner := RainMuffle.new()
	var old_room := RefCounted.new()
	var new_room := RefCounted.new()
	owner.mark(old_room, true)
	eq(owner.mark(new_room, true), 1.0, "in both")
	eq(owner.mark(old_room, false), 1.0, "still in the new one")
	eq(owner.mark(new_room, false), 0.0, "outside")
	eq(owner.mark(new_room, false), 0.0, "left twice")
	owner.free()


func test_cutoff_ends() -> void:
	eq(is_equal_approx(RainMuffle.cutoff(0.0), RainMuffle.OPEN_HZ), true, "open")
	eq(is_equal_approx(RainMuffle.cutoff(1.0), RainMuffle.INSIDE_HZ), true, "inside")
