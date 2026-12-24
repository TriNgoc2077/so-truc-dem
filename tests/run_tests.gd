extends SceneTree
# godot --headless --path . --import
# godot --headless --path . --script tests/run_tests.gd
#
# Runs every test_* function in tests/test_*.gd. A test file extends RefCounted
# and declares `var fails: Array[String]`, `var checks: int` and `eq()`, which
# increments `checks`.
#
# A test fails on a failed check, on any error logged while it runs, if it made
# no check at all, or if it suspends on `await` (tests must be synchronous).
# Errors logged while loading a file, and a file without test functions, fail
# the run too. Limit: errors are seen through Logger, so an error the engine
# does not report there is only caught when it leaves zero checks.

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
		_drain(errors, file, failures)
		if test_script == null or not test_script.can_instantiate():
			failures.append("%s: script failed to load" % file)
			continue
		var count_before := count
		for method: Dictionary in test_script.get_script_method_list():
			var test_name: String = method["name"]
			if not test_name.begins_with("test_"):
				continue
			count += 1
			var where := "%s %s" % [file, test_name]
			for problem in _run_one(test_script, test_name):
				failures.append("%s: %s" % [where, problem])
			# Drained here, not in _run_one: an error there aborts it, and it then
			# returns an empty list that would read as a pass.
			_drain(errors, where, failures)
		if count == count_before:
			failures.append("%s: no test_* function" % file)

	OS.remove_logger(errors)
	if count == 0:
		failures.append("no tests found")
	if failures.is_empty():
		print("PASS %d" % count)
		quit(0)
		return
	for failure in failures:
		printerr("FAIL " + failure)


func _drain(errors: ErrorCounter, where: String, failures: Array[String]) -> void:
	for message in errors.take():
		failures.append("%s: error: %s" % [where, message])


func _run_one(test_script: GDScript, test_name: String) -> Array[String]:
	var problems: Array[String] = []
	var test: Object = test_script.new()
	if test == null:
		problems.append("could not create the test object")
		return problems
	if not ("fails" in test and "checks" in test):
		problems.append("test file must declare `fails` and `checks`")
		return problems
	# A function that suspends on `await` returns its state object at once, and
	# whatever follows the `await` would never be seen.
	var returned: Variant = test.call(test_name)
	if returned is Object and returned.get_class() == "GDScriptFunctionState":
		problems.append("test used `await`; tests must be synchronous")
	problems.append_array(test.get("fails"))
	if test.get("checks") == 0:
		problems.append("no check was performed")
	return problems
