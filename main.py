import pygame
from src.ui.ui_manager import GameUI

WINDOW_SIZE = (960, 600)


def main():
    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Healthy Pomodoro Pet")
    clock = pygame.time.Clock()

    ui = GameUI(WINDOW_SIZE)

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