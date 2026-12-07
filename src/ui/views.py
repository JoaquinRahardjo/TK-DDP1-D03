import pygame
import pygame_gui

from src.models.pet import InsufficientCoinsError


class ShopView:
    """Pop-up Shop & Inventory berbasis model Shop dan Inventory."""

    def __init__(self, manager, shop, pet, on_state_changed, play_sfx=None):
        self.manager = manager
        self.shop = shop
        self.pet = pet
        self.on_state_changed = on_state_changed
        self.play_sfx = play_sfx or (lambda _name: None)
        self.rows = []

        self.window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect((140, 45), (680, 510)),
            manager=self.manager,
            window_display_title="Pet Shop & Inventory",
        )

        self.coins_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 10), (320, 28)),
            text="",
            manager=self.manager,
            container=self.window,
            object_id="#section_title",
        )
        self.info_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 38), (620, 26)),
            text="Beli item dengan Coins, lalu klik Use untuk merawat pet.",
            manager=self.manager,
            container=self.window,
        )

        items = self.shop.list_items()
        for idx, item in enumerate(items):
            y_pos = 74 + (idx * 40)
            stat_label = item.target_stat.capitalize()
            item_lbl = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect((20, y_pos), (335, 34)),
                text=f"{item.name} (+{item.effect} {stat_label}) - {item.price}c",
                manager=self.manager,
                container=self.window,
            )
            stock_lbl = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect((365, y_pos), (85, 34)),
                text="Stok: 0",
                manager=self.manager,
                container=self.window,
            )
            buy_btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect((460, y_pos), (85, 34)),
                text="Buy",
                manager=self.manager,
                container=self.window,
            )
            use_btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect((555, y_pos), (85, 34)),
                text="Use",
                manager=self.manager,
                container=self.window,
            )
            self.rows.append(
                {
                    "item": item,
                    "item_lbl": item_lbl,
                    "stock_lbl": stock_lbl,
                    "buy_btn": buy_btn,
                    "use_btn": use_btn,
                }
            )

        self.refresh()

    def alive(self):
        return self.window is not None and self.window.alive()

    def kill(self):
        if self.window is not None and self.window.alive():
            self.window.kill()

    def refresh(self):
        self.coins_label.set_text(f"Saldo Koin: {self.pet.coins} Coins")
        for row in self.rows:
            qty = self.shop.inventory.count(row["item"].name)
            row["stock_lbl"].set_text(f"Stok: {qty}")
            if qty > 0:
                row["use_btn"].enable()
            else:
                row["use_btn"].disable()

    def handle_button(self, ui_element):
        for row in self.rows:
            item = row["item"]
            if ui_element == row["buy_btn"]:
                try:
                    self.shop.buy(item.name, self.pet)
                    qty = self.shop.inventory.count(item.name)
                    self.info_label.set_text(
                        f"Beli {item.name} berhasil! Stok: {qty} | Sisa koin: {self.pet.coins}"
                    )
                    self.play_sfx("button")
                    self.refresh()
                    self.on_state_changed()
                except InsufficientCoinsError as err:
                    self.info_label.set_text(str(err))
                return True

            if ui_element == row["use_btn"]:
                try:
                    gained = self.shop.use_item(item.name, self.pet)
                    stat_name = item.target_stat.capitalize()
                    if gained > 0:
                        self.info_label.set_text(
                            f"Pakai {item.name}: +{gained} {stat_name}!"
                        )
                    else:
                        self.info_label.set_text(
                            f"Pakai {item.name}: {stat_name} sudah penuh (100)."
                        )
                    self.play_sfx("button")
                    self.refresh()
                    self.on_state_changed()
                except ValueError as err:
                    self.info_label.set_text(str(err))
                return True
        return False


