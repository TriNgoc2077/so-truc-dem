"""Vùng báo người chơi đã vào khu nào: mỗi khu trong data/anomalies.json một Area3D cùng tên.

main.gd nối các vùng (nhóm "area_zone") vào đồng hồ trong ca. Vùng được chạm bằng cả capsule
bán kính 0,3 m, nên hai khu kề nhau cách nhau ít nhất 0,6 m, lối cầu thang không thuộc khu nào,
và khu sau cổng bắt đầu cách tường một đoạn. tests/test_walk.py soát điều đó trên mọi chỗ đi tới được.
"""
from . import tscn
from .pieces import LIFT_X
from .geometry import (ALLEY_END, ALLEY_X, APARTMENT_X, APARTMENT_Z, FLOORS, GARAGE_X, GUARD_X, GUARD_Z,
                       HALL_X, HALL_Z, ROOF, WALL, WELL_X, WELL_Z, base_of)

SCENE = "scenes/generated/vung_khu.tscn"
LOW, HIGH = 0.2, 1.4                # so với mặt sàn: không với tới tầng trên hay tầng dưới
INSET = 0.3                         # lùi vào hai phía của một ranh giới giữa hai khu
EAST = HALL_X - INSET               # các tầng: chừa lối cầu thang phía đông


def volumes():
    """{khu: [((x0, x1), (z0, z1), mặt sàn)]}"""
    court_x, court_z = WELL_X - INSET, WELL_Z - INSET
    side_x, side_z = WELL_X + INSET, WELL_Z + INSET
    south = HALL_Z - 0.1            # cổng hẻm và cửa phòng bảo vệ ở trên tường nam
    hall = lambda base: ((-HALL_X, EAST), (-HALL_Z, HALL_Z), base)
    room = lambda base: ((-APARTMENT_X, APARTMENT_X), (APARTMENT_Z, -HALL_Z), base)
    made = {
        # sân, dãy hành lang nam (bảng tin, cổng) và phòng bảo vệ
        "san": [((-court_x, court_x), (-court_z, south), 0), (GUARD_X, (HALL_Z + WALL, GUARD_Z[1]), 0)],
        # ba dãy hành lang còn lại: hộp thư, thang máy, tiệm tạp hoá
        "tret": [((-HALL_X, -side_x), (-HALL_Z, HALL_Z), 0), ((side_x, EAST), (-HALL_Z, HALL_Z), 0),
                 ((-court_x, court_x), (-HALL_Z, -side_z), 0)],
        "nha_xe": [((GARAGE_X, -HALL_X - 2 * INSET), (-HALL_Z, HALL_Z), 0)],
        "san_thuong": [hall(ROOF), room(ROOF)],
        "hem": [((-ALLEY_X, ALLEY_X), (HALL_Z + WALL + INSET, ALLEY_END), 0)],
    }
    for storey in FLOORS:
        made[f"tang{storey}"] = [hall(base_of(storey)), room(base_of(storey))]
    return made


def render():
    sub, nodes = [], [tscn.node("VungKhu", "Node3D")]
    for area, boxes in volumes().items():
        nodes.append(f'[node name="{area}" type="Area3D" parent="." groups=["area_zone"]]\n'
                     "collision_layer = 0\ncollision_mask = 4\nmonitorable = false")
        for k, ((x0, x1), (z0, z1), base) in enumerate(boxes):
            shape = f"shape_{area}_{k + 1}"
            size = (x1 - x0, HIGH - LOW, z1 - z0)
            spot = ((x0 + x1) / 2, base + (LOW + HIGH) / 2, (z0 + z1) / 2)
            sub.append(f'[sub_resource type="BoxShape3D" id="{shape}"]\nsize = {tscn.vector(size)}')
            nodes.append(tscn.node(
                f"Khoi{k + 1}", "CollisionShape3D", area,
                f"transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {tscn.vector(spot)[8:-1]})",
                f'shape = SubResource("{shape}")'))
    return "\n\n".join(["[gd_scene format=3]", *sub, *nodes]) + "\n"


def elevators():
    """Gốc vùng ở ngay chỗ đặt chân khi ra khỏi thang."""
    nodes = ['[gd_scene format=3]', '[sub_resource type="BoxShape3D" id="vung"]\nsize = Vector3(1.6, 1.4, 1.4)',
             tscn.node("ThangMay", "Node3D")]
    for k in (1, *FLOORS):
        name = f"Tang{k}"
        spot = (LIFT_X, base_of(k), -HALL_Z + 1)
        nodes.append(tscn.node(name, "Area3D", ".", f"transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {tscn.vector(spot)[8:-1]})",
                               "collision_layer = 0", "collision_mask = 4", f"metadata/tang = {k}"))
        nodes.append(tscn.node("Vung", "CollisionShape3D", name, "position = Vector3(0, 0.8, 0)",
                               'shape = SubResource("vung")'))
    return "\n\n".join(nodes) + "\n"
