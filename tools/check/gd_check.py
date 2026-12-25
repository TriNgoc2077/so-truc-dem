"""Soát chéo script, cảnh và .glb: những lỗi mà không có Godot thì tới máy ở nhà mới thấy.

Chạy: python3 -m tools.check.gd_check (và qua tests/test_gd_check.py). Chỉ dùng thư viện chuẩn, dựa trên
bộ đọc của project_check. Nguyên tắc: không chắc thì bỏ qua, không báo; `seen` đếm số chỗ
đã thật sự soát được, để "không có lỗi" không lẫn với "không soát được gì".

Soát: đường dẫn node và kiểu của nó (kể cả trong .glb và ^"../..."), số đối số khi gọi hàm của dự án,
tín hiệu, @export đặt trong .tscn, nhóm, bus, hàm ảo, tên `_abc` chưa khai báo, tên trùng với lớp gốc,
`:=` từ một giá trị Variant.
Không soát:
- lớp lồng trong lớp; %Tên; đường dẫn ghép lúc chạy; unbind và hàm nhận tín hiệu nằm trong biến
- phương thức, thuộc tính, hằng và số đối số của lớp có sẵn (Vector3.UPP); `:=` từ phương thức có sẵn ngoài bảng
- tên không có "_" ở đầu mà chưa khai báo (trừ khi gần giống một hàm hay tín hiệu của script); tên kiểu viết sai
- kiểu của giá trị gán lúc khai báo (`var a: float = "x"`), của tham số chỉ có mặc định (`path := PATH`), của tham số hàm ảo
- thuộc tính lạ hay tín hiệu sai tên ở lớp có sẵn không có trong SCENE_PROPERTIES, CLASS_SIGNALS; tên lớp vật lý
"""
import json
import re
import struct
import sys
from collections import Counter
from dataclasses import dataclass, field
from difflib import get_close_matches
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.check.project_check import Node, Project, reference, sections

# lớp cha: các lớp con trực tiếp (chỉ những lớp chắc chắn; lớp lạ thì bỏ qua)
_TREE = """
Object: Node RefCounted
RefCounted: Resource Tween RandomNumberGenerator RegEx FileAccess DirAccess JSON
Resource: Shape3D Material Mesh Texture2D AudioStream Environment PackedScene Script
Node: Node3D CanvasItem CanvasLayer Timer AudioStreamPlayer WorldEnvironment AnimationPlayer Viewport
Viewport: SubViewport Window
CanvasItem: Control Node2D
Node3D: VisualInstance3D CollisionObject3D CollisionShape3D Camera3D Marker3D AudioStreamPlayer3D LightmapProbe RayCast3D
CollisionObject3D: PhysicsBody3D Area3D
PhysicsBody3D: StaticBody3D CharacterBody3D RigidBody3D
StaticBody3D: AnimatableBody3D
VisualInstance3D: GeometryInstance3D Light3D ReflectionProbe Decal LightmapGI OccluderInstance3D FogVolume VisibleOnScreenNotifier3D
GeometryInstance3D: MeshInstance3D MultiMeshInstance3D GPUParticles3D CPUParticles3D Label3D SpriteBase3D CSGShape3D
SpriteBase3D: Sprite3D AnimatedSprite3D
Light3D: OmniLight3D SpotLight3D DirectionalLight3D
Control: Container BaseButton Label RichTextLabel TextureRect ColorRect Range Panel NinePatchRect LineEdit TextEdit Separator
Container: BoxContainer GridContainer MarginContainer PanelContainer CenterContainer ScrollContainer AspectRatioContainer TabContainer FlowContainer
BoxContainer: VBoxContainer HBoxContainer
BaseButton: Button TextureButton LinkButton
Button: CheckBox CheckButton OptionButton MenuButton
Range: Slider ProgressBar SpinBox ScrollBar
Slider: HSlider VSlider
"""
PARENT = {child: line.split(":")[0] for line in _TREE.strip().splitlines()
          for child in line.split(":")[1].split()}

# hàm ảo -> số tham số
VIRTUALS = {"_init": None, "_ready": 0, "_process": 1, "_physics_process": 1, "_enter_tree": 0, "_exit_tree": 0,
            "_input": 1, "_unhandled_input": 1, "_unhandled_key_input": 1, "_shortcut_input": 1,
            "_gui_input": 1, "_draw": 0, "_notification": 1, "_get": 1, "_set": 2,
            "_get_property_list": 0, "_to_string": 0, "_initialize": 0, "_finalize": 0,
            "_log_error": 8, "_log_message": 2, "_validate_property": 1, "_get_minimum_size": 0,
            "_integrate_forces": 1, "_input_event": None, "_static_init": 0, "_get_configuration_warnings": 0}

OBJECT = set("""get set call callv connect disconnect emit_signal free get_class get_instance_id get_meta set_meta
has_meta remove_meta has_method has_signal is_class is_connected notification set_deferred call_deferred get_script
set_script to_string tr tr_n get_property_list get_method_list get_signal_list is_queued_for_deletion
set_block_signals is_blocking_signals add_user_signal get_indexed set_indexed get_incoming_connections script
get_meta_list get_signal_connection_list notify_property_list_changed set_message_translation
can_translate_messages property_can_revert property_get_revert cancel_free script_changed property_list_changed new
has_user_signal remove_user_signal has_connections get_method_argument_count
get_translation_domain set_translation_domain""".split())
# Thành viên của lớp gốc: khai báo lại là lỗi khi phân tích.
MEMBERS = {
    "Object": OBJECT,
    "RefCounted": {"reference", "unreference", "init_ref", "get_reference_count"},
    "Node": set("""name owner multiplayer process_mode process_priority scene_file_path unique_name_in_owner
        ready renamed tree_entered tree_exited tree_exiting child_entered_tree child_exiting_tree
        add_child remove_child get_child get_children get_child_count get_node get_node_or_null has_node get_parent
        find_child find_children find_parent get_index get_path get_path_to get_tree get_viewport get_window
        get_groups add_to_group remove_from_group is_in_group is_inside_tree is_node_ready queue_free duplicate
        reparent replace_by request_ready move_child add_sibling create_tween set_process
        set_physics_process set_process_input set_process_unhandled_input is_processing print_tree
        rpc set_owner get_owner set_name get_name propagate_call can_process""".split()),
    "Node3D": set("""position rotation scale transform global_position global_rotation global_transform basis
        global_basis quaternion top_level visible rotation_degrees visibility_changed show hide look_at
        rotate rotate_x rotate_y rotate_z rotate_object_local translate to_local to_global
        is_visible_in_tree get_world_3d set_visible""".split()),
    "CanvasItem": set("""visible modulate self_modulate material z_index top_level draw hidden show hide
        is_visible_in_tree queue_redraw get_canvas_item visibility_changed draw_line draw_rect draw_string""".split()),
    "Control": set("""position size scale rotation theme focus_mode mouse_filter tooltip_text pivot_offset
        anchor_left anchor_top anchor_right anchor_bottom custom_minimum_size resized focus_entered focus_exited
        mouse_entered mouse_exited gui_input grab_focus has_focus release_focus set_anchors_preset
        get_rect get_global_rect accept_event size_flags_horizontal size_flags_vertical""".split()),
    "CanvasLayer": {"layer", "offset", "visible", "show", "hide", "rotation", "scale", "transform"},
    "CollisionObject3D": {"get_rid", "collision_layer", "collision_mask", "input_event", "shape_owner_get_owner",
                          "shape_find_owner", "input_ray_pickable"},
    "CharacterBody3D": {"velocity", "move_and_slide", "is_on_floor", "is_on_wall", "is_on_ceiling", "up_direction"},
}
# tín hiệu có sẵn -> số đối số
SIGNALS = {"pressed": 0, "button_down": 0, "button_up": 0, "toggled": 1, "body_entered": 1, "body_exited": 1,
           "area_entered": 1, "area_exited": 1, "focus_entered": 0, "focus_exited": 0, "mouse_entered": 0,
           "mouse_exited": 0, "timeout": 0, "ready": 0, "tree_entered": 0, "tree_exiting": 0, "tree_exited": 0,
           "visibility_changed": 0, "resized": 0, "value_changed": 1, "gui_input": 1}
