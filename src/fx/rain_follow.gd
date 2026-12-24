class_name RainFollow
extends Node3D
## Mưa ở sân thượng và con hẻm: một cụm hạt duy nhất đi theo camera đang dùng, thay vì mưa kín
## cả hai khu. Giếng trời có cụm riêng (rain.tscn).
##
## Hộp phát hạt bị kẹp trong phần lộ thiên của từng nơi, nên không rơi vào buồng thang hay dưới
## mái hiên. Đứng trong nhà nhìn ra cửa thì hộp dừng ở mép ngoài: vẫn thấy mưa bên ngoài.
##
## Tiếng mưa ở đây chỉ theo khoảng cách tới phần lộ thiên, nên đi ngang sân không có chỗ nào nó bật tắt.
## Ở trong nhà thì nhỏ và đục bao nhiêu là việc của RainMuffle, không phải của node này.

## Mỗi nơi: `eye` là chỗ camera đứng thì có mưa, `sky` là phần lộ thiên, `ground` là cao độ mặt nền,
## `floors` là những mảng nền để vẽ vòng nước (mái không có nền ở miệng giếng). Rect2 theo (x, z).
## `fall` là quãng rơi: ở mái, vệt mưa rơi tới tận mặt đất, nên nhìn qua tường chắn hay xuống giếng trời
## không thấy nó đứt giữa trời; phần rơi trên mái thì bị chính mặt mái che.
const PLACES: Array[Dictionary] = [
	{
		eye = AABB(Vector3(-7.2, 15.6, -13.2), Vector3(18.6, 5.0, 19.4)),
		sky = Rect2(-13.0, -19.0, 19.9, 32.0),
		ground = 17.0,
		fall = 17.0 + HEIGHT,
		floors = [
			Rect2(-6.95, -5.95, 1.9, 11.9), Rect2(5.05, -5.95, 1.9, 11.9),
			Rect2(-5.05, 4.05, 10.1, 1.9), Rect2(-5.05, -5.95, 10.1, 1.9), Rect2(-2.95, -12.95, 5.9, 7.0),
		],
	},
	{
		# cả mặt trệt và vế thang đầu: từ đó còn nhìn qua cổng thấy hẻm
		eye = AABB(Vector3(-7.2, -1.0, -6.2), Vector3(18.6, 4.2, 53.2)),
		sky = Rect2(-1.5, 7.2, 3.0, 40.0),
		ground = 0.0,
		fall = HEIGHT,
		floors = [Rect2(-1.5, 7.2, 3.0, 38.0)],
	},
]
const HEIGHT := 6.2                     ## chỗ sinh hạt, tính từ mặt nền
const HALF := 6.0                       ## nửa cạnh hộp phát hạt, lúc chưa bị kẹp
const RING_HALF := 4.0
const SPEED := 10.7                     ## m/s, giữa hai vận tốc của vật liệu hạt trong rain_follow.tscn
const LOUD_DB := -11.0
const DB_PER_METRE := 4.0               ## nhỏ dần khi đứng xa phần lộ thiên
const SILENT_DB := -60.0
const FADE_DB := 60.0                   ## mỗi giây

var _place := -1

@onready var _streaks: GPUParticles3D = $Vet
@onready var _rings: GPUParticles3D = $Ban
@onready var _sound: AudioStreamPlayer = $Tieng


func _ready() -> void:
	_streaks.emitting = false
	_rings.emitting = false
	_sound.volume_db = SILENT_DB


func _process(delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	var eye := camera.global_position if camera else Vector3(0, -100, 0)
	var place := place_at(eye)
	_sound.volume_db = move_toward(_sound.volume_db, loudness(eye), FADE_DB * delta)
	_sound.stream_paused = is_equal_approx(_sound.volume_db, SILENT_DB)
	if place != _place:
		_place = place
		visible = place >= 0
		_streaks.emitting = place >= 0
		_rings.emitting = place >= 0
		if place >= 0:
			_streaks.lifetime = PLACES[place].fall / SPEED
			_streaks.restart()
	if place < 0:
		return
	var ground: float = PLACES[place].ground
	var fall := clip(PLACES[place].sky, eye, HALF)
	_apply(_streaks, fall, ground + HEIGHT, HALF, PLACES[place].fall / PLACES[0].fall)
	var on := nearest(PLACES[place].floors, eye)
	_apply(_rings, clip(PLACES[place].floors[on], eye, RING_HALF), ground + 0.012, RING_HALF, 1.0)


## Nơi có mưa ứng với chỗ camera đứng, -1 là không có.
static func place_at(eye: Vector3) -> int:
	for i in PLACES.size():
		var box: AABB = PLACES[i].eye
		if box.has_point(eye):
			return i
	return -1


## Độ to (dB) của lớp mưa này ở chỗ `eye`, chưa tính trong nhà hay ngoài trời.
static func loudness(eye: Vector3) -> float:
	var place := place_at(eye)
	if place < 0:
		return SILENT_DB
	var sky: Rect2 = PLACES[place].sky
	var at := Vector2(eye.x, eye.z)
	var gap := at.distance_to(at.clamp(sky.position, sky.end))
	return maxf(LOUD_DB - DB_PER_METRE * gap, SILENT_DB)


## Hình vuông nửa cạnh `half` quanh `eye`, dời vào rồi cắt cho nằm trọn trong `area`.
static func clip(area: Rect2, eye: Vector3, half: float) -> Rect2:
	var size := Vector2(minf(area.size.x, 2.0 * half), minf(area.size.y, 2.0 * half))
	var corner := Vector2(eye.x, eye.z) - size / 2.0
	return Rect2(corner.clamp(area.position, area.end - size), size)


## Mảng nền gần `eye` nhất.
static func nearest(floors: Array, eye: Vector3) -> int:
	var at := Vector2(eye.x, eye.z)
	var best := 0
	var least := INF
	for i in floors.size():
		var area: Rect2 = floors[i]
		var gap := at.distance_squared_to(at.clamp(area.position, area.end))
		if gap < least:
			least = gap
			best = i
	return best


func _apply(rain: GPUParticles3D, area: Rect2, height: float, half: float, share: float) -> void:
	var middle := area.get_center()
	rain.global_position = Vector3(middle.x, height, middle.y)
	var process: ParticleProcessMaterial = rain.process_material
	process.emission_box_extents = Vector3(area.size.x / 2.0, 0.0, area.size.y / 2.0)
	# hộp nhỏ hay rơi quãng ngắn thì ít hạt đi, để độ dày mưa như nhau
	rain.amount_ratio = share * area.get_area() / (4.0 * half * half)
