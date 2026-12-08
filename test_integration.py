"""
test_integration.py - Tes integrasi DataManager, Shop, BreakMission, Notifier, Pomodoro, dan GameUI.
Jalankan dari root folder proyek:  python test_integration.py
"""
import json
import os
import tempfile
import unittest
import warnings
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pygame_gui

from main import create_game_session
from src.models.habit import Habit, HabitManager
from src.models.mission import BreakMission
from src.models.pet import Pet
from src.models.shop import Inventory, Shop
from src.systems.data_manager import DataManager
from src.systems.notifier import Notifier
from src.systems.pomodoro import PomodoroState, PomodoroTimer
from src.ui.ui_manager import GameUI


def _press_button(ui: GameUI, button) -> None:
    """Simulasikan event klik tombol pygame_gui di GameUI."""
    event = pygame.event.Event(
        pygame_gui.UI_BUTTON_PRESSED,
        {"ui_element": button, "ui_object_id": button.most_specific_combined_id},
    )
    ui.handle_event(event)


class TestDataManagerIntegration(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.save_path = Path(self.tmpdir.name) / "save_data.json"
        self.dm = DataManager(path=self.save_path, autosave_interval=10.0)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_save_and_load_with_inventory_object_and_settings(self):
        pet = Pet(name="Mochi", hunger=70, thirst=60, mood=85, exp=40, level=2, coins=95)
        hm = HabitManager()
        hm.add_habit("Minum air")
        hm.complete_habit(0, pet)
        inv = Inventory({"Apel": 2, "Bola": 1})
        pomodoro = PomodoroTimer(focus_minutes=30, break_minutes=7)
        pomodoro.completed_focus_sessions = 4
        notifier = Notifier(notifications_enabled=False, sound_enabled=True, volume=0.5)

        settings = {**pomodoro.to_dict(), **notifier.to_dict()}
        ok = self.dm.save_game(
            pet=pet,
            habits=hm,
            inventory=inv,
            coins=pet.coins,
            settings=settings,
        )
        self.assertTrue(ok)
        self.assertTrue(self.dm.has_save())

        loaded = self.dm.load_game(Pet, Habit)
        self.assertTrue(loaded.loaded_from_file)
        self.assertEqual(loaded.warnings, [])
        self.assertEqual(loaded.pet.name, "Mochi")
        self.assertEqual(loaded.pet.level, pet.level)
        self.assertEqual(loaded.pet.coins, pet.coins)
        self.assertEqual(len(loaded.habits), 1)
        self.assertTrue(loaded.habits[0].completed)
        self.assertEqual(loaded.inventory, {"Apel": 2, "Bola": 1})
        self.assertFalse(loaded.is_new_day)
        self.assertEqual(loaded.settings["focus_minutes"], 30.0)
        self.assertEqual(loaded.settings["completed_focus_sessions"], 4)

    def test_new_day_resets_daily_habits_in_session(self):
        pet = Pet(coins=20)
        hm = HabitManager()
        hm.add_habit("Baca buku")
        hm.complete_habit(0, pet)
        self.dm.save_game(pet=pet, habits=hm, inventory={"Apel": 1}, coins=pet.coins)

        raw = json.loads(self.save_path.read_text(encoding="utf-8"))
        raw["last_open_date"] = (date.today() - timedelta(days=1)).isoformat()
        self.save_path.write_text(json.dumps(raw), encoding="utf-8")

        session = create_game_session(data_manager=self.dm)
        self.assertTrue(session["game_data"].is_new_day)
        self.assertEqual(len(session["habit_manager"].habits), 1)
        self.assertFalse(session["habit_manager"].habits[0].completed)
        self.assertEqual(session["shop"].inventory.count("Apel"), 1)
        self.assertEqual(session["initial_status"], "Hari baru! Habit harian di-reset")

    def test_corrupt_save_backs_up_and_recovers(self):
        self.save_path.write_text("{corrupt json!!!", encoding="utf-8")
        session = create_game_session(data_manager=self.dm)
        self.assertFalse(session["game_data"].loaded_from_file)
        self.assertTrue(len(session["game_data"].warnings) >= 1)
        self.assertEqual(session["pet"].level, 1)
        self.assertEqual(session["pet"].coins, 0)
        backups = list(Path(self.tmpdir.name).glob("save_data.corrupt-*.json"))
        self.assertEqual(len(backups), 1)

    def test_autosave_tick_respects_interval(self):
        pet = Pet(coins=15)
        hm = HabitManager()
        snap = lambda: {"pet": pet, "habits": hm, "inventory": {}, "coins": pet.coins, "settings": {}}
        self.assertFalse(self.dm.autosave_tick(5.0, snap))
        self.assertFalse(self.dm.has_save())
        self.assertTrue(self.dm.autosave_tick(5.5, snap))
        self.assertTrue(self.dm.has_save())


class TestGameUIFullIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((960, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.save_path = Path(self.tmpdir.name) / "save_data.json"
        self.dm = DataManager(path=self.save_path, autosave_interval=30.0)

    def tearDown(self):
        self.tmpdir.cleanup()

    def _make_ui(self):
        session = create_game_session(data_manager=self.dm)
        ui = GameUI(
            (960, 600),
            pet=session["pet"],
            habit_manager=session["habit_manager"],
            pomodoro=session["pomodoro"],
            shop=session["shop"],
            mission_manager=session["mission_manager"],
            data_manager=session["data_manager"],
            notifier=session["notifier"],
            initial_status=session["initial_status"],
        )
        return session, ui

    def test_dummy_mode_remains_functional(self):
        ui = GameUI((960, 600))
        ui.update(0.016)
        ui.draw(self.screen)
        _press_button(ui, ui.shop_btn)
        self.assertIsNotNone(ui.shop_window)
        _press_button(ui, ui.buy_food_btn)
        _press_button(ui, ui.test_break_btn)
        self.assertIsNotNone(ui.break_window)
        _press_button(ui, ui.complete_mission_btn)
        self.assertIsNone(ui.break_window)

    def test_habit_shop_and_persistence_round_trip(self):
        session, ui = self._make_ui()
        pet = session["pet"]

        # Tambah habit lewat UI
        ui.habit_input.set_text("Olahraga ringan")
        _press_button(ui, ui.add_habit_btn)
        self.assertEqual(len(session["habit_manager"].habits), 1)
        self.assertTrue(self.dm.has_save())

        # Duplikat ditolak dengan pesan error UI
        ui.habit_input.set_text("olahraga ringan")
        _press_button(ui, ui.add_habit_btn)
        self.assertEqual(len(session["habit_manager"].habits), 1)
        self.assertIn("sudah ada", ui.habit_feedback_label.text)

        # Selesaikan habit -> +10 Coins, +20 EXP dan muncul indikator di bawah bar
        _press_button(ui, ui.habit_row_widgets[0]["done_btn"])
        self.assertEqual(pet.coins, Habit.COIN_REWARD)
        self.assertEqual(pet.exp, Habit.EXP_REWARD)
        self.assertEqual(ui.exp_gain_label.text, f"+{Habit.EXP_REWARD} EXP")
        self.assertEqual(ui.coin_gain_label.text, f"+{Habit.COIN_REWARD} Coins")
        self.assertGreater(ui.exp_gain_label.rect.top, ui.stats_header.rect.top)
        self.assertGreater(ui.coin_gain_label.rect.top, ui.stats_header.rect.top)
        ui.update(5.0)
        self.assertEqual(ui.exp_gain_label.text, "")
        self.assertEqual(ui.coin_gain_label.text, "")

        # Buka Shop & beli Apel (10 Coins) -> masuk Inventory & tersimpan
        _press_button(ui, ui.shop_btn)
        self.assertIsNotNone(ui._shop_view)
        apel_row = next(r for r in ui._shop_view.rows if r["item"].name == "Apel")
        self.assertFalse(apel_row["use_btn"].is_enabled)
        _press_button(ui, apel_row["buy_btn"])
        self.assertEqual(pet.coins, 0)
        self.assertEqual(session["shop"].inventory.count("Apel"), 1)
        self.assertTrue(apel_row["use_btn"].is_enabled)

        # Reload sesi baru dari file save yang sama
        session2 = create_game_session(data_manager=self.dm)
        self.assertEqual(session2["pet"].coins, 0)
        self.assertEqual(session2["pet"].exp, Habit.EXP_REWARD)
        self.assertEqual(session2["shop"].inventory.count("Apel"), 1)
        self.assertTrue(session2["habit_manager"].habits[0].completed)

        # Gunakan Apel pada pet yang lapar
        session2["pet"].hunger = 50
        ui2 = GameUI(
            (960, 600),
            pet=session2["pet"],
            habit_manager=session2["habit_manager"],
            pomodoro=session2["pomodoro"],
            shop=session2["shop"],
            mission_manager=session2["mission_manager"],
            data_manager=session2["data_manager"],
            notifier=session2["notifier"],
        )
        _press_button(ui2, ui2.shop_btn)
        apel_row2 = next(r for r in ui2._shop_view.rows if r["item"].name == "Apel")
        _press_button(ui2, apel_row2["use_btn"])
        self.assertEqual(session2["pet"].hunger, 65)
        self.assertEqual(session2["shop"].inventory.count("Apel"), 0)

    def test_pomodoro_focus_end_triggers_break_missions_and_notifier(self):
        session, ui = self._make_ui()
        pet = session["pet"]
        pomodoro = session["pomodoro"]
        pomodoro.set_durations(1 / 60, 2 / 60)  # 1 detik fokus, 2 detik break

        with (
            patch.object(session["notifier"], "notify", return_value=True) as mock_notify,
            patch.object(session["notifier"], "play_sfx", return_value=True) as mock_sfx,
        ):
            _press_button(ui, ui.start_btn)
            self.assertEqual(pomodoro.state, PomodoroState.FOCUS)
            ui.update(1.5)

            self.assertEqual(pomodoro.state, PomodoroState.BREAK)
            self.assertEqual(pomodoro.completed_focus_sessions, 1)
            self.assertEqual((pet.hunger, pet.thirst, pet.mood), (90, 85, 95))
            self.assertIsNotNone(ui._break_view)
            self.assertEqual(len(session["mission_manager"].current_missions), 3)
            self.assertGreaterEqual(mock_notify.call_count, 1)
            mock_sfx.assert_any_call("timer_sfx")

            # Cek teks notifikasi saat fokus selesai memakai durasi break yang diset user
            notif_args, notif_kwargs = mock_notify.call_args
            self.assertEqual(notif_args[0], "Time to take a break, you deserve it!")
            self.assertEqual(notif_args[1], f"{round(2 / 60, 2):g} minutes break")
            self.assertEqual(notif_kwargs["icon_path"].name, "pet_logo.png")

            # Selesaikan 1 misi dan lewati 1 misi
            _press_button(ui, ui._break_view.rows[0]["done_btn"])
            self.assertEqual(pet.coins, BreakMission.COIN_REWARD)
            self.assertEqual(pet.exp, BreakMission.EXP_REWARD)

            _press_button(ui, ui._break_view.rows[1]["skip_btn"])
            self.assertEqual(pet.mood, 95 - BreakMission.MOOD_PENALTY)

            _press_button(ui, ui._break_view.close_btn)
            self.assertIsNone(ui.break_window)

            # Break selesai -> loop berlanjut otomatis ke FOCUS dan timer_sfx diputar lagi
            sfx_calls_before = mock_sfx.call_count
            ui.update(2.5)
            self.assertEqual(pomodoro.state, PomodoroState.FOCUS)
            self.assertGreater(mock_sfx.call_count, sfx_calls_before)
            mock_sfx.assert_called_with("timer_sfx")

            # Stop dengan Reset menghentikan loop
            _press_button(ui, ui.reset_btn)
            self.assertEqual(pomodoro.state, PomodoroState.IDLE)

    def test_settings_persistence_and_reset_save(self):
        session, ui = self._make_ui()
        _press_button(ui, ui.settings_btn)
        sv = ui._settings_view
        self.assertIsNotNone(sv)

        # Input invalid tidak crash
        sv.focus_input.set_text("nan")
        _press_button(ui, sv.save_btn)
        self.assertIn("tidak valid", sv.info_label.text)

        # Input valid diterapkan pada sesi aktif, lalu saat dibuka ulang timer kembali ke default
        sv.focus_input.set_text("40")
        sv.break_input.set_text("10")
        _press_button(ui, sv.notif_toggle_btn)  # ON -> OFF
        _press_button(ui, sv.sound_toggle_btn)  # ON -> OFF
        _press_button(ui, sv.save_btn)
        self.assertEqual(session["pomodoro"].focus_seconds, 40 * 60)
        self.assertEqual(session["pomodoro"].break_seconds, 10 * 60)

        session2 = create_game_session(data_manager=self.dm)
        self.assertEqual(session2["pomodoro"].focus_seconds, PomodoroTimer.DEFAULT_FOCUS_MINUTES * 60)
        self.assertEqual(session2["pomodoro"].break_seconds, PomodoroTimer.DEFAULT_BREAK_MINUTES * 60)
        self.assertEqual(session2["pomodoro"].state, PomodoroState.IDLE)
        self.assertFalse(session2["notifier"].notifications_enabled)
        self.assertFalse(session2["notifier"].sound_enabled)

        # Konfirmasi 2-klik reset save menghapus file dan save_on_exit tidak menulis ulang
        ui.habit_input.set_text("Habit sementara")
        _press_button(ui, ui.add_habit_btn)
        self.assertTrue(self.dm.has_save())

        _press_button(ui, sv.reset_btn)
        self.assertTrue(self.dm.has_save())  # baru klik pertama
        _press_button(ui, sv.reset_btn)
        self.assertFalse(self.dm.has_save())  # klik kedua menghapus save
        self.assertEqual(len(session["habit_manager"].habits), 0)
        self.assertFalse(ui.save_on_exit())
        self.assertFalse(self.dm.has_save())

    def test_ui_autosave_tick(self):
        _, ui = self._make_ui()
        self.assertFalse(self.dm.has_save())
        ui.update(30.5)
        self.assertTrue(self.dm.has_save())
        self.assertTrue(ui.save_status_label.text.startswith("Autosaved"))

    def test_no_label_clipping_warnings_across_views(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", UserWarning)
            session, ui = self._make_ui()
            _press_button(ui, ui.shop_btn)
            _press_button(ui, ui.settings_btn)
            # Uji semua teks katalog BreakMission termasuk yang terpanjang
            session["mission_manager"].current_missions = [
                BreakMission(name) for name in session["mission_manager"].CATALOG[:3]
            ]
            _press_button(ui, ui.test_break_btn)
            ui.update(0.016)
            ui.draw(self.screen)

        label_warnings = [
            str(w.message) for w in caught if "Label Rect is too small" in str(w.message)
        ]
        self.assertEqual(label_warnings, [])

    def test_pet_sprite_size_logo_and_windows_toast_payload(self):
        _, ui = self._make_ui()
        self.assertIsNotNone(ui.pet_sprites["happy"])
        self.assertEqual(ui.pet_sprites["happy"].get_size(), (300, 300))

        notifier = Notifier()
        self.assertIsNotNone(notifier._find_sfx_file("timer_sfx"))
        with patch("src.systems.notifier.subprocess.run") as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            ok = notifier.notify_focus_end(10, blocking=True)
            self.assertTrue(ok)
            mock_run.assert_called_once()
            env_used = mock_run.call_args.kwargs["env"]
            self.assertIn("Time to take a break, you deserve it!", env_used["TOAST_XML"])
            self.assertIn("10 minutes break", env_used["TOAST_XML"])
            self.assertIn("pet_logo.png", env_used["TOAST_XML"])
            self.assertIn('<audio silent="true"/>', env_used["TOAST_XML"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
