class_name OccasionalSound
extends AudioStreamPlayer3D
## Một tiếng thỉnh thoảng mới có: sau một quãng nghỉ dài ngẫu nhiên thì phát từ một trong các chỗ cố
## định. Chỗ phát là sau tường, ngoài rào hay khe tối; riêng giọt nước rơi ngay trong hành lang tầng bỏ trống,
## nơi không ai lấy làm lạ khi không thấy vũng.

## Toạ độ thế giới: cha của node này phải nằm ở gốc.
@export var points := PackedVector3Array()
@export var min_wait := 20.0
@export var max_wait := 60.0

## Test gán rng đã gieo hạt trước khi node vào cây.
var rng: RandomNumberGenerator
var _wait := -1.0


func _ready() -> void:
	if rng == null:
		rng = RandomNumberGenerator.new()
		rng.randomize()


func _process(delta: float) -> void:
	var index := advance(delta)
	if index < 0:
		return
	position = points[index]
	play()


## Trừ `delta` giây vào quãng nghỉ. Hết quãng thì trả về chỉ số chỗ sẽ phát, chưa hết thì -1.
## Lần gọi đầu chỉ rút quãng nghỉ, để vừa vào game không có tiếng nào.
func advance(delta: float) -> int:
	if points.is_empty():
		return -1
	if _wait < 0.0:
		_wait = rng.randf_range(min_wait, max_wait)
	_wait -= delta
	if _wait > 0.0:
		return -1
	_wait = rng.randf_range(min_wait, max_wait)
	return rng.randi_range(0, points.size() - 1)
