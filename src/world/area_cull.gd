class_name AreaCull
extends Node
## Ẩn cả một khu khi từ chỗ camera đứng chắc chắn không thấy nó: rẻ hơn để GPU vẽ rồi bị tường che.
## Ẩn khung nhà và đồ đạc (`Khung`, `Do`) cùng lúc. Đèn nằm trong `Do` nên cũng tắt theo: vì thế không
## ẩn riêng `Do` khi còn thấy khung. Va chạm, tiếng động và lightmap không đổi.
##
## Mỗi luật dựa vào hình khối khu nhà; tests/test_rooms.py bắn tia trên khung nhà để soát
## từng luật, nên đổi khung mà luật thành sai thì test báo.

## Khu -> node của nó trong main.tscn.
const PLACES := {
	&"nha_xe": ^"NhaXe",
	&"hem": ^"Hem",
	&"tang3": ^"KhuNha/Tang3",
	&"tang4": ^"KhuNha/Tang4",
}
const PARTS: Array[NodePath] = [^"Khung", ^"Do"]
## Probe của những tầng nhìn thấy được từ trong hẻm ẩn cùng tầng: để hiện một mình thì nó chụp ảnh phản chiếu thiếu
## cả tầng rồi giữ luôn. Lúc hiện lại Godot chụp lại một lần.
const PROBE := ^"PhanChieuBac"
const WITH_PROBE: Array[StringName] = [&"tang3", &"tang4"]
## Đầu mỗi đêm hiện mọi khu chừng này khung: khu đang ẩn lúc ReflectionProbe chụp sẽ thiếu trong
## ảnh phản chiếu. Tám probe chụp lần lượt, mỗi cái chừng 8 khung, nên cả lượt mất chừng 64 khung
## tính từ lúc probe đầu tiên lọt vào tầm nhìn.
const WARMUP_FRAMES: int = 80
## Từ tầng 5, sàn hành lang tầng 2 che hết những gì ở sau cổng hẻm. Thấp hơn thì còn thấy một dải nền.
const ABOVE_GATE := 15.0
## Từ độ cao này là sân thượng: nhìn qua tường chắn mái thì thấy hẻm, còn nhà xe thì khuất hẳn.
const ROOF_EYE := 16.5
## Trong hẻm, xa cổng hơn mức này thì qua cổng chỉ còn thấy sân, tầng trệt và
## tầng 2. Tầng 5 không có trong danh sách: mái buồng thang của nó nhô lên khỏi tường chắn mái.
const ALLEY_FAR := 12.0
const ALLEY_HIGH := 3.4

var _state := {}
## Số khung còn phải hiện mọi khu.
var _hold := WARMUP_FRAMES


## Hiện mọi khu trong WARMUP_FRAMES khung tới, rồi mới ẩn như thường.
func show_all() -> void:
	_hold = WARMUP_FRAMES


## Ở `eye` lúc này khu có được hiện không.
func shows(area: StringName, eye: Vector3) -> bool:
	return _hold > 0 or can_see(area, eye)


func _process(_delta: float) -> void:
	refresh()


## Cắt máy khi cây đang tạm dừng.
func refresh() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	for area: StringName in PLACES:
		var on := shows(area, camera.global_position)
		for part in PARTS:
			_show(area, part, on)
		if area in WITH_PROBE:
			_show(area, PROBE, on)
	if _hold > 0:
		_hold -= 1


func _show(area: StringName, part: NodePath, on: bool) -> void:
	var key := "%s/%s" % [PLACES[area], part]
	if _state.get(key) == on:
		return
	_state[key] = on
	var node: Node3D = get_parent().get_node_or_null(key)
	if node == null:
		push_error("AreaCull: không có %s" % key)
	else:
		node.visible = on


## Đứng ở `eye` thì có thể thấy khu này không. Không chắc thì trả lời có.
static func can_see(area: StringName, eye: Vector3) -> bool:
	match area:
		&"nha_xe":
			return eye.y < ROOF_EYE
		&"hem":
			return eye.y < ABOVE_GATE or eye.y > ROOF_EYE
		&"tang3", &"tang4":
			return eye.z < ALLEY_FAR or eye.y > ALLEY_HIGH
	return true
