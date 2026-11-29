"""
habit.py - Class Habit & HabitManager (Anggota 1)
"""


class Habit:
    COIN_REWARD = 10
    EXP_REWARD = 20

    def __init__(self, name, completed=False):
        name = name.strip() if isinstance(name, str) else ""
        if not name:
            raise ValueError("Nama habit tidak boleh kosong.")
        self.name = name
        self.completed = completed

    def to_dict(self):
        return {"name": self.name, "completed": self.completed}

    @classmethod
    def from_dict(cls, data):
        return cls(data["name"], data.get("completed", False))

    def __str__(self):
        return f"[{'x' if self.completed else ' '}] {self.name}"


class HabitManager:
    """Mengelola daftar habit harian (maksimal 5 habit aktif)."""

    MAX_HABITS = 5

    def __init__(self, habits=None):
        self.habits = habits if habits is not None else []

    def add_habit(self, name):
        """Tambah habit. Lempar ValueError jika kosong/duplikat/penuh."""
        if len(self.habits) >= self.MAX_HABITS:
            raise ValueError(
                f"Maksimal {self.MAX_HABITS} habit aktif. Hapus salah satu dulu."
            )
        habit = Habit(name)  # validasi nama kosong ada di sini
        if any(h.name.lower() == habit.name.lower() for h in self.habits):
            raise ValueError(f"Habit '{habit.name}' sudah ada.")
        self.habits.append(habit)
        return habit

    def remove_habit(self, index):
        self._check_index(index)
        return self.habits.pop(index)

    def complete_habit(self, index, pet):
        """
        Tandai habit selesai -> pet dapat Coin & EXP.
        Return dict: {'coins': int, 'exp': int, 'levels_gained': int}
        """
        self._check_index(index)
        habit = self.habits[index]
        if habit.completed:
            raise ValueError(f"Habit '{habit.name}' sudah selesai hari ini.")
        habit.completed = True
        levels = pet.give_reward(Habit.COIN_REWARD, Habit.EXP_REWARD)
        return {"coins": Habit.COIN_REWARD, "exp": Habit.EXP_REWARD,
                "levels_gained": levels}

    def reset_daily(self):
        """Reset centang semua habit (untuk hari baru)."""
        for h in self.habits:
            h.completed = False

    def _check_index(self, index):
        if not 0 <= index < len(self.habits):
            raise IndexError("Nomor habit tidak valid.")

    def to_dict(self):
        return {"habits": [h.to_dict() for h in self.habits]}

    @classmethod
    def from_dict(cls, data):
        return cls([Habit.from_dict(h) for h in data.get("habits", [])])
