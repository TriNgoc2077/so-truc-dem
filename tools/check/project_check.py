"""Soát tĩnh dự án Godot mà không cần Godot. Chạy: python3 -m tools.check.project_check

Đây là bộ đọc chữ vừa đủ dùng, không phải trình phân tích đầy đủ. Nó soát:
đường dẫn res://, id ext/sub_resource, `parent` của node, input action, và
đường `$A/B` trong script gắn vào cảnh (kể cả đi vào bên trong cảnh con).
Không soát được: đường dẫn ghép chuỗi, node tạo lúc chạy, `%Ten`, uid://,
và `$` nằm trong script cha của script được gắn.
"""
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

BUILTIN_ACTIONS = re.compile(
    r"ui_(accept|select|cancel|focus_next|focus_prev|left|right|up|down|page_up|"
    r"page_down|home|end|cut|copy|paste|undo|redo|menu|text_\w+|graph_\w+|"
    r"filedialog_\w+|swap_input_direction|unicode_start|colorpicker_delete_preset|"
    r"accessibility_\w+)$")

# tên hàm -> (có bắt buộc gọi trên Input không, số tham số đầu là tên action)
ACTION_CALLS = {
    "is_action": (False, 1), "is_action_pressed": (False, 1),
    "is_action_released": (False, 1), "is_action_just_pressed": (False, 1),
    "is_action_just_released": (False, 1), "get_action_strength": (False, 1),
    "get_action_raw_strength": (False, 1), "action_press": (True, 1),
    "action_release": (True, 1), "get_axis": (True, 2), "get_vector": (True, 4),
}

# Chuỗi và chú thích của GDScript; chú thích đứng sau để "#" trong chuỗi vẫn là chuỗi.
GD_TOKEN = re.compile(
    r'"""(?:\\.|[^\\])*?"""|\'\'\'(?:\\.|[^\\])*?\'\'\''
    r'|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|#[^\n]*', re.S)
# Trong .tscn, .tres, project.godot: chuỗi được xuống dòng, chú thích bắt đầu bằng ";".
CFG_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|^[ \t]*;[^\n]*', re.S | re.M)


def mask(text, token):
    """Bỏ chú thích và thay mỗi chuỗi bằng "số thứ tự"; trả (chữ đã che, các chuỗi)."""
    strings = []

    def swap(match):
        found = match.group()
        if found[0] not in "\"'":
            return ""
        quote = 3 if found[:3] in ('"""', "'''") else 1
        strings.append(found[quote:-quote])
        return f'"{len(strings) - 1}"'

    return token.sub(swap, text), strings


@dataclass
class Section:
    kind: str
    attrs: dict
    body: str = ""


def sections(masked, strings):
    """Cắt .tscn/.tres thành các mục. Đầu mục là "[" ở đầu dòng, ngoài mọi ngoặc."""
    found, depth, i, body_start = [], 0, 0, 0
    while i < len(masked):
        char = masked[i]
        if char == "[" and depth == 0 and (i == 0 or masked[i - 1] == "\n"):
            end, level = i, 0
            while end < len(masked):
                level += (masked[end] in "([{") - (masked[end] in ")]}")
                if level == 0:
                    break
                end += 1
            if found:
                found[-1].body = masked[body_start:i]
            found.append(header(masked[i + 1:end], strings))
            i = body_start = end + 1
            continue
        depth += (char in "([{") - (char in ")]}")
        i += 1
    if found:
        found[-1].body = masked[body_start:]
    return found


def header(text, strings):
    kind, _, rest = text.partition(" ")
    attrs = {}
    keys = list(re.finditer(r"(\w+)=", rest))
    for key, following in zip(keys, keys[1:] + [None]):
        value = rest[key.end():following.start() if following else len(rest)].strip()
        plain = re.fullmatch(r'"(\d+)"', value)
        attrs[key.group(1)] = strings[int(plain.group(1))] if plain else value
    return Section(kind, attrs)


def reference(value, strings):
    """'ExtResource("3")' -> tên id, không phải dạng đó thì None."""
    match = re.match(r'\s*ExtResource\(\s*"(\d+)"\s*\)', value)
    return strings[int(match.group(1))] if match else None


@dataclass
class Node:
    kind: str = ""
    script: str = None          # đường dẫn res:// của script gắn vào node
    opaque: bool = False        # bên trong không đọc được (.glb, thiếu file...)


@dataclass
class Scene:
    nodes: dict = field(default_factory=dict)       # đường dẫn từ gốc ("." là gốc)
    errors: list = field(default_factory=list)

    def known(self, path):
        """Node có đó, hoặc nằm dưới một node không đọc được bên trong."""
        if path in self.nodes:
            return True
        while path != ".":
            path = path.rpartition("/")[0] or "."
            if path in self.nodes:
                return self.nodes[path].opaque
        return False


