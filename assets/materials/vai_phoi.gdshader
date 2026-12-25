shader_type spatial;
// Vải phơi trên dây: càng xa dây càng đung đưa, cả giàn cùng một cơn gió. Màu nằm ở đỉnh lưới
// (tools/propgen/roof.py), nên một vật liệu dùng cho mọi món; TIME chạy trên GPU, không cần script.

render_mode cull_disabled, diffuse_burley;

// Độ cao dây so với gốc món, trùng HANG trong tools/propgen/roof.py.
uniform float cao_day = 1.95;
uniform float dai = 1.4;
uniform vec3 huong_gio = vec3(0.35, 0.0, 1.0);
// Gấu vải lệch khỏi dây chừng này mét khi gió mạnh nhất: phần nghiêng đều và phần đung đưa. Cộng lại không quá 0,27,
// để hai món cách nhau 0,62 m bay ngược chiều nhau vẫn không chạm.
uniform float nghieng = 0.17;
uniform float lac = 0.08;
// 1 là bay theo gió chung, -1 là bay ngược: sai lệch quan_ao_nguoc_gio đặt riêng cho áo dài
// (instance_shader_parameters/chieu_gio trong scenes/areas/san_thuong.tscn).
instance uniform float chieu_gio = 1.0;

void vertex() {
	vec3 goc = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float xa = clamp((cao_day - VERTEX.y) / dai, 0.0, 1.0);
	float con_gio = 0.75 + 0.25 * sin(TIME * 0.37 + goc.x * 0.12);
	float dua = nghieng + lac * sin(TIME * 1.45 + goc.x * 1.1 + goc.z * 0.8);
	float gon = 0.018 * sin(TIME * 4.1 + goc.x * 5.0 + goc.y * 6.5);
	vec3 day = huong_gio * (dua * con_gio * xa * xa + gon * xa) * chieu_gio;
	VERTEX += (inverse(MODEL_MATRIX) * vec4(day, 0.0)).xyz;
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.92;
	SPECULAR = 0.2;
	// vải mỏng: ánh đèn phía sau ngấm qua một phần
	BACKLIGHT = COLOR.rgb * 0.35;
}
