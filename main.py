import logging
from pathlib import Path

import pygame

from src.models.habit import Habit, HabitManager
from src.models.mission import BreakMissionManager
from src.models.pet import Pet
from src.models.shop import Inventory, Shop
from src.systems.data_manager import DataManager
from src.systems.notifier import Notifier
from src.systems.pomodoro import PomodoroTimer
from src.ui.ui_manager import GameUI

WINDOW_SIZE = (960, 600)
logger = logging.getLogger(__name__)


def create_game_session(data_manager=None):
    """Muat save data dan inisialisasi seluruh model serta sistem aplikasi."""
    dm = data_manager if data_manager is not None else DataManager()
    game_data = dm.load_game(Pet, Habit)

    for warning in game_data.warnings:
        logger.warning("Load warning: %s", warning)

    pet = game_data.pet
    habit_manager = HabitManager(habits=game_data.habits[: HabitManager.MAX_HABITS])

    daily_reset = False
    if game_data.loaded_from_file and game_data.is_new_day:
        habit_manager.reset_daily()
        daily_reset = True

    inventory = Inventory(items=dict(game_data.inventory))
    shop = Shop(inventory=inventory)
    mission_manager = BreakMissionManager()

    pomodoro = PomodoroTimer(auto_start_focus=True)
    sessions = (
        game_data.settings.get("completed_focus_sessions")
        if isinstance(game_data.settings, dict)
        else None
    )
    if isinstance(sessions, int) and not isinstance(sessions, bool) and sessions >= 0:
        pomodoro.completed_focus_sessions = sessions

    notifier = Notifier()
    notifier.apply_settings(game_data.settings)
    notifier.connect_timer(pomodoro)

    if game_data.warnings:
        initial_status = f"Peringatan save ({len(game_data.warnings)}) - cek log"
    elif daily_reset:
        initial_status = "Hari baru! Habit harian di-reset"
    elif game_data.loaded_from_file:
        initial_status = "Data save berhasil dimuat"
    else:
        initial_status = "Game baru dimulai"

    return {
        "data_manager": dm,
        "game_data": game_data,
        "pet": pet,
        "habit_manager": habit_manager,
        "shop": shop,
        "mission_manager": mission_manager,
        "pomodoro": pomodoro,
        "notifier": notifier,
        "initial_status": initial_status,
    }


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    pygame.init()
    logo_path = Path(__file__).resolve().parent / "assets" / "pet_logo.png"
    if logo_path.is_file():
        pygame.display.set_icon(pygame.image.load(str(logo_path)))
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Panda Pet")
    clock = pygame.time.Clock()

    session = create_game_session()
    ui = GameUI(
        WINDOW_SIZE,
        pet=session["pet"],
        habit_manager=session["habit_manager"],
        pomodoro=session["pomodoro"],
        shop=session["shop"],
        mission_manager=session["mission_manager"],
        data_manager=session["data_manager"],
        notifier=session["notifier"],
        initial_status=session["initial_status"],
    )

    running = True
    while running:
        time_delta = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                ui.handle_event(event)

        ui.update(time_delta)
        ui.draw(screen)
        pygame.display.flip()

    ui.save_on_exit()
    pygame.quit()


if __name__ == "__main__":
    main()
