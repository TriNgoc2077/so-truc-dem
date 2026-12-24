extends Node3D
## Các loa mưa quanh giếng trời dùng chung một file: mỗi loa bắt đầu ở một chỗ khác,
## nếu không chúng chồng khít nhau và nghe như một tiếng vang kim loại. pitch_scale của
## chúng cũng khác nhau, để khoảng lệch trôi dần và không nghe ra chu kỳ.


func _ready() -> void:
	var speakers := find_children("*", "AudioStreamPlayer3D", false, false)
	for i in speakers.size():
		var speaker: AudioStreamPlayer3D = speakers[i]
		speaker.play(speaker.stream.get_length() * i / speakers.size())
