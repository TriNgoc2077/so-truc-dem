shader_type canvas_item;
uniform sampler2D frame : hint_screen_texture, filter_linear;

void fragment() {
	vec2 p = SCREEN_UV - 0.5;
	vec3 rgb = texture(frame, SCREEN_UV).rgb;
	float gray = dot(rgb, vec3(0.299, 0.587, 0.114));
	float grain = fract(sin(dot(floor(FRAGCOORD.xy * 0.5), vec2(12.9898,78.233)) + floor(TIME*24.0)) * 43758.5453);
	vec3 faded = mix(vec3(gray) * vec3(0.93, 1.05, 1.0), rgb, 0.16);
	COLOR = vec4((faded * 1.3 + grain * 0.11) * (1.0 - smoothstep(0.12, 0.55, dot(p,p))), 1.0);
}
