import sys
from collections import OrderedDict

MAX_Y = 7
MIN_Y = -2

ROUTE_VERTS = [
    (-2, -2), (-2, 4), (-6, 4), (-6, 7),
    (6, 7), (6, 4), (2, 4), (2, -2),
]


def build_loop():
    pts = []
    m = len(ROUTE_VERTS)
    for i in range(m):
        x1, y1 = ROUTE_VERTS[i]
        x2, y2 = ROUTE_VERTS[(i + 1) % m]
        sx = (x2 > x1) - (x2 < x1)
        sy = (y2 > y1) - (y2 < y1)
        steps = max(abs(x2 - x1), abs(y2 - y1))
        x, y = x1, y1
        for _ in range(steps):
            pts.append((x, y))
            x += sx
            y += sy
    return pts


def possible_positions(head, direction, start):
    loop = build_loop()
    n = len(loop)
    pos_to_idx = {p: i for i, p in enumerate(loop)}

    if head not in pos_to_idx:
        raise ValueError(f"车头初始位置 {head} 不在路线上")
    if direction not in (1, 0, -1):
        raise ValueError("方向只能为 1（顺时针）、0 或 -1（逆时针）")

    h0 = pos_to_idx[head]
    sign = 1 if direction == 1 else -1
    x0, y0 = start

    results = OrderedDict()
    if y0 <= MAX_Y:
        t_lo = max(0, MIN_Y - y0)
        t_hi = MAX_Y - y0
        for t in range(t_lo, t_hi + 1):
            y = y0 + t
            h = (h0 + 2 * sign * t) % n
            for i in range(3):
                px, py = loop[(h - i * sign) % n]
                if py == y and abs(px - x0) <= t:
                    results[(px, py)] = True

    return list(results.keys())


def solve(head, direction, start):
    positions = possible_positions(head, direction, start)
    positions = sorted(positions, key=lambda p: (p[1], p[0]))
    return positions


def mandatory_points(positions, start):
    x0, y0 = start
    if not positions:
        return []
    common = None
    for px, py in positions:
        t = py - y0
        cells = {start, (px, py)}
        if abs(px - x0) == t:
            dx = (px > x0) - (px < x0)
            for s in range(1, t):
                cells.add((x0 + dx * s, y0 + s))
        common = cells if common is None else common & cells
    common.difference_update(positions)
    common.discard(start)
    return sorted(common, key=lambda p: (p[1], p[0]))


def parse_line(line):
    data = line.lstrip("\ufeff").split()
    if len(data) == 4:
        x0, hx, hy, direction = map(int, data)
        y0 = -3
    elif len(data) >= 5:
        x0, y0, hx, hy, direction = map(int, data[:5])
    else:
        raise ValueError("需要 5 个参数（角色x 角色y 车队x 车队y 方向），或 4 个参数（角色x 车队x 车队y 方向，角色y 默认 -3）")
    return (hx, hy), direction, (x0, y0)


def run_case(head, direction, start):
    print(f"角色初始位置: {start}")
    print(f"车头初始位置: {head}    方向: {'顺时针' if direction == 1 else '逆时针'}")

    positions = solve(head, direction, start)
    if not positions:
        print("没有可能的相遇位置")
    else:
        print(f"可能的相遇位置共 {len(positions)} 个:")
        _print_by_y(positions)
        mandatory = mandatory_points(positions, start)
        if mandatory:
            print(f"必须经过的点共 {len(mandatory)} 个:")
            _print_by_y(mandatory)
        else:
            print("没有必须经过的点")


def _print_by_y(points):
    by_y = OrderedDict()
    for x, y in points:
        by_y.setdefault(y, []).append(x)
    for y, xs in by_y.items():
        print("  " + ", ".join(f"({x}, {y})" for x in xs))


def main():
    interactive = sys.stdin.isatty()
    while True:
        if interactive:
            try:
                line = input("\n请输入 角色x 角色y 车队x 车队y 方向（q 退出）: ")
            except (EOFError, KeyboardInterrupt):
                print()
                break
        else:
            line = sys.stdin.readline()
            if line == "":
                break

        text = line.strip()
        if not text:
            continue
        if text.lower() in ("q", "quit", "exit"):
            break

        try:
            head, direction, start = parse_line(text)
            run_case(head, direction, start)
        except ValueError as exc:
            print(f"输入错误: {exc}")


if __name__ == "__main__":
    main()
