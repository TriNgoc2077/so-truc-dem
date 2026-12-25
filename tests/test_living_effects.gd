extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func test_well_is_hidden_only_far_down_the_alley() -> void:
	eq(LivingEffects.shows(&"GiengTroi", Vector3(0, 1.6, 0)), true, "yard")
	eq(LivingEffects.shows(&"GiengTroi", Vector3(-6, 15.2, 0)), true, "fifth floor")
	eq(LivingEffects.shows(&"GiengTroi", Vector3(0, 1.6, 8)), true, "just outside the gate")
	eq(LivingEffects.shows(&"GiengTroi", Vector3(0, 1.6, 30)), false, "far down the alley")


func test_alley_goes_with_its_area() -> void:
	for eye: Vector3 in [Vector3(0, 1.6, 30), Vector3(0, 1.6, 0), Vector3(-6, 15.2, 0), Vector3(-6, 18.6, 0)]:
		eq(LivingEffects.shows(&"Hem", eye), AreaCull.can_see(&"hem", eye), "alley from %s" % eye)
	eq(LivingEffects.shows(&"Hem", Vector3(-6, 15.2, 0)), false, "fifth floor")


func test_roof_is_hidden_below_it() -> void:
	eq(LivingEffects.shows(&"Mai", Vector3(-6, 18.6, 0)), true, "roof")
	eq(LivingEffects.shows(&"Mai", Vector3(-6, 15.2, 0)), false, "fifth floor")


func test_every_place_is_a_node_of_the_scene() -> void:
	var scene: Node = (load("res://scenes/areas/hieu_ung.tscn") as PackedScene).instantiate()
	for place in LivingEffects.PLACES:
		eq(scene.has_node(NodePath(place)), true, "%s" % place)
	eq(scene.get_child_count(), LivingEffects.PLACES.size(), "no place left out")
	scene.free()
