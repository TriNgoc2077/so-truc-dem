extends RefCounted
# Tùy chọn. Mỗi test ghi vào một thư mục riêng trong user://, không đụng file thật.

var fails: Array[String] = []
var checks := 0


func eq(actual: Variant, expected: Variant, label: String) -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		fails.append("%s: expected %s, got %s" % [label, expected, actual])
	checks += 1


func _start() -> String:
	var dir := "user://thu_cai_dat_%d_%d" % [Time.get_ticks_usec(), randi()]
	DirAccess.make_dir_recursive_absolute(dir)
	return dir.path_join("cai_dat.cfg")


func _finish(path: String) -> void:
	var dir := path.get_base_dir()
	for file in DirAccess.get_files_at(dir):
		DirAccess.remove_absolute(dir.path_join(file))
	DirAccess.remove_absolute(dir)


func _same(a: GameSettings, b: GameSettings, label: String) -> void:
	for key: StringName in GameSettings.ITEMS:
		eq(is_equal_approx(a.number(key), b.number(key)), true, "%s %s" % [label, key])


func test_defaults_are_usable_and_change_nothing() -> void:
	var settings := GameSettings.new()
	for key: StringName in GameSettings.ITEMS:
		var usual: Variant = GameSettings.ITEMS[key]["default"]
		eq(GameSettings.clamped(key, usual), usual, "default %s" % key)
		eq(settings.text(key) != "", true, "text %s" % key)
	eq(settings.number(&"render_scale"), 1.0, "scale")
	eq(GameSettings.volume_db(settings.number(&"master")), 0.0, "volume")
	var shadow: Dictionary = SettingsApply.SHADOWS[settings.choice(&"shadow")]
	var group := "rendering/lights_and_shadows/positional_shadow/"
	eq(shadow["atlas"], int(ProjectSettings.get_setting(group + "atlas_size")), "atlas")
	eq(int(shadow["filter"]),
			int(ProjectSettings.get_setting(group + "soft_shadow_filter_quality")), "filter")
	var antialias: Dictionary = SettingsApply.ANTIALIAS[settings.choice(&"antialias")]
	group = "rendering/anti_aliasing/quality/"
	eq(int(antialias["screen"]), int(ProjectSettings.get_setting(group + "screen_space_aa")), "smaa")
	eq(int(antialias["msaa"]), int(ProjectSettings.get_setting(group + "msaa_3d")), "msaa")


func test_clamped() -> void:
	eq(GameSettings.clamped(&"render_scale", 0.1), 0.6, "low")
	eq(GameSettings.clamped(&"render_scale", 9), 1.0, "high")
	eq(GameSettings.clamped(&"render_scale", NAN), 1.0, "nan")
	eq(GameSettings.clamped(&"master", INF), 1.0, "inf")
	eq(GameSettings.clamped(&"master", "0.5"), 1.0, "wrong type")
	eq(GameSettings.clamped(&"shadow", 7), 2, "choice high")
	eq(GameSettings.clamped(&"shadow", -1), 0, "choice low")
	eq(GameSettings.clamped(&"shadow", null), 1, "choice wrong type")
	eq(GameSettings.clamped(&"shadow", 1e30), 2, "choice huge")


func test_view_stays_wider_than_the_phone() -> void:
	eq(GameSettings.ITEMS[&"fov"]["low"] > PhoneCamera.PHONE_FOV, true, "fov")


func test_step_stops_at_the_ends() -> void:
	var settings := GameSettings.new()
	settings.step(&"master", 1)
	eq(settings.text(&"master"), "100%", "top")
	for i in 12:
		settings.step(&"master", -1)
	eq(settings.number(&"master"), 0.0, "bottom")
	settings.step(&"master", 1)
	eq(settings.text(&"master"), "10%", "back up")
	settings.step(&"vsync", -1)
	eq(settings.is_on(&"vsync"), false, "off")
	settings.step(&"vsync", -1)
	eq(settings.text(&"vsync"), "Tắt", "still off")
	settings.step(&"fov", -1)
	eq(settings.text(&"fov"), "74°", "fov")
	settings.reset()
	_same(settings, GameSettings.new(), "reset")


func test_volume_db() -> void:
	eq(GameSettings.volume_db(1.0), 0.0, "full")
	eq(GameSettings.volume_db(0.0), GameSettings.MUTE_DB, "off")
	eq(GameSettings.volume_db(-1.0), GameSettings.MUTE_DB, "below")
	eq(GameSettings.volume_db(0.0000001), GameSettings.MUTE_DB, "tiny")
	eq(absf(GameSettings.volume_db(0.5) + 6.02) < 0.01, true, "half")


func test_round_trip() -> void:
	var path := _start()
	var settings := GameSettings.new()
	for key: StringName in GameSettings.ITEMS:
		settings.step(key, -1)
	settings.put(&"window", 1)
	eq(settings.save_file(path), OK, "saved")
	_same(GameSettings.load_file(path), settings, "loaded")
	eq(settings.save_file(path), OK, "saved over")
	eq(DirAccess.get_files_at(path.get_base_dir()).size(), 1, "no leftover")
	_finish(path)


