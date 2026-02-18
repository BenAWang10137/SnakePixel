import random
import time
from collections import deque

from audio_engine import AudioEngine
from constants import (
    CELL_SIZE,
    EFFECT_TEXT_TICKS,
    FOOD_COUNT,
    GRID_HEIGHT,
    GRID_WIDTH,
    ITEM_COUNT,
    LEVEL_COUNT,
    LEVEL_TARGET_SCORE,
    SPEED_BOOST_TICKS,
)
from pixel_renderer import PixelRenderer


class SnakeLevelsGame:
    def __init__(self, root):
        self.root = root
        self.root.title("贪吃蛇-10关")

        self.canvas = self._build_canvas()
        self.renderer = PixelRenderer(self.canvas, GRID_WIDTH, GRID_HEIGHT)
        self.audio = AudioEngine()

        self._bind_keys()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.level_count = LEVEL_COUNT
        self.level_target_score = LEVEL_TARGET_SCORE
        self.level_food_count = FOOD_COUNT
        self.level_item_count = ITEM_COUNT
        self.level_item_kinds = ["speed", "shield", "bonus", "freeze", "steal"]
        self.start_speed_level = 5

        self.audio.start()
        self.title_screen = True
        self.click_controls = []
        self.click_actions = []
        self.virtual_control_highlights = {}
        self.virtual_control_highlight_seconds = 0.36
        self.paused = False
        self.help_overlay_active = False
        self.game_started = False
        self.countdown_active = False
        self.level_intro_active = False
        self.level_intro_lines = []
        self.seen_item_kinds = set()
        self.countdown_value = 0
        self.p2_mode = "human"
        self.restart_game(start_loop=False, play_start_sound=False)
        self.renderer.draw_title_screen(self)

        self._last_canvas_size = (GRID_WIDTH * CELL_SIZE, GRID_HEIGHT * CELL_SIZE)
        self.canvas.bind("<Configure>", self.on_canvas_resize)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def _build_canvas(self):
        import tkinter as tk

        canvas = tk.Canvas(
            self.root,
            width=GRID_WIDTH * CELL_SIZE,
            height=GRID_HEIGHT * CELL_SIZE,
            bg="black",
            highlightthickness=0,
        )
        canvas.pack(fill="both", expand=True)
        return canvas

    def on_canvas_resize(self, event):
        if event.width <= 0 or event.height <= 0:
            return

        new_size = (event.width, event.height)
        if new_size == self._last_canvas_size:
            return
        self._last_canvas_size = new_size

        self.renderer.set_viewport(event.width, event.height)

        if not hasattr(self, "title_screen"):
            return

        if self.title_screen:
            self.renderer.draw_title_screen(self)
            return

        self.renderer.draw_scene(self)
        if self.level_intro_active:
            self.renderer.draw_level_intro_overlay(self)
        elif self.countdown_active:
            self.renderer.draw_countdown_overlay(self)
        elif self.help_overlay_active:
            self.renderer.draw_help_overlay(self)
        elif self.paused:
            self.renderer.draw_pause_overlay(self)

    def on_canvas_click(self, event):
        world_x, world_y = self.renderer.screen_to_world(event.x, event.y)

        for action in self.click_actions:
            if action["x1"] <= world_x <= action["x2"] and action["y1"] <= world_y <= action["y2"]:
                self.handle_click_action(action["action"], action.get("value"))
                return

        if not self.click_controls:
            return

        for control in self.click_controls:
            if control["x1"] <= world_x <= control["x2"] and control["y1"] <= world_y <= control["y2"]:
                self.change_direction(control["player"], control["direction"])
                return

    def handle_click_action(self, action, value=None):
        if action == "start_game":
            self.start_from_title()
            return

        if action == "toggle_p2_mode":
            self.toggle_p2_mode_title()
            return

        if action == "speed_delta":
            self.set_start_speed_title(self.start_speed_level + int(value or 0))
            return

        if action == "speed_set":
            self.set_start_speed_title(int(value or 1))
            return

        if action == "pause_resume":
            if self.help_overlay_active:
                self.help_overlay_active = False
                self.paused = False
                self.renderer.draw_scene(self)
            elif self.paused:
                self.paused = False
                self.pause_confirm_action = None
                self.pause_confirm_hint = ""
                self.renderer.draw_scene(self)
            return

        if action == "pause_toggle":
            self.toggle_pause()
            return

        if action == "help_toggle":
            self.toggle_help_overlay()
            return

        if action == "pause_help":
            if self.paused and not self.help_overlay_active:
                self.help_overlay_active = True
                self.renderer.draw_scene(self)
                self.renderer.draw_help_overlay(self)
            return

        if action == "pause_title":
            self.handle_quit_request()
            return

        if action == "pause_restart":
            self.handle_restart_request()
            return

        if action == "close_help":
            if self.help_overlay_active:
                self.help_overlay_active = False
                self.paused = False
                self.renderer.draw_scene(self)
            return

        if action == "intro_continue":
            if self.level_intro_active:
                self.level_intro_active = False
                self.level_intro_lines = []
                self.begin_countdown()
            return

        if action == "next_step":
            self.handle_enter()
            return

        if action == "to_title":
            self.go_to_title_screen()
            return

        if action == "restart_now":
            self.restart_game()
            return

    def _set_virtual_control_highlight(self, player, direction):
        now = time.monotonic()
        self.virtual_control_highlights[(player, direction)] = now + self.virtual_control_highlight_seconds

        expired = [key for key, deadline in self.virtual_control_highlights.items() if deadline <= now]
        for key in expired:
            self.virtual_control_highlights.pop(key, None)

        if (
            self.game_started
            and not self.title_screen
            and not self.game_over
            and not self.countdown_active
            and not self.level_intro_active
            and not self.help_overlay_active
        ):
            self.renderer.draw_scene(self)

    def is_virtual_control_highlighted(self, player, direction):
        deadline = self.virtual_control_highlights.get((player, direction), 0.0)
        return time.monotonic() < deadline

    def _bind_keys(self):
        self.root.bind("<Up>", lambda _: self.change_direction("P1", (0, -1)))
        self.root.bind("<Down>", lambda _: self.change_direction("P1", (0, 1)))
        self.root.bind("<Left>", lambda _: self.change_direction("P1", (-1, 0)))
        self.root.bind("<Right>", lambda _: self.change_direction("P1", (1, 0)))

        self.root.bind("w", lambda _: self.change_direction("P2", (0, -1)))
        self.root.bind("a", lambda _: self.change_direction("P2", (-1, 0)))
        self.root.bind("s", lambda _: self.change_direction("P2", (0, 1)))
        self.root.bind("d", lambda _: self.change_direction("P2", (1, 0)))
        self.root.bind("W", lambda _: self.change_direction("P2", (0, -1)))
        self.root.bind("A", lambda _: self.change_direction("P2", (-1, 0)))
        self.root.bind("S", lambda _: self.change_direction("P2", (0, 1)))
        self.root.bind("D", lambda _: self.change_direction("P2", (1, 0)))

        self.root.bind("r", lambda _: self.handle_restart_request())
        self.root.bind("R", lambda _: self.handle_restart_request())
        self.root.bind("q", lambda _: self.handle_quit_request())
        self.root.bind("Q", lambda _: self.handle_quit_request())
        self.root.bind("p", lambda _: self.toggle_pause())
        self.root.bind("P", lambda _: self.toggle_pause())
        self.root.bind("h", lambda _: self.toggle_help_overlay())
        self.root.bind("H", lambda _: self.toggle_help_overlay())
        self.root.bind("<Return>", lambda _: self.handle_enter())
        self.root.bind("t", lambda _: self.toggle_p2_mode_title())
        self.root.bind("T", lambda _: self.toggle_p2_mode_title())
        self.root.bind("<Tab>", lambda _: self.toggle_p2_mode_title())
        self.root.bind("1", lambda _: self.set_start_speed_title(1))
        self.root.bind("2", lambda _: self.set_start_speed_title(2))
        self.root.bind("3", lambda _: self.set_start_speed_title(3))
        self.root.bind("4", lambda _: self.set_start_speed_title(4))
        self.root.bind("5", lambda _: self.set_start_speed_title(5))
        self.root.bind("6", lambda _: self.set_start_speed_title(6))
        self.root.bind("7", lambda _: self.set_start_speed_title(7))
        self.root.bind("8", lambda _: self.set_start_speed_title(8))
        self.root.bind("9", lambda _: self.set_start_speed_title(9))
        self.root.bind("0", lambda _: self.set_start_speed_title(10))

    def toggle_p2_mode_title(self):
        if not self.title_screen:
            return "break"
        self.p2_mode = "cpu" if self.p2_mode == "human" else "human"
        self.renderer.draw_title_screen(self)
        return "break"

    def set_start_speed_title(self, level):
        if not self.title_screen:
            return
        if level < 1 or level > 10:
            return
        self.start_speed_level = level
        self.renderer.draw_title_screen(self)

    def handle_enter(self):
        if self.title_screen:
            self.start_from_title()
            return

        if self.level_intro_active:
            self.level_intro_active = False
            self.level_intro_lines = []
            self.begin_countdown()
            return

        if getattr(self, "return_to_title_on_enter", False):
            self.go_to_title_screen()
            return

        if self.pending_next_level and self.level < LEVEL_COUNT:
            self.pending_next_level = False
            self.game_over = False
            self.end_reason = ""
            self.effect_text = ""
            self.effect_text_ticks = 0
            self.setup_level(self.level + 1)
            self.renderer.draw_scene(self)
            self.start_level_intro_or_countdown()

    def start_from_title(self):
        if not self.title_screen:
            return
        self.title_screen = False
        self.paused = False
        self.pause_confirm_action = None
        self.pause_confirm_hint = ""
        self.help_overlay_active = False
        self.game_started = True
        self.audio.play_sfx("start")
        self.start_level_intro_or_countdown()

    def go_to_title_screen(self):
        self.return_to_title_on_enter = False
        self.title_screen = True
        self.game_started = False
        self.game_over = False
        self.pending_next_level = False
        self.help_overlay_active = False
        self.level_intro_active = False
        self.level_intro_lines = []
        self.paused = False
        self.pause_confirm_action = None
        self.pause_confirm_hint = ""
        self.effect_text = ""
        self.effect_text_ticks = 0
        self.renderer.draw_title_screen(self)

    def _request_pause_confirm(self, action):
        if self.title_screen or self.game_over or not self.game_started or self.countdown_active or self.level_intro_active:
            return

        action_hints = {
            "to_title": "再次按 Q 返回标题页",
            "restart": "再次按 R 重新开始",
        }

        if self.paused and self.pause_confirm_action == action:
            if action == "to_title":
                self.go_to_title_screen()
            else:
                self.restart_game()
            return

        self.help_overlay_active = False
        self.paused = True
        self.pause_confirm_action = action
        self.pause_confirm_hint = action_hints.get(action, "")
        self.renderer.draw_scene(self)
        self.renderer.draw_pause_overlay(self)

    def handle_quit_request(self):
        self._request_pause_confirm("to_title")

    def handle_restart_request(self):
        self._request_pause_confirm("restart")

    def start_level_intro_or_countdown(self):
        if self.show_new_item_quick_guide():
            return
        self.begin_countdown()

    def show_new_item_quick_guide(self):
        new_kinds = [kind for kind in self.level_item_kinds if kind not in self.seen_item_kinds]
        if not new_kinds:
            self.level_intro_active = False
            self.level_intro_lines = []
            return False

        self.level_intro_active = True
        self.paused = False
        self.help_overlay_active = False
        self.level_intro_lines = [self.describe_item_quick_guide(kind) for kind in new_kinds]
        self.seen_item_kinds.update(new_kinds)

        self.renderer.draw_scene(self)
        self.renderer.draw_level_intro_overlay(self)
        return True

    def describe_item_quick_guide(self, item_type):
        descriptions = {
            "speed": "蓝色闪电：短时间加速移动",
            "shield": "蓝色护盾：可抵挡一次碰撞",
            "bonus": "紫色宝石：本关积分 +2",
            "freeze": "冰霜星：短时间冻结对手",
            "steal": "金色利爪：偷取对手积分",
        }
        return descriptions.get(item_type, f"{item_type}：特殊效果")

    def begin_countdown(self):
        self.countdown_active = True
        self.countdown_value = 3
        self.renderer.draw_scene(self)
        self.renderer.draw_countdown_overlay(self)
        self.root.after(1000, self._countdown_tick)

    def _countdown_tick(self):
        if not self.countdown_active or self.game_over or self.title_screen:
            return

        self.countdown_value -= 1
        if self.countdown_value <= 0:
            self.countdown_active = False
            self.countdown_value = 0
            self.renderer.draw_scene(self)
            self.update()
            return

        self.renderer.draw_scene(self)
        self.renderer.draw_countdown_overlay(self)
        self.root.after(1000, self._countdown_tick)

    def toggle_pause(self):
        if self.title_screen or self.game_over or not self.game_started or self.countdown_active or self.level_intro_active:
            return

        if self.help_overlay_active:
            self.help_overlay_active = False
            self.paused = False
            self.renderer.draw_scene(self)
            return

        self.paused = not self.paused
        if self.paused:
            self.pause_confirm_action = None
            self.pause_confirm_hint = ""
            self.renderer.draw_scene(self)
            self.renderer.draw_pause_overlay(self)
        else:
            self.pause_confirm_action = None
            self.pause_confirm_hint = ""
            self.renderer.draw_scene(self)

    def toggle_help_overlay(self):
        if self.title_screen or self.game_over or not self.game_started or self.countdown_active or self.level_intro_active:
            return

        self.help_overlay_active = not self.help_overlay_active
        if self.help_overlay_active:
            self.paused = True
            self.renderer.draw_scene(self)
            self.renderer.draw_help_overlay(self)
        else:
            self.paused = False
            self.renderer.draw_scene(self)

    def on_close(self):
        self.audio.stop()
        self.root.destroy()

    def restart_game(self, start_loop=True, play_start_sound=True):
        self.total_scores = {"P1": 0, "P2": 0}
        self.level_scores = {"P1": 0, "P2": 0}
        self.level_wins = {"P1": 0, "P2": 0}

        self.effect_text = ""
        self.effect_text_ticks = 0
        self.game_over = False
        self.end_reason = ""
        self.pending_next_level = False
        self.return_to_title_on_enter = False
        self.paused = False
        self.help_overlay_active = False
        self.countdown_active = False
        self.level_intro_active = False
        self.level_intro_lines = []
        self.pause_confirm_action = None
        self.pause_confirm_hint = ""
        self.seen_item_kinds = set()
        self.countdown_value = 0

        self.setup_level(1)
        self.renderer.draw_scene(self)
        if play_start_sound:
            self.audio.play_sfx("start")
        if start_loop:
            self.title_screen = False
            self.game_started = True
            self.start_level_intro_or_countdown()

    def setup_level(self, level):
        self.level = level
        self.level_scores = {"P1": 0, "P2": 0}
        self.level_tick_count = 0

        level_config = self.get_level_config(level)
        self.current_speed_ms = level_config["speed_ms"]
        self.level_target_score = level_config["target_score"]
        self.level_food_count = level_config["food_count"]
        self.level_item_count = level_config["item_count"]
        self.level_item_kinds = level_config["item_kinds"]
        self.level_min_ticks = level_config.get("min_ticks", 0)
        self.level_win_margin = level_config.get("win_margin", 1)

        self.spawn_snakes = {
            "P1": [(4, 4), (3, 4)],
            "P2": [(GRID_WIDTH - 5, GRID_HEIGHT - 5), (GRID_WIDTH - 4, GRID_HEIGHT - 5)],
        }
        self.default_directions = {"P1": (1, 0), "P2": (-1, 0)}

        self.p1_snake = list(self.spawn_snakes["P1"])
        self.p2_snake = list(self.spawn_snakes["P2"])

        self.p1_direction = self.default_directions["P1"]
        self.p1_next_direction = self.default_directions["P1"]
        self.p2_direction = self.default_directions["P2"]
        self.p2_next_direction = self.default_directions["P2"]

        self.speed_boost = {"P1": 0, "P2": 0}
        self.shields = {"P1": 0, "P2": 0}
        self.frozen_ticks = {"P1": 0, "P2": 0}
        self.respawn_deadline = {"P1": 0.0, "P2": 0.0}
        self.respawn_animation_ticks = {"P1": 0, "P2": 0}
        self.crash_markers = {"P1": None, "P2": None}

        self.walls = self.generate_level_walls(level)
        self.items = []
        self.foods = []

        while len(self.foods) < self.level_food_count:
            self.foods.append(self.new_food())

        while len(self.items) < self.level_item_count:
            self.items.append(self.new_item())

    def get_level_config(self, level):
        level_configs = [
            {"speed_ms": 255, "target_score": 10, "food_count": 5, "item_count": 3, "item_kinds": ["speed", "shield", "bonus"]},
            {"speed_ms": 240, "target_score": 12, "food_count": 5, "item_count": 3, "item_kinds": ["speed", "shield", "bonus"]},
            {"speed_ms": 225, "target_score": 14, "food_count": 4, "item_count": 3, "item_kinds": ["speed", "shield", "bonus"]},
            {"speed_ms": 210, "target_score": 16, "food_count": 4, "item_count": 3, "item_kinds": ["speed", "shield", "bonus", "freeze"]},
            {"speed_ms": 196, "target_score": 18, "food_count": 3, "item_count": 3, "item_kinds": ["speed", "bonus", "freeze"]},
            {"speed_ms": 182, "target_score": 20, "food_count": 3, "item_count": 2, "item_kinds": ["shield", "bonus", "freeze"]},
            {"speed_ms": 168, "target_score": 22, "food_count": 3, "item_count": 2, "item_kinds": ["speed", "shield", "steal"]},
            {"speed_ms": 154, "target_score": 24, "food_count": 2, "item_count": 2, "item_kinds": ["speed", "bonus", "steal"]},
            {"speed_ms": 142, "target_score": 27, "food_count": 2, "item_count": 1, "item_kinds": ["speed", "steal"]},
            {
                "speed_ms": 130,
                "target_score": 36,
                "food_count": 2,
                "item_count": 2,
                "item_kinds": ["freeze", "steal", "speed"],
                "min_ticks": 260,
                "win_margin": 2,
            },
        ]

        config_index = max(0, min(level - 1, len(level_configs) - 1))
        level_config = dict(level_configs[config_index])
        speed_scale = self.get_start_speed_scale()
        level_config["speed_ms"] = max(110, int(level_config["speed_ms"] * speed_scale))
        return level_config

    def get_start_speed_scale(self):
        level = max(1, min(10, self.start_speed_level))
        # 1 = slowest, 10 = fastest
        return 1.55 - (level - 1) * (0.65 / 9)

    def change_direction(self, player, new_direction):
        if self.game_over or self.paused or self.title_screen or self.countdown_active or self.level_intro_active:
            return

        if player == "P1":
            current = self.p1_direction
            if (new_direction[0] + current[0], new_direction[1] + current[1]) != (0, 0):
                self.p1_next_direction = new_direction
                self._set_virtual_control_highlight(player, new_direction)
            return

        current = self.p2_direction
        if self.p2_mode == "cpu":
            return
        if (new_direction[0] + current[0], new_direction[1] + current[1]) != (0, 0):
            self.p2_next_direction = new_direction
            self._set_virtual_control_highlight(player, new_direction)

    def set_effect_text(self, text):
        self.effect_text = text
        self.effect_text_ticks = EFFECT_TEXT_TICKS

    def player_display_name(self, player):
        return "玩家1" if player == "P1" else "玩家2"

    def player_eye_style(self, player):
        if self.respawn_animation_ticks[player] > 0:
            return "x"
        return "normal"

    def get_crash_markers(self):
        markers = []
        for player, marker in self.crash_markers.items():
            if marker is None:
                continue
            markers.append({"player": player, "pos": marker["pos"], "ticks": marker["ticks"]})
        return markers

    def get_player_snake(self, player):
        return self.p1_snake if player == "P1" else self.p2_snake

    def set_player_snake(self, player, snake):
        if player == "P1":
            self.p1_snake = snake
        else:
            self.p2_snake = snake

    def _begin_respawn(self, player):
        snake = self.get_player_snake(player)
        if not snake:
            return

        self.crash_markers[player] = {"pos": snake[0], "ticks": 10}
        self.set_player_snake(player, [])
        self.respawn_deadline[player] = time.monotonic() + 5.0
        self.speed_boost[player] = 0
        self.frozen_ticks[player] = 0
        self.set_effect_text(f"{self.player_display_name(player)} 撞到障碍，5秒后重生")

    def _can_respawn(self, player):
        spawn_cells = self.spawn_snakes[player]
        other_player = "P2" if player == "P1" else "P1"
        occupied = set(self.get_player_snake(other_player)) | self.walls | set(self.foods) | {item["pos"] for item in self.items}
        return all(cell not in occupied for cell in spawn_cells)

    def _respawn_player(self, player):
        self.set_player_snake(player, list(self.spawn_snakes[player]))

        if player == "P1":
            self.p1_direction = self.default_directions["P1"]
            self.p1_next_direction = self.default_directions["P1"]
        else:
            self.p2_direction = self.default_directions["P2"]
            self.p2_next_direction = self.default_directions["P2"]

        self.respawn_deadline[player] = 0.0
        self.respawn_animation_ticks[player] = 12
        self.set_effect_text(f"{self.player_display_name(player)} 已重生")

    def _update_respawn_states(self):
        now = time.monotonic()
        for player in ("P1", "P2"):
            snake = self.get_player_snake(player)
            if snake:
                continue

            if now < self.respawn_deadline[player]:
                continue

            if not self._can_respawn(player):
                self.respawn_deadline[player] = now + 0.25
                continue

            self._respawn_player(player)

    def end_game(self, reason):
        if self.game_over:
            return
        self.game_over = True
        self.end_reason = reason
        self.audio.play_sfx("game_over")
        self.renderer.draw_scene(self)

    def update(self):
        if self.game_over or self.title_screen:
            return

        if self.level_intro_active:
            self.renderer.draw_scene(self)
            self.renderer.draw_level_intro_overlay(self)
            return

        if self.countdown_active:
            self.renderer.draw_scene(self)
            self.renderer.draw_countdown_overlay(self)
            return

        self._update_respawn_states()

        if self.paused:
            self.renderer.draw_scene(self)
            if self.help_overlay_active:
                self.renderer.draw_help_overlay(self)
            else:
                self.renderer.draw_pause_overlay(self)
            self.root.after(self.current_speed_ms, self.update)
            return

        if self.p2_mode == "cpu":
            self.update_cpu_direction()

        self.level_tick_count += 1

        max_steps = max(self.player_steps_this_tick("P1"), self.player_steps_this_tick("P2"))

        for step in range(max_steps):
            if step < self.player_steps_this_tick("P1") and self.try_move_player("P1"):
                return

            if step < self.player_steps_this_tick("P2") and self.try_move_player("P2"):
                return

            if self.p1_snake and self.p2_snake and self.p1_snake[0] == self.p2_snake[0]:
                self.end_game("双方蛇头相撞，平局")
                return

        self._tick_temporary_effects()

        self.renderer.draw_scene(self)
        self.root.after(self.current_speed_ms, self.update)

    def _tick_temporary_effects(self):
        if self.speed_boost["P1"] > 0:
            self.speed_boost["P1"] -= 1
        if self.speed_boost["P2"] > 0:
            self.speed_boost["P2"] -= 1
        if self.frozen_ticks["P1"] > 0:
            self.frozen_ticks["P1"] -= 1
        if self.frozen_ticks["P2"] > 0:
            self.frozen_ticks["P2"] -= 1

        for player in ("P1", "P2"):
            if self.respawn_animation_ticks[player] > 0:
                self.respawn_animation_ticks[player] -= 1

            marker = self.crash_markers[player]
            if marker is not None:
                marker["ticks"] -= 1
                if marker["ticks"] <= 0:
                    self.crash_markers[player] = None

        if self.effect_text_ticks > 0:
            self.effect_text_ticks -= 1
            if self.effect_text_ticks == 0:
                self.effect_text = ""

    def try_move_player(self, player):
        snake, other_snake, direction = self._resolve_player_state(player)

        if not snake:
            return False

        head_x, head_y = snake[0]
        new_head = (head_x + direction[0], head_y + direction[1])

        if self._is_collision(new_head, snake, other_snake):
            if self.shields[player] > 0:
                self.shields[player] -= 1
                self.set_effect_text(f"{self.player_display_name(player)} 护盾生效")
                self.audio.play_sfx("shield")
                return False

            self._begin_respawn(player)
            return False

        snake.insert(0, new_head)

        if new_head in self.foods:
            self.add_points(player, 1)
            self.audio.play_sfx("eat")
            self.foods.remove(new_head)
            while len(self.foods) < self.level_food_count:
                self.foods.append(self.new_food())
        else:
            snake.pop()

        self._check_item_pickup(player, new_head)

        if self.finish_level_if_needed():
            return True

        return False

    def _resolve_player_state(self, player):
        if player == "P1":
            self.p1_direction = self.p1_next_direction
            return self.p1_snake, self.p2_snake, self.p1_direction

        self.p2_direction = self.p2_next_direction
        return self.p2_snake, self.p1_snake, self.p2_direction

    def update_cpu_direction(self):
        if not self.p2_snake:
            return

        head_x, head_y = self.p2_snake[0]
        reverse = (-self.p2_direction[0], -self.p2_direction[1])
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        preferred_dirs = [direction for direction in directions if direction != reverse]
        fallback_dirs = [direction for direction in directions if direction == reverse]

        candidate_dirs = []
        for direction in preferred_dirs + fallback_dirs:
            next_cell = (head_x + direction[0], head_y + direction[1])
            if self._cpu_cell_blocked(next_cell):
                continue
            candidate_dirs.append(direction)

        if not candidate_dirs:
            return

        targets = self._cpu_collect_targets()
        p1_head = self.p1_snake[0] if self.p1_snake else None

        best_dir = None
        best_cost = float("inf")

        for direction in candidate_dirs:
            next_cell = (head_x + direction[0], head_y + direction[1])
            cost = 0.0

            open_cells = self._cpu_reachable_cells(next_cell, limit=140)
            if open_cells <= 6:
                cost += 180
            elif open_cells <= 10:
                cost += 70
            elif open_cells <= 16:
                cost += 25
            else:
                cost -= min(open_cells, 40) * 0.25

            best_target_cost = None
            for target in targets:
                distance = self._cpu_shortest_distance(next_cell, target["pos"], max_steps=130)
                if distance is None:
                    continue
                target_cost = distance * 1.9 - target["value"]
                if best_target_cost is None or target_cost < best_target_cost:
                    best_target_cost = target_cost

            if best_target_cost is None:
                cost += 55
                center = (GRID_WIDTH // 2, GRID_HEIGHT // 2)
                cost += abs(next_cell[0] - center[0]) + abs(next_cell[1] - center[1])
            else:
                cost += best_target_cost

            if p1_head:
                enemy_dist = abs(next_cell[0] - p1_head[0]) + abs(next_cell[1] - p1_head[1])
                if enemy_dist <= 1:
                    cost += 14
                elif enemy_dist == 2:
                    cost += 5

            if cost < best_cost:
                best_cost = cost
                best_dir = direction

        if best_dir is not None:
            self.p2_next_direction = best_dir

    def _cpu_collect_targets(self):
        targets = []

        p1_score = self.level_scores["P1"]
        p2_score = self.level_scores["P2"]
        score_gap = max(0, p1_score - p2_score)

        for food in self.foods:
            targets.append({"pos": food, "value": 9 + score_gap * 0.3})

        for item in self.items:
            item_type = item["type"]
            if item_type == "speed":
                value = 8 if self.speed_boost["P2"] <= 4 else 4
            elif item_type == "shield":
                value = 10 if self.shields["P2"] == 0 else 6
            elif item_type == "bonus":
                value = 14 + score_gap * 0.2
            elif item_type == "freeze":
                value = 12 if self.frozen_ticks["P1"] == 0 else 5
            elif item_type == "steal":
                value = 7 + min(self.level_scores["P1"], 5) * 1.5
            else:
                value = 6

            targets.append({"pos": item["pos"], "value": value})

        return targets

    def _cpu_cell_blocked(self, cell):
        x, y = cell
        if not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
            return True
        if cell in self.walls:
            return True
        if self.p1_snake and cell in self.p1_snake:
            return True

        if not self.p2_snake:
            return False

        own_body = self.p2_snake[1:]
        if len(self.p2_snake) > 2:
            own_body = own_body[:-1]
        return cell in own_body

    def _cpu_shortest_distance(self, start, goal, max_steps=120):
        if start == goal:
            return 0

        queue = deque([(start, 0)])
        visited = {start}

        while queue:
            cell, dist = queue.popleft()
            if dist >= max_steps:
                continue

            cx, cy = cell
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nxt = (cx + dx, cy + dy)
                if nxt in visited:
                    continue
                if self._cpu_cell_blocked(nxt):
                    continue
                if nxt == goal:
                    return dist + 1
                visited.add(nxt)
                queue.append((nxt, dist + 1))

        return None

    def _cpu_reachable_cells(self, start, limit=120):
        if self._cpu_cell_blocked(start):
            return 0

        queue = deque([start])
        visited = {start}

        while queue and len(visited) < limit:
            cell = queue.popleft()
            cx, cy = cell
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nxt = (cx + dx, cy + dy)
                if nxt in visited:
                    continue
                if self._cpu_cell_blocked(nxt):
                    continue
                visited.add(nxt)
                queue.append(nxt)

        return len(visited)

    def _is_collision(self, new_head, self_snake, other_snake):
        hit_border = not (0 <= new_head[0] < GRID_WIDTH and 0 <= new_head[1] < GRID_HEIGHT)
        hit_self = new_head in self_snake[1:]
        hit_wall = new_head in self.walls
        hit_other = new_head in other_snake
        return hit_border or hit_self or hit_wall or hit_other

    def _check_item_pickup(self, player, head_pos):
        for item in self.items:
            if item["pos"] == head_pos:
                self.items.remove(item)
                self.apply_item_effect(player, item["type"])
                self.items.append(self.new_item())
                break

    def player_steps_this_tick(self, player):
        if not self.get_player_snake(player):
            return 0
        if self.frozen_ticks[player] > 0:
            return 0
        return 2 if self.speed_boost[player] > 0 else 1

    def apply_item_effect(self, player, item_type):
        player_name = self.player_display_name(player)
        if item_type == "speed":
            self.speed_boost[player] = max(self.speed_boost[player], SPEED_BOOST_TICKS)
            self.set_effect_text(f"{player_name} 拿到加速")
        elif item_type == "shield":
            self.shields[player] += 1
            self.set_effect_text(f"{player_name} 拿到护盾")
        elif item_type == "bonus":
            self.add_points(player, 2)
            self.set_effect_text(f"{player_name} 拿到加分 +2")
        elif item_type == "freeze":
            opponent = "P2" if player == "P1" else "P1"
            freeze_ticks = 10 if self.level >= 10 else 8
            self.frozen_ticks[opponent] = max(self.frozen_ticks[opponent], freeze_ticks)
            self.set_effect_text(f"{player_name} 冻结了 {self.player_display_name(opponent)}")
        elif item_type == "steal":
            opponent = "P2" if player == "P1" else "P1"
            steal_points = 2 if self.level >= 10 else 1
            moved = min(steal_points, self.level_scores[opponent])
            if moved > 0:
                self.level_scores[opponent] -= moved
                self.total_scores[opponent] -= moved
                self.add_points(player, moved)
                self.set_effect_text(f"{player_name} 抢分 +{moved}")
            else:
                self.set_effect_text(f"{player_name} 抢分失败")

        self.audio.play_sfx("item")

    def add_points(self, player, points):
        self.level_scores[player] += points
        self.total_scores[player] += points

    def check_level_winner(self):
        p1 = self.level_scores["P1"]
        p2 = self.level_scores["P2"]

        if self.level_tick_count < self.level_min_ticks:
            return None

        if p1 < self.level_target_score and p2 < self.level_target_score:
            return None

        if abs(p1 - p2) < self.level_win_margin:
            return None

        if p1 > p2:
            return "P1"
        return "P2"

    def finish_level_if_needed(self):
        winner = self.check_level_winner()
        if winner is None:
            return False

        if winner == "DRAW":
            return self.finish_level_by_winner("DRAW", f"第 {self.level} 关平局")
        return self.finish_level_by_winner(winner, f"第 {self.level} 关 {self.player_display_name(winner)} 获胜")

    def finish_level_by_winner(self, winner, message):
        if winner == "P1":
            self.level_wins["P1"] += 1
        elif winner == "P2":
            self.level_wins["P2"] += 1

        if self.level >= LEVEL_COUNT:
            self._finish_final_game()
            return True

        self.pending_next_level = True
        self.game_over = True
        self.end_reason = f"{message}\n按回车进入下一关"
        self.audio.play_sfx("level")
        self.renderer.draw_scene(self)
        return True

    def _finish_final_game(self):
        p1_wins = self.level_wins["P1"]
        p2_wins = self.level_wins["P2"]

        if p1_wins > p2_wins:
            final_text = f"10关结束，玩家1 获胜（关卡胜场 {p1_wins}:{p2_wins}）"
        elif p2_wins > p1_wins:
            final_text = f"10关结束，玩家2 获胜（关卡胜场 {p2_wins}:{p1_wins}）"
        else:
            final_text = f"10关结束，平局（关卡胜场 {p1_wins}:{p2_wins}）"

        self.return_to_title_on_enter = True
        self.end_game(f"{final_text}\n按回车返回标题页")

    def occupied_cells(self):
        item_positions = {item["pos"] for item in self.items}
        return set(self.p1_snake) | set(self.p2_snake) | self.walls | set(self.foods) | item_positions

    def new_food(self):
        while True:
            cell = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
            if cell not in self.occupied_cells():
                return cell

    def new_item(self):
        while True:
            cell = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
            if cell not in self.occupied_cells():
                return {"type": random.choice(self.level_item_kinds), "pos": cell}

    def generate_level_walls(self, level):
        walls = set()
        mid_x = GRID_WIDTH // 2
        mid_y = GRID_HEIGHT // 2

        def add_rect_outline(x1, y1, x2, y2):
            for x in range(x1, x2 + 1):
                walls.add((x, y1))
                walls.add((x, y2))
            for y in range(y1, y2 + 1):
                walls.add((x1, y))
                walls.add((x2, y))

        def clear_spawn_safety_zone():
            start_cells = [(4, 4), (GRID_WIDTH - 5, GRID_HEIGHT - 5)]
            for sx, sy in start_cells:
                for dx in range(-2, 3):
                    for dy in range(-2, 3):
                        walls.discard((sx + dx, sy + dy))

        for x in range(GRID_WIDTH):
            walls.add((x, 0))
            walls.add((x, GRID_HEIGHT - 1))
        for y in range(GRID_HEIGHT):
            walls.add((0, y))
            walls.add((GRID_WIDTH - 1, y))

        if level == 2:
            for y in range(1, GRID_HEIGHT - 1):
                if y not in (6, 7, GRID_HEIGHT - 8, GRID_HEIGHT - 7):
                    walls.add((mid_x, y))

        elif level == 3:
            for x in range(1, GRID_WIDTH - 1):
                if x not in (9, 10, GRID_WIDTH - 11, GRID_WIDTH - 10):
                    walls.add((x, mid_y))

        elif level == 4:
            add_rect_outline(3, 3, 11, 9)
            add_rect_outline(GRID_WIDTH - 12, 3, GRID_WIDTH - 4, 9)
            add_rect_outline(3, GRID_HEIGHT - 10, 11, GRID_HEIGHT - 4)
            add_rect_outline(GRID_WIDTH - 12, GRID_HEIGHT - 10, GRID_WIDTH - 4, GRID_HEIGHT - 4)

        elif level == 5:
            for y in range(3, GRID_HEIGHT - 3):
                if y not in (mid_y - 1, mid_y, mid_y + 1):
                    walls.add((mid_x, y))
            for x in range(4, GRID_WIDTH - 4):
                if x not in (mid_x - 2, mid_x - 1, mid_x, mid_x + 1, mid_x + 2):
                    walls.add((x, mid_y))

        elif level == 6:
            add_rect_outline(4, 4, GRID_WIDTH - 5, GRID_HEIGHT - 5)
            add_rect_outline(8, 8, GRID_WIDTH - 9, GRID_HEIGHT - 9)
            for x in range(4, 12):
                walls.discard((x, 4))
            for y in range(GRID_HEIGHT - 12, GRID_HEIGHT - 4):
                walls.discard((GRID_WIDTH - 5, y))
            for x in range(GRID_WIDTH - 12, GRID_WIDTH - 4):
                walls.discard((x, GRID_HEIGHT - 9))

        elif level == 7:
            add_rect_outline(3, 3, mid_x - 2, GRID_HEIGHT - 4)
            add_rect_outline(mid_x + 1, 3, GRID_WIDTH - 4, GRID_HEIGHT - 4)
            for y in range(mid_y - 2, mid_y + 3):
                walls.discard((mid_x - 2, y))
                walls.discard((mid_x + 1, y))

        elif level == 8:
            for y in range(4, GRID_HEIGHT - 4, 4):
                if (y // 4) % 2 == 0:
                    for x in range(2, GRID_WIDTH - 8):
                        walls.add((x, y))
                else:
                    for x in range(8, GRID_WIDTH - 2):
                        walls.add((x, y))

        elif level == 9:
            for y in range(2, GRID_HEIGHT - 2):
                if y not in (5, 6, GRID_HEIGHT - 7, GRID_HEIGHT - 6):
                    walls.add((GRID_WIDTH // 3, y))
                if y not in (9, 10, GRID_HEIGHT - 11, GRID_HEIGHT - 10):
                    walls.add((GRID_WIDTH * 2 // 3, y))

            for x in range(GRID_WIDTH // 3 + 2, GRID_WIDTH * 2 // 3 - 1):
                if x % 3 != 0:
                    walls.add((x, mid_y))

        elif level >= 10:
            for y in range(2, GRID_HEIGHT - 2):
                if y % 3 != 0:
                    walls.add((mid_x, y))

            for x in range(2, GRID_WIDTH - 2):
                if x % 4 != 0:
                    walls.add((x, mid_y))

            for offset in range(3, 10):
                walls.add((mid_x - offset, mid_y - offset))
                walls.add((mid_x + offset, mid_y - offset))
                walls.add((mid_x - offset, mid_y + offset))
                walls.add((mid_x + offset, mid_y + offset))

        clear_spawn_safety_zone()
        walls.discard(self.p1_snake[0])
        walls.discard(self.p1_snake[1])
        walls.discard(self.p2_snake[0])
        walls.discard(self.p2_snake[1])
        return walls
