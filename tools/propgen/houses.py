"""Các căn nhà phố hai bên hẻm. Khung nhà (tools/levelgen/alley.py) và mặt tiền (outside.py) cùng đọc từ đây.

Từng căn: (phía, z0, z1, cao, màu vữa). Phía -1 là tây, 1 là đông. Mỗi phía tám căn, liền nhau từ gần tới xa.
"""
FIRST_WEST, FIRST_EAST, LAST = 10.0, 9.4, 48.0
HOUSES = (
    (-1, FIRST_WEST, 14.5, 7.0, "vua_xanh"), (-1, 14.5, 19.0, 10.1, "tuong_voi"), (-1, 19.0, 23.7, 6.8, "vua_hong"),
    (-1, 23.7, 28.2, 9.9, "vua_xanh"), (-1, 28.2, 33.0, 7.1, "tuong_voi"), (-1, 33.0, 37.6, 10.4, "vua_hong"),
    (-1, 37.6, 42.0, 6.9, "tuong_voi"), (-1, 42.0, LAST, 10.0, "vua_xanh"),
    (1, FIRST_EAST, 14.0, 6.9, "vua_hong"), (1, 14.0, 18.6, 9.9, "vua_xanh"), (1, 18.6, 23.2, 7.1, "tuong_voi"),
    (1, 23.2, 27.8, 10.3, "vua_hong"), (1, 27.8, 32.6, 6.8, "vua_xanh"), (1, 32.6, 37.2, 9.8, "tuong_voi"),
    (1, 37.2, 41.8, 7.0, "vua_hong"), (1, 41.8, LAST, 10.0, "tuong_voi"),
)


def row(side, half):
    """Bốn căn của một nửa dãy: half 0 là nửa gần toà nhà."""
    mine = [h for h in HOUSES if h[0] == side]
    return mine[4 * half:4 * half + 4]
