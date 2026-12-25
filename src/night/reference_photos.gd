class_name ReferencePhotos
extends RefCounted
## Ảnh "lúc bình thường" của từng khu: tên, chú thích và chỗ đặt máy khi chụp.
## Sổ trực và bộ chụp (-- --capture-reference) dùng chung bảng này.

const PATH := "res://assets/reference/%s.jpg"

const LIST: Array[Dictionary] = [
	# Cửa 203 và biển bên phải nó, nhìn từ trên giếng trời.
	{"slug": "hanh_lang_bac", "area": &"tang2", "caption": "Tầng 2, hành lang bắc",
			"eye": Vector3(3.2, 5.3, -2.2), "look_at": Vector3(3.2, 4.6, -6.0), "fov": 60.0},
	# Đôi dép trước cửa 206.
	{"slug": "hanh_lang_nam", "area": &"tang2", "caption": "Tầng 2, hành lang nam",
			"eye": Vector3(1.8, 5.0, 4.3), "look_at": Vector3(-0.1, 4.15, 5.8), "fov": 65.0},
	# Di ảnh trên tường trái, đủ gần để thấy hai con mắt.
	{"slug": "can_203", "area": &"tang2", "caption": "Căn 203",
			"eye": Vector3(-1.2, 5.0, -9.4), "look_at": Vector3(-3.0, 4.85, -10.0), "fov": 50.0},
	# Cây bàng và miếu, nhìn từ tầng 2.
	{"slug": "gieng_troi", "area": &"san", "caption": "Giếng trời",
			"eye": Vector3(4.5, 6.2, 3.6), "look_at": Vector3(-2.0, 1.5, -2.0), "fov": 75.0},
	# Hai cây nến của miếu.
	{"slug": "mieu", "area": &"san", "caption": "Miếu ngoài sân",
			"eye": Vector3(-2.2, 1.6, -1.2), "look_at": Vector3(-2.55, 1.2, -3.3), "fov": 50.0},
	{"slug": "thang_may", "area": &"tret", "caption": "Tầng trệt, thang máy",
			"eye": Vector3(2.4, 1.6, -4.3), "look_at": Vector3(2.2, 1.35, -6.0), "fov": 60.0},
	# Ô số 7 và trần trên nó.
	{"slug": "nha_xe", "area": &"nha_xe", "caption": "Nhà xe, ô số 7",
			"eye": Vector3(-14.5, 1.6, -0.6), "look_at": Vector3(-13.9, 1.5, -4.9), "fov": 60.0},
	# Cửa 304 cùng tấm thảm.
	{"slug": "tang3_bac", "area": &"tang3", "caption": "Tầng 3, hành lang bắc",
			"eye": Vector3(3.0, 8.4, -4.4), "look_at": Vector3(4.9, 7.8, -6.0), "fov": 60.0},
	# Cửa 306 và chậu cây.
	{"slug": "tang3_nam", "area": &"tang3", "caption": "Tầng 3, hành lang nam",
			"eye": Vector3(3.7, 8.4, 4.4), "look_at": Vector3(0.6, 8.25, 5.8), "fov": 62.0},
	# Trần hành lang và những vết ố.
	{"slug": "tang4_bac", "area": &"tang4", "caption": "Tầng 4, hành lang bắc",
			"eye": Vector3(-0.4, 11.8, -4.7), "look_at": Vector3(-4.0, 12.8, -5.0), "fov": 60.0},
	# Hai ghế nhỏ giữa phòng và khoảng tường dưới vạch đo chiều cao.
	{"slug": "can_403", "area": &"tang4", "caption": "Căn 403",
			"eye": Vector3(0.3, 11.8, -6.9), "look_at": Vector3(-1.5, 10.6, -9.6), "fov": 60.0},
	# Tivi nhiễu hạt là chuyện thường; chiếc cặp trên phản cho biết là phòng nào.
	{"slug": "can_403_tivi", "area": &"tang4", "caption": "Căn 403, góc tivi",
			"eye": Vector3(1.0, 11.8, -8.4), "look_at": Vector3(2.35, 10.9, -9.65), "fov": 55.0},
	# Mâm cơm của chú Bảy: một cái bát.
	{"slug": "can_503", "area": &"tang5", "caption": "Căn 503",
			"eye": Vector3(-0.3, 15.2, -8.3), "look_at": Vector3(-1.55, 14.4, -9.4), "fov": 50.0},
	# Dây phơi đồ, bồn nước phía sau.
	{"slug": "san_thuong", "area": &"san_thuong", "caption": "Sân thượng, chỗ phơi đồ",
			"eye": Vector3(-2.95, 18.7, -7.9), "look_at": Vector3(1.2, 18.1, -10.6), "fov": 65.0},
	# Ghế phủ áo mưa ở gần, xe hủ tiếu ở xa.
	{"slug": "hem", "area": &"hem", "caption": "Con hẻm sau cổng",
			"eye": Vector3(0.3, 1.6, 11.6), "look_at": Vector3(0.9, 0.9, 18.0), "fov": 65.0},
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
