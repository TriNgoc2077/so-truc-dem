extends Node
## -- --check-photos: thử khung ảnh của điện thoại trong cảnh thật, không vào ca.

const FOLDER := "user://kiem_tra_anh"
const TV := &"tivi_thay_ban"
const PORTRAIT := &"di_anh_nhin"
## Chỗ đứng như trong test_anomaly_scene.py, mắt cao 1,6 m. Riêng di ảnh
## đứng sát phía đối diện phòng 203 để thử ở khoảng cách 4,9 m.
const EYES := {
	&"mieu_lua_xanh": Vector3(-1.6, 1.6, 0.2),
	&"bang_tin_ngay_mai": Vector3(-1.9, 1.6, 4.2),
	&"cay_bang_doi_cho": Vector3(0.0, 1.6, 0.4),
	&"bong_nguoi_ban_truc": Vector3(4.6, 1.6, 2.2),
	&"thang_may_tang_6": Vector3(1.6, 1.6, -4.3),
	&"so_phong_trung": Vector3(5.0, 5.0, -4.4),
	&"dep_quay_ra": Vector3(0.0, 5.0, 4.4),
	&"di_anh_nhin": Vector3(2.0, 5.0, -10.0),
	&"mat_cua_304": Vector3(0.8, 8.4, -4.5),
	&"chau_cay_nguoc": Vector3(-2.6, 8.4, 4.5),
	&"ghe_quay_tuong": Vector3(0.2, 11.8, -7.4),
	&"tivi_thay_ban": Vector3(-0.3, 11.8, -8.4),
	&"dau_chan_tran": Vector3(0.2, 11.8, -4.9),
	&"so_503_nguoc": Vector3(0.0, 15.2, -4.4),
	&"mam_com_them_bat": Vector3(-0.4, 15.2, -8.4),
	&"quan_ao_nguoc_gio": Vector3(-2.4, 18.6, -9.2),
	&"bon_nuoc_dau_tay": Vector3(0.3, 18.6, -10.4),
	&"xe_tren_tran": Vector3(-14.5, 1.6, 0.0),
	&"hu_tieu_khong_bong": Vector3(0.42, 1.6, 28.0),
	&"ao_mua_ngoi": Vector3(0.4, 1.6, 11.4),
}
## Vẫn nhìn thẳng tới điểm ngắm, nhưng xa hơn giới hạn.
const FAR_EYES := {
	&"so_phong_trung": Vector3(-0.5, 5.0, -4.4),
	&"dep_quay_ra": Vector3(5.0, 5.0, 4.4),
	PORTRAIT: Vector3(2.4, 5.0, -10.0),
}

var _head: Node3D
var _phone: PhoneCamera


func start(player: Player, phone: PhoneCamera, cull: AreaCull) -> void:
	if DisplayServer.get_name() == "headless":
		_fail("cần cửa sổ thật, đừng chạy --headless")
		return
	if DirAccess.make_dir_recursive_absolute(FOLDER) != OK:
		_fail("không tạo được thư mục %s" % FOLDER)
		return
	var db := AnomalyDB.load_file()
	var ids := db.all_ids()
	if ids.size() != 20:
		_fail("cần 20 sai lệch, đọc được %d" % ids.size())
		return
	get_tree().call_group("flicker", "hold")
	get_tree().call_group("anomaly", "set_odd", false)
	var placed: Dictionary[StringName, Anomaly] = {}
	for anomaly: Anomaly in get_tree().get_nodes_in_group("anomaly"):
		placed[anomaly.id] = anomaly

	# Giữ nguyên đầu và đèn pin, không để trọng lực hay nội suy dời máy.
	player.set_physics_process(false)
	player.set_process(false)
	_head = player.get_node("Head")
	_phone = phone
	var camera: Camera3D = _head.get_node("Camera3D")
	camera.current = true
	camera.fov = PhoneCamera.PHONE_FOV
	_head.get_node("Flashlight").show()
	var failed := false
	for id in ids:
		cull.show_all()
		var reason := await _check(id, placed.get(id), db.max_distance(id))
		if not reason.is_empty():
			print("PHOTO_CHECK FAIL %s: %s" % [id, reason])
			failed = true
	if not failed:
		print("PHOTO_CHECK OK %d" % ids.size())
	get_tree().quit(1 if failed else 0)


