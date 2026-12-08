import os
from datetime import date, datetime

import pygame
import pygame_gui

from src.models.mission import BreakMissionManager
from src.models.pet import Pet
from src.models.shop import Shop
from src.ui.views import BreakMissionView, SettingsView, ShopView


class GameUI:
    def __init__(
        self,
        window_size=(960, 600),
        pet=None,
        habit_manager=None,
        pomodoro=None,
        shop=None,
        mission_manager=None,
        data_manager=None,
        notifier=None,
        initial_status="",
    ):
        self.window_size = window_size
        theme_path = "assets/theme.json" if os.path.exists("assets/theme.json") else None
        self.manager = pygame_gui.UIManager(window_size, theme_path)

        # Objek backend (None = mode dummy untuk UI standalone)
        self.pet = pet
        self.habit_manager = habit_manager
        self.pomodoro = pomodoro
        self.shop = shop if shop is not None else (Shop() if pet is not None else None)
        self.mission_manager = (
            mission_manager
            if mission_manager is not None
            else (BreakMissionManager() if pet is not None else None)
        )
        self.data_manager = data_manager
        self.notifier = notifier

        if self.pomodoro is not None and hasattr(self.pomodoro, "subscribe"):
            self.pomodoro.subscribe("focus_end", self._on_focus_end)
            self.pomodoro.subscribe("break_end", self._on_break_end)

        # Data dummy cadangan saat testing UI sendiri
        self.level = 1
        self.exp = 30
        self.coins = 50
        self.hunger = 80
        self.thirst = 75
        self.mood = 90
        self.dummy_habits = ["Minum air putih", "Review materi DDP 1"]
        self.habit_row_widgets = []

        self._current_date = date.today().isoformat()
        self._just_reset = False
        self._reward_gain_timer = 0.0

        # Referensi jendela pop-up aktif
        self._shop_view = None
        self._break_view = None
        self._settings_view = None
        self.shop_window = None
        self.break_window = None
        self.settings_window = None

        # Muat aset sprite pet
        self.pet_sprites = self._load_pet_sprites()

        self._setup_pet_panel()
        self._setup_pomodoro_panel()
        self._setup_habit_panel()

        if initial_status:
            self._set_save_status(initial_status)

        self.sync_from_models()
        self.refresh_habit_list()

    # ------------------------------------------------------------------
    # Helper integrasi backend & persistence
    # ------------------------------------------------------------------
    def _play_sfx(self, name):
        if self.notifier is not None:
            self.notifier.play_sfx(name)

    def _show_habit_reward_gain(self, exp_amount, coin_amount):
        self._set_label_text(self.exp_gain_label, f"+{exp_amount} EXP")
        self._set_label_text(self.coin_gain_label, f"+{coin_amount} Coins")
        self._reward_gain_timer = 4.5

    def _clear_reward_gain(self):
        self._set_label_text(self.exp_gain_label, "")
        self._set_label_text(self.coin_gain_label, "")
        self._reward_gain_timer = 0.0

    def _set_save_status(self, text):
        if hasattr(self, "save_status_label") and self.save_status_label.text != text:
            self.save_status_label.set_text(text)

    @staticmethod
    def _set_label_text(label, text):
        if label.text != text:
            label.set_text(text)

    @staticmethod
    def _set_bar_progress(bar, value):
        if bar.current_progress != value:
            bar.set_current_progress(value)

    def build_save_snapshot(self):
        """Bangun snapshot state game untuk disimpan oleh DataManager."""
        settings = {}
        if self.pomodoro is not None and hasattr(self.pomodoro, "to_dict"):
            settings.update(self.pomodoro.to_dict())
        if self.notifier is not None and hasattr(self.notifier, "to_dict"):
            settings.update(self.notifier.to_dict())

        inventory_data = {}
        if self.shop is not None:
            inventory_data = dict(self.shop.inventory.items)

        return {
            "pet": self.pet,
            "habits": self.habit_manager if self.habit_manager is not None else [],
            "inventory": inventory_data,
            "coins": self.pet.coins if self.pet is not None else self.coins,
            "settings": settings,
        }

    def save_now(self, reason="Tersimpan"):
        """Simpan progres saat ini lewat DataManager (jika tersedia)."""
        if self.data_manager is None or self.pet is None:
            self._set_save_status("Save tidak aktif (mode dummy).")
            return False

        self._just_reset = False
        ok = self.data_manager.save_game(**self.build_save_snapshot())
        if ok:
            stamp = datetime.now().strftime("%H:%M:%S")
            self._set_save_status(f"{reason} ({stamp})")
        else:
            self._set_save_status("Gagal menyimpan data!")
        return ok

    def save_on_exit(self):
        """Simpan progres saat keluar aplikasi kecuali baru saja reset save."""
        if self._just_reset:
            return False
        return self.save_now(reason="Tersimpan")

    def _on_model_state_changed(self):
        """Dipanggil setelah interaksi shop/mission mengubah state pet/inventory."""
        self.sync_from_models()
        self.save_now()

    def _on_focus_end(self):
        """Dipanggil otomatis oleh PomodoroTimer saat sesi fokus selesai."""
        if self.pet is not None:
            self.pet.decay_per_cycle()
        if self.mission_manager is not None:
            self.mission_manager.generate_missions(3)
        if self._break_view is not None and self._break_view.alive():
            self._break_view.kill()
            self._break_view = None
            self.break_window = None
        elif self.break_window is not None and self.break_window.alive():
            self.break_window.kill()
            self.break_window = None

        self.sync_from_models()
        self.save_now()
        self.open_break_popup()

    def _on_break_end(self):
        """Dipanggil otomatis oleh PomodoroTimer saat sesi break selesai."""
        self.sync_from_models()
        self.save_now()

    # ------------------------------------------------------------------
    # Setup UI
    # ------------------------------------------------------------------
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
                loaded[state] = pygame.transform.smoothscale(img, (300, 300))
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
            relative_rect=pygame.Rect((40, 24), (380, 26)),
            text=f"Level {self.level}  |  EXP: {self.exp}/100  |  Coins: {self.coins}",
            manager=self.manager,
            object_id="#section_title",
        )
        self.exp_gain_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((165, 50), (115, 22)),
            text="",
            manager=self.manager,
            object_id="#reward_label",
        )
        self.coin_gain_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((285, 50), (125, 22)),
            text="",
            manager=self.manager,
            object_id="#reward_label",
        )

        # Status Bar: Hunger
        self.hunger_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((50, 295), (360, 22)),
            text=f"Hunger: {self.hunger}/100",
            manager=self.manager,
        )
        self.hunger_bar = pygame_gui.elements.UIProgressBar(
            relative_rect=pygame.Rect((50, 317), (360, 20)),
            manager=self.manager,
            object_id="#hunger_bar",
        )
        self.hunger_bar.set_current_progress(self.hunger)

        # Status Bar: Thirst
        self.thirst_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((50, 340), (360, 22)),
            text=f"Thirst: {self.thirst}/100",
            manager=self.manager,
        )
        self.thirst_bar = pygame_gui.elements.UIProgressBar(
            relative_rect=pygame.Rect((50, 362), (360, 20)),
            manager=self.manager,
            object_id="#thirst_bar",
        )
        self.thirst_bar.set_current_progress(self.thirst)

        # Status Bar: Mood
        self.mood_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((50, 385), (360, 22)),
            text=f"Mood: {self.mood}/100",
            manager=self.manager,
        )
        self.mood_bar = pygame_gui.elements.UIProgressBar(
            relative_rect=pygame.Rect((50, 407), (360, 20)),
            manager=self.manager,
            object_id="#mood_bar",
        )
        self.mood_bar.set_current_progress(self.mood)

        # Tombol aksi Pet, Break, Settings, Save
        self.shop_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((50, 446), (175, 40)),
            text="Open Shop",
            manager=self.manager,
        )
        self.test_break_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((235, 446), (175, 40)),
            text="Break Missions",
            manager=self.manager,
        )
        self.settings_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((50, 496), (175, 38)),
            text="Settings",
            manager=self.manager,
        )
        self.save_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((235, 496), (175, 38)),
            text="Save Game",
            manager=self.manager,
        )
        self.save_status_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((50, 542), (360, 24)),
            text="Siap bermain",
            manager=self.manager,
            object_id="#sub_label",
        )

    def _setup_pomodoro_panel(self):
        self.pomo_title = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 24), (440, 26)),
            text="POMODORO TIMER - READY",
            manager=self.manager,
            object_id="#section_title",
        )
        self.timer_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 52), (440, 62)),
            text="25:00",
            manager=self.manager,
            object_id="#timer_label",
        )
        self.start_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((480, 120), (102, 38)),
            text="Start",
            manager=self.manager,
        )
        self.pause_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((592, 120), (102, 38)),
            text="Pause",
            manager=self.manager,
        )
        self.reset_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((704, 120), (102, 38)),
            text="Reset",
            manager=self.manager,
        )
        self.skip_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((816, 120), (102, 38)),
            text="Skip",
            manager=self.manager,
        )
        self.pomo_info_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 170), (310, 24)),
            text="Focus selesai: 0  |  25m / 5m",
            manager=self.manager,
            object_id="#sub_label",
        )
        self.fast_forward_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((800, 166), (118, 28)),
            text="Demo: 1x",
            manager=self.manager,
        )

    def _setup_habit_panel(self):
        self.habit_title = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 242), (440, 26)),
            text="DAILY HABITS (Max. 5)",
            manager=self.manager,
            object_id="#section_title",
        )
        self.habit_input = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect((480, 276), (345, 36)),
            manager=self.manager,
        )
        self.add_habit_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((835, 276), (85, 36)),
            text="+ Add",
            manager=self.manager,
        )
        self.habit_feedback_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 546), (440, 24)),
            text="Selesaikan habit untuk dapat +10 Coins & +20 EXP.",
            manager=self.manager,
            object_id="#sub_label",
        )

    # ------------------------------------------------------------------
    # Sinkronisasi tampilan
    # ------------------------------------------------------------------
    def _update_stats_display(self):
        self.hunger = max(0, min(100, self.hunger))
        self.thirst = max(0, min(100, self.thirst))
        self.mood = max(0, min(100, self.mood))

        if self.pet is not None:
            max_exp = self.pet.exp_to_next_level()
            header_text = (
                f"{self.pet.name} | Lv {self.level} | "
                f"EXP: {self.exp}/{max_exp} | Coins: {self.coins}"
            )
        else:
            if self.exp >= 100:
                self.level += self.exp // 100
                self.exp = self.exp % 100
            max_exp = 100
            header_text = f"Level {self.level}  |  EXP: {self.exp}/{max_exp}  |  Coins: {self.coins}"

        self._set_label_text(self.stats_header, header_text)
        self._set_label_text(self.hunger_label, f"Hunger: {self.hunger}/100")
        self._set_bar_progress(self.hunger_bar, self.hunger)

        self._set_label_text(self.thirst_label, f"Thirst: {self.thirst}/100")
        self._set_bar_progress(self.thirst_bar, self.thirst)

        self._set_label_text(self.mood_label, f"Mood: {self.mood}/100")
        self._set_bar_progress(self.mood_bar, self.mood)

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

        if self._shop_view is not None and self._shop_view.alive():
            self._shop_view.refresh()

        if self.pomodoro is not None:
            self._set_label_text(self.timer_label, self.pomodoro.remaining_text)
            state_val = getattr(self.pomodoro.state, "value", "idle")
            if getattr(self.pomodoro, "paused", False):
                status_text = "PAUSED"
            elif state_val == "focus":
                status_text = "FOCUS SESSION"
            elif state_val == "break":
                status_text = "BREAK TIME"
            else:
                status_text = "READY"
            self._set_label_text(self.pomo_title, f"POMODORO TIMER - {status_text}")

            focus_m = round(self.pomodoro.focus_seconds / 60, 2)
            break_m = round(self.pomodoro.break_seconds / 60, 2)
            sessions = self.pomodoro.completed_focus_sessions
            self._set_label_text(
                self.pomo_info_label,
                f"Focus selesai: {sessions}  |  {focus_m:g}m / {break_m:g}m",
            )
            ff_text = f"Demo: {self.pomodoro.speed:g}x"
            if self.fast_forward_btn.text != ff_text:
                self.fast_forward_btn.set_text(ff_text)

    # ------------------------------------------------------------------
    # Pop-ups: Shop, Break Missions, Settings
    # ------------------------------------------------------------------
    def open_shop_popup(self):
        if self.shop_window is not None and self.shop_window.alive():
            return

        if self.shop is not None and self.pet is not None:
            self._shop_view = ShopView(
                manager=self.manager,
                shop=self.shop,
                pet=self.pet,
                on_state_changed=self._on_model_state_changed,
                play_sfx=self._play_sfx,
            )
            self.shop_window = self._shop_view.window
            return

        # Mode dummy cadangan saat pet/shop None
        self._shop_view = None
        self.shop_window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect((225, 140), (510, 290)),
            manager=self.manager,
            window_display_title="Pet Shop",
        )
        self.shop_info_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 15), (450, 30)),
            text=f"Saldo Koin Kamu: {self.coins} Coins",
            manager=self.manager,
            container=self.shop_window,
            object_id="#section_title",
        )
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

    def _handle_dummy_shop_purchase(self, stat, amount, cost):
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

        if self.mission_manager is not None and self.pet is not None:
            if not self.mission_manager.pending_missions():
                self.mission_manager.generate_missions(3)
            self._break_view = BreakMissionView(
                manager=self.manager,
                mission_manager=self.mission_manager,
                pet=self.pet,
                on_state_changed=self._on_model_state_changed,
                play_sfx=self._play_sfx,
            )
            self.break_window = self._break_view.window
            return

        # Mode dummy cadangan
        self._break_view = None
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

    def open_settings_popup(self):
        if self.settings_window is not None and self.settings_window.alive():
            return

        self._settings_view = SettingsView(
            manager=self.manager,
            pomodoro=self.pomodoro,
            notifier=self.notifier,
            on_apply_settings=self._apply_settings,
            on_reset_save=self._reset_save_data,
            play_sfx=self._play_sfx,
        )
        self.settings_window = self._settings_view.window

    def _apply_settings(self, focus_min, break_min, notif_enabled, sound_enabled):
        if self.pomodoro is not None:
            self.pomodoro.set_durations(focus_min, break_min)
        if self.notifier is not None:
            self.notifier.notifications_enabled = notif_enabled
            self.notifier.sound_enabled = sound_enabled
        self.sync_from_models()
        self.save_now(reason="Pengaturan disimpan")

    def _reset_save_data(self):
        if self.data_manager is not None:
            self.data_manager.delete_save()

        if self.pet is not None:
            fresh = Pet()
            self.pet.name = fresh.name
            self.pet.hunger = fresh.hunger
            self.pet.thirst = fresh.thirst
            self.pet.mood = fresh.mood
            self.pet.exp = fresh.exp
            self.pet.level = fresh.level
            self.pet.coins = fresh.coins

        if self.habit_manager is not None:
            self.habit_manager.habits.clear()
        if self.shop is not None:
            self.shop.inventory.items.clear()
        if self.mission_manager is not None:
            self.mission_manager.current_missions.clear()
        if self.pomodoro is not None:
            self.pomodoro.reset()
            self.pomodoro.set_fast_forward(False)
            self.pomodoro.set_durations(
                self.pomodoro.DEFAULT_FOCUS_MINUTES,
                self.pomodoro.DEFAULT_BREAK_MINUTES,
            )
            self.pomodoro.completed_focus_sessions = 0

        if self._shop_view is not None and self._shop_view.alive():
            self._shop_view.refresh()
        if self._break_view is not None and self._break_view.alive():
            self._break_view.kill()
            self._break_view = None
            self.break_window = None

        self._just_reset = True
        self._clear_reward_gain()
        self.sync_from_models()
        self.refresh_habit_list()
        self._set_save_status("Save dihapus. Game baru dimulai!")

    # ------------------------------------------------------------------
    # Habit list
    # ------------------------------------------------------------------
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
            y_pos = 322 + (idx * 44)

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

    def _handle_add_habit(self):
        new_habit = self.habit_input.get_text().strip()
        if not new_habit:
            self._set_label_text(self.habit_feedback_label, "Nama habit tidak boleh kosong.")
            return

        if self.habit_manager is not None:
            try:
                self.habit_manager.add_habit(new_habit)
                self.habit_input.set_text("")
                self._set_label_text(
                    self.habit_feedback_label, f"Habit '{new_habit}' ditambahkan!"
                )
                self._play_sfx("button")
                self.refresh_habit_list()
                self.save_now()
            except ValueError as err:
                self._set_label_text(self.habit_feedback_label, str(err))
        elif len(self.dummy_habits) < 5:
            self.dummy_habits.append(new_habit)
            self.habit_input.set_text("")
            self.refresh_habit_list()
        else:
            self._set_label_text(self.habit_feedback_label, "Maksimal 5 habit aktif.")

    # ------------------------------------------------------------------
    # Event & Update loop
    # ------------------------------------------------------------------
    def handle_event(self, event):
        if event.type == pygame_gui.UI_WINDOW_CLOSE:
            if event.ui_element == self.shop_window:
                self._shop_view = None
                self.shop_window = None
            elif event.ui_element == self.break_window:
                self._break_view = None
                self.break_window = None
            elif event.ui_element == self.settings_window:
                self._settings_view = None
                self.settings_window = None

        if (
            event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED
            and event.ui_element == self.habit_input
        ):
            self._handle_add_habit()

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            self._handle_button_pressed(event.ui_element)

        self.manager.process_events(event)

    def _handle_button_pressed(self, element):
        # Pop-up view handlers
        if self._shop_view is not None and self._shop_view.alive():
            if self._shop_view.handle_button(element):
                return

        if self._break_view is not None and self._break_view.alive():
            result = self._break_view.handle_button(element)
            if result == "closed":
                self._break_view = None
                self.break_window = None
                return
            if result == "handled":
                return

        if self._settings_view is not None and self._settings_view.alive():
            result = self._settings_view.handle_button(element)
            if result == "closed":
                self._settings_view = None
                self.settings_window = None
                return
            if result == "handled":
                return

        # Kontrol Pomodoro
        if element == self.start_btn:
            if self.pomodoro is not None:
                if getattr(self.pomodoro, "paused", False):
                    self.pomodoro.resume()
                elif getattr(self.pomodoro.state, "value", "idle") == "idle":
                    self.pomodoro.start_focus()
                self._play_sfx("button")
                self.sync_from_models()
        elif element == self.pause_btn:
            if self.pomodoro is not None:
                self.pomodoro.pause()
                self._play_sfx("button")
                self.sync_from_models()
        elif element == self.reset_btn:
            if self.pomodoro is not None:
                self.pomodoro.reset()
                self._play_sfx("button")
                self.sync_from_models()
        elif element == self.skip_btn:
            if self.pomodoro is not None:
                self.pomodoro.skip()
                self._play_sfx("button")
                self.sync_from_models()
        elif element == self.fast_forward_btn:
            if self.pomodoro is not None:
                self.pomodoro.set_fast_forward(not self.pomodoro.fast_forward)
                self._play_sfx("button")
                self.sync_from_models()

        # Buka Pop-up & Save
        elif element == self.shop_btn:
            self._play_sfx("button")
            self.open_shop_popup()
        elif element == self.test_break_btn:
            self._play_sfx("button")
            self.open_break_popup()
        elif element == self.settings_btn:
            self._play_sfx("button")
            self.open_settings_popup()
        elif element == self.save_btn:
            self._play_sfx("button")
            self.save_now(reason="Tersimpan")

        # Tambah Habit
        elif element == self.add_habit_btn:
            self._handle_add_habit()

        # Tombol Pop-up Shop (mode dummy saja)
        elif (
            self._shop_view is None
            and self.shop_window is not None
            and element == getattr(self, "buy_food_btn", None)
        ):
            self._handle_dummy_shop_purchase("hunger", 25, 15)
        elif (
            self._shop_view is None
            and self.shop_window is not None
            and element == getattr(self, "buy_drink_btn", None)
        ):
            self._handle_dummy_shop_purchase("thirst", 25, 10)
        elif (
            self._shop_view is None
            and self.shop_window is not None
            and element == getattr(self, "buy_toy_btn", None)
        ):
            self._handle_dummy_shop_purchase("mood", 25, 20)

        # Tombol Pop-up Break (mode dummy saja)
        elif (
            self._break_view is None
            and self.break_window is not None
            and element == getattr(self, "complete_mission_btn", None)
        ):
            self.exp += 20
            self.coins += 15
            self.mood += 10
            self._update_stats_display()
            self.break_window.kill()
            self.break_window = None
        elif (
            self._break_view is None
            and self.break_window is not None
            and element == getattr(self, "skip_mission_btn", None)
        ):
            self.mood -= 25
            self._update_stats_display()
            self.break_window.kill()
            self.break_window = None

        # Tombol Done / X pada setiap baris habit
        else:
            for row in self.habit_row_widgets:
                if element == row["done_btn"]:
                    if self.habit_manager is not None:
                        try:
                            res = self.habit_manager.complete_habit(row["index"], self.pet)
                            msg = f"+{res['coins']} Coins, +{res['exp']} EXP!"
                            if res["levels_gained"] > 0:
                                msg += f" LEVEL UP! (Lv {self.pet.level})"
                                self._play_sfx("level_up")
                            else:
                                self._play_sfx("button")
                            self._set_label_text(self.habit_feedback_label, msg)
                            self._show_habit_reward_gain(res["exp"], res["coins"])
                            self.sync_from_models()
                            self.refresh_habit_list()
                            self.save_now()
                        except ValueError as err:
                            self._set_label_text(self.habit_feedback_label, str(err))
                    else:
                        self.dummy_habits.pop(row["index"])
                        self.coins += 10
                        self.exp += 15
                        self._show_habit_reward_gain(15, 10)
                        self._update_stats_display()
                        self.refresh_habit_list()
                    break

                elif element == row["del_btn"]:
                    if self.habit_manager is not None:
                        removed = self.habit_manager.remove_habit(row["index"])
                        self._set_label_text(
                            self.habit_feedback_label, f"Habit '{removed.name}' dihapus."
                        )
                        self._play_sfx("button")
                        self.refresh_habit_list()
                        self.save_now()
                    else:
                        self.dummy_habits.pop(row["index"])
                        self.refresh_habit_list()
                    break

    def update(self, time_delta):
        # Cek pergantian hari saat aplikasi tetap terbuka melewati tengah malam
        today_str = date.today().isoformat()
        if today_str != self._current_date:
            self._current_date = today_str
            if self.habit_manager is not None:
                self.habit_manager.reset_daily()
                self.refresh_habit_list()
                self._set_label_text(
                    self.habit_feedback_label, "Hari baru! Status centang habit di-reset."
                )
                self.save_now(reason="Reset harian tersimpan")

        if self._reward_gain_timer > 0:
            self._reward_gain_timer -= max(0.0, time_delta)
            if self._reward_gain_timer <= 0:
                self._clear_reward_gain()

        if self.pomodoro is not None:
            self.pomodoro.update(time_delta)
            self.sync_from_models()

        if (
            self.data_manager is not None
            and self.pet is not None
            and not self._just_reset
            and self.data_manager.autosave_tick(time_delta, self.build_save_snapshot)
        ):
            stamp = datetime.now().strftime("%H:%M:%S")
            self._set_save_status(f"Autosaved ({stamp})")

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
            screen.blit(sprite, (80, 42))
        else:
            fallback_colors = {
                "happy": (175, 215, 200),
                "hungry": (240, 175, 140),
                "thirsty": (155, 200, 240),
                "sad": (185, 190, 205),
            }
            pygame.draw.rect(
                screen, fallback_colors[current_state], (80, 74, 300, 220), border_radius=20
            )

        self.manager.draw_ui(screen)
