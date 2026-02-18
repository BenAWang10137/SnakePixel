import random

from constants import CELL_SIZE, COLORS, UI_BIG_FONT, UI_FONT, UI_PANEL_HEIGHT


class PixelRenderer:
    def __init__(self, canvas, width_cells, height_cells):
        self.canvas = canvas
        self.width_cells = width_cells
        self.height_cells = height_cells
        self.width_px = width_cells * CELL_SIZE
        self.height_px = height_cells * CELL_SIZE
        self.base_width_px = self.width_px
        self.base_height_px = self.height_px
        self.viewport_width = self.base_width_px
        self.viewport_height = self.base_height_px
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.stars = self._build_stars(90)

    def set_viewport(self, width, height):
        self.viewport_width = max(1, int(width))
        self.viewport_height = max(1, int(height))

        scale_x = self.viewport_width / self.base_width_px
        scale_y = self.viewport_height / self.base_height_px
        self.scale = min(scale_x, scale_y)

        draw_width = int(self.base_width_px * self.scale)
        draw_height = int(self.base_height_px * self.scale)
        self.offset_x = (self.viewport_width - draw_width) // 2
        self.offset_y = (self.viewport_height - draw_height) // 2

    def _apply_view_transform(self):
        if self.scale != 1.0:
            self.canvas.scale("all", 0, 0, self.scale, self.scale)
        if self.offset_x or self.offset_y:
            self.canvas.move("all", self.offset_x, self.offset_y)

    def screen_to_world(self, screen_x, screen_y):
        if self.scale <= 0:
            return float(screen_x), float(screen_y)
        world_x = (screen_x - self.offset_x) / self.scale
        world_y = (screen_y - self.offset_y) / self.scale
        return world_x, world_y

    def _build_stars(self, count):
        stars = []
        for _ in range(count):
            stars.append(
                (
                    random.randint(0, self.width_px - 2),
                    random.randint(UI_PANEL_HEIGHT + 4, self.height_px // 2),
                    random.choice([1, 1, 2]),
                )
            )
        return stars

    def draw_scene(self, game):
        self.canvas.delete("all")
        self._draw_background()
        game.click_controls = []
        game.click_actions = []
        self._draw_walls(game.walls)
        self._draw_foods(game.foods)
        self._draw_items(game.items)
        self._draw_snake(
            game.p1_snake,
            COLORS["p1_head"],
            COLORS["p1_body"],
            game.p1_direction,
            eye_style=game.player_eye_style("P1"),
        )
        self._draw_snake(
            game.p2_snake,
            COLORS["p2_head"],
            COLORS["p2_body"],
            game.p2_direction,
            eye_style=game.player_eye_style("P2"),
        )
        self._draw_crash_markers(game)
        self._draw_hud(game)
        self._draw_quick_action_buttons(game)
        self._draw_touch_controls(game)

        if game.effect_text:
            self.canvas.create_text(
                self.width_px // 2,
                UI_PANEL_HEIGHT - 12,
                anchor="n",
                fill=COLORS["effect"],
                text=game.effect_text,
                font=UI_FONT,
            )

        if game.game_over:
            if getattr(game, "return_to_title_on_enter", False):
                hint = "按回车返回标题页"
            elif getattr(game, "pending_next_level", False):
                hint = "按回车进入下一关"
            else:
                hint = "按 R 重新开始"
            self.canvas.create_text(
                self.width_px // 2,
                self.height_px // 2,
                fill="white",
                text=f"游戏结束\n{game.end_reason}\n{hint}",
                font=UI_BIG_FONT,
            )

            button_y = self.height_px - 74
            if getattr(game, "return_to_title_on_enter", False):
                self._draw_action_button(game, self.width_px // 2 - 85, button_y, self.width_px // 2 + 85, button_y + 34, "返回标题页", "to_title")
            elif getattr(game, "pending_next_level", False):
                self._draw_action_button(game, self.width_px // 2 - 160, button_y, self.width_px // 2 - 10, button_y + 34, "进入下一关", "next_step")
                self._draw_action_button(game, self.width_px // 2 + 10, button_y, self.width_px // 2 + 160, button_y + 34, "返回标题页", "to_title")
            else:
                self._draw_action_button(game, self.width_px // 2 - 160, button_y, self.width_px // 2 - 10, button_y + 34, "重新开始", "restart_now")
                self._draw_action_button(game, self.width_px // 2 + 10, button_y, self.width_px // 2 + 160, button_y + 34, "返回标题页", "to_title")
        self._apply_view_transform()

    def draw_title_screen(self, game):
        self.canvas.delete("all")
        self._draw_background()
        game.click_controls = []
        game.click_actions = []

        title = "像素贪吃蛇竞技场"
        self.canvas.create_text(
            self.width_px // 2,
            120,
            fill="#ffe38a",
            text=title,
            font=("Terminal", 24, "bold"),
        )

        self._draw_title_snake_icon(self.width_px // 2 - 150, 200, COLORS["p1_head"], COLORS["p1_body"])
        self._draw_title_snake_icon(self.width_px // 2 + 70, 200, COLORS["p2_head"], COLORS["p2_body"])

        icon_y = 11
        icon_slots = ["food", "speed", "shield", "bonus", "freeze", "steal"]
        start_x = self.width_cells // 2 - 11
        for index, icon_type in enumerate(icon_slots):
            icon_x = start_x + index * 4
            if icon_type == "food":
                self.draw_food(icon_x, icon_y)
            else:
                self.draw_item({"type": icon_type, "pos": (icon_x, icon_y)})

        lines = [
            "玩家1：方向键",
            f"玩家2模式：{'电脑' if game.p2_mode == 'cpu' else '玩家'}（按 T/TAB 切换）",
            f"起始速度档位：{game.start_speed_level}/10（1-9，0=10）",
            "玩家2操作：WASD（仅玩家模式）",
            "P：暂停  |  H：帮助  |  R：重开  |  Q：结束",
            "按回车开始游戏",
        ]

        y = 314
        for text in lines:
            self.canvas.create_text(
                self.width_px // 2,
                y,
                fill="#edf2ff",
                text=text,
                font=UI_FONT,
            )
            y += 30

        button_y = 486
        self._draw_action_button(game, self.width_px // 2 - 170, button_y, self.width_px // 2 - 20, button_y + 32, "开始游戏", "start_game")
        self._draw_action_button(game, self.width_px // 2 + 20, button_y, self.width_px // 2 + 170, button_y + 32, "切换玩家2模式", "toggle_p2_mode")
        speed_y = button_y + 40
        self._draw_action_button(game, self.width_px // 2 - 90, speed_y, self.width_px // 2 - 18, speed_y + 28, "速度 -", "speed_delta", -1)
        self._draw_action_button(game, self.width_px // 2 + 18, speed_y, self.width_px // 2 + 90, speed_y + 28, "速度 +", "speed_delta", 1)

        self.canvas.create_text(
            self.width_px // 2,
            self.height_px - 48,
            fill="#c6d4ff",
            text="作者：Lele（陈童乐）和 Ben",
            font=UI_FONT,
        )

        self.canvas.create_text(
            self.width_px - 14,
            self.height_px - 10,
            anchor="se",
            fill="#7f93c8",
            text="测试版 1.1.0",
            font=UI_FONT,
        )
        self._apply_view_transform()

    def draw_pause_overlay(self, game):
        self.canvas.create_rectangle(
            0,
            0,
            self.width_px,
            self.height_px,
            fill="#000000",
            stipple="gray50",
            outline="",
        )
        self.canvas.create_rectangle(
            self.width_px // 2 - 240,
            self.height_px // 2 - 120,
            self.width_px // 2 + 240,
            self.height_px // 2 + 120,
            fill="#121828",
            outline="#4d5f8f",
            width=3,
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 - 55,
            fill="#ffe38a",
            text="游戏已暂停",
            font=("Terminal", 26, "bold"),
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 - 5,
            fill="#edf2ff",
            text=f"第 {game.level} 关  |  玩家1 {game.level_scores['P1']} : {game.level_scores['P2']} 玩家2",
            font=UI_FONT,
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 + 35,
            fill="#9fb5ff",
            text=getattr(game, "pause_confirm_hint", "") or "按 P 继续  |  按 Q 返回标题页  |  按 R 重新开始",
            font=UI_FONT,
        )

        button_y = self.height_px // 2 + 62
        self._draw_action_button(game, self.width_px // 2 - 250, button_y, self.width_px // 2 - 130, button_y + 32, "继续游戏", "pause_resume")
        self._draw_action_button(game, self.width_px // 2 - 120, button_y, self.width_px // 2, button_y + 32, "帮助", "pause_help")
        self._draw_action_button(game, self.width_px // 2 + 10, button_y, self.width_px // 2 + 130, button_y + 32, "返回标题", "pause_title")
        self._draw_action_button(game, self.width_px // 2 + 140, button_y, self.width_px // 2 + 250, button_y + 32, "重新开始", "pause_restart")
        self._apply_view_transform()

    def draw_countdown_overlay(self, game):
        self.canvas.create_rectangle(
            0,
            0,
            self.width_px,
            self.height_px,
            fill="#000000",
            stipple="gray50",
            outline="",
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 - 30,
            fill="#ffe38a",
            text="准备",
            font=("Terminal", 24, "bold"),
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 + 25,
            fill="#edf2ff",
            text=str(game.countdown_value),
            font=("Terminal", 34, "bold"),
        )
        self._apply_view_transform()

    def draw_help_overlay(self, game):
        self.canvas.create_rectangle(
            0,
            0,
            self.width_px,
            self.height_px,
            fill="#000000",
            stipple="gray50",
            outline="",
        )
        self.canvas.create_rectangle(
            self.width_px // 2 - 330,
            self.height_px // 2 - 195,
            self.width_px // 2 + 330,
            self.height_px // 2 + 195,
            fill="#121828",
            outline="#4d5f8f",
            width=3,
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 - 156,
            fill="#ffe38a",
            text="帮助",
            font=("Terminal", 24, "bold"),
        )

        lines = [
            "苹果：+1 分",
            "蓝色闪电：短时加速",
            "蓝色护盾：抵挡一次碰撞",
            "紫色宝石：+2 分",
            "冰霜星：冻结对手",
            "金色利爪：偷取积分",
        ]
        for index, line in enumerate(lines):
            self.canvas.create_text(
                self.width_px // 2,
                self.height_px // 2 - 106 + index * 32,
                fill="#edf2ff",
                text=line,
                font=UI_FONT,
            )

        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 + 146,
            fill="#9fb5ff",
            text="按 H 或 P 继续游戏",
            font=UI_FONT,
        )
        self._draw_action_button(
            game,
            self.width_px // 2 - 85,
            self.height_px // 2 + 162,
            self.width_px // 2 + 85,
            self.height_px // 2 + 194,
            "关闭帮助",
            "close_help",
        )
        self._apply_view_transform()

    def draw_level_intro_overlay(self, game):
        self.canvas.create_rectangle(
            0,
            0,
            self.width_px,
            self.height_px,
            fill="#000000",
            stipple="gray50",
            outline="",
        )
        self.canvas.create_rectangle(
            self.width_px // 2 - 340,
            self.height_px // 2 - 180,
            self.width_px // 2 + 340,
            self.height_px // 2 + 180,
            fill="#121828",
            outline="#4d5f8f",
            width=3,
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 - 140,
            fill="#ffe38a",
            text=f"第 {game.level} 关 快速说明",
            font=("Terminal", 22, "bold"),
        )

        for index, line in enumerate(getattr(game, "level_intro_lines", [])):
            self.canvas.create_text(
                self.width_px // 2,
                self.height_px // 2 - 78 + index * 34,
                fill="#edf2ff",
                text=line,
                font=UI_FONT,
            )

        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 + 132,
            fill="#9fb5ff",
            text="按回车开始倒计时",
            font=UI_FONT,
        )
        self._draw_action_button(
            game,
            self.width_px // 2 - 120,
            self.height_px // 2 + 156,
            self.width_px // 2 + 120,
            self.height_px // 2 + 190,
            "开始倒计时",
            "intro_continue",
        )
        self._apply_view_transform()

    def _draw_action_button(self, game, x1, y1, x2, y2, label, action, value=None):
        self.canvas.create_rectangle(
            x1,
            y1,
            x2,
            y2,
            fill="#182849",
            stipple="gray50",
            outline="#8fa5d8",
            width=2,
        )
        self.canvas.create_text(
            (x1 + x2) // 2,
            (y1 + y2) // 2,
            fill="#edf2ff",
            text=label,
            font=UI_FONT,
        )
        game.click_actions.append({"x1": x1, "y1": y1, "x2": x2, "y2": y2, "action": action, "value": value})

    def _draw_title_snake_icon(self, start_x, start_y, head_color, body_color):
        block = 16
        body = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (3, 2), (4, 2)]
        for idx, (bx, by) in enumerate(body):
            color = head_color if idx == len(body) - 1 else body_color
            self.canvas.create_rectangle(
                start_x + bx * block,
                start_y + by * block,
                start_x + (bx + 1) * block,
                start_y + (by + 1) * block,
                fill=color,
                outline="#101322",
            )

    def _draw_background(self):
        band_count = 24
        for i in range(band_count):
            ratio = i / (band_count - 1)
            r = int(28 + (11 - 28) * ratio)
            g = int(42 + (15 - 42) * ratio)
            b = int(74 + (30 - 74) * ratio)
            color = f"#{r:02x}{g:02x}{b:02x}"
            y1 = UI_PANEL_HEIGHT + int((self.height_px - UI_PANEL_HEIGHT) * i / band_count)
            y2 = UI_PANEL_HEIGHT + int((self.height_px - UI_PANEL_HEIGHT) * (i + 1) / band_count)
            self.canvas.create_rectangle(0, y1, self.width_px, y2, fill=color, outline="")

        self.canvas.create_rectangle(0, 0, self.width_px, UI_PANEL_HEIGHT, fill=COLORS["panel_bg"], outline=COLORS["panel_border"], width=2)

        self._draw_stars()
        self._draw_mountains()
        self._draw_ground_grid()

    def _draw_stars(self):
        for x, y, size in self.stars:
            self.canvas.create_rectangle(x, y, x + size, y + size, fill="#dfe8ff", outline="")

    def _draw_mountains(self):
        self._draw_mountain_layer(COLORS["mountain_far"], 160, 12)
        self._draw_mountain_layer(COLORS["mountain_mid"], 120, 10)
        self._draw_mountain_layer(COLORS["mountain_near"], 90, 8)

    def _draw_mountain_layer(self, color, peak_height, stride_cells):
        points = [0, self.height_px]
        x = 0
        step = stride_cells * CELL_SIZE
        while x <= self.width_px + step:
            points.extend([x, self.height_px - peak_height])
            x += step // 2
            points.extend([x, self.height_px])
            x += step // 2
        self.canvas.create_polygon(points, fill=color, outline="")

    def _draw_ground_grid(self):
        grid_color = "#1e2a47"
        for x in range(0, self.width_px + 1, CELL_SIZE):
            self.canvas.create_line(x, UI_PANEL_HEIGHT, x, self.height_px, fill=grid_color)
        for y in range(UI_PANEL_HEIGHT, self.height_px + 1, CELL_SIZE):
            self.canvas.create_line(0, y, self.width_px, y, fill=grid_color)

    def _draw_walls(self, walls):
        for x, y in walls:
            self.draw_cell(x, y, COLORS["wall"])

    def _draw_foods(self, foods):
        for x, y in foods:
            self.draw_food(x, y)

    def _draw_items(self, items):
        for item in items:
            self.draw_item(item)

    def _draw_snake(self, snake, head_color, body_color, direction, eye_style="normal"):
        if not snake:
            return

        for index, (x, y) in enumerate(snake):
            if index == 0:
                self.draw_cell(x, y, head_color)
                self._draw_head_features(x, y, direction, eye_style=eye_style)
            elif index == len(snake) - 1 and len(snake) > 1:
                self.draw_cell(x, y, body_color)
                self._draw_tail(snake, index, body_color)
            else:
                self.draw_cell(x, y, body_color)

    def _draw_head_features(self, x, y, direction, eye_style="normal"):
        x1 = x * CELL_SIZE
        y1 = y * CELL_SIZE
        eye = max(2, CELL_SIZE // 7)

        if direction == (1, 0):
            eyes = [(x1 + CELL_SIZE - 7, y1 + 6), (x1 + CELL_SIZE - 7, y1 + CELL_SIZE - 8)]
            mouth = (x1 + CELL_SIZE - 3, y1 + CELL_SIZE // 2, x1 + CELL_SIZE - 1, y1 + CELL_SIZE // 2)
        elif direction == (-1, 0):
            eyes = [(x1 + 5, y1 + 6), (x1 + 5, y1 + CELL_SIZE - 8)]
            mouth = (x1 + 1, y1 + CELL_SIZE // 2, x1 + 3, y1 + CELL_SIZE // 2)
        elif direction == (0, -1):
            eyes = [(x1 + 6, y1 + 5), (x1 + CELL_SIZE - 8, y1 + 5)]
            mouth = (x1 + CELL_SIZE // 2, y1 + 1, x1 + CELL_SIZE // 2, y1 + 3)
        else:
            eyes = [(x1 + 6, y1 + CELL_SIZE - 7), (x1 + CELL_SIZE - 8, y1 + CELL_SIZE - 7)]
            mouth = (x1 + CELL_SIZE // 2, y1 + CELL_SIZE - 3, x1 + CELL_SIZE // 2, y1 + CELL_SIZE - 1)

        if eye_style == "x":
            self._draw_x_eyes(eyes, eye)
            return

        for ex, ey in eyes:
            self.canvas.create_oval(ex, ey, ex + eye, ey + eye, fill="black", outline="")
        self.canvas.create_line(*mouth, fill="black", width=2)

    def _draw_x_eyes(self, eyes, eye_size):
        line_len = eye_size + 2
        for ex, ey in eyes:
            cx = ex + eye_size // 2
            cy = ey + eye_size // 2
            self.canvas.create_line(
                cx - line_len // 2,
                cy - line_len // 2,
                cx + line_len // 2,
                cy + line_len // 2,
                fill="black",
                width=2,
            )
            self.canvas.create_line(
                cx - line_len // 2,
                cy + line_len // 2,
                cx + line_len // 2,
                cy - line_len // 2,
                fill="black",
                width=2,
            )

    def _draw_crash_markers(self, game):
        for marker in game.get_crash_markers():
            pos = marker.get("pos")
            if pos is None:
                continue
            x, y = pos
            color = COLORS["p1_head"] if marker.get("player") == "P1" else COLORS["p2_head"]
            self.draw_cell(x, y, color)
            self._draw_head_features(x, y, (1, 0), eye_style="x")

    def _draw_tail(self, snake, tail_index, color):
        tail_x, tail_y = snake[tail_index]
        prev_x, prev_y = snake[tail_index - 1]

        dx = tail_x - prev_x
        dy = tail_y - prev_y

        x1 = tail_x * CELL_SIZE
        y1 = tail_y * CELL_SIZE
        cx = x1 + CELL_SIZE // 2
        cy = y1 + CELL_SIZE // 2

        if dx == 1:
            points = [x1 + CELL_SIZE, cy, x1 + CELL_SIZE // 2, y1 + 4, x1 + CELL_SIZE // 2, y1 + CELL_SIZE - 4]
        elif dx == -1:
            points = [x1, cy, x1 + CELL_SIZE // 2, y1 + 4, x1 + CELL_SIZE // 2, y1 + CELL_SIZE - 4]
        elif dy == 1:
            points = [cx, y1 + CELL_SIZE, x1 + 4, y1 + CELL_SIZE // 2, x1 + CELL_SIZE - 4, y1 + CELL_SIZE // 2]
        else:
            points = [cx, y1, x1 + 4, y1 + CELL_SIZE // 2, x1 + CELL_SIZE - 4, y1 + CELL_SIZE // 2]

        self.canvas.create_polygon(points, fill=color, outline="")

    def _draw_hud(self, game):
        p1_boost = game.speed_boost["P1"] // 5
        p2_boost = game.speed_boost["P2"] // 5
        p2_label = "电脑" if game.p2_mode == "cpu" else "WASD"
        hud_text = (
            f"关卡 {game.level}/{game.level_count}  目标 {game.level_target_score}  苹果 {len(game.foods)}  速度 {game.current_speed_ms}毫秒\n"
            f"玩家1(方向键) 本关:{game.level_scores['P1']} 总分:{game.total_scores['P1']} 胜场:{game.level_wins['P1']} 护盾:{game.shields['P1']} 加速:{p1_boost}秒\n"
            f"玩家2({p2_label}) 本关:{game.level_scores['P2']} 总分:{game.total_scores['P2']} 胜场:{game.level_wins['P2']} 护盾:{game.shields['P2']} 加速:{p2_boost}秒"
        )

        self.canvas.create_text(
            8,
            8,
            anchor="nw",
            fill=COLORS["panel_text"],
            text=hud_text,
            font=UI_FONT,
            width=self.width_px - 210,
            justify="left",
        )

    def _draw_quick_action_buttons(self, game):
        y1 = 10
        y2 = 38
        help_x1 = self.width_px - 180
        help_x2 = self.width_px - 96
        pause_x1 = self.width_px - 90
        pause_x2 = self.width_px - 10

        self._draw_action_button(game, help_x1, y1, help_x2, y2, "帮助", "help_toggle")
        self._draw_action_button(game, pause_x1, y1, pause_x2, y2, "暂停", "pause_toggle")

    def _draw_touch_controls(self, game):
        button_size = 44
        gap = 10
        pad_width = button_size * 3 + gap * 2
        pad_height = button_size * 3 + gap * 2
        pad_top = self.height_px - pad_height - 22

        left_x = 22
        right_x = self.width_px - pad_width - 22

        self._draw_control_pad(
            game,
            left_x,
            pad_top,
            player="P1",
            labels={"up": "↑", "left": "←", "down": "↓", "right": "→"},
            title="玩家1 点击方向",
        )
        self._draw_control_pad(
            game,
            right_x,
            pad_top,
            player="P2",
            labels={"up": "W", "left": "A", "down": "S", "right": "D"},
            title="玩家2 点击方向",
        )

    def _draw_control_pad(self, game, base_x, base_y, player, labels, title):
        button_size = 44
        gap = 10
        center_x = base_x + button_size + gap
        center_y = base_y + button_size + gap

        positions = {
            "up": (center_x, base_y, (0, -1)),
            "left": (base_x, center_y, (-1, 0)),
            "down": (center_x, center_y + button_size + gap, (0, 1)),
            "right": (center_x + button_size + gap, center_y, (1, 0)),
        }

        self.canvas.create_text(
            center_x + button_size // 2,
            base_y - 12,
            fill="#c8d7ff",
            text=title,
            font=UI_FONT,
        )

        for key, (x, y, direction) in positions.items():
            highlighted = game.is_virtual_control_highlighted(player, direction)
            self.canvas.create_rectangle(
                x,
                y,
                x + button_size,
                y + button_size,
                fill="#3a568f" if highlighted else "#1b2a4a",
                stipple="" if highlighted else "gray50",
                outline="#d7e3ff" if highlighted else "#7f95cf",
                width=2,
            )
            self.canvas.create_text(
                x + button_size // 2,
                y + button_size // 2,
                fill="#ffffff" if highlighted else "#edf2ff",
                text=labels[key],
                font=UI_FONT,
            )

            game.click_controls.append(
                {
                    "x1": x,
                    "y1": y,
                    "x2": x + button_size,
                    "y2": y + button_size,
                    "player": player,
                    "direction": direction,
                }
            )

    def draw_cell(self, x, y, color):
        x1 = x * CELL_SIZE
        y1 = y * CELL_SIZE
        x2 = x1 + CELL_SIZE
        y2 = y1 + CELL_SIZE
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#101322")

    def draw_food(self, x, y):
        x1 = x * CELL_SIZE
        y1 = y * CELL_SIZE
        p = CELL_SIZE // 6

        apple_pixels = [
            (1, 1), (2, 1), (3, 1),
            (0, 2), (1, 2), (2, 2), (3, 2), (4, 2),
            (0, 3), (1, 3), (2, 3), (3, 3), (4, 3),
            (1, 4), (2, 4), (3, 4),
        ]

        for px, py in apple_pixels:
            self.canvas.create_rectangle(
                x1 + px * p,
                y1 + py * p,
                x1 + (px + 1) * p,
                y1 + (py + 1) * p,
                fill="#f04141",
                outline="",
            )

        self.canvas.create_rectangle(x1 + 2 * p, y1, x1 + 3 * p, y1 + p, fill="#7a4a26", outline="")
        self.canvas.create_rectangle(x1 + 3 * p, y1, x1 + 4 * p, y1 + p, fill="#41aa5d", outline="")

    def draw_item(self, item):
        x, y = item["pos"]
        x1 = x * CELL_SIZE
        y1 = y * CELL_SIZE
        p = CELL_SIZE // 6

        if item["type"] == "speed":
            pixels = [(3, 0), (2, 1), (3, 1), (2, 2), (3, 2), (1, 3), (2, 3), (2, 4), (1, 5)]
            color = "#00d7ff"
        elif item["type"] == "shield":
            pixels = [
                (1, 1), (2, 1), (3, 1), (4, 1),
                (1, 2), (4, 2),
                (1, 3), (4, 3),
                (1, 4), (4, 4),
                (2, 5), (3, 5),
            ]
            color = "#4da3ff"
        elif item["type"] == "freeze":
            pixels = [
                (2, 0), (3, 0),
                (1, 1), (2, 1), (3, 1), (4, 1),
                (0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (5, 2),
                (1, 3), (2, 3), (3, 3), (4, 3),
                (2, 4), (3, 4),
                (2, 5), (3, 5),
            ]
            color = "#8ce9ff"
        elif item["type"] == "steal":
            pixels = [
                (1, 1), (2, 1), (3, 1),
                (1, 2), (4, 2),
                (1, 3), (2, 3), (4, 3),
                (1, 4), (3, 4), (4, 4),
                (2, 5), (3, 5),
            ]
            color = "#ffcf5a"
        else:
            pixels = [(2, 1), (1, 2), (2, 2), (3, 2), (2, 3), (1, 4), (2, 4), (3, 4), (2, 5)]
            color = "#c86cff"

        for px, py in pixels:
            self.canvas.create_rectangle(
                x1 + px * p,
                y1 + py * p,
                x1 + (px + 1) * p,
                y1 + (py + 1) * p,
                fill=color,
                outline="",
            )
