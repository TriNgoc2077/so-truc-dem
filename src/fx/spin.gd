extends Node3D
## Quay cánh quạt (node "canh" trong quat_tran.glb, quat_ban.glb) quanh `axis` của nó.

## Radian mỗi giây. Chậm để đếm được từng cánh.
@export var speed := 2.4
@export var axis := Vector3.UP

@onready var _blades: Node3D = $canh


func _process(delta: float) -> void:
	_blades.rotate_object_local(axis, speed * delta)
