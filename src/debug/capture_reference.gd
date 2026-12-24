class_name CaptureReference
extends Node
## `-- --capture-reference`: chụp ảnh "lúc bình thường" theo ReferencePhotos.LIST
## vào assets/reference/ rồi thoát. Cần cửa sổ thật, không chạy với --headless.
## In `REFERENCE OK n`; hỏng thì báo lỗi và thoát với mã 1.

const RENDER_SIZE := Vector2i(1920, 1080)
## Số khung chờ ở mỗi chỗ để dựng xong shader và bóng.
const WARMUP_FRAMES := 60


## Đèn pin của người chơi được chép sang máy chụp, để ảnh giống cái người chơi thấy.
func start(flashlight: SpotLight3D) -> void:
	if DisplayServer.get_name() == "headless":
		_fail("cần cửa sổ thật, đừng chạy --headless")
		return
	var folder := (ReferencePhotos.PATH % "x").get_base_dir()
	if DirAccess.make_dir_recursive_absolute(folder) != OK:
		_fail("không tạo được thư mục %s" % folder)
		return
	var window := get_window()
	window.content_scale_size = RENDER_SIZE
	window.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
	get_tree().call_group("anomaly", "set_odd", false)
	var camera := Camera3D.new()
	add_child(camera)
	var light: SpotLight3D = flashlight.duplicate()
	camera.add_child(light)
	light.visible = true
	flashlight.visible = false
	camera.current = true

	for entry in ReferencePhotos.LIST:
		camera.fov = entry["fov"]
		camera.position = entry["eye"]
		camera.look_at(entry["look_at"])
		for i in WARMUP_FRAMES:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image == null or image.is_empty():
			_fail("không lấy được ảnh %s" % entry["slug"])
			return
		image = image.get_region(Rect2i(PhoneCamera.photo_rect(Vector2(image.get_size()))))
		image.resize(PhoneCamera.PHOTO_SIZE.x, PhoneCamera.PHOTO_SIZE.y,
				Image.INTERPOLATE_BILINEAR)
		var path: String = ReferencePhotos.PATH % entry["slug"]
		if image.save_jpg(path, 0.92) != OK:
			_fail("không ghi được %s" % path)
			return

	print("REFERENCE OK %d" % ReferencePhotos.LIST.size())
	get_tree().quit()


func _fail(message: String) -> void:
	push_error("CaptureReference: " + message)
	get_tree().quit(1)
