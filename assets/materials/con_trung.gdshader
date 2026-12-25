shader_type spatial;
// Vài con thiêu thân bay quanh đèn: mỗi con một miếng lưới nhỏ, gập ở giữa làm hai cánh. Vị trí gốc của từng con
// (MultiMesh trong scenes/areas/hieu_ung.tscn) cho nó một nhịp riêng; TIME chạy trên GPU, không cần script.

render_mode unshaded, cull_disabled, shadows_disabled;

uniform vec3 mau : source_color = vec3(0.42, 0.34, 0.22);
// Bay lệch khỏi gốc xa nhất chừng này mét theo mỗi trục; tests/test_effects.py đọc số này.
uniform vec3 tam = vec3(0.2, 0.1, 0.18);

void vertex() {
	vec3 goc = MODEL_MATRIX[3].xyz;
	float pha = dot(goc, vec3(12.9, 78.2, 37.7));
	float quay = TIME * 1.3 + pha;
	vec3 canh = VERTEX;
	canh.y += abs(canh.x) * sin(TIME * 38.0 + pha);
	VERTEX.x = canh.x * cos(quay) - canh.z * sin(quay);
	VERTEX.y = canh.y;
	VERTEX.z = canh.x * sin(quay) + canh.z * cos(quay);
	VERTEX += tam * vec3(sin(TIME * 1.9 + pha), sin(TIME * 3.1 + pha * 2.3), cos(TIME * 1.7 + pha * 1.7));
}

void fragment() {
	ALBEDO = mau;
}
