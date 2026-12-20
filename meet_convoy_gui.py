"""meet_convoy.py 的图形界面版本（tkinter，默认暗黑模式）。

左键点击地图标记角色起点，右键标记车队车头（可切换）。
地图上显示完整车队（车头 + 两节车厢）、建筑地标和可选路线；
右侧可多选希望经过的建筑，优先推荐经过食堂或树屋的路线。
"""

import tkinter as tk

from meet_convoy import build_loop, mandatory_points, solve

X_MIN, X_MAX = -6, 6
Y_MIN, Y_MAX = -5, 10

CELL = 44
MARGIN = 32

ROUTE = set(build_loop())

# 建筑地标：(名称, 坐标)
BUILDINGS = [
    ("食堂", (-3, 6)),
    ("树屋", (3, 6)),
    ("喷泉", (0, 0)),
    ("哲人釜", (0, 9)),
]
BUILDING_BY_CELL = {cell: name for name, cell in BUILDINGS}
RECOMMENDED_BUILDINGS = ("食堂", "树屋")
FRAMED_CELLS = [(-3, -3), (3, -3)]

# 可多选的建筑选项：食堂/树屋合并为同一选项（只能去其中一个）
BUILDING_GROUPS = [
    {
        "name": "食堂/树屋",
        "alternatives": [("食堂", (-3, 6)), ("树屋", (3, 6))],
        "recommended": True,
    },
    {
        "name": "喷泉",
        "alternatives": [("喷泉", (0, 0))],
        "recommended": False,
    },
    {
        "name": "哲人釜",
        "alternatives": [("哲人釜", (0, 9))],
        "recommended": False,
    },
]
DEFAULT_GROUPS = {"食堂/树屋"}

# 暗黑配色
BG = "#0f172a"
PANEL = "#1e293b"
FG = "#e2e8f0"
MUTED = "#94a3b8"
CANVAS_BG = "#0b1220"
PLAIN_FILL = "#111a2e"
ROUTE_FILL = "#1e3a5f"
GRID_LINE = "#334155"
POSSIBLE_FILL = "#166534"
POSSIBLE_TEXT = "#bbf7d0"
MANDATORY_FILL = "#9a3412"
MANDATORY_TEXT = "#fed7aa"
BUILDING_FILL = "#713f12"
BUILDING_OUTLINE = "#eab308"
BUILDING_TEXT = "#fef3c7"
START_COLOR = "#c084fc"
HEAD_COLOR = "#60a5fa"
CAR_COLOR = "#38bdf8"
BTN_BG = "#334155"
BTN_ACTIVE = "#475569"
HINT_COLOR = "#f87171"
ROUTE_RECOMMENDED_COLOR = "#facc15"
ROUTE_NORMAL_COLOR = "#64748b"
ROUTE_RANGE_NORMAL_COLOR = "#94a3b8"
ROUTE_SELECTED_COLOR = "#f8fafc"


def format_points(points):
    """按 y 坐标分组格式化点列表。"""
    if not points:
        return "（无）"
    by_y = {}
    for x, y in points:
        by_y.setdefault(y, []).append(x)
    lines = []
    for y in sorted(by_y):
        xs = sorted(by_y[y])
        lines.append(f"  y={y:+d}: " + ", ".join(f"({x}, {y})" for x in xs))
    return "\n".join(lines)


def convoy_cells(head, direction):
    """返回完整车队所在格子：车头、第一节车厢、第二节车厢。"""
    loop = build_loop()
    n = len(loop)
    h0 = loop.index(head)
    sign = 1 if direction == 1 else -1
    return [loop[(h0 - i * sign) % n] for i in range(3)]


