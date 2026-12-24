class_name RainMuffle
extends Node
## Chủ duy nhất của độ to và độ đục tiếng mưa (bus "Mua"): người chơi đang ở trong ít nhất
## một vùng trong nhà (Area3D thuộc nhóm "indoor") thì mưa nhỏ và đục lại.
##
## Nhớ các vùng đang ở trong, chứ không theo tin vào ra cuối cùng: đi hay bị đưa thẳng từ
## vùng này sang vùng kia thì tin "vào" có thể tới trước tin "ra".

const ZONES := &"indoor"
const BUS := &"Mua"
const INSIDE_DB := -9.0
const INSIDE_HZ := 1300.0
const OPEN_HZ := 18000.0
const SECONDS := 0.8

## 0 là ngoài trời, 1 là trong nhà.
var muffle := 0.0:
	set = set_muffle

var _inside := {}
var _tween: Tween


func _ready() -> void:
	for zone: Area3D in get_tree().get_nodes_in_group(ZONES):
		zone.body_entered.connect(_on_body.bind(zone, true))
		zone.body_exited.connect(_on_body.bind(zone, false))
	set_muffle(0.0)


# Bus còn đó khi cảnh đã đóng.
func _exit_tree() -> void:
	set_muffle(0.0)


func set_muffle(amount: float) -> void:
	muffle = amount
	var bus := AudioServer.get_bus_index(BUS)
	if bus < 0:
		return
	AudioServer.set_bus_volume_db(bus, INSIDE_DB * amount)
	if AudioServer.get_bus_effect_count(bus) > 0:
		var filter := AudioServer.get_bus_effect(bus, 0) as AudioEffectFilter
		if filter != null:
			filter.cutoff_hz = cutoff(amount)


## Ghi nhận vào hay ra một vùng; trả về mức `muffle` cần tới.
func mark(zone: Object, inside: bool) -> float:
	if inside:
		_inside[zone.get_instance_id()] = true
	else:
		_inside.erase(zone.get_instance_id())
	return 0.0 if _inside.is_empty() else 1.0


## Tai nghe tần số theo tỉ lệ, nên chia đều theo luỹ thừa.
static func cutoff(amount: float) -> float:
	return OPEN_HZ * pow(INSIDE_HZ / OPEN_HZ, amount)


func _on_body(body: Node3D, zone: Area3D, inside: bool) -> void:
	if not body is Player:
		return
	var target := mark(zone, inside)
	if not is_inside_tree():
		return
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "muffle", target, SECONDS)
