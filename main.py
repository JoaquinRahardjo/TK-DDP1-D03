import pygame
from src.ui.ui_manager import GameUI
from src.models.pet import Pet
from src.models.habit import HabitManager
from src.systems.pomodoro import PomodoroTimer

WINDOW_SIZE = (960, 600)


def main():
    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Healthy Pomodoro Pet")
    clock = pygame.time.Clock()

    # Di main.py nanti saat integrasi:
    pet = Pet(coins=50) #coins hanya untuk testing, nanti dihapus
    habit_manager = HabitManager()
    pomodoro = PomodoroTimer()

    ui = GameUI(WINDOW_SIZE, pet=pet, habit_manager=habit_manager, pomodoro=pomodoro)

    running = True
    while running:
        time_delta = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            ui.handle_event(event)

        ui.update(time_delta)
        ui.draw(screen)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()