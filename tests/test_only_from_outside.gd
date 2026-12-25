extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_hidden_inside_the_room() -> void:
	for shown: bool in [true, false]:
		for looking: bool in [true, false]:
			eq(OnlyFromOutside.shows_next(shown, true, looking), false, "inside")


func test_never_pops_into_view() -> void:
	eq(OnlyFromOutside.shows_next(false, false, true), false, "looking at the empty chair")
	eq(OnlyFromOutside.shows_next(false, false, false), true, "looked away")
	eq(OnlyFromOutside.shows_next(true, false, true), true, "stays while looked at")