def path_between(a, b):
    """角色从 a 走到 b 的格子序列（含端点）。

    每步 y+1，横向变化不超过 1；不可达时返回 None。
    """
    ax, ay = a
    bx, by = b
    dy = by - ay
    if dy < 0 or abs(bx - ax) > dy:
        return None
    if dy == 0:
        return [a] if a == b else None
    dx = bx - ax
    path = [a]
    for k in range(1, dy + 1):
        path.append((ax + (dx * k) // dy, ay + k))
    return path


def segment_range(a, b):
    """从 a 到 b 的所有可行路径可能经过的格子集合。"""
    ax, ay = a
    bx, by = b
    dy = by - ay
    if dy < 0 or abs(bx - ax) > dy:
        return set()
    cells = set()
    for k in range(dy + 1):
        y = ay + k
        rem = dy - k
        x_lo = max(ax - k, bx - rem, X_MIN)
        x_hi = min(ax + k, bx + rem, X_MAX)
        for x in range(x_lo, x_hi + 1):
            cells.add((x, y))
    return cells


def make_route(start, buildings, meeting):
    """构造一条经过指定建筑（按 y 递增顺序）并到达相遇点的路线。"""
    ordered = sorted(buildings, key=lambda b: (b[1][1], b[1][0]))
    points = [start] + [b[1] for b in ordered] + [meeting]
    full = [start]
    range_cells = set()
    for a, b in zip(points, points[1:]):
        seg = path_between(a, b)
        if seg is None:
            return None
        full.extend(seg[1:])
        range_cells |= segment_range(a, b)
    names = [b[0] for b in ordered]
    return {
        "meeting": meeting,
        "path": full,
        "range": range_cells,
        "waypoints": names,
        "recommended": any(n in RECOMMENDED_BUILDINGS for n in names),
    }


def make_route_for_groups(start, groups, meeting):
    """每组选一个建筑（如食堂/树屋自动选可行的一个）构造路线。"""
    choices = [[]]
    for group in groups:
        choices = [base + [alt] for alt in group["alternatives"] for base in choices]
    for combo in choices:
        route = make_route(start, combo, meeting)
        if route is not None:
            return route
    return None


def build_route_options(start, positions, selected_group_names):
    """为每个可能的相遇位置给出一条路线；勾选食堂/树屋时优先经过它。"""
    selected_groups = [g for g in BUILDING_GROUPS if g["name"] in selected_group_names]
    options = []
    for meeting in positions:
        plan = make_route_for_groups(start, selected_groups, meeting)
        if plan is not None:
            options.append(plan)
    options.sort(key=lambda opt: (not opt["recommended"], opt["meeting"][1], opt["meeting"][0]))
    return options


def route_label(opt):
    star = "★推荐 " if opt["recommended"] else ""
    via = "经" + "、".join(opt["waypoints"]) if opt["waypoints"] else "直达"
    x, y = opt["meeting"]
    return f"{star}{via} → 相遇({x}, {y})"


def group_label(group):
    if len(group["alternatives"]) == 1:
        name, (x, y) = group["alternatives"][0]
        return f"{name} ({x}, {y})"
    coords = "/".join(f"({x},{y})" for _, (x, y) in group["alternatives"])
    return f"{group['name']}  {coords}"


def selection_hint(selected_names, routes):
    if not selected_names:
        return ""
    if "哲人釜" in selected_names:
        return "哲人釜在 (0,9)，高于车队最高位置，无法在相遇前经过"
    if not routes:
        return "没有经过所选建筑的可行路线"
    return ""


class ConvoyApp:
    DEFAULT_START = (-3, -3)
    DEFAULT_HEAD = (2, -2)
    DEFAULT_DIR = 1

    def __init__(self, root):
        self.root = root
        root.title("车队相遇位置 - 图形版")
        root.configure(bg=BG)

        self.start = self.DEFAULT_START
        self.head = self.DEFAULT_HEAD
        self.direction = self.DEFAULT_DIR

        # 计算结果缓存
        self.positions = []
        self.mandatory = []
        self.convoy = []
        self.routes = []
        self.error = None
        self.build_hint = ""
        self.selected_buildings = []
        self.selected_route = None
        self.head_vec = (0, -1)

        main = tk.Frame(root, bg=BG, padx=10, pady=10)
        main.pack(fill="both", expand=True)

        # ---------- 左侧：网格地图 ----------
        left = tk.Frame(main, bg=BG)
        left.pack(side="left", fill="y")

        canvas_w = MARGIN * 2 + (X_MAX - X_MIN + 1) * CELL
        canvas_h = MARGIN * 2 + (Y_MAX - Y_MIN + 1) * CELL
        self.canvas = tk.Canvas(
            left, width=canvas_w, height=canvas_h,
            bg=CANVAS_BG, highlightthickness=0,
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", lambda e: self.on_click(e, 1))
        self.canvas.bind("<Button-3>", lambda e: self.on_click(e, 3))
        self.canvas.bind("<Motion>", self.on_motion)

        # ---------- 右侧：控制与结果 ----------
        right = tk.Frame(main, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=(14, 0))

        click_box = tk.Frame(right, bg=PANEL, padx=10, pady=6, highlightbackground=GRID_LINE, highlightthickness=1)
        click_box.pack(fill="x")
        click_top = tk.Frame(click_box, bg=PANEL)
        click_top.pack(fill="x")
        tk.Label(click_top, text="鼠标标记", bg=PANEL, fg=FG,
                 font=("Microsoft YaHei", 10, "bold")).pack(side="left")
        tk.Button(
            click_top, text="切换左右键", command=self.toggle_buttons,
            bg=BTN_BG, fg=FG, activebackground=BTN_ACTIVE, activeforeground=FG,
            relief="flat", padx=8, pady=2, cursor="hand2",
        ).pack(side="right")
        # 左键默认标记角色，右键默认标记车头
        self.click_mode_var = tk.StringVar(value="start")
        self.click_desc_var = tk.StringVar()
        tk.Label(click_box, textvariable=self.click_desc_var, bg=PANEL, fg=FG,
                 justify="left", anchor="w").pack(fill="x", pady=(2, 0))

        dir_box = tk.Frame(right, bg=PANEL, padx=10, pady=8, highlightbackground=GRID_LINE, highlightthickness=1)
        dir_box.pack(fill="x", pady=(8, 0))
        tk.Label(dir_box, text="车队方向", bg=PANEL, fg=FG,
                 font=("Microsoft YaHei", 10, "bold")).pack(anchor="w")
        self.dir_var = tk.IntVar(value=self.DEFAULT_DIR)
        row = tk.Frame(dir_box, bg=PANEL)
        row.pack(fill="x")
        for text, val in (("顺时针", 1), ("逆时针", -1)):
            tk.Radiobutton(
                row, text=text, variable=self.dir_var, value=val,
                command=self.refresh, bg=PANEL, fg=FG, selectcolor=CANVAS_BG,
                activebackground=PANEL, activeforeground=FG, highlightthickness=0,
            ).pack(side="left", padx=(0, 12))

        build_box = tk.Frame(right, bg=PANEL, padx=10, pady=8, highlightbackground=GRID_LINE, highlightthickness=1)
        build_box.pack(fill="x", pady=(8, 0))
        tk.Label(build_box, text="希望经过的建筑（可多选）", bg=PANEL, fg=FG,
                 font=("Microsoft YaHei", 10, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        self.building_vars = {}
        for idx, group in enumerate(BUILDING_GROUPS):
            name = group["name"]
            var = tk.BooleanVar(value=name in DEFAULT_GROUPS)
            self.building_vars[name] = var
            if idx == 0:
                grid_row, grid_col, span = 1, 0, 2
            else:
                grid_row, grid_col, span = 2, idx - 1, 1
            tk.Checkbutton(
                build_box, text=group_label(group), variable=var,
                command=self.refresh, bg=PANEL, fg=FG, selectcolor=CANVAS_BG,
                activebackground=PANEL, activeforeground=FG, highlightthickness=0,
                anchor="w",
            ).grid(row=grid_row, column=grid_col, columnspan=span, sticky="w", padx=(0, 10))
        tk.Label(build_box, text="食堂/树屋只能去其中一个；取消勾选则不经过它",
                 bg=PANEL, fg=MUTED, wraplength=310, justify="left").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))

        tk.Label(
            right,
            text=("浅蓝=路线  绿色=可能相遇  橙色=必须经过  金色=建筑\n"
                  "紫圆=角色  蓝色三角=车头(尖端指向)  蓝框车=车厢\n"
                  "金线=推荐路线(经食堂/树屋)  灰线=其他路线  白线=选中路线\n"
                  "细线网络=该路线所有可能经过的范围（金=推荐 灰=其他 白=选中）"),
            bg=BG, fg=MUTED, justify="left", anchor="w", wraplength=330,
        ).pack(fill="x", pady=(8, 0))

        self.coord_var = tk.StringVar(value="")
        tk.Label(right, textvariable=self.coord_var, bg=BG, fg=MUTED,
                 anchor="w").pack(fill="x", pady=(2, 0))

        self.state_var = tk.StringVar()
        tk.Label(right, textvariable=self.state_var, bg=BG, fg=FG,
                 justify="left", anchor="w").pack(fill="x", pady=(6, 2))

        self.hint_var = tk.StringVar(value="")
        tk.Label(right, textvariable=self.hint_var, bg=BG, fg=HINT_COLOR,
                 anchor="w", justify="left", wraplength=330).pack(fill="x")

        route_box = tk.Frame(right, bg=PANEL, padx=6, pady=6, highlightbackground=GRID_LINE, highlightthickness=1)
        route_box.pack(fill="both", expand=True, pady=(8, 0))
        tk.Label(route_box, text="可选路线（点击高亮）", bg=PANEL, fg=FG,
                 font=("Microsoft YaHei", 10, "bold")).pack(anchor="w")
        route_frame = tk.Frame(route_box, bg=PANEL)
        route_frame.pack(fill="both", expand=True, pady=(4, 0))
        self.route_listbox = tk.Listbox(
            route_frame, height=4, width=38, bg=CANVAS_BG, fg=FG,
            selectbackground=BTN_ACTIVE, selectforeground="#fde047",
            highlightthickness=0, relief="flat", activestyle="none",
            font=("Microsoft YaHei", 9), exportselection=False,
        )
        route_scroll = tk.Scrollbar(
            route_frame, orient="vertical", command=self.route_listbox.yview,
            bg=BTN_BG, troughcolor=CANVAS_BG, activebackground=BTN_ACTIVE,
            highlightthickness=0, relief="flat",
        )
        self.route_listbox.configure(yscrollcommand=route_scroll.set)
        self.route_listbox.pack(side="left", fill="both", expand=True)
        route_scroll.pack(side="right", fill="y")
        self.route_listbox.bind("<<ListboxSelect>>", self.on_route_select)

        result_box = tk.Frame(right, bg=PANEL, padx=6, pady=6, highlightbackground=GRID_LINE, highlightthickness=1)
        result_box.pack(fill="both", expand=True, pady=(8, 0))
        tk.Label(result_box, text="结果", bg=PANEL, fg=FG,
                 font=("Microsoft YaHei", 10, "bold")).pack(anchor="w")
        text_frame = tk.Frame(result_box, bg=PANEL)
        text_frame.pack(fill="both", expand=True, pady=(4, 0))
        self.result_text = tk.Text(
            text_frame, width=38, height=5, wrap="word", state="disabled",
            bg=CANVAS_BG, fg=FG, insertbackground=FG, relief="flat",
            font=("Consolas", 10), padx=6, pady=6,
        )
        scroll = tk.Scrollbar(
            text_frame, orient="vertical", command=self.result_text.yview,
            bg=BTN_BG, troughcolor=CANVAS_BG, activebackground=BTN_ACTIVE,
            highlightthickness=0, relief="flat",
        )
        self.result_text.configure(yscrollcommand=scroll.set)
        self.result_text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        tk.Button(
            right, text="恢复默认", command=self.reset,
            bg=BTN_BG, fg=FG, activebackground=BTN_ACTIVE, activeforeground=FG,
            relief="flat", padx=10, pady=4, cursor="hand2",
        ).pack(anchor="e", pady=(8, 0))

        self.refresh()

    # ---------- 坐标与格子换算 ----------
    @staticmethod
    def cell_rect(x, y):
        col = x - X_MIN
        row = Y_MAX - y
        x1 = MARGIN + col * CELL
        y1 = MARGIN + row * CELL
        return x1, y1, x1 + CELL, y1 + CELL

    @classmethod
    def cell_center(cls, x, y):
        x1, y1, x2, y2 = cls.cell_rect(x, y)
        return (x1 + x2) / 2, (y1 + y2) / 2

    @staticmethod
    def point_to_cell(px, py):
        col = int((px - MARGIN) // CELL)
        row = int((py - MARGIN) // CELL)
        if 0 <= col <= X_MAX - X_MIN and 0 <= row <= Y_MAX - Y_MIN:
            return X_MIN + col, Y_MAX - row
        return None

    # ---------- 交互 ----------
    def role_for_button(self, button):
        """左键/右键各自对应的角色，可通过切换改变。"""
        left_role = self.click_mode_var.get()
        right_role = "head" if left_role == "start" else "start"
        return left_role if button == 1 else right_role

    def toggle_buttons(self):
        self.click_mode_var.set("head" if self.click_mode_var.get() == "start" else "start")
        self.update_click_desc()
        self.hint_var.set("")

    def update_click_desc(self):
        left = "角色起点" if self.click_mode_var.get() == "start" else "车队车头"
        right = "车队车头" if self.click_mode_var.get() == "start" else "角色起点"
        self.click_desc_var.set(f"左键：{left}    |    右键：{right}")

    def on_click(self, event, button):
        cell = self.point_to_cell(event.x, event.y)
        if cell is None:
            return
        role = self.role_for_button(button)
        if role == "start":
            self.start = cell
        else:
            if cell not in ROUTE:
                btn_name = "左键" if button == 1 else "右键"
                self.hint_var.set(f"{btn_name}：车头必须在浅蓝色路线格子上")
                return
            self.head = cell
        self.refresh()

    def on_motion(self, event):
        cell = self.point_to_cell(event.x, event.y)
        if cell is None:
            self.coord_var.set("")
            return
        parts = [f"光标位置: ({cell[0]}, {cell[1]})", "路线" if cell in ROUTE else "非路线"]
        name = BUILDING_BY_CELL.get(cell)
        if name:
            parts.append(f"建筑: {name}")
        elif cell in FRAMED_CELLS:
            parts.append("黄框标记")
        self.coord_var.set("  ".join(parts))

    def on_route_select(self, event=None):
        sel = self.route_listbox.curselection()
        if sel and sel[0] < len(self.routes):
            self.selected_route = sel[0]
        else:
            self.selected_route = None
        self.draw()

    def reset(self):
        self.start = self.DEFAULT_START
        self.head = self.DEFAULT_HEAD
        self.dir_var.set(self.DEFAULT_DIR)
        self.click_mode_var.set("start")
        for name, var in self.building_vars.items():
            var.set(name in DEFAULT_GROUPS)
        self.refresh()

    # ---------- 计算 ----------
    def refresh(self):
        self.direction = self.dir_var.get()
        self.hint_var.set("")
        self.update_click_desc()
        self.compute()
        self.fill_route_listbox()
        if self.build_hint:
            self.hint_var.set(self.build_hint)
        self.draw()

    def compute(self):
        self.positions = []
        self.mandatory = []
        self.convoy = []
        self.routes = []
        self.error = None
        self.build_hint = ""
        self.selected_route = None
        self.head_vec = (0, -1)

        if self.head in ROUTE:
            self.convoy = convoy_cells(self.head, self.direction)
            self.head_vec = self.head_vector()
            try:
                self.positions = solve(self.head, self.direction, self.start)
                self.mandatory = mandatory_points(self.positions, self.start)
            except ValueError as exc:
                self.error = str(exc)
        else:
            self.error = "车头不在路线上"

        self.selected_buildings = [
            g["name"] for g in BUILDING_GROUPS if self.building_vars[g["name"]].get()
        ]
        if not self.error and self.positions:
            self.routes = build_route_options(self.start, self.positions, self.selected_buildings)
        if not self.error:
            self.build_hint = selection_hint(self.selected_buildings, self.routes)

    def fill_route_listbox(self):
        self.route_listbox.delete(0, "end")
        if self.routes:
            for opt in self.routes:
                self.route_listbox.insert("end", route_label(opt))
        else:
            self.route_listbox.insert("end", "（暂无符合条件的路线）")
        self.route_listbox.selection_clear(0, "end")
        self.selected_route = None

    # ---------- 绘制 ----------
    def head_vector(self):
        """车头在画布上的前进方向单位向量（画布 y 轴向下）。"""
        loop = build_loop()
        n = len(loop)
        h0 = loop.index(self.head)
        sign = 1 if self.direction == 1 else -1
        nx, ny = loop[(h0 + sign) % n]
        hx, hy = self.head
        dx, dy = nx - hx, ny - hy
        length = (dx * dx + dy * dy) ** 0.5 or 1.0
        return dx / length, -dy / length

    def draw_route(self, c, path, color, width):
        coords = []
        for x, y in path:
            cx, cy = self.cell_center(x, y)
            coords.extend((cx, cy))
        if len(path) >= 2:
            c.create_line(*coords, fill=color, width=width,
                          capstyle="round", joinstyle="round")
        else:
            cx, cy = self.cell_center(*path[0])
            r = 9
            c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=color, width=width)

    def draw_range(self, c, cells, color, width):
        """把范围内相邻的可达格子用和路径相同的线连接。"""
        for x, y in cells:
            cx, cy = self.cell_center(x, y)
            for dx in (-1, 0, 1):
                nxt = (x + dx, y + 1)
                if nxt in cells:
                    nx, ny = self.cell_center(*nxt)
                    c.create_line(cx, cy, nx, ny, fill=color, width=width)

    def draw(self):
        c = self.canvas
        c.delete("all")

        # 底层：网格与路线
        for y in range(Y_MAX, Y_MIN - 1, -1):
            for x in range(X_MIN, X_MAX + 1):
                x1, y1, x2, y2 = self.cell_rect(x, y)
                fill = ROUTE_FILL if (x, y) in ROUTE else PLAIN_FILL
                c.create_rectangle(x1, y1, x2, y2, fill=fill, outline=GRID_LINE)

        # 坐标刻度
        grid_bottom = MARGIN + (Y_MAX - Y_MIN + 1) * CELL
        for x in range(X_MIN, X_MAX + 1):
            cx, _ = self.cell_center(x, Y_MIN)
            c.create_text(cx, grid_bottom + 12, text=str(x), fill=MUTED, font=("Consolas", 9))
        for y in range(Y_MIN, Y_MAX + 1):
            _, cy = self.cell_center(X_MIN, y)
            c.create_text(MARGIN - 14, cy, text=str(y), fill=MUTED, font=("Consolas", 9))

        # 结果填色
        for points, fill in ((self.positions, POSSIBLE_FILL), (self.mandatory, MANDATORY_FILL)):
            for x, y in points:
                x1, y1, x2, y2 = self.cell_rect(x, y)
                c.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y2 - 1, fill=fill, outline=GRID_LINE)

        # 路线范围（细线网络）：普通 → 推荐 → 选中（最上层）
        for idx, opt in enumerate(self.routes):
            if idx == self.selected_route:
                continue
            if opt["recommended"]:
                self.draw_range(c, opt["range"], ROUTE_RECOMMENDED_COLOR, 1)
            else:
                self.draw_range(c, opt["range"], ROUTE_RANGE_NORMAL_COLOR, 1)
        if self.selected_route is not None and 0 <= self.selected_route < len(self.routes):
            self.draw_range(c, self.routes[self.selected_route]["range"],
                            ROUTE_SELECTED_COLOR, 2)

        # 路线连线：普通 → 推荐 → 选中（最上层）
        for idx, opt in enumerate(self.routes):
            if idx == self.selected_route:
                continue
            if opt["recommended"]:
                self.draw_route(c, opt["path"], ROUTE_RECOMMENDED_COLOR, 3)
            else:
                self.draw_route(c, opt["path"], ROUTE_NORMAL_COLOR, 2)
        if self.selected_route is not None and 0 <= self.selected_route < len(self.routes):
            self.draw_route(c, self.routes[self.selected_route]["path"],
                            ROUTE_SELECTED_COLOR, 4)

        # 建筑地标
        for name, (bx, by) in BUILDINGS:
            x1, y1, x2, y2 = self.cell_rect(bx, by)
            c.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y2 - 1,
                               fill=BUILDING_FILL, outline=BUILDING_OUTLINE, width=2)
            cx, cy = self.cell_center(bx, by)
            c.create_text(cx, cy, text=name, fill=BUILDING_TEXT,
                          font=("Microsoft YaHei", 8, "bold"))

        # 黄框标识点（无名称）
        for bx, by in FRAMED_CELLS:
            x1, y1, x2, y2 = self.cell_rect(bx, by)
            c.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y2 - 1,
                               fill=BUILDING_FILL, outline=BUILDING_OUTLINE, width=2)

        # 结果文字（左上角，带底色遮住下方连线）
        for points, text, fill, color in (
            (self.positions, "遇", POSSIBLE_FILL, POSSIBLE_TEXT),
            (self.mandatory, "必", MANDATORY_FILL, MANDATORY_TEXT),
        ):
            for x, y in points:
                x1, y1, _, _ = self.cell_rect(x, y)
                c.create_rectangle(x1 + 2, y1 + 2, x1 + 15, y1 + 14, fill=fill, outline=fill)
                c.create_text(x1 + 8, y1 + 8, text=text, fill=color,
                              font=("Microsoft YaHei", 8, "bold"))

        # 车厢：两节（内框 + 角标）
        if self.convoy:
            for x, y in self.convoy[1:]:
                x1, y1, x2, y2 = self.cell_rect(x, y)
                inset = 5
                c.create_rectangle(x1 + inset, y1 + inset, x2 - inset, y2 - inset,
                                   outline=CAR_COLOR, width=2)
                c.create_text(x2 - inset - 1, y2 - inset - 1, text="车", fill=CAR_COLOR,
                              anchor="se", font=("Microsoft YaHei", 8, "bold"))

        # 车头：三角形，尖端指向车队前进方向
        if self.head in ROUTE:
            cx, cy = self.cell_center(*self.head)
            vx, vy = self.head_vec
            px, py = -vy, vx
            tip_len = CELL * 0.32
            back_len = CELL * 0.24
            half_w = CELL * 0.24
            tip = (cx + vx * tip_len, cy + vy * tip_len)
            base_cx, base_cy = cx - vx * back_len, cy - vy * back_len
            left = (base_cx + px * half_w, base_cy + py * half_w)
            right = (base_cx - px * half_w, base_cy - py * half_w)
            c.create_polygon(*tip, *left, *right,
                             fill=HEAD_COLOR, outline="#dbeafe", width=1)

        # 角色：紫色圆形
        cx, cy = self.cell_center(*self.start)
        r = CELL * 0.28
        c.create_oval(cx - r, cy - r, cx + r, cy + r,
                      fill=START_COLOR, outline="#f5d0fe", width=2)
        c.create_text(cx, cy, text="角", fill="#1e1b4b",
                      font=("Microsoft YaHei", 9, "bold"))

        # 右侧状态与结果文本
        state = (
            f"角色起点: ({self.start[0]}, {self.start[1]})\n"
            f"车头: ({self.head[0]}, {self.head[1]})    "
            f"方向: {'顺时针' if self.direction == 1 else '逆时针'}"
        )
        if self.convoy:
            state += "\n车队位置: " + "  ".join(f"({x}, {y})" for x, y in self.convoy)
        self.state_var.set(state)

        if self.error:
            body = f"错误: {self.error}"
        elif not self.positions:
            body = "没有可能的相遇位置"
        else:
            lines = [f"可能的相遇位置共 {len(self.positions)} 个:", format_points(self.positions)]
            if self.mandatory:
                lines += ["", f"必须经过的点共 {len(self.mandatory)} 个:", format_points(self.mandatory)]
            else:
                lines += ["", "没有必须经过的点"]
            body = "\n".join(lines)

        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", body)
        self.result_text.configure(state="disabled")


def main():
    root = tk.Tk()
    root.withdraw()
    root.configure(bg=BG)
    ConvoyApp(root)
    root.update_idletasks()
    root.deiconify()
    root.mainloop()


if __name__ == "__main__":
    main()