# Mọi tín hiệu tự khai báo của từng lớp. Chỉ kết luận khi cả dãy lớp cha đều có ở đây.
CLASS_SIGNALS = {
    "Object": "script_changed property_list_changed",
    "RefCounted": "", "Tween": "finished loop_finished step_finished",
    "Node": """ready renamed tree_entered tree_exiting tree_exited child_entered_tree child_exiting_tree
        child_order_changed replacing_by editor_description_changed editor_state_changed""",
    "Timer": "timeout", "AudioStreamPlayer": "finished", "CanvasLayer": "visibility_changed",
    "Node3D": "visibility_changed", "AudioStreamPlayer3D": "finished", "Marker3D": "", "CollisionShape3D": "",
    "CollisionObject3D": "input_event mouse_entered mouse_exited",
    "PhysicsBody3D": "", "StaticBody3D": "", "CharacterBody3D": "",
    "Area3D": """body_entered body_exited body_shape_entered body_shape_exited area_entered area_exited
        area_shape_entered area_shape_exited""",
    "VisualInstance3D": "", "GeometryInstance3D": "", "MeshInstance3D": "", "Light3D": "", "SpotLight3D": "",
    "OmniLight3D": "", "GPUParticles3D": "finished",
    "CanvasItem": "draw hidden visibility_changed item_rect_changed",
    "Control": """resized gui_input mouse_entered mouse_exited focus_entered focus_exited size_flags_changed
        minimum_size_changed theme_changed""",
    "Container": "pre_sort_children sort_children", "BoxContainer": "", "VBoxContainer": "", "HBoxContainer": "",
    "GridContainer": "", "ScrollContainer": "scroll_started scroll_ended",
    "BaseButton": "pressed button_up button_down toggled", "Button": "", "CheckBox": "", "CheckButton": "",
    "OptionButton": "item_selected item_focused", "Label": "", "TextureRect": "", "ColorRect": "",
    "Range": "value_changed changed", "Slider": "drag_started drag_ended", "HSlider": "",
}
CLASS_SIGNALS = {kind: set(names.split()) for kind, names in CLASS_SIGNALS.items()}
# Mọi thuộc tính (không có "/") mà một cảnh có thể ghi, cho những lớp mà node gắn script hay dùng. Cũng cần đủ dãy cha.
SCENE_PROPERTIES = {
    "Object": "script",
    "Node": """process_mode process_priority process_physics_priority process_thread_group process_thread_group_order
        process_thread_messages physics_interpolation_mode auto_translate_mode editor_description
        unique_name_in_owner""",
    "CanvasLayer": """layer visible offset rotation scale transform custom_viewport follow_viewport_enabled
        follow_viewport_scale""",
    "Node3D": """transform position rotation rotation_edit_mode rotation_order rotation_degrees quaternion basis scale top_level
        visible visibility_parent""",
    "AudioStreamPlayer3D": """stream attenuation_model volume_db volume_linear unit_size max_db pitch_scale playing autoplay
        stream_paused max_distance max_polyphony panning_strength bus area_mask playback_type emission_angle_enabled
        emission_angle_degrees emission_angle_filter_attenuation_db attenuation_filter_cutoff_hz
        attenuation_filter_db doppler_tracking""",
    "CollisionObject3D": """disable_mode collision_layer collision_mask collision_priority input_ray_pickable
        input_capture_on_drag""",
    "PhysicsBody3D": """axis_lock_linear_x axis_lock_linear_y axis_lock_linear_z axis_lock_angular_x
        axis_lock_angular_y axis_lock_angular_z""",
    "CharacterBody3D": """motion_mode up_direction slide_on_ceiling velocity max_slides wall_min_slide_angle
        floor_stop_on_slope floor_constant_speed floor_block_on_wall floor_max_angle floor_snap_length
        platform_on_leave platform_floor_layers platform_wall_layers safe_margin""",
    "CanvasItem": """visible modulate self_modulate show_behind_parent top_level clip_children light_mask
        visibility_layer z_index z_as_relative y_sort_enabled texture_filter texture_repeat material
        use_parent_material""",
    "Control": """clip_contents custom_minimum_size custom_maximum_size layout_direction layout_mode anchors_preset anchor_left anchor_top
        anchor_right anchor_bottom offset_left offset_top offset_right offset_bottom grow_horizontal
        grow_vertical size position global_position rotation rotation_degrees scale pivot_offset pivot_offset_ratio
        size_flags_horizontal size_flags_vertical size_flags_stretch_ratio localize_numeral_system auto_translate
        tooltip_text tooltip_auto_translate_mode focus_neighbor_left focus_neighbor_top focus_neighbor_right
        focus_neighbor_bottom focus_next focus_previous focus_mode focus_behavior_recursive mouse_filter
        mouse_behavior_recursive mouse_force_pass_scroll_events mouse_default_cursor_shape
        shortcut_context theme theme_type_variation accessibility_name accessibility_description accessibility_live
        accessibility_controls_nodes accessibility_described_by_nodes accessibility_labeled_by_nodes
        accessibility_flow_to_nodes offset_transform_enabled offset_transform_position offset_transform_position_ratio
        offset_transform_scale offset_transform_rotation offset_transform_pivot offset_transform_pivot_ratio
        offset_transform_visual_only""",
    "Container": "", "BoxContainer": "alignment vertical", "VBoxContainer": "", "HBoxContainer": "",
}
SCENE_PROPERTIES = {kind: set(names.split()) for kind, names in SCENE_PROPERTIES.items()}
# Hàm và phương thức có sẵn trả về Variant: `var x :=` từ đó là lỗi.
VARIANT_CALLS = set("""max min clamp abs sign lerp snapped wrap floor ceil round str_to_var bytes_to_var""".split())
VARIANT_METHODS = {"Array": set("back front pop_back pop_front pop_at pick_random reduce max min get".split()),
                   "Dictionary": {"get", "get_or_add", "find_key"}}
