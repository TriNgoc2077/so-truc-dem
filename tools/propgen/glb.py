"""Ghi Mesh thành .glb (glTF 2.0): mỗi phần một node ngang hàng, mỗi vật liệu một primitive.

Màu trong Material là sRGB, glTF cần tuyến tính. COLOR_0 đã tuyến tính sẵn: Godot 4.8 bật
"vertex color use as albedo" khi thấy COLOR_0 và không đổi gamma (gltf_document.cpp).
"""
import json
import struct

from . import pictures

ARRAY, ELEMENT = 34962, 34963
FLOAT, SHORT, INT = 5126, 5123, 5125


def linear(text):
    """"rrggbb" kiểu sRGB -> ba số tuyến tính."""
    out = []
    for i in (0, 2, 4):
        c = int(text[i:i + 2], 16) / 255
        out.append(round(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4, 6))
    return out


class Buffer:
    def __init__(self):
        self.data, self.views, self.accessors = bytearray(), [], []

    def view(self, data, target=None):
        self.data += bytes(-len(self.data) % 4)
        view = {"buffer": 0, "byteOffset": len(self.data), "byteLength": len(data)}
        if target:
            view["target"] = target
        self.views.append(view)
        self.data += data
        return len(self.views) - 1

    def accessor(self, rows, kind, component=FLOAT, target=ARRAY, limits=False, **extra):
        letter = {FLOAT: "f", SHORT: "H", INT: "I"}[component]
        flat = [value for row in rows for value in row]
        data = struct.pack(f"<{len(flat)}{letter}", *flat)
        made = {"bufferView": self.view(data, target), "componentType": component,
                "count": len(rows), "type": kind, **extra}
        if limits:                                      # đúng số đã làm tròn trong file
            stored = struct.unpack(f"<{len(flat)}{letter}", data)
            width = len(rows[0])
            made["min"] = [min(stored[k::width]) for k in range(width)]
            made["max"] = [max(stored[k::width]) for k in range(width)]
        self.accessors.append(made)
        return len(self.accessors) - 1


def write(name, mesh):
    buffer = Buffer()
    materials, images, nodes, meshes = [], [], [], []
    index_of = {}

    def material(m):
        if m in index_of:
            return index_of[m]
        pbr = {"baseColorFactor": [*linear(m.colour), 1.0],
               "metallicFactor": m.metal, "roughnessFactor": m.rough}
        if m.image:
            if m.image not in images:
                images.append(m.image)
            pbr["baseColorTexture"] = {"index": images.index(m.image)}
        made = {"name": m.name, "pbrMetallicRoughness": pbr}
        if m.glow:
            made["emissiveFactor"] = linear(m.glow)
            if m.image:                                 # ảnh tự sáng: màn hình tivi
                made["emissiveTexture"] = {"index": images.index(m.image)}
            made["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": m.power}}
        if m.two_sided:
            made["doubleSided"] = True
        materials.append(made)
        index_of[m] = len(materials) - 1
        return index_of[m]

    for label, part in mesh.parts.items():
        primitives = []
        for m, s in part.surfaces.items():
            attributes = {"POSITION": buffer.accessor(s.points, "VEC3", limits=True),
                          "NORMAL": buffer.accessor(s.normals, "VEC3"),
                          "TEXCOORD_0": buffer.accessor(s.uvs, "VEC2")}
            if any(colour != (1, 1, 1) for colour in s.colours):
                rows = [(*(round(c * 65535) for c in colour), 65535) for colour in s.colours]
                attributes["COLOR_0"] = buffer.accessor(rows, "VEC4", SHORT, normalized=True)
            size = SHORT if len(s.points) < 65535 else INT
            corners = buffer.accessor([(i,) for i in s.indices], "SCALAR", size, ELEMENT)
            primitives.append({"attributes": attributes, "indices": corners,
                               "material": material(m), "mode": 4})
        meshes.append({"name": label, "primitives": primitives})
        node = {"name": label, "mesh": len(meshes) - 1}
        if any(part.pivot):
            node["translation"] = list(part.pivot)
        nodes.append(node)

    document = {
        "asset": {"version": "2.0", "generator": "tools/propgen"},
        "scene": 0, "scenes": [{"name": name, "nodes": list(range(len(nodes)))}],
        "nodes": nodes, "meshes": meshes, "materials": materials,
    }
    if images:
        # 9987: lọc tuyến tính qua mipmap; 10497: lặp ảnh
        document["samplers"] = [{"magFilter": 9729, "minFilter": 9987,
                                 "wrapS": 10497, "wrapT": 10497}]
        document["images"] = [{"name": image, "mimeType": "image/png",
                               "bufferView": buffer.view(pictures.png(image))} for image in images]
        document["textures"] = [{"sampler": 0, "source": i} for i in range(len(images))]
    if any("extensions" in m for m in materials):
        document["extensionsUsed"] = ["KHR_materials_emissive_strength"]
    buffer.data += bytes(-len(buffer.data) % 4)
    document |= {"accessors": buffer.accessors, "bufferViews": buffer.views,
                 "buffers": [{"byteLength": len(buffer.data)}]}

    text = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    body = (struct.pack("<I4s", len(text), b"JSON") + text
            + struct.pack("<I4s", len(buffer.data), b"BIN\0") + bytes(buffer.data))
    return struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body
