extends Area3D
## Người chơi vào vùng này thì tiếng mưa (bus "Mua") nhỏ và đục lại; ra thì trở lại.

const BUS := &"Mua"
const INSIDE_DB := -9.0
const INSIDE_HZ := 1300.0
const OPEN_HZ := 18000.0
const SECONDS := 0.8

## 0 là ngoài trời, 1 là trong nhà.
var muffle := 0.0:
	set = set_muffle

var _tween: Tween


func _ready() -> void:
	body_entered.connect(_on_body.bind(1.0))
	body_exited.connect(_on_body.bind(0.0))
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


## Tai nghe tần số theo tỉ lệ, nên chia đều theo luỹ thừa.
static func cutoff(amount: float) -> float:
	return OPEN_HZ * pow(INSIDE_HZ / OPEN_HZ, amount)


func _on_body(body: Node3D, amount: float) -> void:
	if not body is Player or not is_inside_tree():
		return
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "muffle", amount, SECONDS)
