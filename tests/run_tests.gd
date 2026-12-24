extends SceneTree
# godot --headless --path . --import
# godot --headless --path . --script tests/run_tests.gd
#
# Runs every test_* function in tests/test_*.gd. A test file extends RefCounted
# and declares `var fails: Array[String]`, `var checks: int` and `eq()`, which
# increments `checks`.
#
# A test fails on a failed check, on any error logged while it runs, or if it
# made no check at all. Limit: errors are seen through Logger, so an error the
# engine does not report there is only caught when it leaves zero checks.

const TEST_DIR := "res://tests"


class ErrorCounter extends Logger:
	var _mutex := Mutex.new()
	var _messages: Array[String] = []

	func _log_error(_function: String, file: String, line: int, code: String,
			rationale: String, _editor_notify: bool, error_type: int,
			_script_backtraces: Array[ScriptBacktrace]) -> void:
		if error_type == ERROR_TYPE_WARNING:
			return
		_mutex.lock()
		_messages.append("%s:%d %s" % [file, line, code if rationale.is_empty() else rationale])
		_mutex.unlock()

	func take() -> Array[String]:
		_mutex.lock()
		var taken: Array[String] = _messages.duplicate()
		_messages.clear()
		_mutex.unlock()
		return taken


func _initialize() -> void:
	# Exit code stays 1 unless the very last line is reached with no failure.
	quit(1)
	var errors := ErrorCounter.new()
	OS.add_logger(errors)

	var failures: Array[String] = []
	var count := 0
	var files := Array(DirAccess.get_files_at(TEST_DIR))
	files.sort()
	for file: String in files:
		if not (file.begins_with("test_") and file.ends_with(".gd")):
			continue
		var test_script: GDScript = load(TEST_DIR.path_join(file))
		if test_script == null or not test_script.can_instantiate():
			failures.append("%s: script failed to load" % file)
			continue
		for method: Dictionary in test_script.get_script_method_list():
			var test_name: String = method["name"]
			if not test_name.begins_with("test_"):
				continue
			count += 1
			for problem in _run_one(test_script, test_name, errors):
				failures.append("%s %s: %s" % [file, test_name, problem])

	OS.remove_logger(errors)
	if count == 0:
		failures.append("no tests found")
	if failures.is_empty():
		print("PASS %d" % count)
		quit(0)
		return
	for failure in failures:
		printerr("FAIL " + failure)


func _run_one(test_script: GDScript, test_name: String, errors: ErrorCounter) -> Array[String]:
	var problems: Array[String] = []
	errors.take()
	var test: Object = test_script.new()
	if test == null:
		problems.append("could not create the test object")
		return problems
	if not ("fails" in test and "checks" in test):
		problems.append("test file must declare `fails` and `checks`")
		return problems
	test.call(test_name)
	problems.append_array(test.get("fails"))
	for message in errors.take():
		problems.append("error: " + message)
	if test.get("checks") == 0:
		problems.append("no check was performed")
	return problems
