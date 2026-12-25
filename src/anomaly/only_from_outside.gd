class_name OnlyFromOutside
extends Node
## Vật chỉ thấy được từ ngoài một căn phòng: bước vào phòng là nó mất, và nó không bao giờ hiện ra
## ngay trước mắt, chỉ trở lại sau khi người chơi đã ở ngoài và nhìn đi chỗ khác.
##
## Chỉ đổi `visible` của `figure` (node sai lệch), không đụng hai trạng thái bên trong. PhoneCamera bỏ qua sai lệch
## không hiện, nên ảnh chụp và thứ nhìn thấy luôn khớp nhau.

## Tính thêm ngần này quanh phòng (m): đứng ở ngưỡng cửa đã là trong phòng.
const MARGIN := 0.3
## Lệch khỏi hướng nhìn hơn mức này thì chắc chắn ngoài khung hình (góc nhìn 75 độ, màn hình 21:9).
const AWAY_DEGREES := 80.0

@export var figure: Node3D
## Khối hộp (BoxShape3D) của căn phòng.
@export var room: CollisionShape3D


## Khung hình tới có hiện không: `shown` là khung trước.
static func shows_next(shown: bool, inside: bool, looking: bool) -> bool:
	return not inside and (shown or not looking)


## Chạy sau khi người chơi di chuyển và trước khi vẽ, nên đêm bắt đầu trong phòng thì không khung nào lộ nó ra.
func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var eye := camera.global_position
	var size := (room.shape as BoxShape3D).size
	var box := AABB(-size / 2.0, size).grow(MARGIN)
	var inside := box.has_point(room.global_transform.affine_inverse() * eye)
	var toward := figure.global_position + Vector3.UP - eye
	var ahead := -camera.global_basis.z
	var looking := ahead.angle_to(toward) < deg_to_rad(AWAY_DEGREES)
	figure.visible = shows_next(figure.visible, inside, looking)
