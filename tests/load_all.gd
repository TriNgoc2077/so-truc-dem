extends SceneTree
# godot --headless --path . --import
# godot --headless --path . --script tests/load_all.gd
#
# Loads every .gd, .tscn and .tres under src, scenes and assets, and creates each
# scene once (never added to the tree, so no _ready runs). Prints `LOAD OK n`,
# or one `FAIL` line per problem and exits 1. Warnings are printed as `WARN`
# and do not fail the run.

const ErrorCounter = preload("res://tests/error_counter.gd")
const ROOTS: Array[String] = ["res://src", "res://scenes", "res://assets"]
const EXTENSIONS: Array[String] = ["gd", "tscn", "tres"]


func _initialize() -> void:
	# Exit code stays 1 unless the very last line is reached with no failure.
	quit(1)
	var errors := ErrorCounter.new()
	OS.add_logger(errors)

	var failures: Array[String] = []
	var files: Array[String] = []
	for root_dir in ROOTS:
		_collect(root_dir, files, failures)

	for path in files:
		var problem := _check(path)
		if not problem.is_empty():
			failures.append("%s: %s" % [path, problem])
		for message in errors.take():
			failures.append("%s: error: %s" % [path, message])
		for message in errors.take_warnings():
			print("WARN %s: %s" % [path, message])

	OS.remove_logger(errors)
	if files.is_empty():
		failures.append("no files found")
	if failures.is_empty():
		print("LOAD OK %d" % files.size())
		quit(0)
		return
	for failure in failures:
		printerr("FAIL " + failure)


func _collect(dir_path: String, files: Array[String], failures: Array[String]) -> void:
	if DirAccess.open(dir_path) == null:
		failures.append("%s: cannot open folder" % dir_path)
		return
	for file in DirAccess.get_files_at(dir_path):
		if file.get_extension() in EXTENSIONS:
			files.append(dir_path.path_join(file))
	for sub in DirAccess.get_directories_at(dir_path):
		_collect(dir_path.path_join(sub), files, failures)


## Returns "" when the file loads (and, for a scene, can be created).
func _check(path: String) -> String:
	var resource: Resource = load(path)
	if resource == null:
		return "failed to load"
	# A script with a parse error may still load as an object that cannot be used.
	if resource is GDScript and not (resource as GDScript).can_instantiate():
		return "script cannot be instantiated"
	if resource is PackedScene:
		var node: Node = (resource as PackedScene).instantiate()
		if node == null:
			return "scene cannot be instantiated"
		node.free()
	return ""
