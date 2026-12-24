class_name Bench
extends Node
## F3: hiện FPS và VRAM. start(): tắt VSync, đưa camera riêng đi qua 6 điểm
## trong 30 giây, in một dòng BENCH rồi thoát.

const DURATION := 30.0
## Trước khi đo, đứng ở từng điểm ít nhất chừng này giây VÀ chừng này khung đã vẽ,
## để dựng sẵn shader. Một khung khựng lâu cũng không làm nhảy mất điểm nào.
const WARMUP_SECONDS := 0.5
const WARMUP_FRAMES := 30
const OVERLAY_INTERVAL := 0.25
const MIB := 1048576.0

## Đi lần lượt: hành lang bắc, đông, nam, góc tây nam, trên miệng giếng trời
## nhìn xuống, rồi hạ xuống sân nhìn lên.
const POINTS: Array[Vector3] = [
	Vector3(-6.0, 5.0, -5.0),
	Vector3(6.0, 5.0, -5.0),
	Vector3(6.0, 5.0, 5.0),
	Vector3(-6.0, 5.0, 5.0),
	Vector3(0.0, 5.4, 0.0),
	Vector3(0.0, 1.6, 0.0),
]
## Độ. 0 nhìn về -Z (bắc), 180 về +Z (nam), -90 về +X (đông), 90 về -X (tây).
const YAWS: Array[float] = [-90.0, 180.0, 90.0, 0.0, 0.0, 90.0]
## Độ. Âm là cúi xuống.
const PITCHES: Array[float] = [-8.0, -10.0, -8.0, -12.0, -70.0, 55.0]

var _running := false
var _measuring := false
var _warmup_point := 0
var _warmup_frames := 0
var _warmup_start_usec := 0
var _start_usec := 0
var _last_usec := 0
var _frame_times := PackedFloat64Array()
var _peak_vram := 0.0
var _camera: Camera3D
var _overlay: Label
var _overlay_wait := 0.0


func _ready() -> void:
	var layer := CanvasLayer.new()
	layer.add_to_group("hide_in_photo")
	add_child(layer)
	_overlay = Label.new()
	_overlay.position = Vector2(12.0, 8.0)
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.visible = false
	layer.add_child(_overlay)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("debug_fps"):
		_overlay.visible = not _overlay.visible
		_overlay_wait = 0.0


func _process(delta: float) -> void:
	if _overlay.visible:
		_update_overlay(delta)
	if _running:
		_step()


## Đèn pin của người chơi được chép sang camera đo, để số đo tính cả đèn có bóng.
func start(flashlight: SpotLight3D) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	# Luôn dựng hình đúng 1920x1080, dù Windows có thu hay phóng cửa sổ.
	var window := get_window()
	window.content_scale_size = Vector2i(1920, 1080)
	window.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
	_camera = Camera3D.new()
	add_child(_camera)
	var light: SpotLight3D = flashlight.duplicate()
	_camera.add_child(light)
	light.visible = true
	flashlight.visible = false
	_camera.current = true
	_place(0.0)
	_running = true


## Thời gian mỗi khung (giây) -> {"avg_fps", "low1_fps"}.
## low1_fps là nghịch đảo của thời gian trung bình 1% khung chậm nhất (ít nhất 1 khung).
static func frame_stats(times: PackedFloat64Array) -> Dictionary:
	if times.is_empty():
		return {"avg_fps": 0.0, "low1_fps": 0.0}
	var sorted := times.duplicate()
	sorted.sort()
	var slow_count := maxi(1, floori(sorted.size() * 0.01))
	var total := 0.0
	var slow_total := 0.0
	for i in sorted.size():
		total += sorted[i]
		if i >= sorted.size() - slow_count:
			slow_total += sorted[i]
	return {"avg_fps": sorted.size() / total, "low1_fps": slow_count / slow_total}


func _step() -> void:
	# Đồng hồ thật: delta của _process bị chặn trên nên che mất khung hình khựng.
	var now := Time.get_ticks_usec()
	if not _measuring:
		_warm_up(now)
		return

	var elapsed := (now - _start_usec) / 1000000.0
	_frame_times.append((now - _last_usec) / 1000000.0)
	_last_usec = now
	_peak_vram = maxf(_peak_vram,
			Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED))
	if elapsed < DURATION:
		_place(elapsed / DURATION)
		return

	_running = false
	var stats := frame_stats(_frame_times)
	print("BENCH avg_fps=%.1f low1_fps=%.1f vram_mb=%.0f"
			% [stats["avg_fps"], stats["low1_fps"], _peak_vram / MIB])
	get_tree().quit()


## Gọi một lần mỗi khung, trước khi khung đó được vẽ: ở lần gọi thứ n tại một
## điểm thì mới chắc có n - 1 khung đã vẽ xong ở đó.
func _warm_up(now: int) -> void:
	if _warmup_frames == 0:
		_warmup_start_usec = now
	_warmup_frames += 1
	if _warmup_frames <= WARMUP_FRAMES \
			or now - _warmup_start_usec < WARMUP_SECONDS * 1000000.0:
		return
	_warmup_frames = 0
	_warmup_point += 1
	if _warmup_point < POINTS.size():
		_look_from(POINTS[_warmup_point], YAWS[_warmup_point], PITCHES[_warmup_point])
		return
	_measuring = true
	_start_usec = now
	_last_usec = now
	_place(0.0)


## progress từ 0 đến 1 trên cả đường đi; mỗi đoạn dài bằng nhau về thời gian.
func _place(progress: float) -> void:
	var along := clampf(progress, 0.0, 1.0) * (POINTS.size() - 1)
	var i := mini(floori(along), POINTS.size() - 2)
	var t := along - i
	_look_from(POINTS[i].lerp(POINTS[i + 1], t),
			rad_to_deg(lerp_angle(deg_to_rad(YAWS[i]), deg_to_rad(YAWS[i + 1]), t)),
			lerpf(PITCHES[i], PITCHES[i + 1], t))


func _look_from(point: Vector3, yaw: float, pitch: float) -> void:
	_camera.position = point
	_camera.rotation_degrees = Vector3(pitch, yaw, 0.0)


func _update_overlay(delta: float) -> void:
	_overlay_wait -= delta
	if _overlay_wait > 0.0:
		return
	_overlay_wait = OVERLAY_INTERVAL
	_overlay.text = "FPS %d\nVRAM %.0f MB" % [
		Engine.get_frames_per_second(),
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / MIB]