class Project:
    def __init__(self, root):
        self.root = root
        self.errors = []
        self.files = {}         # đường dẫn tương đối -> (chữ đã che, các chuỗi)
        self.scenes = {}
        for path in sorted(root.rglob("*")):
            name = path.relative_to(root)
            if any(part.startswith(".") for part in name.parts) or not path.is_file():
                continue
            if path.suffix not in (".tscn", ".tres", ".gd") and name.as_posix() != "project.godot":
                continue
            try:
                text = path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError:
                self.error(name.as_posix(), "không phải UTF-8")
                continue
            self.files[name.as_posix()] = mask(text, GD_TOKEN if path.suffix == ".gd" else CFG_TOKEN)

        self.classes = {}       # class_name -> đường dẫn tương đối của script
        for name, (masked, _) in self.files.items():
            match = re.search(r"^class_name\s+(\w+)", masked, re.M)
            if name.endswith(".gd") and match:
                self.classes[match.group(1)] = name

    def error(self, name, message):
        self.errors.append(f"{name}: {message}")

    def check_paths(self, name):
        for value in self.files[name][1]:
            value = value.removeprefix("*")
            if not value.startswith("res://") or "%" in value or "{" in value:
                continue
            relative = value.removeprefix("res://").split("::")[0]
            if not (self.root / relative).exists():
                self.error(name, f"không có {value}")

    def check_ids(self, name):
        masked, strings = self.files[name]
        parts = sections(masked, strings)
        for section_kind, call in (("ext_resource", "ExtResource"), ("sub_resource", "SubResource")):
            ids = [s.attrs.get("id") for s in parts if s.kind == section_kind]
            # Godot chỉ nhận chữ, số, "_" trong id của sub_resource (resource.cpp, 4.8);
            # id ext_resource không bị soát như vậy nhưng ta giữ chung một quy tắc.
            for ident in sorted({i for i in ids if i and not re.fullmatch(r"[A-Za-z0-9_]+", i)}):
                self.error(name, f'id {section_kind} "{ident}" có ký tự ngoài A-Z a-z 0-9 _')
            for ident in sorted({i for i in ids if ids.count(i) > 1}):
                self.error(name, f'id {section_kind} trùng: "{ident}"')
            used = {strings[int(n)] for n in re.findall(rf'\b{call}\(\s*"(\d+)"\s*\)', masked)}
            for ident in sorted(used - set(ids)):
                self.error(name, f'{call}("{ident}") chưa được khai báo')

    def scene(self, name, above=()):
        """Cây node của một cảnh, mở hết các cảnh con."""
        if name in self.scenes:
            return self.scenes[name]
        scene = Scene()
        masked, strings = self.files[name]
        parts = sections(masked, strings)
        resources = {s.attrs.get("id"): s.attrs.get("path", "")
                     for s in parts if s.kind == "ext_resource"}
        for part in parts:
            if part.kind != "node":
                continue
            parent = part.attrs.get("parent")
            node_name = part.attrs.get("name", "")
            if parent is None:
                path = "."
            else:
                parent = parent.removeprefix("./") or "."
                path = node_name if parent == "." else f"{parent}/{node_name}"
                if not scene.known(parent):
                    scene.errors.append(f'node "{node_name}": parent "{parent}" không có')
                    continue

            match = re.search(r"^script = (.+)$", part.body, re.M)
            script = resources.get(reference(match.group(1), strings)) if match else None
            if "instance" in part.attrs or "instance_placeholder" in part.attrs:
                self.expand(scene, path, resources.get(reference(part.attrs.get("instance", ""),
                                                                 strings), ""), name, above)
                if script:
                    scene.nodes[path].script = script
            elif "type" in part.attrs:
                if path in scene.nodes:
                    scene.errors.append(f'node "{path}" trùng tên')
                scene.nodes[path] = Node(part.attrs["type"], script)
            elif not scene.known(path):
                scene.errors.append(f'node "{path}" sửa đè một node không có trong cảnh con')
            elif script and path in scene.nodes:
                scene.nodes[path].script = script
        self.scenes[name] = scene
        return scene

    def expand(self, scene, path, source, name, above):
        target = source.removeprefix("res://")
        if target == name or target in above:
            scene.errors.append(f'node "{path}": các cảnh instance nhau thành vòng ({source})')
        elif target.endswith(".tscn") and target in self.files:
            inner = self.scene(target, (*above, name))
            for sub, node in inner.nodes.items():
                full = path if sub == "." else sub if path == "." else f"{path}/{sub}"
                scene.nodes[full] = Node(node.kind, node.script, node.opaque)
            if "." in inner.nodes:
                return
        scene.nodes[path] = Node(opaque=True)

    def class_chain(self, script):
        """Các class_name mà script ở đường dẫn res:// này là, kể cả lớp cha."""
        name, seen, found = (script or "").removeprefix("res://"), set(), set()
        while name in self.files and name not in seen:
            seen.add(name)
            masked, strings = self.files[name]
            own = re.search(r"^class_name\s+(\w+)", masked, re.M)
            if own:
                found.add(own.group(1))
            base = re.search(r'^(?:class_name\s+\w+\s+)?extends\s+(?:"(\d+)"|(\w+))', masked, re.M)
            if not base:
                break
            if base.group(1):
                name = strings[int(base.group(1))].removeprefix("res://")
            else:
                found.add(base.group(2))
                name = self.classes.get(base.group(2), "")
        return found

    def check_node_paths(self, scene_name, scene):
        for at, node in scene.nodes.items():
            script = (node.script or "").removeprefix("res://")
            if script not in self.files:
                continue
            masked, strings = self.files[script]
            pattern = re.compile(
                r'(?::\s*(?P<type>\w+)\s*=\s*)?'
                r'(?:(?:\$|(?<![\w.])get_node\(\s*\^?(?="))\s*'
                r'(?:"(?P<quoted>\d+)"|(?P<bare>\w+(?:/\w+)*(?![\w/%]))))')
            for match in pattern.finditer(masked):
                quoted = match.group("quoted")
                written = strings[int(quoted)] if quoted else match.group("bare")
                if written.startswith("/") or "%" in written or ":" in written:
                    continue
                steps = [] if at == "." else at.split("/")
                for step in written.split("/"):
                    if step == "..":
                        if not steps:
                            break           # ra ngoài cảnh này: không biết được
                        steps.pop()
                    elif step not in (".", ""):
                        steps.append(step)
                else:
                    target = "/".join(steps) or "."
                    where = f'{scene_name}, node "{at}"'
                    if not scene.known(target):
                        self.error(script, f'"{written}" không có trong {where}')
                        continue
                    wanted, found = match.group("type"), scene.nodes.get(target)
                    if (wanted in self.classes and found and not found.opaque
                            and wanted not in self.class_chain(found.script)):
                        self.error(script, f'"{written}" trong {where} không phải {wanted}')

    def check_actions(self):
        declared = set()
        if "project.godot" in self.files:
            masked, _ = self.files["project.godot"]
            block = re.search(r"^\[input\]$(.*?)(?=^\[|\Z)", masked, re.M | re.S)
            if block:
                declared = set(re.findall(r"^([\w.\-/]+)=\{", block.group(1), re.M))
        scripts = {n: f for n, f in self.files.items() if n.endswith(".gd")}
        for masked, strings in scripts.values():            # action tạo lúc chạy
            declared |= {strings[int(n)] for n in
                         re.findall(r'InputMap\.add_action\(\s*&?"(\d+)"', masked)}
        for name, (masked, strings) in scripts.items():
            for call in re.finditer(r"(\bInput\s*\.\s*)?\b(\w+)\s*\(", masked):
                on_input, count = ACTION_CALLS.get(call.group(2), (False, 0))
                if not count or (on_input and not call.group(1)):
                    continue
                rest = masked[call.end():]
                for _ in range(count):
                    argument = re.match(r'\s*&?"(\d+)"\s*', rest)
                    if not argument:
                        break
                    action = strings[int(argument.group(1))]
                    if action not in declared and not BUILTIN_ACTIONS.match(action):
                        self.error(name, f'input action "{action}" không có trong project.godot')
                    rest = rest[argument.end():].removeprefix(",")


def check(root: Path) -> list[str]:
    """Danh sách lỗi của dự án Godot ở `root`; rỗng nghĩa là ổn."""
    project = Project(Path(root))
    for name in project.files:
        project.check_paths(name)
        if name.endswith((".tscn", ".tres")):
            project.check_ids(name)
    for name in project.files:
        if name.endswith(".tscn"):
            scene = project.scene(name)
            for message in scene.errors:
                project.error(name, message)
            project.check_node_paths(name, scene)
    project.check_actions()
    return list(dict.fromkeys(project.errors))


def main():
    errors = check(Path(__file__).resolve().parents[2])
    for error in errors:
        print(error)
    if errors:
        return 1
    print("project_check: ổn")
    return 0


if __name__ == "__main__":
    sys.exit(main())
