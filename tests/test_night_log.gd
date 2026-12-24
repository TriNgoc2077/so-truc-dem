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


func test_found_missed_wrong() -> void:
	var n := NightLog.new([&"a", &"b"])
	n.set_verdict(n.add_photo(null, [&"a"]).id, PhotoRecord.Verdict.REPORT)
	var bad := n.add_photo(null, [])
	n.set_verdict(bad.id, PhotoRecord.Verdict.REPORT)
	var r := n.submit()
	eq(r.found, [&"a"], "found")
	eq(r.missed, [&"b"], "missed")
	eq(r.wrong_photo_ids, [bad.id], "wrong")


func test_same_anomaly_twice() -> void:
	var n := NightLog.new([&"a"])
	for i in 2:
		n.set_verdict(n.add_photo(null, [&"a"]).id, PhotoRecord.Verdict.REPORT)
	var r := n.submit()
	eq(r.found.size(), 1, "found once")
	eq(r.wrong_photo_ids.size(), 0, "not wrong")


func test_one_photo_two_anomalies() -> void:
	var n := NightLog.new([&"a", &"b"])
	n.set_verdict(n.add_photo(null, [&"a", &"b"]).id, PhotoRecord.Verdict.REPORT)
	eq(n.submit().found.size(), 2, "both")


func test_empty_submit() -> void:
	eq(NightLog.new([&"a"]).submit().missed, [&"a"], "all missed")


func test_album_and_pending_ignored() -> void:
	var n := NightLog.new([&"a"])
	n.add_photo(null, [&"a"])
	n.set_verdict(n.add_photo(null, []).id, PhotoRecord.Verdict.ALBUM)
	var r := n.submit()
	eq(r.found.size(), 0, "pending not counted")
	eq(r.wrong_photo_ids.size(), 0, "album not wrong")


func test_full_and_remove() -> void:
	var n := NightLog.new([])
	for i in NightLog.MAX_PHOTOS:
		n.add_photo(null, [])
	eq(n.add_photo(null, []), null, "full")
	n.remove_photo(n.photos[0].id)
	eq(n.add_photo(null, []) != null, true, "room again")


func test_inactive_anomaly_is_wrong() -> void:
	var n := NightLog.new([&"a"])
	var photo := n.add_photo(null, [&"z"])
	n.set_verdict(photo.id, PhotoRecord.Verdict.REPORT)
	var r := n.submit()
	eq(r.found.size(), 0, "inactive not found")
	eq(r.wrong_photo_ids, [photo.id], "inactive is wrong")


func test_results_follow_active_order() -> void:
	var n := NightLog.new([&"a", &"b", &"c", &"d"])
	n.set_verdict(n.add_photo(null, [&"c"]).id, PhotoRecord.Verdict.REPORT)
	n.set_verdict(n.add_photo(null, [&"a"]).id, PhotoRecord.Verdict.REPORT)
	var r := n.submit()
	eq(r.found, [&"a", &"c"], "found order")
	eq(r.missed, [&"b", &"d"], "missed order")


func test_ids_not_reused() -> void:
	var n := NightLog.new([])
	var first := n.add_photo(null, [])
	var second := n.add_photo(null, [])
	n.remove_photo(second.id)
	var third := n.add_photo(null, [])
	eq(third.id != first.id and third.id != second.id, true, "fresh id")
