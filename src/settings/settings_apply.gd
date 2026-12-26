class_name SettingsApply
extends RefCounted
## Đưa GameSettings vào cửa sổ, hình, tiếng và người chơi. Chế độ công cụ (--bench,
## --capture-reference) không tạo đối tượng này nên luôn đo và chụp theo mặc định.

signal glimpses_changed(on: bool)

const RAIN_BUS := &"Mua"
const EFFECTS_BUS := &"HieuUng"
## Cỡ bản đồ bóng của đèn và độ mềm mép bóng, theo mức "Bóng đổ". Không có mức tắt: đèn pin sẽ
## chiếu xuyên tường. Mức 1 là mặc định của Godot.
const SHADOWS: Array[Dictionary] = [
	{"atlas": 2048, "filter": RenderingServer.SHADOW_QUALITY_HARD},
	{"atlas": 4096, "filter": RenderingServer.SHADOW_QUALITY_SOFT_LOW},
	{"atlas": 4096, "filter": RenderingServer.SHADOW_QUALITY_SOFT_HIGH},
]
## Theo mức "Khử răng cưa". Mức 1 là mức đặt trong project.godot. SMAA làm mượt cả hình sau khi vẽ xong mà
## chữ còn rõ hơn FXAA; mức 2 thêm MSAA cho mép vật thể.
const ANTIALIAS: Array[Dictionary] = [
	{"screen": Viewport.SCREEN_SPACE_AA_DISABLED, "msaa": Viewport.MSAA_DISABLED},
	{"screen": Viewport.SCREEN_SPACE_AA_SMAA, "msaa": Viewport.MSAA_DISABLED},
	{"screen": Viewport.SCREEN_SPACE_AA_SMAA, "msaa": Viewport.MSAA_2X},
]

var _fps: Label
var _player: Player
var _phone: PhoneCamera
var _environment: Environment
var _base_sensitivity: float


## Gọi khi cả cảnh đã _ready: tiếng bước chân và màn trập được tạo ở đó.
func _init(player: Player, phone: PhoneCamera, environment: Environment, fps: Label) -> void:
	_fps = fps
	_player = player
	_phone = phone
	_environment = environment
	_base_sensitivity = player.mouse_sensitivity
	route_effects(player.get_tree().root)


func apply(settings: GameSettings) -> void:
	glimpses_changed.emit(settings.is_on(&"glimpses"))
	Engine.max_fps = [0, 30, 60, 120][settings.choice(&"fps_limit")]
	_fps.visible = settings.is_on(&"show_fps")
	_apply_window(settings)
	_apply_picture(settings)
	apply_sound(settings)
	apply_player(settings, _player, _phone, _base_sensitivity)


static func apply_player(settings: GameSettings, player: Player, phone: PhoneCamera,
		base_sensitivity: float) -> void:
	player.mouse_sensitivity = base_sensitivity * settings.number(&"sensitivity")
	player.invert_y = settings.is_on(&"invert_y")
	phone.set_base_fov(settings.number(&"fov"))


## Mọi loa còn ở Master chuyển sang bus tiếng động; mưa có bus riêng nên không đổi.
static func route_effects(top: Node) -> void:
	if AudioServer.get_bus_index(EFFECTS_BUS) < 0:
		return
	for kind: String in ["AudioStreamPlayer", "AudioStreamPlayer3D"]:
		# Loa tạo bằng code không có owner nên phải tìm cả chúng.
		for speaker: Node in top.find_children("*", kind, true, false):
			if speaker.get("bus") == &"Master":
				speaker.set("bus", EFFECTS_BUS)


func _apply_window(settings: GameSettings) -> void:
	var window := _player.get_window()
	var full := window.mode in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]
	# Chỉ đụng khi cần đổi, để cửa sổ đang phóng to không bị thu lại.
	if full != settings.is_on(&"window"):
		window.mode = Window.MODE_WINDOWED if full else Window.MODE_FULLSCREEN
	# Đặt lại VSync có thể làm khựng một nhịp, nên cũng chỉ khi đổi.
	var vsync := DisplayServer.VSYNC_ENABLED if settings.is_on(&"vsync") \
			else DisplayServer.VSYNC_DISABLED
	if DisplayServer.window_get_vsync_mode() != vsync:
		DisplayServer.window_set_vsync_mode(vsync)


func _apply_picture(settings: GameSettings) -> void:
	var viewport := _player.get_viewport()
	var scale := settings.number(&"render_scale")
	viewport.scaling_3d_scale = scale
	viewport.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR \
			if settings.is_on(&"fsr") and scale < 1.0 else Viewport.SCALING_3D_MODE_BILINEAR
	var antialias := ANTIALIAS[settings.choice(&"antialias")]
	viewport.screen_space_aa = antialias["screen"]
	viewport.msaa_3d = antialias["msaa"]
	var shadow := SHADOWS[settings.choice(&"shadow")]
	if viewport.positional_shadow_atlas_size != shadow["atlas"]:
		viewport.positional_shadow_atlas_size = shadow["atlas"]
	RenderingServer.positional_soft_shadow_filter_set_quality(shadow["filter"])
	_environment.glow_enabled = settings.is_on(&"glow")


static func apply_sound(settings: GameSettings) -> void:
	AudioServer.set_bus_volume_db(0, GameSettings.volume_db(settings.number(&"master")))
	var effects := AudioServer.get_bus_index(EFFECTS_BUS)
	if effects >= 0:
		AudioServer.set_bus_volume_db(effects, GameSettings.volume_db(settings.number(&"effects")))
	# Độ to của bus mưa do RainMuffle giữ, nên phần của người chơi nằm ở hiệu ứng khuếch đại.
	var gain := rain_gain()
	if gain != null:
		gain.volume_db = GameSettings.volume_db(settings.number(&"rain"))


static func rain_gain() -> AudioEffectAmplify:
	var bus := AudioServer.get_bus_index(RAIN_BUS)
	if bus < 0:
		return null
	for i in AudioServer.get_bus_effect_count(bus):
		var gain := AudioServer.get_bus_effect(bus, i) as AudioEffectAmplify
		if gain != null:
			return gain
	return null
