"""Hai nhánh độc lập ngoài khối bake của khu nhà."""
from dataclasses import replace

from . import upper
from .pieces import Block, Dressing, Lamp, Note, Prop, VANG_AM, whole


def cabin():
    # Gốc giữa ngưỡng, +Z về hành lang. Cao su cao hơn gạch 6 mm.
    steel = "sat_son"
    blocks = [
        Block("San", (0, -0.024, -0.77), (1.38, 0.06, 1.56), "day_dien", solid=True),
        Block("Tran", (0, 2.22, -0.85), (1.38, 0.04, 1.4), steel, solid=True),
        Block("Lung", (0, 1.1, -1.57), (1.38, 2.2, 0.04), steel, solid=True),
        Block("Den", (0, 2.18, -0.89), (0.52, 0.035, 0.15), "bong_den_am"),
        Block("Bang", (0.635, 1.22, -0.55), (0.03, 0.78, 0.16), "day_dien"),
        Block("Man", (0, 2.09, -0.234), (0.24, 0.18, 0.04), "day_dien"),
        Block("Gieng", (0, 1.06, -0.06), (1.12, 2.12, 0.02), "day_dien"),
        Block("Go", (0, 0, -0.09), (1.08, 0.18, 0.02), "vi_nhom"),
        Block("Vet", (0, 0, -0.11), (1.06, 0.16, 0.01), "bong_den_am"),
        # mạch gạch của giếng thang, trôi đúng tốc độ thật nên thấy là đang đi
        *(Block(f"Mach{k}", (0, 0, -0.08), (1.08, 0.05, 0.01), "tuong_voi") for k in range(5)),
    ]
    for name, sign in (("Trai", -1), ("Phai", 1)):
        blocks += [
            Block("Vach" + name, (sign * 0.67, 1.1, -0.875), (0.04, 2.2, 1.35), steel, solid=True),
            Block("Nep" + name, (sign * 0.60, 1.1, -0.21), (0.10, 2.2, 0.02), steel),
        ]
        # Hai cánh có khe kính từ 1,03 đến 1,83 m.
        for part, x, y, w, h in (("Duoi", 0.275, 0.515, 0.55, 1.03), ("Tren", 0.275, 1.975, 0.55, 0.29),
                                  ("Trong", 0.105, 1.43, 0.21, 0.8), ("Ngoai", 0.445, 1.43, 0.21, 0.8),
                                  ("Kinh", 0.275, 1.43, 0.13, 0.8)):
            glass = part == "Kinh"
            blocks.append(Block(name + part, (sign * x, y, -0.17), (w, h, 0.008 if glass else 0.04),
                                "kinh" if glass else steel))
    notes = [Note("So", "1", (0, 2.09, -0.256), 180, 0.11, "ffb456")]
    for k in range(1, 6):
        y = 0.83 + k * 0.13
        blocks.append(Block(f"Nut{k}", (0.61, y, -0.55), (0.02, 0.1, 0.1), "num_cua"))
        notes.append(Note(f"Chu{k}", str(k), (0.598, y, -0.55), -90, 0.063))
    return Dressing("Buong", [], blocks, [Lamp("Sang", (0, 1.99, -0.89), VANG_AM, 0.65, 2.1)], notes=notes)


def room():
    # Toạ độ mặt bằng như khu nhà, cao độ tương đối so với sàn tầng 2.
    blocks = [
        Block("San", (4.6, -0.05, 7.745), (4.2, 0.1, 3.09), "gach_bong", solid=True),
        Block("Tran", (4.6, 2.85, 7.745), (4.2, 0.1, 3.09), "tuong_voi", solid=True),
        Block("Sau", (4.6, 1.4, 9.34), (4.2, 2.8, 0.1), "tuong_voi", solid=True),
        *(Block(f"Vach{k}", (x, 1.4, 7.745), (0.1, 2.8, 3.09), "tuong_voi", solid=True)
          for k, x in enumerate((2.55, 6.65))),
        Block("Den", (4.5, 2.73, 7.9), (0.16, 0.16, 0.16), "bong_den_am", "ball"),
        Block("Am", (3.3, 0.83, 8.26), (0.18, 0.18, 0.18), "goi", "ball"),
        Block("Nap", (3.3, 0.92, 8.26), (0.11, 0.02, 0.11), "num_cua", "rod"),
        Block("Voi", (3.40, 0.85, 8.26), (0.08, 0.04, 0.04), "goi"),
        *(Block(f"Chen{k}", (x, 0.775, 8.1), (0.078, 0.07, 0.078), "goi", "rod")
          for k, x in enumerate((3.2, 3.37))),
    ]
    for b in upper.bed(207, 0) + upper.wardrobe(207, 0):
        x, y, z = b.at
        at = (x + 3.53, y, z + 20.26) if b.group.startswith("phan") else (x + 7.45, y, z + 19.2)
        blocks.append(replace(b, at=at))
    props = [Prop("Ban", "ban_tron", (3.3, 0, 8.2), solid=whole("ban_tron")),
             Prop("Ghe", "ghe_go", (3.3, 0, 8.92), 180, solid=whole("ghe_go")),
             Prop("Lich", "lich_treo", (2.6, 1.4, 8.2), 90),
             Prop("Dep", "dep", (4.49, 0, 7.45)),
             Prop("Khung", "khung_cua", (4, 0, 6.215), 180),
             Prop("Canh", "canh_cua", (4.4, 0, 6.24), 180, solid=(((-0.03, 0.03), (0, 1.78), (-0.8, 0)),))]
    return Dressing("Phong207", props, blocks, [Lamp("Sang", (4.5, 2.5, 7.9), VANG_AM, 2.3, 4.5)])
