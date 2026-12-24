class_name ReferencePhotos
extends RefCounted
## Ảnh "lúc bình thường" của từng khu: tên, chú thích và chỗ đặt máy khi chụp.
## Sổ trực và bộ chụp (-- --capture-reference) dùng chung bảng này.

const PATH := "res://assets/reference/%s.jpg"

const LIST: Array[Dictionary] = [
	# Cửa 203 và biển bên phải nó, nhìn từ trên giếng trời.
	{"slug": "hanh_lang_bac", "caption": "Hành lang bắc",
			"eye": Vector3(3.2, 5.3, -2.2), "look_at": Vector3(3.2, 4.6, -6.0), "fov": 60.0},
	# Đôi dép trước cửa 206.
	{"slug": "hanh_lang_nam", "caption": "Hành lang nam",
			"eye": Vector3(1.8, 5.0, 4.3), "look_at": Vector3(-0.1, 4.15, 5.8), "fov": 65.0},
	# Di ảnh trên tường trái, đủ gần để thấy hai con mắt.
	{"slug": "can_203", "caption": "Căn 203",
			"eye": Vector3(-1.2, 5.0, -9.4), "look_at": Vector3(-3.0, 4.85, -10.0), "fov": 50.0},
	{"slug": "gieng_troi", "caption": "Giếng trời",
			"eye": Vector3(4.5, 6.2, 3.6), "look_at": Vector3(-2.0, 1.5, -2.0), "fov": 75.0},
]


## null nếu chưa chụp. Ảnh chưa được import (vừa chụp xong) thì đọc thẳng file
## .jpg. Bản xuất không có file .jpg: ảnh phải được import trước khi xuất;
## kiem_tra.ps1 import lại ngay sau khi chụp.
static func load_texture(slug: String) -> Texture2D:
	var path := PATH % slug
	if ResourceLoader.exists(path):
		return load(path) as Texture2D
	if FileAccess.file_exists(path):
		var image := Image.load_from_file(path)
		if image != null and not image.is_empty():
			return ImageTexture.create_from_image(image)
	return null
