class_name LivingEffects
extends Node3D
## Các hiệu ứng nhỏ cho chỗ này có người ở (scenes/areas/hieu_ung.tscn): nước nhỏ từ mép sàn và mái hiên,
## côn trùng quanh đèn, sương là là. Đêm nào cũng có và luôn như nhau, nên không bao giờ là sai lệch.
##
## Mỗi node con là một nơi; đứng ở chỗ chắc chắn không thấy nơi đó thì ẩn cả nơi. Ẩn (`visible`) chứ không
## tắt `emitting`: CPUParticles3D đang ẩn thì thôi tính, và lúc hiện lại hạt đã có sẵn giữa không trung.

const PLACES: Array[StringName] = [&"GiengTroi", &"Hem", &"Mai"]


func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	for place in PLACES:
		var node: Node3D = get_node(NodePath(place))
		node.visible = shows(place, camera.global_position)


## Đứng ở `eye` thì nơi này có được hiện không. Hẻm theo đúng luật của AreaCull.
static func shows(place: StringName, eye: Vector3) -> bool:
	match place:
		&"GiengTroi":
			return eye.z < AreaCull.ALLEY_FAR
		&"Hem":
			return AreaCull.can_see(&"hem", eye)
		&"Mai":
			return eye.y > AreaCull.ROOF_EYE
	return true
