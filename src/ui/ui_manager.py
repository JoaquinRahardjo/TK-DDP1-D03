import pygame
import pygame_gui


class GameUI:
    def __init__(self, window_size=(960, 600)):
        self.window_size = window_size
        self.manager = pygame_gui.UIManager(window_size)

        # Data dummy sementara (nanti diganti objek Pet & Habit dari Anggota 1)
        self.level = 1
        self.exp = 30
        self.coins = 50
        self.hunger = 80
        self.thirst = 75
        self.mood = 90
        self.dummy_habits = ["Minum air putih", "Review materi DDP 1"]
        self.habit_row_widgets = []

        self._setup_pet_panel()
        self._setup_pomodoro_panel()
        self._setup_habit_panel()
        self.refresh_habit_list()

    def _setup_pet_panel(self):
        # Info Level, EXP, dan Coins
        self.stats_header = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((40, 35), (380, 30)),
            text=f"Level {self.level}  |  EXP: {self.exp}/100  |  Coins: {self.coins}",
            manager=self.manager,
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
        )
        self.mood_bar.set_current_progress(self.mood)

        # Tombol Shop & Tombol Simulasi Break Mission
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
        )
        self.timer_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 68), (440, 50)),
            text="25:00",
            manager=self.manager,
        )
        self.start_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((495, 135), (125, 42)),
            text="Start",
            manager=self.manager,
        )
        self.pause_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((637, 135), (125, 42)),
            text="Pause",
            manager=self.manager,
        )
        self.reset_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((780, 135), (125, 42)),
            text="Reset",
            manager=self.manager,
        )

    def _setup_habit_panel(self):
        self.habit_title = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect((480, 242), (440, 28)),
            text="DAILY HABITS (Max 5)",
            manager=self.manager,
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

    def refresh_habit_list(self):
        # Hapus widget baris lama sebelum menggambar ulang daftar terbaru
        for row in self.habit_row_widgets:
            row["label"].kill()
            row["done_btn"].kill()
            row["del_btn"].kill()
        self.habit_row_widgets.clear()

        for idx, habit_text in enumerate(self.dummy_habits[:5]):
            y_pos = 330 + (idx * 46)
            lbl = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect((480, y_pos), (290, 36)),
                text=f"{idx + 1}. {habit_text}",
                manager=self.manager,
            )
            done_btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect((780, y_pos), (85, 36)),
                text="Done",
                manager=self.manager,
            )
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
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.start_btn:
                print("[UI] Pomodoro Start diklik")
            elif event.ui_element == self.pause_btn:
                print("[UI] Pomodoro Pause diklik")
            elif event.ui_element == self.reset_btn:
                print("[UI] Pomodoro Reset diklik")
            elif event.ui_element == self.shop_btn:
                print("[UI] Membuka jendela Shop...")
            elif event.ui_element == self.test_break_btn:
                print("[UI] Membuka pop-up Misi Break...")
            elif event.ui_element == self.add_habit_btn:
                new_habit = self.habit_input.get_text().strip()
                if new_habit and len(self.dummy_habits) < 5:
                    self.dummy_habits.append(new_habit)
                    self.habit_input.set_text("")
                    self.refresh_habit_list()
            else:
                # Cek klik tombol Done / X pada setiap baris habit
                for row in self.habit_row_widgets:
                    if event.ui_element == row["done_btn"]:
                        completed = self.dummy_habits.pop(row["index"])
                        self.coins += 10
                        self.exp += 15
                        self.stats_header.set_text(
                            f"Level {self.level}  |  EXP: {self.exp}/100  |  Coins: {self.coins}"
                        )
                        print(f"[UI] Habit '{completed}' selesai! +10 Coins, +15 EXP")
                        self.refresh_habit_list()
                        break
                    elif event.ui_element == row["del_btn"]:
                        self.dummy_habits.pop(row["index"])
                        self.refresh_habit_list()
                        break

        self.manager.process_events(event)

    def update(self, time_delta):
        self.manager.update(time_delta)

    def draw(self, screen):
        # Background utama
        screen.fill((242, 238, 230))

        # Kartu latar untuk 3 zona agar tata letak rapi
        pygame.draw.rect(screen, (255, 253, 248), (20, 20, 420, 560), border_radius=14)
        pygame.draw.rect(screen, (255, 253, 248), (460, 20, 480, 190), border_radius=14)
        pygame.draw.rect(screen, (255, 253, 248), (460, 230, 480, 350), border_radius=14)

        # Area placeholder Pet (nanti diganti screen.blit(pet_sprite, (130, 80)))
        pygame.draw.rect(screen, (175, 215, 200), (130, 80, 200, 200), border_radius=20)

        self.manager.draw_ui(screen)