class BreakMissionView:
    """Pop-up misi istirahat sehat berbasis BreakMissionManager."""

    def __init__(self, manager, mission_manager, pet, on_state_changed, play_sfx=None):
        self.manager = manager
        self.mission_manager = mission_manager
        self.pet = pet
        self.on_state_changed = on_state_changed
        self.play_sfx = play_sfx or (lambda _name: None)
        self.rows = []

        self.window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect((140, 115), (680, 355)),
            manager=self.manager,
            window_display_title="Break Time Missions!",
        )

        self.header_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 12), (620, 28)),
            text="Misi Istirahat Sehat - Selesaikan untuk Coin & EXP!",
            manager=self.manager,
            container=self.window,
            object_id="#section_title",
        )
        self.info_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 42), (620, 26)),
            text="Pilih 'Selesai' setelah melakukan misi, atau 'Lewati' (-10 Mood).",
            manager=self.manager,
            container=self.window,
        )

        for idx, mission in enumerate(self.mission_manager.current_missions):
            y_pos = 78 + (idx * 58)
            mission_lbl = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect((20, y_pos), (425, 38)),
                text="",
                manager=self.manager,
                container=self.window,
            )
            done_btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect((455, y_pos), (95, 38)),
                text="Selesai",
                manager=self.manager,
                container=self.window,
            )
            skip_btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect((560, y_pos), (95, 38)),
                text="Lewati",
                manager=self.manager,
                container=self.window,
            )
            self.rows.append(
                {
                    "index": idx,
                    "mission": mission,
                    "label": mission_lbl,
                    "done_btn": done_btn,
                    "skip_btn": skip_btn,
                }
            )

        self.close_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((265, 262), (140, 38)),
            text="Tutup",
            manager=self.manager,
            container=self.window,
        )
        self.refresh()

    def alive(self):
        return self.window is not None and self.window.alive()

    def kill(self):
        if self.window is not None and self.window.alive():
            self.window.kill()

    def refresh(self):
        for row in self.rows:
            mission = row["mission"]
            idx = row["index"] + 1
            if mission.status == "completed":
                row["label"].set_text(f"{idx}. [v] {mission.name}")
                row["done_btn"].disable()
                row["skip_btn"].disable()
            elif mission.status == "skipped":
                row["label"].set_text(f"{idx}. [x] {mission.name}")
                row["done_btn"].disable()
                row["skip_btn"].disable()
            else:
                row["label"].set_text(f"{idx}. {mission.name}")
                row["done_btn"].enable()
                row["skip_btn"].enable()

    def handle_button(self, ui_element):
        if ui_element == self.close_btn:
            self.kill()
            return "closed"

        for row in self.rows:
            mission = row["mission"]
            if ui_element == row["done_btn"]:
                try:
                    res = mission.complete(self.pet)
                    msg = f"Misi selesai! +{res['coins']} Coins, +{res['exp']} EXP"
                    if res["levels_gained"] > 0:
                        msg += f" (LEVEL UP! Lv {self.pet.level})"
                        self.play_sfx("level_up")
                    else:
                        self.play_sfx("button")
                    self.info_label.set_text(msg)
                    self.refresh()
                    self.on_state_changed()
                except ValueError as err:
                    self.info_label.set_text(str(err))
                return "handled"

            if ui_element == row["skip_btn"]:
                try:
                    res = mission.skip(self.pet)
                    self.info_label.set_text(
                        f"Misi dilewati (-{res['mood_penalty']} Mood)."
                    )
                    self.play_sfx("button")
                    self.refresh()
                    self.on_state_changed()
                except ValueError as err:
                    self.info_label.set_text(str(err))
                return "handled"

        return None