func _check(id: StringName, anomaly: Anomaly, limit: float) -> String:
	if anomaly == null or anomaly.target == null or not EYES.has(id):
		return "thiếu sai lệch, điểm ngắm hoặc chỗ đứng"
	var point := anomaly.target.global_position
	_head.global_position = EYES[id]
	_head.look_at(point)
	var errors: Array[String] = []
	var distance := _head.global_position.distance_to(point)
	if id == PORTRAIT and (distance < 4.8 or distance > 5.0):
		errors.append("di ảnh cách %.2f m, cần 4,8–5 m" % distance)

	anomaly.set_odd(true)
	await _settle()
	var odd := _phone.ids_in_view()
	if odd != [id]:
		errors.append("lúc lạ cách %.2f m nhận %s" % [distance, odd])
	var photo := _save(id)
	if photo == null:
		errors.append("không lưu được ảnh lạ")

	anomaly.set_odd(false)
	await _settle()
	var normal := _phone.ids_in_view()
	if not normal.is_empty():
		errors.append("lúc thường vẫn nhận %s" % [normal])
	if id == PORTRAIT or id == TV:
		var plain := _save("%s_thuong" % id)
		if plain == null:
			errors.append("không lưu được ảnh thường")
		elif id == TV and photo != null:
			_check_tv(anomaly, photo, plain, errors)

	if FAR_EYES.has(id):
		_head.global_position = FAR_EYES[id]
		_head.look_at(point)
		anomaly.set_odd(true)
		await _settle()
		distance = _head.global_position.distance_to(point)
		var far := _phone.ids_in_view()
		if distance <= limit or not far.is_empty():
			errors.append("thử ngoài tầm %.2f/%.2f m nhận %s" % [distance, limit, far])
		anomaly.set_odd(false)
	return ", ".join(errors)


func _settle() -> void:
	# Đợi va chạm đổi xong và máy dựng lại ảnh từ chỗ đứng mới.
	await get_tree().physics_frame
	await get_tree().physics_frame
	await RenderingServer.frame_post_draw


func _save(name_in_folder: String) -> Image:
	var image := get_viewport().get_texture().get_image()
	if image == null or image.is_empty():
		return null
	var path := FOLDER.path_join(name_in_folder + ".jpg")
	var photo := PhoneCamera.to_photo(image)
	return photo if photo.save_jpg(path, 0.92) == OK else null


## Hai mẫu tivi có cùng khung kính. Lấy phần giữa để bỏ viền và mép xiên.
func _check_tv(anomaly: Anomaly, odd: Image, normal: Image, errors: Array[String]) -> void:
	var screen := anomaly.normal_node.get_node_or_null("Tivi/man_hinh") as MeshInstance3D
	if screen == null:
		errors.append("thiếu màn hình tivi")
		return
	var camera := get_viewport().get_camera_3d()
	var crop := PhoneCamera.photo_rect(get_viewport().get_visible_rect().size)
	var box := screen.get_aabb()
	var bounds := Rect2()
	for i in 8:
		var point := camera.unproject_position(screen.to_global(box.get_endpoint(i)))
		var pixel := (point - crop.position) / crop.size * Vector2(odd.get_size())
		bounds = Rect2(pixel, Vector2.ZERO) if i == 0 else bounds.expand(pixel)
	var region := Rect2i(bounds.position + bounds.size * 0.2, bounds.size * 0.6)
	if not region.has_area() or not Rect2i(Vector2i.ZERO, odd.get_size()).encloses(region):
		errors.append("không thấy màn hình trong ảnh")
		return

	var white_odd := 0
	var white_normal := 0
	var difference := 0.0
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			var a := odd.get_pixel(x, y)
			var b := normal.get_pixel(x, y)
			if minf(a.r, minf(a.g, a.b)) >= 0.95:
				white_odd += 1
			if minf(b.r, minf(b.g, b.b)) >= 0.95:
				white_normal += 1
			difference += (absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b)) / 3.0
	var count := float(region.get_area())
	if white_odd / count > 0.5:
		errors.append("màn hình lạ trắng xoá")
	if white_normal / count > 0.5:
		errors.append("màn hình thường trắng xoá")
	if difference / count < 0.05:
		errors.append("hai hình tivi gần như giống nhau")


func _fail(reason: String) -> void:
	print("PHOTO_CHECK FAIL " + reason)
	get_tree().quit(1)
