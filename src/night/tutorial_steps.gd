class_name TutorialSteps
extends RefCounted
## Nhớ cả những việc làm trước lời nhắc.

enum Step {NOTE, PHOTO, CROUCH, MARK, SUBMIT}

const HINTS := [
	"Lại bàn trực, bấm E để đọc ghi chú nhận ca.",
	"Ra ngoài, giữ chuột phải rồi bấm chuột trái để chụp một tấm.",
	"Giữ Ctrl để thử ngồi xuống.",
	"Bấm Tab mở sổ trực, đánh dấu ảnh vào Album.",
	"Về bàn trực, bấm E rồi chọn Chốt sổ.",
]

var _done := {}


func finish(step: Step) -> void:
	_done[step] = true


func hint() -> String:
	for step in HINTS.size():
		if not _done.has(step):
			return HINTS[step]
	return ""
