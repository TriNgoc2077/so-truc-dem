extends Logger
## Gom lỗi và cảnh báo mà engine ghi ra, để run_tests.gd và load_all.gd đọc lại.
## Dùng: const ErrorCounter = preload("res://tests/error_counter.gd")

var _mutex := Mutex.new()
var _messages: Array[String] = []
var _warnings: Array[String] = []


func _log_error(_function: String, file: String, line: int, code: String,
		rationale: String, _editor_notify: bool, error_type: int,
		_script_backtraces: Array[ScriptBacktrace]) -> void:
	var message := "%s:%d %s" % [file, line, code if rationale.is_empty() else rationale]
	_mutex.lock()
	if error_type == ERROR_TYPE_WARNING:
		_warnings.append(message)
	else:
		_messages.append(message)
	_mutex.unlock()


## Lỗi từ lần lấy trước đến giờ.
func take() -> Array[String]:
	return _take(_messages)


## Cảnh báo từ lần lấy trước đến giờ.
func take_warnings() -> Array[String]:
	return _take(_warnings)


func _take(from: Array[String]) -> Array[String]:
	_mutex.lock()
	var taken: Array[String] = from.duplicate()
	from.clear()
	_mutex.unlock()
	return taken
