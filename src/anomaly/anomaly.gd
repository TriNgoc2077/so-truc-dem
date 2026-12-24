class_name Anomaly
extends Node3D
## Một chỗ có thể sai lệch: trạng thái bình thường và trạng thái lạ.
## Lúc đầu là bình thường. Một số sai lệch chỉ có một trong hai node.

@export var id: StringName
@export var normal_node: Node3D
@export var odd_node: Node3D
## Điểm mà ảnh phải thấy, cách bề mặt 5 cm về phía người xem.
@export var target: Marker3D

var is_odd := false


func _ready() -> void:
	add_to_group("anomaly")
	set_odd(is_odd)


func set_odd(on: bool) -> void:
	is_odd = on
	_show(normal_node, not on)
	_show(odd_node, on)


## Các vật va chạm của chính sai lệch này, để tia chụp ảnh bỏ qua.
func collision_rids() -> Array[RID]:
	var rids: Array[RID] = []
	for part: Node in [self, normal_node, odd_node]:
		if part == null:
			continue
		var bodies := part.find_children("*", "CollisionObject3D", true, false)
		if part is CollisionObject3D:
			bodies.append(part)
		for body: CollisionObject3D in bodies:
			rids.append(body.get_rid())
	return rids


# set_deferred: set_odd có thể được gọi trong lúc đang tính vật lý.
func _show(part: Node3D, on: bool) -> void:
	if part == null:
		return
	part.visible = on
	var shapes := part.find_children("*", "CollisionShape3D", true, false)
	if part is CollisionShape3D:
		shapes.append(part)
	for shape in shapes:
		shape.set_deferred("disabled", not on)
