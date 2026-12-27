// Bóng người: đen hẳn ở giữa, mép tan ra như khói, nên nhìn gần vẫn không rõ là gì.
shader_type spatial;
render_mode unshaded, shadows_disabled, cull_back;

instance uniform float fade = 0.0;

float grain(vec3 p) {
	return fract(sin(dot(floor(p), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float smoke(vec3 p) {
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(grain(p), grain(p + vec3(1, 0, 0)), f.x), mix(grain(p + vec3(0, 1, 0)), grain(p + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(grain(p + vec3(0, 0, 1)), grain(p + vec3(1, 0, 1)), f.x), mix(grain(p + vec3(0, 1, 1)), grain(p + vec3(1, 1, 1)), f.x), f.y), f.z);
}

varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float facing = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float drift = smoke(at * 26.0 + vec3(0.0, -TIME * 1.7, TIME * 0.4));
	ALBEDO = vec3(0.004, 0.004, 0.005);
	ALPHA = smoothstep(0.12, 0.62, facing + (drift - 0.5) * 0.55) * (1.0 - fade);
}
