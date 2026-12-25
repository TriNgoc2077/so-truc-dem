class_name Encroachment
extends Node
## Tòa nhà lấn dần: đổi cảnh theo mức lấn 0 đến 3, đặt một lần ở đầu mỗi đêm. Mức sau gồm cả mức trước.
##   1: tối hơn, nhạt màu, sương dày hơn, hai cây đèn chập chờn yếu đi hoặc tắt
##   2: vài cửa đóng hé ra một khoảng tối, thỉnh thoảng có tiếng ở xa
##   3: hành lang bắc tầng 4 dài thêm một đoạn về phía đông (scenes/areas/tang4_dai.tscn)
##
## Ánh sáng đã bake thì không tự tối đi được, nên mức 1 chỉnh ở Environment. Không thứ nào ở đây là
## sai lệch: không ảnh đối chiếu nào chụp cánh cửa hay đầu hành lang này, và ghi chú của Bảy nói rõ.
##
## Đây là chỗ duy nhất đổi Environment lúc chơi, nên trời sáng ở hai kết thúc (`set_dawn`) cũng nằm ở đây.
## tests/test_encroachment_light.py và test_ending.py đọc các bảng dưới đây để soát độ sáng ở mọi điểm ngắm.

const TOP := 3
const AJAR := 2
const LONGER := 3

## Theo mức 0 đến 3. Phơi sáng và màu nhân vào giá trị trong main.tscn; sương là mật độ.
const EXPOSURE: Array[float] = [1.0, 0.93, 0.88, 0.83]
const SATURATION: Array[float] = [1.0, 0.82, 0.68, 0.55]
const FOG: Array[float] = [0.012, 0.015, 0.018, 0.021]
## Phần sáng còn lại của hai đèn chập chờn. Đèn tầng 2 có trong ảnh đối chiếu nên không tắt hẳn.
const LAMP_FLOOR_2: Array[float] = [1.0, 0.7, 0.55, 0.45]
const LAMP_GARAGE: Array[float] = [1.0, 0.0, 0.0, 0.0]

## Lúc trời đã sáng hẳn. Phơi sáng, độ đậm màu và mật độ sương nhân tiếp vào số của mức lấn; các số
## khác thay cho số trong main.tscn. Trời sáng là trời mưa phùn: sương ngả trắng phủ gần kín mây đêm, đèn đã bake
## vẫn cháy như cũ mà nhạt đi trong đó. Không có thêm đèn nào.
const DAWN_EXPOSURE := 1.7
const DAWN_SATURATION := 0.85
const DAWN_FOG := 1.8
const DAWN_FOG_COLOR := Color(0.6, 0.64, 0.69)
const DAWN_FOG_ON_SKY := 0.88
const DAWN_SKY_ENERGY := 1.4
const DAWN_AMBIENT_COLOR := Color(0.55, 0.6, 0.68)
const DAWN_AMBIENT_ENERGY := 0.6
## Độ dày của sương là là ban đêm, bằng số mặc định trong suong_thap.gdshader.
const MIST := 0.2

## Cửa đóng -> khung có cánh hé thay cho nó. Phía sau là hốc tối thật (tools/levelgen/changes.py).
const DOORS := {
	^"../KhuNha/Tang4/Do/cua_404": ^"../KhuNha/Tang4/Do/CuaHe404",
	^"../KhuNha/Tang5/Do/cua_504": ^"../KhuNha/Tang5/Do/CuaHe504",
}
## Bóng giả dưới chân hai cánh đóng: cánh hé không còn đứng ở đó.
const DOOR_SHADOWS: Array[NodePath] = [
	^"../KhuNha/Tang4/Do/bong_cua_404", ^"../KhuNha/Tang5/Do/bong_cua_504",
]
## Các ReflectionProbe thấy những thứ đổi theo mức.
const PROBES: Array[NodePath] = [
	^"../KhuNha/Tang2/PhanChieuBac", ^"../KhuNha/Tang4/PhanChieuBac", ^"../KhuNha/Tang5/PhanChieuBac",
	^"../NhaXe/PhanChieu",
]
## Các probe còn lại: không thấy thứ gì đổi theo mức, nhưng cũng soi trời và sương.
const OTHER_PROBES: Array[NodePath] = [
	^"../KhuNha/San/PhanChieuSan", ^"../KhuNha/Tang3/PhanChieuBac", ^"../KhuNha/SanThuong/PhanChieuMai",
	^"../Hem/PhanChieu",
]
## Mảng tường đông của hành lang bắc tầng 4, mở ra ở mức 3.
const WALL_MESH := ^"../KhuNha/Tang4/Khung/tuong_mo_tang4"
const WALL_SHAPE := ^"../KhuNha/Tang4/Khung/than/tuong_mo_tang4"
const EXTENSION := ^"../Tang4Dai"
## Trong đoạn dài thêm, kể cả ô tường mở ra; rộng hơn một chút mỗi phía.
const EXTENSION_SPACE := AABB(Vector3(6.6, 9.9, -6.4), Vector3(6.2, 3.8, 2.8))

## Tiếng ở xa: thưa, nhỏ, phát từ những chỗ không ai tới được.
const QUIET_MIN := 45.0
const QUIET_MAX := 110.0
const FAR_SOUNDS: Array[AudioStream] = [
	preload("res://assets/audio/cua_ken_xa.wav"), preload("res://assets/audio/dong_xa.wav"),
]
const FAR_POINTS: Array[Vector3] = [
	Vector3(-10.0, 12.0, -9.0), Vector3(12.0, 15.5, 7.0), Vector3(-9.0, 15.0, 8.0), Vector3(5.0, 11.5, -9.0),
]

var level := 0
## 0 là đêm, 1 là trời đã sáng.
var dawn := 0.0