class SettingsView:
    """Pop-up pengaturan timer, notifikasi/suara, dan reset data save."""

    def __init__(
        self,
        manager,
        pomodoro,
        notifier,
        on_apply_settings,
        on_reset_save,
        play_sfx=None,
    ):
        self.manager = manager
        self.pomodoro = pomodoro
        self.notifier = notifier
        self.on_apply_settings = on_apply_settings
        self.on_reset_save = on_reset_save
        self.play_sfx = play_sfx or (lambda _name: None)

        self._notifications_enabled = (
            notifier.notifications_enabled if notifier is not None else True
        )
        self._sound_enabled = notifier.sound_enabled if notifier is not None else True
        self._confirm_reset = False

        self.window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect((210, 95), (540, 405)),
            manager=self.manager,
            window_display_title="Settings & Save Data",
        )

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 20), (235, 34)),
            text="Durasi Fokus (menit):",
            manager=self.manager,
            container=self.window,
        )
        focus_val = f"{round(pomodoro.focus_seconds / 60, 2):g}" if pomodoro is not None else "25"
        self.focus_input = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect((270, 20), (235, 34)),
            manager=self.manager,
            container=self.window,
        )
        self.focus_input.set_text(focus_val)

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 68), (235, 34)),
            text="Durasi Break (menit):",
            manager=self.manager,
            container=self.window,
        )
        break_val = f"{round(pomodoro.break_seconds / 60, 2):g}" if pomodoro is not None else "5"
        self.break_input = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect((270, 68), (235, 34)),
            manager=self.manager,
            container=self.window,
        )
        self.break_input.set_text(break_val)

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 118), (235, 34)),
            text="Notifikasi Desktop:",
            manager=self.manager,
            container=self.window,
        )
        self.notif_toggle_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((270, 118), (235, 34)),
            text=self._toggle_text(self._notifications_enabled),
            manager=self.manager,
            container=self.window,
        )

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 166), (235, 34)),
            text="Efek Suara (SFX):",
            manager=self.manager,
            container=self.window,
        )
        self.sound_toggle_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((270, 166), (235, 34)),
            text=self._toggle_text(self._sound_enabled),
            manager=self.manager,
            container=self.window,
        )

        self.info_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((20, 212), (485, 28)),
            text="Perubahan durasi berlaku mulai sesi berikutnya.",
            manager=self.manager,
            container=self.window,
        )

        self.save_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((20, 254), (235, 40)),
            text="Simpan Pengaturan",
            manager=self.manager,
            container=self.window,
        )
        self.reset_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((270, 254), (235, 40)),
            text="Reset Save (Game Baru)",
            manager=self.manager,
            container=self.window,
        )
        self.close_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((195, 308), (150, 36)),
            text="Tutup",
            manager=self.manager,
            container=self.window,
        )

    @staticmethod
    def _toggle_text(enabled):
        return "ON" if enabled else "OFF"

    def alive(self):
        return self.window is not None and self.window.alive()

    def kill(self):
        if self.window is not None and self.window.alive():
            self.window.kill()

    def handle_button(self, ui_element):
        if ui_element == self.close_btn:
            self.kill()
            return "closed"

        if ui_element == self.notif_toggle_btn:
            self._notifications_enabled = not self._notifications_enabled
            self.notif_toggle_btn.set_text(self._toggle_text(self._notifications_enabled))
            self.play_sfx("button")
            return "handled"

        if ui_element == self.sound_toggle_btn:
            self._sound_enabled = not self._sound_enabled
            self.sound_toggle_btn.set_text(self._toggle_text(self._sound_enabled))
            self.play_sfx("button")
            return "handled"

        if ui_element == self.save_btn:
            self._confirm_reset = False
            self.reset_btn.set_text("Reset Save (Game Baru)")
            try:
                focus_min = float(self.focus_input.get_text().strip())
                break_min = float(self.break_input.get_text().strip())
                self.on_apply_settings(
                    focus_min,
                    break_min,
                    self._notifications_enabled,
                    self._sound_enabled,
                )
                self.info_label.set_text("Pengaturan disimpan!")
                self.play_sfx("button")
            except ValueError as err:
                self.info_label.set_text(f"Input tidak valid: {err}")
            return "handled"

        if ui_element == self.reset_btn:
            if not self._confirm_reset:
                self._confirm_reset = True
                self.reset_btn.set_text("Konfirmasi Reset?")
                self.info_label.set_text(
                    "Klik sekali lagi untuk menghapus save & mulai baru!"
                )
                return "handled"

            self.on_reset_save()
            self._confirm_reset = False
            self.reset_btn.set_text("Reset Save (Game Baru)")
            self.focus_input.set_text(
                f"{round(self.pomodoro.focus_seconds / 60, 2):g}" if self.pomodoro else "25"
            )
            self.break_input.set_text(
                f"{round(self.pomodoro.break_seconds / 60, 2):g}" if self.pomodoro else "5"
            )
            self.info_label.set_text("Save dihapus. Memulai game baru!")
            self.play_sfx("button")
            return "handled"

        return None