func test_unfinished_rename_keeps_the_settings() -> void:
	var path := _start()
	var settings := GameSettings.new()
	settings.put(&"fov", 65.0)
	eq(settings.save_file(path), OK, "saved")
	eq(DirAccess.rename_absolute(path, path + ".tmp"), OK, "only the temporary file is left")
	_same(GameSettings.load_file(path), settings, "loaded")
	settings.put(&"fov", 70.0)
	eq(settings.save_file(path), OK, "saved again")
	eq(GameSettings.load_file(path).number(&"fov"), 70.0, "the real file wins")
	_finish(path)


# Không thử file sai cú pháp ở đây: có thể Godot in lỗi ra console, mà bộ test coi mọi lỗi là hỏng.
func test_missing_or_bad_file_gives_defaults() -> void:
	var path := _start()
	_same(GameSettings.load_file(path), GameSettings.new(), "missing")
	var config := ConfigFile.new()
	config.set_value(GameSettings.SECTION, "master", "to")
	config.set_value(GameSettings.SECTION, "fov", [90])
	config.set_value(GameSettings.SECTION, "shadow", 99)
	config.set_value(GameSettings.SECTION, "la", 1)
	config.save(path)
	var loaded := GameSettings.load_file(path)
	eq(loaded.number(&"master"), 1.0, "text")
	eq(loaded.number(&"fov"), 75.0, "list")
	eq(loaded.choice(&"shadow"), 2, "too big")
	eq(loaded.choice(&"vsync"), 1, "not in the file")
	eq(loaded.choice(&"antialias"), 1, "file from before this option")
	_finish(path)


func test_apply_player() -> void:
	var player := Player.new()
	var phone := PhoneCamera.new()
	var settings := GameSettings.new()
	settings.put(&"sensitivity", 2.0)
	settings.put(&"invert_y", 1)
	settings.put(&"fov", 60.0)
	SettingsApply.apply_player(settings, player, phone, 0.0025)
	eq(is_equal_approx(player.mouse_sensitivity, 0.005), true, "sensitivity")
	eq(player.invert_y, true, "invert")
	eq(phone._base_fov, 60.0, "fov")
	phone.free()
	player.free()


func test_apply_sound() -> void:
	var settings := GameSettings.new()
	settings.put(&"master", 0.5)
	settings.put(&"rain", 0.0)
	settings.put(&"effects", 0.2)
	SettingsApply.apply_sound(settings)
	var effects := AudioServer.get_bus_index(SettingsApply.EFFECTS_BUS)
	eq(absf(AudioServer.get_bus_volume_db(0) + 6.02) < 0.01, true, "master")
	eq(absf(AudioServer.get_bus_volume_db(effects) + 13.98) < 0.01, true, "effects")
	eq(is_equal_approx(SettingsApply.rain_gain().volume_db, GameSettings.MUTE_DB), true, "rain")
	SettingsApply.apply_sound(GameSettings.new())
	eq(AudioServer.get_bus_volume_db(0), 0.0, "back to normal")


# Mỗi thanh âm lượng phải có chỗ của nó trong default_bus_layout.tres.
func test_buses_exist() -> void:
	eq(AudioServer.get_bus_index(SettingsApply.EFFECTS_BUS) > 0, true, "effects")
	eq(SettingsApply.rain_gain() != null, true, "rain")


func test_route_effects_leaves_the_rain() -> void:
	var top := Node.new()
	var step := AudioStreamPlayer.new()
	var lamp := AudioStreamPlayer3D.new()
	var rain := AudioStreamPlayer3D.new()
	rain.bus = SettingsApply.RAIN_BUS
	for speaker: Node in [step, lamp, rain]:
		top.add_child(speaker)
	SettingsApply.route_effects(top)
	eq(step.bus, SettingsApply.EFFECTS_BUS, "step")
	eq(lamp.bus, SettingsApply.EFFECTS_BUS, "lamp")
	eq(rain.bus, SettingsApply.RAIN_BUS, "rain")
	top.free()


func test_fps_in_old_and_new_files() -> void:
	var path := _start()
	var old := ConfigFile.new()
	old.set_value(GameSettings.SECTION, "vsync", 0)
	eq(old.save(path), OK, "file cũ")
	var settings := GameSettings.load_file(path)
	eq(settings.is_on(&"vsync"), false, "giữ tùy chọn cũ")
	eq(settings.is_on(&"show_fps"), false, "mặc định ẩn")
	eq(settings.text(&"glimpses"), "Bật", "file cũ thiếu mục bóng")
	settings.step(&"glimpses", -1)
	eq(settings.text(&"glimpses"), "Tắt", "tắt bóng")
	for name in ["Không", "30", "60", "120"]:
		eq(settings.text(&"fps_limit"), name, "giới hạn")
		settings.step(&"fps_limit", 1)
	settings.step(&"show_fps", 1)
	eq(settings.save_file(path), OK, "ghi")
	_same(settings, GameSettings.load_file(path), "đọc lại")
	_finish(path)