var _rng := RandomNumberGenerator.new()
var _wait := QUIET_MAX
## Lần chụp lại sau dời probe về phía nào, mét.
var _nudge := 0.001
## Các giá trị trong main.tscn, đọc một lần lúc đầu.
var _exposure := 1.0
var _saturation := 1.0
var _fog_color: Color
var _fog_on_sky := 0.0
var _sky_energy := 1.0
var _ambient_color: Color
var _ambient_energy := 0.0

@onready var _air: Environment = ($"../MoiTruong" as WorldEnvironment).environment
@onready var _lamp_floor_2: Flicker = $"../KhuNha/Tang2/DenChapChon"
@onready var _lamp_garage: Flicker = $"../NhaXe/DenChapChon"
@onready var _wall_mesh: Node3D = get_node(WALL_MESH)
@onready var _wall_shape: CollisionShape3D = get_node(WALL_SHAPE)
@onready var _extension: Node3D = get_node(EXTENSION)
@onready var _far: AudioStreamPlayer3D = $TiengXa
## Ba tấm sương là là dùng chung một vật liệu, nên chỉnh ở một tấm là đủ.
@onready var _mist: ShaderMaterial = (($"../HieuUng/Hem/SuongGan" as MeshInstance3D).mesh as PlaneMesh).material


func _ready() -> void:
	_rng.randomize()
	_exposure = _air.tonemap_exposure
	_saturation = _air.adjustment_saturation
	_fog_color = _air.fog_light_color
	_fog_on_sky = _air.fog_sky_affect
	_sky_energy = _air.background_energy_multiplier
	_ambient_color = _air.ambient_light_color
	_ambient_energy = _air.ambient_light_energy
	set_level(0)


func _process(delta: float) -> void:
	_wait -= delta
	if _wait > 0.0:
		return
	_wait = next_wait(_rng)
	_far.global_position = FAR_POINTS[_rng.randi_range(0, FAR_POINTS.size() - 1)]
	_far.stream = FAR_SOUNDS[_rng.randi_range(0, FAR_SOUNDS.size() - 1)]
	_far.play()


## Gọi lại bao nhiêu lần, lên hay xuống, kết quả chỉ tùy `to`. Gọi sau khi đã đưa người chơi về
## chỗ xuất phát: đoạn hành lang mức 3 vừa hiện ra vừa có va chạm. Trời thì về lại đêm.
func set_level(to: int) -> void:
	var before := level
	# Probe chụp lúc trời sáng thì còn giữ trời sáng, dù mức không đổi.
	var was_dawn := dawn > 0.0
	level = clampi(to, 0, TOP)
	set_dawn(0.0)
	_lamp_floor_2.strength = LAMP_FLOOR_2[level]
	_lamp_garage.strength = LAMP_GARAGE[level]
	for closed: NodePath in DOORS:
		(get_node(closed) as Node3D).visible = level < AJAR
		(get_node(DOORS[closed]) as Node3D).visible = level >= AJAR
	for shadow: NodePath in DOOR_SHADOWS:
		(get_node(shadow) as Node3D).visible = level < AJAR
	_far.stop()
	_wait = next_wait(_rng)
	set_process(level >= AJAR)
	_open_extension(level >= LONGER)
	if level != before or was_dawn:
		_recapture()


## Trời sáng tới đâu, 0 đến 1, trên nền của mức lấn đang có.
func set_dawn(to: float) -> void:
	dawn = clampf(to, 0.0, 1.0)
	_air.tonemap_exposure = _exposure * EXPOSURE[level] * lerpf(1.0, DAWN_EXPOSURE, dawn)
	_air.adjustment_enabled = level > 0 or dawn > 0.0
	_air.adjustment_saturation = _saturation * SATURATION[level] * lerpf(1.0, DAWN_SATURATION, dawn)
	_air.fog_density = FOG[level] * lerpf(1.0, DAWN_FOG, dawn)
	_air.fog_light_color = _fog_color.lerp(DAWN_FOG_COLOR, dawn)
	_air.fog_sky_affect = lerpf(_fog_on_sky, DAWN_FOG_ON_SKY, dawn)
	_air.background_energy_multiplier = lerpf(_sky_energy, DAWN_SKY_ENERGY, dawn)
	_air.ambient_light_color = _ambient_color.lerp(DAWN_AMBIENT_COLOR, dawn)
	_air.ambient_light_energy = lerpf(_ambient_energy, DAWN_AMBIENT_ENERGY, dawn)
	# Màu sương hợp với trời đêm; trời sáng mà còn thì thành vệt tối.
	_mist.set_shader_parameter(&"day", MIST * (1.0 - dawn))


func _open_extension(open: bool) -> void:
	_wall_mesh.visible = not open
	_wall_shape.set_deferred("disabled", open)
	_extension.visible = open
	for shape: Node in _extension.find_children("*", "CollisionShape3D", true, false):
		shape.set_deferred("disabled", not open)


## Probe chỉ chụp một lần, và chụp lại khi nó đổi chỗ: dời 1 mm, lần sau dời về. Đầu đêm người chơi ở
## phòng bảo vệ và AreaCull đang hiện mọi khu, nên ảnh mới có đủ mọi thứ. Lần nào cũng dời đủ mọi probe:
## chúng dùng chung `_nudge`, dời lẻ thì có cái trôi dần.
func _recapture() -> void:
	for path: NodePath in PROBES + OTHER_PROBES:
		(get_node(path) as ReflectionProbe).position.y += _nudge
	_nudge = -_nudge


static func next_wait(rng: RandomNumberGenerator) -> float:
	return rng.randf_range(QUIET_MIN, QUIET_MAX)


static func in_extension(at: Vector3) -> bool:
	return EXTENSION_SPACE.has_point(at)