BUILTIN_VALUES = {"int", "float", "bool", "String", "StringName", "NodePath", "Dictionary", "Callable", "Signal"}

TOKEN = re.compile(r'[&^]?"\d+"|\$(?:"\d+"|%?\w+(?:/%?\w+)*)|\d[\w.]*|\w+|:=|->|\*\*=?|<<=?|>>=?'
                   r'|[=!<>+\-*/%&|^]=|&&|\|\||\\\n|\S|\n')
OPEN, CLOSE = "([{", ")]}"
OPERATORS = {"==", "!=", "<", ">", "<=", ">=", "+", "-", "*", "/", "%"}
# Các kiểu tự đổi được sang nhau khi truyền hay trả về.
FAMILY = {"int": "số", "float": "số", "bool": "số", "String": "chữ", "StringName": "chữ", "NodePath": "chữ",
          "Vector2": "Vector2", "Vector3": "Vector3", "Dictionary": "Dictionary", "Color": "Color"}


@dataclass
class Func:
    params: list            # (tên, kiểu hoặc None, có mặc định)
    returns: str = None
    static: bool = False
    line: int = 0
    span: tuple = (0, 0)    # các token của thân hàm
    head: int = 0           # token đầu của khai báo
    always: bool = True     # không thấy đường nào ra khỏi hàm mà thiếu `return`

    def takes(self, count):
        return sum(not p[2] for p in self.params) <= count <= len(self.params)


@dataclass
class Script:
    name: str
    tokens: list
    lines: list
    strings: list
    base: str = "RefCounted"
    class_name: str = None
    vars: dict = field(default_factory=dict)        # tên -> kiểu, None là không rõ
    exports: dict = field(default_factory=dict)
    funcs: dict = field(default_factory=dict)
    signals: dict = field(default_factory=dict)     # tên -> số đối số
    consts: dict = field(default_factory=dict)
    preloads: dict = field(default_factory=dict)    # const -> đường dẫn tương đối
    enums: set = field(default_factory=set)
    shared: set = field(default_factory=set)        # các `static var`
    declared: list = field(default_factory=list)
    inner: list = field(default_factory=list)       # các đoạn token của lớp lồng, không soát


def closing(tokens, start):
    """Vị trí ngoặc đóng của ngoặc mở ở `start`."""
    depth = 0
    for i in range(start, len(tokens)):
        depth += (tokens[i] in OPEN) - (tokens[i] in CLOSE)
        if depth == 0:
            return i
    return len(tokens) - 1


def split_args(tokens, start, end):
    """Các đối số giữa hai ngoặc, mỗi cái là (đầu, cuối)."""
    parts, depth, at = [], 0, start + 1
    for i in range(start + 1, end):
        depth += (tokens[i] in OPEN) - (tokens[i] in CLOSE)
        if tokens[i] == "," and depth == 0:
            parts.append((at, i))
            at = i + 1
    parts.append((at, end))
    return [p for p in parts if any(t != "\n" for t in tokens[p[0]:p[1]])]


def read_type(tokens, i):
    """Kiểu viết ở `i` -> (kiểu, vị trí sau nó)."""
    text = tokens[i]
    i += 1
    while i + 1 < len(tokens) and tokens[i] == ".":
        text += "." + tokens[i + 1]
        i += 2
    if i < len(tokens) and tokens[i] == "[":
        end = closing(tokens, i)
        text += "".join(tokens[i:end + 1])
        i = end + 1
    return text, i


def read_params(tokens, start, end):
    params = []
    for a, b in split_args(tokens, start, end):
        part = [t for t in tokens[a:b] if t != "\n"]
        kind = read_type(part, 2)[0] if len(part) > 2 and part[1] == ":" else None
        params.append((part[0], kind, "=" in part or ":=" in part))
    return params


def literal_type(value):
    """Kiểu của `:=` khi vế phải là một hằng đơn giản."""
    if len(value) != 1:
        return None
    text = value[0]
    if text in ("true", "false"):
        return "bool"
    if text[0] == '"':
        return "String"
    if text[0] == "&":
        return "StringName"
    if text[0].isdigit():
        return "float" if "." in text else "int"
    return {"{": "Dictionary"}.get(text)


def ends_with_return(text):
    """Câu cuối ở mức ngoài cùng của thân hàm có trả về không; if/else và match thì coi như có."""
    last = [row for row in text if re.match(r"\t[^\s)\]}]", row)]
    return not last or bool(re.match(r"\t(return|else|match|while|pass)\b", last[-1]))


