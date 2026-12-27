"""Hai nhánh độc lập ngoài khối bake của khu nhà."""
from dataclasses import replace

from . import upper
from .pieces import Block, Dressing, Lamp, Note, Prop, TRANG_NGA, VANG_AM, whole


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


def room(number):
    """Căn x07. Toạ độ mặt bằng như khu nhà, cao độ tương đối so với sàn tầng của nó."""
    blocks = [
        Block("San", (4.6, -0.05, 7.745), (4.2, 0.1, 3.09), "gach_bong", solid=True),
        Block("Tran", (4.6, 2.85, 7.745), (4.2, 0.1, 3.09), "tuong_voi", solid=True),
        Block("Sau", (4.6, 1.4, 9.34), (4.2, 2.8, 0.1), "tuong_voi", solid=True),
        *(Block(f"Vach{k}", (x, 1.4, 7.745), (0.1, 2.8, 3.09), "tuong_voi", solid=True)
          for k, x in enumerate((2.55, 6.65))),
    ]
    for b in upper.bed(number, 0, bare=number == 407) + upper.wardrobe(number, 0):
        x, y, z = b.at
        at = (x + 3.53, y, z + 20.26) if b.group.startswith("phan") else (x + 7.45, y, z + 19.2)
        blocks.append(replace(b, at=at))
    props = [Prop("Khung", "khung_cua", (4, 0, 6.215), 180),
             Prop("Canh", "canh_cua", (4.4, 0, 6.24), 180, solid=(((-0.03, 0.03), (0, 1.78), (-0.8, 0)),))]
    made, extra, lamp = FURNITURE[number]()
    if number != 407:                   # căn bỏ hoang không còn bóng đèn
        blocks.append(Block("Den", (4.5, 2.73, 7.9), (0.16, 0.16, 0.16), "bong_den_am", "ball"))
    return Dressing(f"Phong{number}", props + made, blocks + extra, [lamp])


def ba_chin():
    return [Prop("Ban", "ban_tron", (3.3, 0, 8.2), solid=whole("ban_tron")),
            Prop("Ghe", "ghe_go", (3.3, 0, 8.92), 180, solid=whole("ghe_go")),
            Prop("Lich", "lich_treo", (2.6, 1.4, 8.2), 90),
            Prop("Dep", "dep", (4.49, 0, 7.45))], [
        Block("Am", (3.3, 0.83, 8.26), (0.18, 0.18, 0.18), "goi", "ball"),
        Block("Nap", (3.3, 0.92, 8.26), (0.11, 0.02, 0.11), "num_cua", "rod"),
        Block("Voi", (3.40, 0.85, 8.26), (0.08, 0.04, 0.04), "goi"),
        *(Block(f"Chen{k}", (x, 0.775, 8.1), (0.078, 0.07, 0.078), "goi", "rod")
          for k, x in enumerate((3.2, 3.37)))], Lamp("Sang", (4.5, 2.5, 7.9), VANG_AM, 2.3, 4.5)


def cau_ut():
    """Dắt xe đạp vào tận phòng, quạt kê trên ghế nhựa."""
    return [Prop("Xe", "xe_dap", (2.96, 0, 8.2), 4, solid=(((-0.28, 0.28), (0, 1.0), (-0.87, 0.87)),)),
            Prop("Ghe", "ghe_nhua", (4.3, 0, 9.02), 6, solid=whole("ghe_nhua"), paint=upper.GHE_XANH),
            Prop("Quat", "quat_ban", (4.3, 0.45, 9.02), 180),
            Prop("DepTrai", "dep", (4.5, 0, 7.5), 24, paint=upper.XANH),
            Prop("DepPhai", "dep", (4.62, 0, 7.92), -50, paint=upper.XANH)], [], \
        Lamp("Sang", (4.5, 2.5, 7.9), TRANG_NGA, 2.1, 4.5)


def bo_hoang():
    """Phản trơ, ghế phủ khăn quay mặt ra cửa. Tối để nhìn ra hành lang bắc thì rõ."""
    return [Prop("Ghe", "ghe_phu_khan", (3.05, 0, 8.7), 160, solid=whole("ghe_phu_khan")),
            Prop("Gach", "gach_vo", (3.45, 0, 7.6), 35),
            Prop("Dep", "dep", (4.55, 0, 8.9), 80, paint=upper.NAU)], [], \
        Lamp("Sang", (4.5, 2.4, 8.2), upper.XANH_TIVI, 0.4, 4.5)


def ngan_nap():
    """Mọi thứ thẳng hàng như cả tầng 5. Ghế quay mặt vào tường."""
    return [Prop("Ghe", "ghe_go", (3.4, 0, 8.7), 0, solid=whole("ghe_go")),
            Prop("Lich", "lich_treo", (3.4, 1.4, 9.29), 180),
            Prop("Chau", "chau_cay", (2.85, 0, 6.6), 0, solid=whole("chau_cay")),
            Prop("DepTrai", "dep", (4.42, 0, 8.14)), Prop("DepPhai", "dep", (4.42, 0, 8.38))], [], \
        Lamp("Sang", (4.5, 2.5, 7.9), VANG_AM, 1.4, 4.5)


FURNITURE = {207: ba_chin, 307: cau_ut, 407: bo_hoang, 507: ngan_nap}
