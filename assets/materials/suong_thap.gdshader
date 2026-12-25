shader_type spatial;
// Sương là là: một tấm phẳng nằm ngang sát nền, loang lổ và trôi rất chậm. Tan dần ở bốn mép và khi tới gần mắt,
// nên không thấy mép tấm mà cũng không cần đọc độ sâu của màn hình.

render_mode unshaded, depth_draw_never, shadows_disabled;

uniform sampler2D dam_nhat : repeat_enable, filter_linear_mipmap;
uniform vec3 mau : source_color = vec3(0.3, 0.35, 0.44);
uniform float day = 0.2;

varying vec2 cho;

void vertex() {
	cho = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	// tốc độ trôi chia hết cho 3600 giây, lúc TIME quay vòng thì sương không nhảy
	float mot = texture(dam_nhat, cho * 0.13 + vec2(TIME * 0.0075, TIME * 0.005)).r;
	float hai = texture(dam_nhat, cho * 0.31 - vec2(TIME * 0.005, TIME * 0.01)).r;
	vec2 mep = smoothstep(vec2(0.0), vec2(0.3), UV) * smoothstep(vec2(0.0), vec2(0.3), vec2(1.0) - UV);
	float xa = smoothstep(1.2, 3.5, length(VERTEX));
	ALBEDO = mau;
	ALPHA = day * smoothstep(0.3, 1.1, mot + hai * 0.6) * mep.x * mep.y * xa;
}