def read_script(name, masked, strings):
    tokens, lines, line = [], [], 1
    depth = 0
    for match in TOKEN.finditer(masked):
        text = match.group()
        if text in ("\n", "\\\n"):
            line += 1
            if depth or text != "\n":
                continue
        depth += (text in OPEN) - (text in CLOSE)
        tokens.append(text)
        lines.append(line)
    tokens.append("\n")
    lines.append(line)
    s = Script(name, tokens, lines, strings)
    # Dòng nào thụt vào thì thuộc thân hàm hoặc thân thuộc tính: dò theo chữ gốc.
    indented = {n for n, text in enumerate(masked.split("\n"), 1) if text[:1] in " \t"}
    starts = [i for i in range(len(tokens)) if tokens[i] != "\n" and (i == 0 or tokens[i - 1] == "\n")
              and lines[i] not in indented]
    for start, after in zip(starts, starts[1:] + [len(tokens)]):
        i, export, static = start, False, False
        while tokens[i] == "@":
            export |= tokens[i + 1].startswith("export")
            i += 2
            if tokens[i] == "(":
                i = closing(tokens, i) + 1
            while tokens[i] == "\n" and i + 1 < after:
                i += 1
        if tokens[i] == "static":
            static, i = True, i + 1
        word = tokens[i]
        if word == "class_name":
            s.class_name = tokens[i + 1]
            i += 2
            word = tokens[i]
        if word == "extends":
            target = tokens[i + 1]
            s.base = strings[int(target[1:-1])] if target[0] == '"' else target
        elif word in ("var", "const"):
            own, i = tokens[i + 1], i + 2
            kind = None
            if tokens[i] == ":":
                kind, i = read_type(tokens, i + 1)
            if tokens[i] in ("=", ":="):
                end = next((k for k in range(i, after) if tokens[k] == "\n"), after)
                value = tokens[i + 1:end]
                inferred = tokens[i] == ":="
                if value[-1:] == [":"]:
                    value = value[:-1]
                if inferred and value[:1] and value[0][0] == "{":
                    kind = "Dictionary"
                elif inferred:
                    kind = literal_type(value)
                    if len(value) > 3 and value[1:4] == [".", "new", "("] \
                            and closing(value, 3) == len(value) - 1:
                        kind = value[0]
                if word == "const" and value[:2] == ["preload", "("] and value[2][0] == '"':
                    s.preloads[own] = strings[int(value[2][1:-1])].removeprefix("res://")
            if static:
                s.shared.add(own)
            (s.vars if word == "var" else s.consts)[own] = kind
            if export:
                s.exports[own] = kind
            s.declared.append((own, lines[start]))
        elif word == "class":
            s.inner.append((start, after))
        elif word == "signal":
            end = closing(tokens, i + 2) if tokens[i + 2] == "(" else 0
            s.signals[tokens[i + 1]] = len(split_args(tokens, i + 2, end)) if end else 0
            s.declared.append((tokens[i + 1], lines[start]))
        elif word == "enum":
            brace = tokens.index("{", i)
            if brace > i + 1:
                s.enums.add(tokens[i + 1])
            else:
                for a, _ in split_args(tokens, brace, closing(tokens, brace)):
                    s.consts[tokens[a]] = "int"
        elif word == "func":
            end = closing(tokens, i + 2)
            returns, k = None, end + 1
            if tokens[k] == "->":
                returns, k = read_type(tokens, k + 1)
            s.funcs[tokens[i + 1]] = Func(read_params(tokens, i + 2, end), returns, static,
                                          lines[i], (k + 1, after), start,
                                          ends_with_return(masked.split("\n")[lines[k]:lines[after - 1]]))
            s.declared.append((tokens[i + 1], lines[start]))
    return s


def ancestors(kind):
    found = []
    while kind:
        found.append(kind)
        kind = PARENT.get(kind)
    return found


def whole(table, kind):
    """Gộp bảng của `kind` và mọi lớp cha; None nếu thiếu một lớp, khi đó không kết luận được gì."""
    found = set()
    for each in ancestors(kind) or [None]:
        if each not in table:
            return None
        found |= table[each]
    return found


def glb_nodes(path):
    """Các node của một .glb (đường dẫn -> kiểu); None nếu bộ nhập có thể đổi tên hay thêm node."""
    data = path.read_bytes()
    if data[:4] != b"glTF":
        return None
    length = struct.unpack("<I", data[12:16])[0]
    doc = json.loads(data[20:20 + length])
    nodes = doc.get("nodes", [])
    names = [n.get("name", "") for n in nodes]
    if (doc.get("animations") or doc.get("skins") or len(set(names)) != len(names)
            or not all(re.fullmatch(r"\w+", n) for n in names)):
        return None
    found = {".": "Node3D"}

    def walk(index, above):
        node = nodes[index]
        own = above + node["name"]
        extra = node.get("extensions") or "camera" in node
        found[own] = "MeshInstance3D" if "mesh" in node else "" if extra else "Node3D"
        for child in node.get("children", []):
            walk(child, own + "/")

    for index in doc["scenes"][doc.get("scene", 0)].get("nodes", []):
        walk(index, "")
    return found


