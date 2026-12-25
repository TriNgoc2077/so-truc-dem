class_name NightLog
extends RefCounted
# The photos of one night and how they are scored.

const MAX_PHOTOS := 40

var photos: Array[PhotoRecord] = []

var _active_ids: Array[StringName] = []
var _next_id := 1
var _night := 0


func _init(active_ids: Array[StringName], night := 0) -> void:
	_active_ids.assign(active_ids)
	_night = night


# Returns null when the log is full.
func add_photo(image: Image, ids: Array[StringName], viewpoint: StringName = &"") -> PhotoRecord:
	if photos.size() >= MAX_PHOTOS:
		return null
	var photo := PhotoRecord.new()
	photo.id = _next_id
	_next_id += 1
	photo.image = image
	photo.anomaly_ids.assign(ids)
	photo.viewpoint = viewpoint
	photos.append(photo)
	return photo


func set_verdict(photo_id: int, verdict: PhotoRecord.Verdict) -> void:
	for photo in photos:
		if photo.id == photo_id:
			photo.verdict = verdict
			return


func remove_photo(photo_id: int) -> void:
	for i in photos.size():
		if photos[i].id == photo_id:
			photos.remove_at(i)
			return


# Only REPORT photos count. One with no active anomaly is wrong, unless it is a viewpoint
# photo showing no anomaly: that one is just an album photo.
func submit() -> NightResult:
	var result := NightResult.new()
	result.night = _night
	var reported := {}
	for photo in photos:
		if photo.verdict != PhotoRecord.Verdict.REPORT:
			continue
		var hit := false
		for anomaly_id in photo.anomaly_ids:
			if anomaly_id in _active_ids:
				reported[anomaly_id] = true
				hit = true
		if not hit and (photo.viewpoint == &"" or not photo.anomaly_ids.is_empty()):
			result.wrong_photo_ids.append(photo.id)
	for anomaly_id in _active_ids:
		if anomaly_id in reported:
			result.found.append(anomaly_id)
		else:
			result.missed.append(anomaly_id)
	return result
