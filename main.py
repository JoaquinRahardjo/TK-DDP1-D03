import pygame
import pygame_gui

pygame.init()

# 1. Setup Jendela
WINDOW_SIZE = (960, 600)
screen = pygame.display.set_mode(WINDOW_SIZE)
pygame.display.set_caption("Healthy Pomodoro Pet")
clock = pygame.time.Clock()

# 2. Setup Manager pygame_gui
manager = pygame_gui.UIManager(WINDOW_SIZE)

# Contoh Komponen UI (Pakai koordinat dari sketsa Langkah 3)
start_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect((500, 150), (100, 40)),
    text="Start",
    manager=manager
)

hunger_bar = pygame_gui.elements.UIProgressBar(
    relative_rect=pygame.Rect((50, 400), (300, 25)),
    manager=manager
)
hunger_bar.set_current_progress(80)  # Data dummy 80%

# 3. Game Loop Utama
running = True
while running:
    time_delta = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # Cek klik tombol pygame_gui
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == start_button:
                print("Tombol Start diklik!")

        manager.process_events(event)

    manager.update(time_delta)

    # 4. Gambar ke Layar
    screen.fill((245, 240, 230))  # Warna background krem lembut
    # Area pet placeholder (ganti dengan screen.blit(gambar_pet, (125, 130)) nanti)
    pygame.draw.rect(screen, (180, 210, 200), (125, 130, 200, 200), border_radius=16)

    manager.draw_ui(screen)
    pygame.display.flip()

pygame.quit()