class Linked(Project):
    """Dự án với cảnh, .glb và script đã nối với nhau."""

    def __init__(self, root):
        super().__init__(Path(root))
        self.seen = Counter()
        self.glb = {}
        self.scripts = {name: read_script(name, *self.files[name])
                        for name in self.files if name.endswith(".gd")}

    def expand(self, scene, path, source, name, above):
        target = source.removeprefix("res://")
        if target.endswith(".glb") and (self.root / target).is_file():
            if target not in self.glb:
                self.glb[target] = glb_nodes(self.root / target)
            inner = self.glb[target]
            if inner:
                for sub, kind in inner.items():
                    full = path if sub == "." else sub if path == "." else f"{path}/{sub}"
                    scene.nodes[full] = Node(kind)
                return
        super().expand(scene, path, source, name, above)

    def report(self, script, line, message):
        self.error(f"{script.name}:{line}", message)

    # --- tra cứu ---

    def script_of(self, kind):
        return self.scripts.get(self.classes.get(kind, kind)) if kind else None

    def lineage(self, script):
        """Script và các script cha, rồi tên lớp có sẵn ở gốc."""
        chain = []
        while script and script not in chain:
            chain.append(script)
            base = script.base
            script = self.script_of(base.removeprefix("res://"))
        return chain, base

    def native(self, script):
        """Mọi thành viên đã biết của lớp gốc."""
        return set().union(OBJECT, *(MEMBERS.get(k, ()) for k in ancestors(self.lineage(script)[1])))

    def find(self, script, table, name):
        for each in self.lineage(script)[0]:
            if name in getattr(each, table):
                return getattr(each, table)[name]
        return None

    def has(self, script, name):
        return any(name in getattr(each, table) for each in self.lineage(script)[0]
                   for table in ("vars", "funcs", "signals", "consts", "enums"))

    def surely_missing(self, script, name):
        """Bảng thành viên có sẵn không đủ, nên chỉ chắc khi tên có "_" ở đầu, gần giống một hàm, hoặc gốc RefCounted."""
        if self.has(script, name) or name in self.native(script):
            return False
        chain, base = self.lineage(script)
        return (name[0] == "_" or base == "RefCounted"
                or bool(get_close_matches(name, [f for each in chain for f in each.funcs], 1, 0.8)))

    def is_a(self, node, wanted):
        """True, False, hoặc None nếu không biết chắc."""
        if wanted in self.classes:
            return None if node.opaque else wanted in self.class_chain(node.script)
        if node.opaque or node.kind not in PARENT or wanted not in PARENT:
            return None
        return wanted in ancestors(node.kind)

    # --- cảnh ---

    def check_scenes(self):
        resolved = {}               # (script, dòng, đường dẫn) -> có thấy ở cảnh nào không
        for name in [n for n in self.files if n.endswith(".tscn")]:
            scene = self.scene(name)
            for message in scene.errors:
                self.error(name, message)
            self.check_properties(name, scene)
            for at, node in scene.nodes.items():
                script = self.scripts.get((node.script or "").removeprefix("res://"))
                if not script:
                    continue
                base = self.lineage(script)[1]
                self.seen["script trên node"] += 1
                if node.kind in PARENT and base in PARENT and base not in ancestors(node.kind):
                    self.error(name, f'node "{at}" là {node.kind} nhưng {script.name} extends {base}')
                for owner in self.lineage(script)[0]:
                    self.check_paths_of(owner, name, scene, at, resolved)
        for (script, line, written), found in resolved.items():
            if not found and not any(e.startswith(f'{script}:{line}: "{written}"') for e in self.errors):
                self.error(f"{script}:{line}", f'"{written}" không có trong cảnh nào dùng script này')

    def check_paths_of(self, script, scene_name, scene, at, resolved):
        tokens = script.tokens
        for i, token in enumerate(tokens):
            loose, wanted, start = False, None, i
            if token[0] == "$" and len(token) > 1:
                written = script.strings[int(token[2:-1])] if token[1] == '"' else token[1:]
            elif token[0] in '"^' and token[-1:] == '"' and tokens[i - 1] == "(" \
                    and tokens[i - 2] in ("get_node", "get_node_or_null") and tokens[i - 3] != ".":
                written = script.strings[int(token.strip('^"'))]
                loose, start = tokens[i - 2] == "get_node_or_null", i - 2
            elif token[0] == "^" and token[-1:] == '"' \
                    and script.strings[int(token[2:-1])].startswith("../"):
                written = script.strings[int(token[2:-1])]
            else:
                continue
            if written.startswith("/") or "%" in written or ":" in written or "{" in written:
                continue
            if tokens[start - 1] == "=" and tokens[start - 3] == ":":
                wanted = tokens[start - 2]
            elif tokens[i + 1] == "as":
                wanted = tokens[i + 2]
            key = (script.name, script.lines[i], written)
            steps = [] if at == "." else at.split("/")
            for step in written.split("/"):
                if step == ".." and not steps:
                    resolved.setdefault(key, False)
                    break
                if step == "..":
                    steps.pop()
                elif step not in (".", ""):
                    steps.append(step)
            else:
                target = "/".join(steps) or "."
                known = scene.known(target)
                resolved[key] = resolved.get(key, False) or known
                self.seen["đường dẫn node"] += 1
                where = f'{scene_name}, node "{at}"'
                if not known:
                    if not loose:
                        self.report(script, script.lines[i], f'"{written}" không có trong {where}')
                elif wanted and target in scene.nodes and self.is_a(scene.nodes[target], wanted) is False:
                    self.report(script, script.lines[i], f'"{written}" trong {where} không phải {wanted}')

    def check_properties(self, name, scene):
        masked, strings = self.files[name]
        for part in sections(masked, strings):
            if part.kind == "connection":
                self.check_connection(name, scene, part)
            if part.kind != "node":
                continue
            parent = part.attrs.get("parent")
            own = part.attrs.get("name", "")
            at = "." if parent is None else own if parent == "." else f"{parent}/{own}"
            node = scene.nodes.get(at)
            script = node and self.scripts.get((node.script or "").removeprefix("res://"))
            if not script:
                continue
            exports, others = {}, set()
            for each in self.lineage(script)[0]:
                exports.update(each.exports)
                others |= set(each.vars) - set(each.exports)
            listed = {strings[int(n)] for n in re.findall(r'"(\d+)"', part.attrs.get("node_paths", ""))}
            for match in re.finditer(r"^(\w+) = (.*)$", part.body, re.M):
                prop, value = match.groups()
                where = f'node "{at}"'
                if prop in others:
                    self.error(name, f"{where}: {prop} không phải @export của {script.name}")
                elif prop in exports:
                    self.seen["@export trong cảnh"] += 1
                    self.check_value(name, scene, at, prop, exports[prop], value, listed, strings)
                elif self.unknown_property(script, node, prop, exports):
                    self.error(name, f"{where}: {prop} không có trong {script.name}")

    def unknown_property(self, script, node, prop, exports):
        kind = node.kind if node.kind in PARENT else self.lineage(script)[1]
        known = whole(SCENE_PROPERTIES, kind)
        if known is not None:
            return prop not in known
        return prop not in self.native(script) and bool(get_close_matches(prop, exports, 1, 0.8))

    def check_value(self, name, scene, at, prop, kind, value, listed, strings):
        where = f'node "{at}": {prop} = {value}'
        path = re.fullmatch(r'NodePath\("(\d+)"\)', value)
        base = self.lineage(self.script_of(kind))[1] if kind in self.classes else kind
        if "Node" in ancestors(base):
            if not path or prop not in listed:
                self.error(name, f"{where}: thiếu {prop} trong node_paths của node này")
                return
            steps = [] if at == "." else at.split("/")
            for step in strings[int(path.group(1))].split("/"):
                if step == ".." and not steps:
                    return
                steps = steps[:-1] if step == ".." else steps + [step] * (step != ".")
            target = "/".join(steps) or "."
            if not scene.known(target):
                self.error(name, f'{where}: không có node "{target}"')
            elif target in scene.nodes and self.is_a(scene.nodes[target], kind) is False:
                self.error(name, f'{where}: "{target}" không phải {kind}')
            return
        shapes = {"bool": r"true|false", "int": r"-?\d+", "float": r"-?[\d.]+(e-?\d+)?|inf|-inf",
                  "String": r'"\d+"', "StringName": r'&?"\d+"', "Vector3": r"Vector3\(.*\)",
                  "Vector2": r"Vector2\(.*\)", "Color": r"Color\(.*\)"}
        if kind in shapes and not re.fullmatch(shapes[kind], value):
            self.error(name, f"{where} không phải {kind}")

    def check_connection(self, name, scene, part):
        source = scene.nodes.get(part.attrs.get("from", "."))
        target = scene.nodes.get(part.attrs.get("to", "."))
        method, signal = part.attrs.get("method", ""), part.attrs.get("signal", "")
        for end in ("from", "to"):
            if not scene.known(part.attrs.get(end, ".")):
                self.error(name, f'connection: không có node "{part.attrs.get(end)}"')
        script = target and self.scripts.get((target.script or "").removeprefix("res://"))
        if not script:
            return
        func = self.find(script, "funcs", method)
        if not func:
            if self.surely_missing(script, method):
                self.error(name, f"connection: {script.name} không có hàm {method}")
            return
        giver = source and self.scripts.get((source.script or "").removeprefix("res://"))
        count = self.find(giver, "signals", signal) if giver else None
        count = SIGNALS.get(signal) if count is None else count
        if count is not None and "binds" not in part.attrs and "unbinds" not in part.attrs \
                and not func.takes(count):
            self.error(name, f"connection: {signal} đưa {count} đối số, {method} không nhận được")

    # --- script ---

    def names(self):
        """Các nhóm và bus có thật."""
        groups, buses = set(), {"Master"}
        for name, (masked, strings) in self.files.items():
            if name.endswith(".tscn"):
                for found in re.findall(r"groups=\[([^\]]*)\]", masked):
                    groups |= {strings[int(n)] for n in re.findall(r'"(\d+)"', found)}
            elif name.endswith(".gd"):
                groups |= {strings[int(n)] for n in re.findall(r'add_to_group\(\s*&?"(\d+)"', masked)}
            elif name == "default_bus_layout.tres":
                buses |= {strings[int(n)] for n in re.findall(r'^bus/\d+/name = &?"(\d+)"', masked, re.M)}
        return groups, buses

    def text_of(self, script, tokens):
        """Chuỗi của một đối số: chuỗi viết thẳng hoặc hằng chuỗi của script."""
        tokens = [t for t in tokens if t != "\n"]
        if len(tokens) == 1 and tokens[0][-1] == '"' and tokens[0][0] in '&"':
            return script.strings[int(tokens[0].strip('&"'))]
        if len(tokens) == 1 and tokens[0] in script.consts:
            k = next((i for i in range(len(script.tokens) - 1)
                      if script.tokens[i] == "const" and script.tokens[i + 1] == tokens[0]), None)
            end = script.tokens.index("\n", k)
            if script.tokens[end - 2] in ("=", ":=") and script.tokens[end - 1][-1] == '"':
                return self.text_of(script, script.tokens[end - 1:end])
        return None

    def check_scripts(self):
        self.groups, self.buses = self.names()
        for name, (masked, strings) in self.files.items():
            if name.endswith(".tscn"):
                for n in re.findall(r'^bus = &?"(\d+)"', masked, re.M):
                    self.seen["bus"] += 1
                    if strings[int(n)] not in self.buses:
                        self.error(name, f'bus "{strings[int(n)]}" không có trong default_bus_layout.tres')
        for script in self.scripts.values():
            self.check_declared(script)
            covered = list(script.inner)
            for func in script.funcs.values():
                self.check_body(script, func.span, func.params, func)
                covered.append((func.head, func.span[1]))
            edges = [0] + [x for span in sorted(covered) for x in span] + [len(script.tokens)]
            for span in zip(edges[::2], edges[1::2]):
                self.check_body(script, span, [])

    def check_declared(self, script):
        base = self.lineage(script)[1]
        above = self.lineage(script)[0][1:]
        seen = set()
        for name, line in script.declared:
            self.seen["khai báo"] += 1
            if name in seen:
                self.report(script, line, f"{name} khai báo hai lần")
            seen.add(name)
            owner = next((k for k in ancestors(base) if name in MEMBERS.get(k, ())), None)
            if owner:
                self.report(script, line, f"{name} trùng tên với thành viên của {owner}")
            func = script.funcs.get(name)
            if not func:
                if any(self.has(each, name) for each in above):
                    self.report(script, line, f"{name} đã có ở script cha")
                continue
            wanted = VIRTUALS.get(name)
            if wanted is not None:
                self.seen["hàm ảo"] += 1
                if len(func.params) != wanted:
                    self.report(script, line, f"{name} phải có {wanted} tham số")
            elif name not in VIRTUALS and name[0] == "_" and script.tokens.count(name) == 1:
                near = get_close_matches(name, VIRTUALS, 1, 0.85)
                if near and not any(name in s.tokens for s in self.scripts.values() if s is not script):
                    self.report(script, line, f"{name} không ai gọi; có phải là {near[0]}?")

    def check_returns(self, script, func, scope):
        tokens, (start, end) = script.tokens, func.span
        if not func.returns or "func" in tokens[start:end]:
            return
        self.seen["hàm có kiểu trả về"] += 1
        if func.returns != "void" and not func.always:
            self.report(script, func.line, f"có đường ra khỏi hàm mà không trả về {func.returns}")
        for i in range(start, end):
            if tokens[i] != "return":
                continue
            empty = tokens[i + 1] == "\n"
            if empty != (func.returns == "void"):
                self.report(script, script.lines[i], f"return không khớp với -> {func.returns}")
            elif not empty:
                self.fits(script, scope, i + 1, tokens.index("\n", i), func.returns, script.lines[i])

    def fits(self, script, scope, start, end, wanted, line):
        """Biểu thức chắc chắn không đổi được sang kiểu `wanted` thì báo."""
        value = [t for t in script.tokens[start:end] if t != "\n"]
        kind = literal_type(value)
        if value == ["null"] and wanted in FAMILY:
            self.report(script, line, f"null không phải {wanted}")
        elif not kind and value and re.match(r"[^\W\d]", value[0]):
            kind, stop = self.chain(script, scope, start, end)
            kind = kind if stop == end else None
        if kind in FAMILY and wanted in FAMILY and FAMILY[kind] != FAMILY[wanted]:
            self.report(script, line, f"đưa {kind} vào chỗ cần {wanted}")

    def variant_operand(self, script, scope, start, stop):
        """`:=` từ một phép tính mà một vế là Variant (và/hoặc/not thì luôn ra bool)."""
        tokens, depth, operands, found = script.tokens, 0, [start], False
        for i in range(start, stop):
            depth += (tokens[i] in OPEN) - (tokens[i] in CLOSE)
            if depth == 0 and tokens[i] in ("and", "or", "not", "!", "if", "is", "as", "in", "&&", "||", "func", "await"):
                return False
            if depth == 0 and tokens[i] in OPERATORS and i > start:
                operands.append(i + 1)
        if "null" in tokens[start:stop]:        # so với null thì luôn ra bool
            return False
        for i in operands if len(operands) > 1 else []:
            if re.match(r"[^\W\d]", tokens[i]):
                found |= self.chain(script, scope, i, stop)[0] == "Variant"
        return found

    def check_body(self, script, span, params, func=None):
        tokens, (start, end) = script.tokens, span
        scope = {}

        def declare(name, kind):
            scope[name] = kind if scope.get(name, kind) == kind else None

        for name, kind, _ in params:
            declare(name, kind)
        # Hai lượt: lượt đầu gom tên, lượt sau mới soát, để kiểu suy ra được dùng ở mọi chỗ.
        for i in range(start, end):
            word = tokens[i]
            if word in ("var", "const", "for") and tokens[i - 1] != "." and re.match(r"[^\W\d]", tokens[i + 1]):
                name, kind = tokens[i + 1], None
                if tokens[i + 2] == ":":
                    kind = read_type(tokens, i + 3)[0]
                elif word == "for" and tokens[i + 2] == "in":
                    kind, stop = self.chain(script, scope, i + 3, end)
                    kind = kind[6:-1] if kind and kind.startswith("Array[") and tokens[stop] == ":" else None
                elif tokens[i + 2] == ":=":
                    kind, stop = self.chain(script, scope, i + 3, end)
                    if tokens[stop] != "\n" or kind == "Variant":
                        kind = None
                    kind = kind or literal_type(tokens[i + 3:tokens.index("\n", i)])
                declare(name, kind)
            elif word == "func" and tokens[i + 1] == "(":
                for name, kind, _ in read_params(tokens, i + 1, closing(tokens, i + 1)):
                    declare(name, kind)
            elif word == "set" and tokens[i + 1] == "(" and tokens[i + 3:i + 5] == [")", ":"]:
                declare(tokens[i + 2], None)
        if func:
            self.check_returns(script, func, scope)
        i = start
        while i < end:
            if func and func.static and re.match(r"[^\W\d]", tokens[i]) and tokens[i] not in scope \
                    and tokens[i - 1] not in (".", "func") and not (tokens[i + 1] == "=" and self.in_dict(tokens, i)):
                own = self.find(script, "funcs", tokens[i])
                if (own and not own.static or any(tokens[i] in s.vars and tokens[i] not in s.shared
                                                  for s in self.lineage(script)[0])):
                    self.report(script, script.lines[i], f"hàm static không dùng được {tokens[i]}")
            if tokens[i] == ":=" and tokens[i - 2] in ("var", "const"):
                kind, stop = self.chain(script, scope, i + 1, end)
                self.seen["kiểu suy ra"] += bool(kind)
                line_end = next((k for k in range(i, end) if tokens[k] == "\n"), end)
                if (kind == "Variant" and tokens[stop] in ("\n", ":")
                        or self.variant_operand(script, scope, i + 1, line_end)):
                    self.report(script, script.lines[i], f"{tokens[i - 1]} := một giá trị Variant, phải ghi rõ kiểu")
            if re.match(r"[^\W\d]", tokens[i]) and tokens[i - 1] not in (".", "func", "var", "const", "for", "signal",
                                                                         "enum", "class_name", "extends", "@", "->"):
                self.chain(script, scope, i, end, True)
            elif tokens[i] == "(" and not re.match(r"\w", tokens[i - 1]) and tokens[i - 1] not in CLOSE:
                self.chain(script, scope, i, end, True)
            i += 1

    def chain(self, script, scope, i, end, check=False):
        """Đi dọc `a.b(c)[d]` từ `i`: trả (kiểu, vị trí sau nó). Kiểu None là không rõ."""
        tokens = script.tokens
        name, line, kind = tokens[i], script.lines[i], None
        i += 1
        if name == "(":
            close = closing(tokens, i - 1)
            if tokens[close - 2] == "as":
                kind = tokens[close - 1]
            i = close + 1
        elif name in scope:
            kind = scope[name]
        elif name == "self":
            kind = script.name
        elif self.has(script, name):
            kind, i = self.member(script, script, name, i, line, check, scope)
        elif name in self.classes:
            kind = "@" + name
        elif name in VARIANT_CALLS and tokens[i] == "(":
            kind, i = "Variant", closing(tokens, i) + 1
        elif name in BUILTIN_VALUES and tokens[i] == "(":
            kind, i = name, closing(tokens, i) + 1
        elif name == "JSON":
            kind = "@JSON"
        elif check and tokens[i] == "." and tokens[i + 1] in ("emit", "connect") \
                and self.bad_signal(script, self.lineage(script)[1], name):
            self.report(script, line, f"không có tín hiệu {name}")
        elif check and re.match(r"_\w", name) and name not in VIRTUALS \
                and not (tokens[i] == "=" and self.in_dict(tokens, i - 1)):
            self.report(script, line, f"{name} chưa được khai báo")
        elif check and tokens[i] == "(" and name not in self.native(script):
            mine = [f for s in self.lineage(script)[0] for f in s.funcs if len(f) > 5]
            near = get_close_matches(name, mine, 1, 0.88)
            if near:
                self.report(script, line, f"không có hàm {name}(); có phải là {near[0]}()?")
            self.named_call(script, name, i, line, check)
        elif check and tokens[i] == "(":
            self.named_call(script, name, i, line, check)
        while i < end:
            if tokens[i] == "[":
                kind = (kind[6:-1] if kind and kind.startswith("Array[")
                        else "Variant" if kind in ("Array", "Dictionary") else None)
                i = closing(tokens, i) + 1
            elif tokens[i] == "." and re.match(r"[^\W\d]", tokens[i + 1]):
                name, line = tokens[i + 1], script.lines[i + 1]
                i += 2
                if tokens[i] == "(" and check:
                    self.named_call(script, name, i, line, check)
                target = self.script_of((kind or "").removeprefix("@"))
                if check and tokens[i] == "." and tokens[i + 1] in ("emit", "connect") and not (
                        target and self.has(target, name)):
                    signals = whole(CLASS_SIGNALS, self.lineage(target)[1] if target else kind)
                    if signals is not None and name not in signals:
                        self.report(script, line, f"{kind} không có tín hiệu {name}")
                        break
                if name in ("emit", "connect") and kind and kind.startswith("Signal/"):
                    kind, i = self.signal_call(script, scope, kind, name, i, line, check)
                elif name == "connect" and tokens[i] == "(" and tokens[i - 3] in SIGNALS and not target:
                    count = SIGNALS[tokens[i - 3]]
                    kind, i = self.signal_call(script, scope, f"Signal/{count}", name, i, line, check)
                elif target:
                    kind, i = self.member(script, target, name, i, line, check, scope, kind[0] == "@")
                else:
                    family = (kind or "").split("[")[0]
                    given = name in VARIANT_METHODS.get(family, ()) or (kind, name) == ("@JSON", "parse_string") \
                        or (name == "get_meta" and tokens[i] == "(")
                    kind = "Variant" if given else None
                    if tokens[i] == "(":
                        i = closing(tokens, i) + 1
            elif tokens[i] == "(":
                kind, i = None, closing(tokens, i) + 1
            else:
                break
        return kind, i

    def bad_signal(self, script, base, name):
        """Tên trần trước `.emit`, `.connect`: báo khi gần giống một tín hiệu thật mà không phải nó."""
        own = {n for each in self.lineage(script)[0] for n in each.signals}
        native = whole(CLASS_SIGNALS, base)
        return (name not in (native or ()) and name not in self.native(script)
                and bool(get_close_matches(name, own | (native or set()), 1, 0.8)))

    @staticmethod
    def in_dict(tokens, i):
        """`tên = giá trị` là khoá của một Dictionary kiểu Lua."""
        depth = 0
        while i > 0:
            i -= 1
            depth += (tokens[i] in CLOSE) - (tokens[i] in OPEN)
            if depth < 0:
                return tokens[i] == "{"
        return False

    def member(self, script, target, name, i, line, check, scope, meta=False):
        """`name` của script `target`, `i` ở ngay sau nó."""
        tokens = script.tokens
        called = tokens[i] == "("
        if name == "new" and meta:
            init = self.find(target, "funcs", "_init") or Func([])
            self.arity(script, init, f"{target.class_name}.new", i, line, check, scope)
            return target.class_name, closing(tokens, i) + 1 if called else i
        func = self.find(target, "funcs", name)
        if func:
            if not called:
                return "Callable", i
            self.arity(script, func, name, i, line, check, scope)
            if check and meta and not func.static:
                self.report(script, line, f"{name}() không phải static, phải gọi trên một đối tượng")
            returns = func.returns or "Variant"     # không ghi "->" thì không suy ra kiểu được
            if target.enums and returns in target.enums:
                returns = None
            return returns, closing(tokens, i) + 1
        count = self.find(target, "signals", name)
        if count is not None:
            return f"Signal/{count}", i
        for table in ("vars", "consts"):
            for each in self.lineage(target)[0]:
                if name in getattr(each, table):
                    if name in each.preloads:
                        return "@" + each.preloads[name], i
                    return getattr(each, table)[name], i
        if check and not self.has(target, name) and name not in self.native(target):
            mine = {n for s in self.lineage(target)[0]
                    for t in (s.vars, s.funcs, s.signals, s.consts, s.enums) for n in t}
            self.seen["thành viên lạ"] += 1
            if self.lineage(target)[1] == "RefCounted" or name[0] == "_" or get_close_matches(name, mine, 1, 0.8):
                self.report(script, line, f"{target.name} không có {name}")
        return None, closing(tokens, i) + 1 if called else i

    def arity(self, script, func, name, i, line, check, scope):
        if not check or script.tokens[i] != "(":
            return
        self.seen["lời gọi"] += 1
        args = split_args(script.tokens, i, closing(script.tokens, i))
        count = len(args)
        for (start, end), (_, wanted, _) in zip(args, func.params):
            self.fits(script, scope, start, end, wanted, line)
        if not func.takes(count):
            self.report(script, line, f"{name}() nhận {self.expected(func)} đối số, đang đưa {count}")

    @staticmethod
    def expected(func):
        least = sum(not p[2] for p in func.params)
        return str(least) if least == len(func.params) else f"{least} đến {len(func.params)}"

    def signal_call(self, script, scope, kind, name, i, line, check):
        tokens, count = script.tokens, int(kind.split("/")[1])
        if tokens[i] != "(":
            return f"Emit/{count}" if name == "emit" else None, i
        close = closing(tokens, i)
        args = split_args(tokens, i, close)
        if check and name == "emit":
            self.seen["emit"] += 1
            if len(args) != count:
                self.report(script, line, f"emit() cần {count} đối số, đang đưa {len(args)}")
        elif check and args:
            self.handler(script, scope, tokens, *args[0], count, line)
        return None, close + 1

    def handler(self, script, scope, tokens, start, end, count, line):
        """Soát hàm nhận một tín hiệu đưa `count` đối số: `f`, `f.bind(a)`, `x.f`, `tín_hiệu.emit`."""
        part = tokens[start:end]
        if part[0] == "func":
            close = closing(part, 1)
            func = Func(read_params(part, 1, close))
            self.seen["connect"] += 1
            if not func.takes(count):
                self.report(script, line, f"tín hiệu đưa {count} đối số, lambda nhận {self.expected(func)}")
            return
        if len(part) > 3 and part[-1] == ")" and "bind" in part:
            at = part.index("bind")
            if part[at + 1] != "(" or closing(part, at + 1) != len(part) - 1:
                return
            count += len(split_args(part, at + 1, len(part) - 1))
            part = part[:at - 1]
        if "(" in part or "[" in part or part[0] in scope and len(part) == 1:
            return
        owner = script
        if len(part) == 3 and part[1] == ".":
            if part[2] == "emit":
                wanted = self.find(script, "signals", part[0])
                if wanted is not None:
                    self.seen["connect"] += 1
                    if wanted != count:
                        self.report(script, line, f"{part[0]}.emit nhận {wanted} đối số, tín hiệu đưa {count}")
                return
            kind = scope.get(part[0]) or self.find(script, "vars", part[0])
            owner = self.script_of(kind) if part[0] != "self" else script
        elif len(part) != 1:
            return
        if not owner:
            return
        func = self.find(owner, "funcs", part[-1])
        self.seen["connect"] += 1
        if func and not func.takes(count):
            self.report(script, line, f"tín hiệu đưa {count} đối số (kể cả bind), "
                                      f"{part[-1]}() nhận {self.expected(func)}")
        elif not func and self.surely_missing(owner, part[-1]):
            self.report(script, line, f"không có hàm nhận tín hiệu {part[-1]}")

    def named_call(self, script, name, i, line, check):
        """Các hàm có sẵn nhận tên nhóm, bus, hàm hay thuộc tính dưới dạng chuỗi."""
        if not check or name not in ("call_group", "get_nodes_in_group", "is_in_group", "get_first_node_in_group",
                                     "get_bus_index", "tween_property"):
            return
        tokens = script.tokens
        args = split_args(tokens, i, closing(tokens, i))
        texts = [self.text_of(script, tokens[a:b]) for a, b in args[:2]]
        if not texts:
            return
        if name == "get_bus_index":
            self.seen["bus"] += 1
            if texts[0] is not None and texts[0] not in self.buses:
                self.report(script, line, f'bus "{texts[0]}" không có')
        elif name == "tween_property":
            prop = (texts[1] or "").split(":")[0] if len(texts) > 1 else ""
            if tokens[args[0][0]:args[0][1]] == ["self"] and prop and not self.has(script, prop):
                near = get_close_matches(prop, [v for s in self.lineage(script)[0] for v in s.vars], 1, 0.8)
                if near and prop not in self.native(script):
                    self.report(script, line, f'tween_property: không có thuộc tính "{prop}"')
        elif texts[0] is not None:
            self.seen["nhóm"] += 1
            if texts[0] not in self.groups:
                self.report(script, line, f'nhóm "{texts[0]}" không có ở cảnh hay script nào')
            if name == "call_group" and len(texts) > 1 and texts[1] and not any(
                    texts[1] in known for known in MEMBERS.values()):
                funcs = [s.funcs[texts[1]] for s in self.scripts.values() if texts[1] in s.funcs]
                # Bảng phương thức có sẵn không đủ: tên lạ thì chỉ báo khi gần giống một hàm của dự án.
                if not funcs and not get_close_matches(
                        texts[1], {f for s in self.scripts.values() for f in s.funcs}, 1, 0.8):
                    return
                if not any(f.takes(len(args) - 2) for f in funcs):
                    self.report(script, line, f'call_group: không script nào có {texts[1]}() '
                                              f'nhận {len(args) - 2} đối số')


def run(root):
    project = Linked(root)
    project.check_scenes()
    project.check_scripts()
    return project


def check(root):
    """Danh sách lỗi của dự án Godot ở `root`; rỗng nghĩa là ổn."""
    return list(dict.fromkeys(run(root).errors))


def main():
    project = run(Path(__file__).resolve().parents[2])
    for error in dict.fromkeys(project.errors):
        print(error)
    print("gd_check:", "có lỗi" if project.errors else "ổn",
          ", ".join(f"{k} {n}" for k, n in sorted(project.seen.items())))
    return 1 if project.errors else 0


if __name__ == "__main__":
    sys.exit(main())
