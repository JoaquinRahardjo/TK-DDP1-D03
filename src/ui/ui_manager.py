import os
import pygame
import pygame_gui

try:
    from src.models.pet import InsufficientCoinsError
except ImportError:
    class InsufficientCoinsError(Exception):
        pass


class GameUI:
    def __init__(self, window_size=(960, 600), pet=None, habit_manager=None, pomodoro=None):
        self.window_size = window_size
        theme_path = "assets/theme.json" if os.path.exists("assets/theme.json") else None
        self.manager = pygame_gui.UIManager(window_size, theme_path)

        # Objek backend dari Anggota 1 & 2 (None = pakai mode dummy)
        self.pet = pet
        self.habit_manager = habit_manager
        self.pomodoro = pomodoro

        if self.pomodoro is not None and hasattr(self.pomodoro, "subscribe"):
            self.pomodoro.subscribe("focus_end", self._on_focus_end)
            self.pomodoro.subscribe("break_end", self.sync_from_models)

        # Data dummy cadangan saat testing UI sendiri
        self.level = 1
        self.exp = 30
        self.coins = 50
        self.hunger = 80
        self.thirst = 75
        self.mood = 90
        self.dummy_habits = ["Minum air putih", "Review materi DDP 1"]
        self.habit_row_widgets = []

        # Referensi jendela pop-up aktif
        self.shop_window = None
        self.break_window = None

        # Muat aset sprite pet
        self.pet_sprites = self._load_pet_sprites()

        self._setup_pet_panel()
        self._setup_pomodoro_panel()
        self._setup_habit_panel()
        self.sync_from_models()
        self.refresh_habit_list()

    def _on_focus_end(self):
        """Dipanggil otomatis oleh PomodoroTimer saat sesi fokus selesai."""
        if self.pet is not None:
            self.pet.decay_per_cycle()
        self.sync_from_models()
        self.open_break_popup()

    def _load_pet_sprites(self):
        sprite_files = {
            "happy": "assets/pet_happy.png",
            "hungry": "assets/pet_hungry.png",
            "thirsty": "assets/pet_thirsty.png",
            "sad": "assets/pet_sad.png",
        }
        loaded = {}
        for state, path in sprite_files.items():
            if os.path.exists(path):
                img = pygame.image.load(path).convert_alpha()
                loaded[state] = pygame.transform.smoothscale(img, (200, 200))
            else:
                loaded[state] = None
        return loaded

    def _get_pet_state(self):
        if self.pet is not None:
            return self.pet.get_expression()
        if self.mood < 40:
            return "sad"
        if self.hunger < 40:
            return "hungry"
        if self.thirst < 40:
            return "thirsty"
        return "happy"

    def _setup_pet_panel(self):
        self.stats_header = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((40, 35), (380, 30)),
            text=f"Level {self.level}  |  EXP: {self.exp}/100  |  Coins: {self.coins}",
            manager=self.manager,
            object_id="#section_title",
        )

        # Status Bar: Hunger
        self.hunger_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((50, 295), (360, 24)),
            text=f"Hunger: {self.hunger}/100",
            manager=self.manager,
        )
        self.hunger_bar = pygame_gui.elements.UIProgressBar(
            relative_rect=pygame.Rect((50, 320), (360, 22)),
            manager=self.manager,
            object_id="#hunger_bar",
        )
        self.hunger_bar.set_current_progress(self.hunger)

        # Status Bar: Thirst
        self.thirst_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((50, 350), (360, 24)),
            text=f"Thirst: {self.thirst}/100",
            manager=self.manager,
        )
        self.thirst_bar = pygame_gui.elements.UIProgressBar(
            relative_rect=pygame.Rect((50, 375), (360, 22)),
            manager=self.manager,
            object_id="#thirst_bar",
        )
        self.thirst_bar.set_current_progress(self.thirst)

        # Status Bar: Mood
        self.mood_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((50, 405), (360, 24)),
            text=f"Mood: {self.mood}/100",
            manager=self.manager,
        )
        self.mood_bar = pygame_gui.elements.UIProgressBar(
            relative_rect=pygame.Rect((50, 430), (360, 22)),
            manager=self.manager,
            object_id="#mood_bar",
        )
        self.mood_bar.set_current_progress(self.mood)

        # Tombol Shop & Simulasi Break Mission
        self.shop_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((50, 485), (170, 45)),
            text="Open Shop",
            manager=self.manager,
        )
        self.test_break_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((240, 485), (170, 45)),
            text="Test Break",
            manager=self.manager,
        )

    def _setup_pomodoro_panel(self):
        self.pomo_title = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 32), (440, 28)),
            text="POMODORO TIMER - FOCUS SESSION",
            manager=self.manager,
            object_id="#section_title",
        )
        self.timer_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 65), (440, 60)),
            text="25:00",
            manager=self.manager,
            object_id="#timer_label",
        )
        self.start_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((495, 140), (125, 42)),
            text="Start",
            manager=self.manager,
        )
        self.pause_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((637, 140), (125, 42)),
            text="Pause",
            manager=self.manager,
        )
        self.reset_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((780, 140), (125, 42)),
            text="Reset",
            manager=self.manager,
        )

    def _setup_habit_panel(self):
        self.habit_title = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 242), (440, 28)),
            text="HABITS (Max. 5)",
            manager=self.manager,
            object_id="#section_title",
        )
        self.habit_input = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect((480, 278), (345, 36)),
            manager=self.manager,
        )
        self.add_habit_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((835, 278), (85, 36)),
            text="+ Add",
            manager=self.manager,
        )

    def _update_stats_display(self):
        self.hunger = max(0, min(100, self.hunger))
        self.thirst = max(0, min(100, self.thirst))
        self.mood = max(0, min(100, self.mood))

        if self.pet is not None:
            max_exp = self.pet.exp_to_next_level()
        else:
            if self.exp >= 100:
                self.level += self.exp // 100
                self.exp = self.exp % 100
            max_exp = 100

        self.stats_header.set_text(
            f"Level {self.level}  |  EXP: {self.exp}/{max_exp}  |  Coins: {self.coins}"
        )
        self.hunger_label.set_text(f"Hunger: {self.hunger}/100")
        self.hunger_bar.set_current_progress(self.hunger)

        self.thirst_label.set_text(f"Thirst: {self.thirst}/100")
        self.thirst_bar.set_current_progress(self.thirst)

        self.mood_label.set_text(f"Mood: {self.mood}/100")
        self.mood_bar.set_current_progress(self.mood)

    def sync_from_models(self):
        """Sinkronkan tampilan UI dengan atribut terbaru dari Pet & PomodoroTimer."""
        if self.pet is not None:
            self.level = self.pet.level
            self.exp = self.pet.exp
            self.coins = self.pet.coins
            self.hunger = self.pet.hunger
            self.thirst = self.pet.thirst
            self.mood = self.pet.mood

        self._update_stats_display()

        if self.pomodoro is not None:
            self.timer_label.set_text(self.pomodoro.remaining_text)
            state_val = getattr(self.pomodoro.state, "value", "idle")
            if getattr(self.pomodoro, "paused", False):
                status_text = "PAUSED"
            elif state_val == "focus":
                status_text = "FOCUS SESSION"
            elif state_val == "break":
                status_text = "BREAK TIME"
            else:
                status_text = "READY"
            self.pomo_title.set_text(f"POMODORO TIMER - {status_text}")

    def open_shop_popup(self):
        if self.shop_window is not None and self.shop_window.alive():
            return

        current_coins = self.pet.coins if self.pet is not None else self.coins

        self.shop_window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect((225, 140), (510, 290)),
            manager=self.manager,
            window_display_title="Pet Shop",
        )

        self.shop_info_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 15), (450, 30)),
            text=f"Saldo Koin Kamu: {current_coins} Coins",
            manager=self.manager,
            container=self.shop_window,
            object_id="#section_title",
        )

        # Item 1: Food
        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 65), (320, 35)),
            text="Healthy Meal (+25 Hunger) - 15 Coins",
            manager=self.manager,
            container=self.shop_window,
        )
        self.buy_food_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((360, 65), (105, 35)),
            text="Buy",
            manager=self.manager,
            container=self.shop_window,
        )

        # Item 2: Drink
        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 115), (320, 35)),
            text="Fresh Water (+25 Thirst) - 10 Coins",
            manager=self.manager,
            container=self.shop_window,
        )
        self.buy_drink_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((360, 115), (105, 35)),
            text="Buy",
            manager=self.manager,
            container=self.shop_window,
        )

        # Item 3: Toy
        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 165), (320, 35)),
            text="Plush Toy (+25 Mood) - 20 Coins",
            manager=self.manager,
            container=self.shop_window,
        )
        self.buy_toy_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((360, 165), (105, 35)),
            text="Buy",
            manager=self.manager,
            container=self.shop_window,
        )

    def _handle_shop_purchase(self, stat, amount, cost, item_name):
        if self.pet is not None:
            try:
                self.pet.spend_coins(cost)
                gained = self.pet.restore(stat, amount)
                self.sync_from_models()
                self.shop_info_label.set_text(
                    f"Beli {item_name} (+{gained} {stat.capitalize()})! Sisa: {self.pet.coins} Coins"
                )
            except InsufficientCoinsError as err:
                self.shop_info_label.set_text(str(err))
        else:
            if self.coins >= cost:
                self.coins -= cost
                setattr(self, stat, getattr(self, stat) + amount)
                self._update_stats_display()
                self.shop_info_label.set_text(f"Saldo Koin Kamu: {self.coins} Coins")
            else:
                self.shop_info_label.set_text(f"Koin tidak cukup! (Butuh {cost} Coins)")

    def open_break_popup(self):
        if self.break_window is not None and self.break_window.alive():
            return

        self.break_window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect((250, 165), (460, 240)),
            manager=self.manager,
            window_display_title="Break Time Mission!",
        )

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 20), (400, 30)),
            text="Misi Istirahat Sehat (5 Menit):",
            manager=self.manager,
            container=self.break_window,
            object_id="#section_title",
        )
        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 58), (400, 35)),
            text="Minum 1 gelas air putih & regangkan bahu!",
            manager=self.manager,
            container=self.break_window,
        )

        self.complete_mission_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((45, 125), (170, 42)),
            text="Selesai (+Reward)",
            manager=self.manager,
            container=self.break_window,
        )
        self.skip_mission_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((235, 125), (170, 42)),
            text="Lewati (-Mood)",
            manager=self.manager,
            container=self.break_window,
        )

    def refresh_habit_list(self):
        for row in self.habit_row_widgets:
            row["label"].kill()
            row["done_btn"].kill()
            row["del_btn"].kill()
        self.habit_row_widgets.clear()

        habits_source = (
            self.habit_manager.habits
            if self.habit_manager is not None
            else self.dummy_habits
        )

        for idx, item in enumerate(habits_source[:5]):
            y_pos = 330 + (idx * 46)

            if self.habit_manager is not None:
                habit_name = item.name
                is_completed = item.completed
            else:
                habit_name = item
                is_completed = False

            display_text = (
                f"{idx + 1}. [v] {habit_name}"
                if is_completed
                else f"{idx + 1}. {habit_name}"
            )

            lbl = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect((480, y_pos), (290, 36)),
                text=display_text,
                manager=self.manager,
            )
            done_btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect((780, y_pos), (85, 36)),
                text="Done!" if is_completed else "Done",
                manager=self.manager,
            )
            if is_completed:
                done_btn.disable()

            del_btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect((875, y_pos), (45, 36)),
                text="X",
                manager=self.manager,
            )
            self.habit_row_widgets.append(
                {
                    "index": idx,
                    "label": lbl,
                    "done_btn": done_btn,
                    "del_btn": del_btn,
                }
            )

    def handle_event(self, event):
        if event.type == pygame_gui.UI_WINDOW_CLOSE:
            if event.ui_element == self.shop_window:
                self.shop_window = None
            elif event.ui_element == self.break_window:
                self.break_window = None

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            # Kontrol Pomodoro
            if event.ui_element == self.start_btn:
                if self.pomodoro is not None:
                    if getattr(self.pomodoro, "paused", False):
                        self.pomodoro.resume()
                    elif getattr(self.pomodoro.state, "value", "idle") == "idle":
                        self.pomodoro.start_focus()
                    self.sync_from_models()
                else:
                    print("[UI] Mode dummy: Pomodoro Start diklik")

            elif event.ui_element == self.pause_btn:
                if self.pomodoro is not None:
                    self.pomodoro.pause()
                    self.sync_from_models()
                else:
                    print("[UI] Mode dummy: Pomodoro Pause diklik")

            elif event.ui_element == self.reset_btn:
                if self.pomodoro is not None:
                    self.pomodoro.reset()
                    self.sync_from_models()
                else:
                    print("[UI] Mode dummy: Pomodoro Reset diklik")

            # Buka Pop-up Shop & Break
            elif event.ui_element == self.shop_btn:
                self.open_shop_popup()
            elif event.ui_element == self.test_break_btn:
                self.open_break_popup()

            # Tambah Habit
            elif event.ui_element == self.add_habit_btn:
                new_habit = self.habit_input.get_text().strip()
                if new_habit:
                    if self.habit_manager is not None:
                        try:
                            self.habit_manager.add_habit(new_habit)
                            self.habit_input.set_text("")
                            self.refresh_habit_list()
                        except ValueError as err:
                            print(f"[Habit] {err}")
                    elif len(self.dummy_habits) < 5:
                        self.dummy_habits.append(new_habit)
                        self.habit_input.set_text("")
                        self.refresh_habit_list()

            # Tombol di dalam Pop-up Shop
            elif self.shop_window is not None and event.ui_element == self.buy_food_btn:
                self._handle_shop_purchase("hunger", 25, 15, "Healthy Meal")
            elif self.shop_window is not None and event.ui_element == self.buy_drink_btn:
                self._handle_shop_purchase("thirst", 25, 10, "Fresh Water")
            elif self.shop_window is not None and event.ui_element == self.buy_toy_btn:
                self._handle_shop_purchase("mood", 25, 20, "Plush Toy")

            # Tombol di dalam Pop-up Break Mission
            elif self.break_window is not None and event.ui_element == self.complete_mission_btn:
                if self.pet is not None:
                    self.pet.give_reward(coins=15, exp=20)
                    self.pet.restore("mood", 10)
                    self.sync_from_models()
                else:
                    self.exp += 20
                    self.coins += 15
                    self.mood += 10
                    self._update_stats_display()
                self.break_window.kill()
                self.break_window = None

            elif self.break_window is not None and event.ui_element == self.skip_mission_btn:
                if self.pet is not None:
                    self.pet.decrease_mood(25)
                    self.sync_from_models()
                else:
                    self.mood -= 25
                    self._update_stats_display()
                self.break_window.kill()
                self.break_window = None

            # Tombol Done / X pada setiap baris habit
            else:
                for row in self.habit_row_widgets:
                    if event.ui_element == row["done_btn"]:
                        if self.habit_manager is not None:
                            try:
                                self.habit_manager.complete_habit(row["index"], self.pet)
                                self.sync_from_models()
                                self.refresh_habit_list()
                            except ValueError as err:
                                print(f"[Habit] {err}")
                        else:
                            self.dummy_habits.pop(row["index"])
                            self.coins += 10
                            self.exp += 15
                            self._update_stats_display()
                            self.refresh_habit_list()
                        break

                    elif event.ui_element == row["del_btn"]:
                        if self.habit_manager is not None:
                            self.habit_manager.remove_habit(row["index"])
                        else:
                            self.dummy_habits.pop(row["index"])
                        self.refresh_habit_list()
                        break

        self.manager.process_events(event)

    def update(self, time_delta):
        if self.pomodoro is not None:
            self.pomodoro.update(time_delta)
            self.sync_from_models()

        self.manager.update(time_delta)

    def draw(self, screen):
        screen.fill((242, 238, 230))

        # Kartu latar 3 zona utama
        pygame.draw.rect(screen, (255, 253, 248), (20, 20, 420, 560), border_radius=14)
        pygame.draw.rect(screen, (255, 253, 248), (460, 20, 480, 190), border_radius=14)
        pygame.draw.rect(screen, (255, 253, 248), (460, 230, 480, 350), border_radius=14)

        # Render sprite pet sesuai kondisi, atau gunakan kotak warna sebagai fallback
        current_state = self._get_pet_state()
        sprite = self.pet_sprites.get(current_state)

        if sprite is not None:
            screen.blit(sprite, (130, 80))
        else:
            fallback_colors = {
                "happy": (175, 215, 200),
                "hungry": (240, 175, 140),
                "thirsty": (155, 200, 240),
                "sad": (185, 190, 205),
            }
            pygame.draw.rect(
                screen, fallback_colors[current_state], (130, 80, 200, 200), border_radius=20
            )

        self.manager.draw_ui(screen)