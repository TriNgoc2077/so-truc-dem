extends RefCounted

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	# Comparing unrelated types with == is a runtime error, so check types first.
	var nullable := [TYPE_NIL, TYPE_OBJECT]
	var comparable := typeof(actual) == typeof(expected) \
			or (typeof(actual) in nullable and typeof(expected) in nullable)
	if not comparable or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func _result(night: int, missed: int, wrong: int, found: Array[StringName] = []) -> NightResult:
	var result := NightResult.new()
	result.night = night
	for i in missed:
		result.missed.append(StringName("sot_%d" % i))
	for i in wrong:
		result.wrong_photo_ids.append(i + 1)
	result.found.assign(found)
	return result


func test_level_and_ending_table() -> void:
	# độ lấn, mức, kết thúc
	for row: Array in [[0, 0, &"roi_ca"], [2, 0, &"roi_ca"], [3, 1, &"roi_ca"], [7, 1, &"roi_ca"],
			[8, 2, &"roi_ca"], [9, 2, &"o_lai"], [13, 2, &"o_lai"], [14, 3, &"o_lai"]]:
		var run := RunState.new()
		run.encroachment = row[0]
		eq(run.level(), row[1], "level at %d" % row[0])
		eq(run.ending(), row[2], "ending at %d" % row[0])


func test_apply_counts_missed_and_at_most_three_wrong() -> void:
	var run := RunState.new()
	run.night = 1
	eq(run.apply(_result(1, 2, 1)), 3, "missed and wrong")
	eq(run.apply(_result(2, 1, 5)), 4, "wrong capped at 3")
	eq(run.encroachment, 7, "total")
	eq(run.night, 3, "advanced")


func test_training_shift_adds_nothing() -> void:
	var run := RunState.new()
	eq(run.apply(_result(0, 2, 3, [&"a"])), 0, "added")
	eq(run.encroachment, 0, "encroachment")
	eq(run.found, [], "found")
	eq(run.night, 1, "advanced")


func test_same_result_twice_counts_once() -> void:
	var run := RunState.new()
	run.night = 1
	var result := _result(1, 1, 0, [&"a"])
	run.apply(result)
	eq(run.apply(result), 0, "second time")
	eq(run.encroachment, 1, "encroachment")
	eq(run.night, 2, "night")


func test_found_is_unique() -> void:
	var run := RunState.new()
	run.night = 1
	run.apply(_result(1, 0, 0, [&"a", &"b"]))
	run.apply(_result(2, 0, 0, [&"b", &"c"]))
	eq(run.found, [&"a", &"b", &"c"], "ids")


func test_over_after_night_5() -> void:
	var run := RunState.new()
	run.night = 5
	eq(run.is_over(), false, "before")
	run.apply(_result(5, 4, 0))
	eq(run.is_over(), true, "after")
	eq(run.apply(_result(6, 4, 0)), 0, "nothing after the end")
	eq(run.night, 6, "stays")


func test_round_trip_through_json() -> void:
	var run := RunState.new()
	run.night = 1
	run.apply(_result(1, 2, 0, [&"a", &"b"]))
	var back := RunState.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	eq(back.night, 2, "night")
	eq(back.encroachment, 2, "encroachment")
	eq(back.found, [&"a", &"b"], "found")
	run.night = 6
	eq(RunState.from_dict(run.to_dict()).is_over(), true, "finished run")


func test_phase() -> void:
	var run := RunState.new()
	eq(run.phase(), &"dem", "new run")
	run.night = 6
	eq(run.phase(), &"ket_thuc", "finished, ending not seen")
	run.ended = true
	eq(run.phase(), &"het", "ending seen")
	var back := RunState.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	eq(back.phase(), &"het", "kept in the file")
	eq(RunState.TOTAL, 20, "anomalies in a run")


func test_ended_is_optional_and_checked() -> void:
	var old := {"night": 6, "encroachment": 9, "found": []}
	eq(RunState.from_dict(old).phase(), &"ket_thuc", "file without the key")
	for row: Array in [[6, 1], [6, "true"], [6, null], [5, true]]:
		eq(RunState.from_dict({"night": row[0], "encroachment": 9, "found": [], "ended": row[1]}), null,
				"night %s, ended %s" % row)
	eq(RunState.from_dict({"night": 5, "encroachment": 9, "found": [], "ended": false}) != null, true, "not ended")


func test_from_dict_rejects_bad_data() -> void:
	var good := {"night": 3, "encroachment": 4, "found": ["a"]}
	eq(RunState.from_dict(good) != null, true, "good")
	var bad: Array = [["night", -1], ["night", 7], ["night", 2.5], ["night", "3"], ["night", true],
			["night", NAN], ["night", null], ["encroachment", -1], ["encroachment", 15],
			["encroachment", 1.5], ["encroachment", "4"], ["found", "a"], ["found", [1]],
			["found", ["a", "a"]], ["found", [""]],
			["found", ["a", "b", "c", "d", "e", "f", "g", "h", "i"]]]
	for row: Array in bad:
		var data := good.duplicate()
		data[row[0]] = row[1]
		eq(RunState.from_dict(data), null, "%s = %s" % [row[0], row[1]])
	for key: String in good:
		var data := good.duplicate()
		data.erase(key)
		eq(RunState.from_dict(data), null, "no " + key)
