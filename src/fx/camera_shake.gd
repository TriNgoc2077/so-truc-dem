class_name CameraShake
extends Camera3D
## Dịch mặt ảnh, không sửa hướng hay vị trí của đầu.

var _left := 0.0
var _duration := 0.0
var _amplitude := 0.0
var _dip := false


func shake(amplitude: float, seconds: float, dip := false) -> void:
	_amplitude = amplitude
	_duration = seconds
	_left = seconds
	_dip = dip
	h_offset = 0
	v_offset = 0


func _process(delta: float) -> void:
	if _left <= 0:
		return
	_left = maxf(0, _left - delta)
	var t := _duration - _left
	var strength := _amplitude * _left / _duration
	h_offset = strength * sin(t * 97)
	v_offset = strength * (sin(t * 134) - (4 * sin(PI * t / _duration) if _dip else 0.0))
