class_name Viewpoints
extends RefCounted
## Tám góc ngắm đẹp (data/viewpoints.json): tấm ảnh chụp gần đúng góc thì được ghi tên góc.
## Không đụng gì tới cảnh, không có dấu hiệu nào chỉ đường: người chơi tự tìm ra.

const PATH := "res://data/viewpoints.json"
## Mắt cao chừng này trên sàn, và được lệch chừng này.
const EYE := 1.6
const EYE_SLACK := 0.6

## [{"id": StringName, "name": String, "eye": Vector3, "target": Vector3, "radius": float,
## "angle": float (độ), "night": int}]
var views: Array[Dictionary] = []


static func load_file(path := PATH) -> Viewpoints:
	var made := Viewpoints.new()
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK or not json.data is Dictionary \
			or not (json.data as Dictionary).get("viewpoints") is Array:
		push_error("Viewpoints: không đọc được %s" % path)
		return made
	for item: Dictionary in (json.data as Dictionary)["viewpoints"]:
		made.views.append({"id": StringName(str(item["id"])), "name": str(item["name"]),
				"eye": _point(item["stand"]) + Vector3(0.0, EYE, 0.0),
				"target": _point(item["look_at"]), "radius": float(item["radius"]),
				"angle": float(item["angle"]), "night": int(item["night"])})
	return made


## Id góc ngắm mà tấm ảnh này chụp được, &"" nếu không có. `camera` là global_transform của
## máy ảnh, `fov` là góc đứng (độ), `night` là đêm đang chơi (khu chưa mở thì chưa tính).
## Đứng trong vòng `radius` và chĩa lệch đích không quá `angle` là được; đích phải nằm trong
## khung. Nhiều góc cùng khớp thì lấy góc chĩa đúng nhất.
func identify(camera: Transform3D, fov: float, night: int) -> StringName:
	var best: StringName = &""
	var best_off := INF
	var forward := -camera.basis.z.normalized()
	for view in views:
		if night < int(view["night"]):
			continue
		var stand: Vector3 = view["eye"]
		var away := camera.origin - stand
		if Vector2(away.x, away.z).length() > float(view["radius"]) or absf(away.y) > EYE_SLACK:
			continue
		var target: Vector3 = view["target"]
		var off := rad_to_deg(forward.angle_to(target - camera.origin))
		if off <= minf(float(view["angle"]), fov / 2.0) and off < best_off:
			best = view["id"]
			best_off = off
	return best


## Tên tiếng Việt của một góc, "" nếu không có id đó.
func name_of(id: StringName) -> String:
	for view in views:
		if view["id"] == id:
			return view["name"]
	return ""


static func _point(value: Variant) -> Vector3:
	var list: Array = value
	return Vector3(float(list[0]), float(list[1]), float(list[2]))
