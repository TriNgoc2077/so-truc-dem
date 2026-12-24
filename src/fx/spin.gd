extends Node3D
## Quay cánh quạt trần (node "canh" trong quat_tran.glb) quanh trục đứng của nó.

## Radian mỗi giây. Chậm để đếm được từng cánh.
@export var speed := 2.4

@onready var _blades: Node3D = $canh


func _process(delta: float) -> void:
	_blades.rotate_y(speed * delta)
