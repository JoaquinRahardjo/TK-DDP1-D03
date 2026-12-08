"""
pet.py - Class Pet (Anggota 1: Core OOP & Game Economy)

Catatan skala status (0-100):
    100 = penuh/kenyang/senang, 0 = kosong/lapar banget/sedih banget.
Jadi "hunger" yang tinggi artinya pet KENYANG. Item makanan menaikkan nilainya.
"""


class InsufficientCoinsError(Exception):
    """Dilempar saat Coin tidak cukup untuk membeli sesuatu."""


class Pet:
    MIN_STATUS = 0
    MAX_STATUS = 100
    STATUS_NAMES = ("hunger", "thirst", "mood")

    # Penurunan status per 1 siklus Pomodoro selesai
    DECAY_PER_CYCLE = {"hunger": 10, "thirst": 15, "mood": 5}

    # Ambang batas status dianggap "rendah" (untuk ekspresi gambar)
    LOW_THRESHOLD = 40

    def __init__(self, name="Panda", hunger=100, thirst=100, mood=100,
                 exp=0, level=1, coins=0):
        self.name = name
        self.hunger = self._clamp(hunger)
        self.thirst = self._clamp(thirst)
        self.mood = self._clamp(mood)
        self.exp = max(0, int(exp))
        self.level = max(1, int(level))
        self.coins = max(0, int(coins))

    # ---------- Helper ----------
    @classmethod
    def _clamp(cls, value):
        """Jaga nilai status tetap di rentang 0-100."""
        return max(cls.MIN_STATUS, min(cls.MAX_STATUS, value))

    # ---------- EXP & Level ----------
    def exp_to_next_level(self):
        """EXP yang dibutuhkan untuk naik dari level sekarang."""
        return 100 + (self.level - 1) * 50

    def add_exp(self, amount):
        """Tambah EXP. Return jumlah level yang naik (0 jika tidak naik)."""
        if amount < 0:
            raise ValueError("EXP tidak boleh negatif.")
        self.exp += amount
        levels_gained = 0
        while self.exp >= self.exp_to_next_level():
            self.exp -= self.exp_to_next_level()
            self.level += 1
            levels_gained += 1
        return levels_gained

    # ---------- Coins ----------
    def add_coins(self, amount):
        if amount < 0:
            raise ValueError("Coin yang ditambah tidak boleh negatif.")
        self.coins += amount

    def spend_coins(self, amount):
        """Kurangi Coin. Lempar InsufficientCoinsError kalau tidak cukup."""
        if amount < 0:
            raise ValueError("Coin yang dibelanjakan tidak boleh negatif.")
        if amount > self.coins:
            raise InsufficientCoinsError(
                f"Coin tidak cukup! Butuh {amount}, kamu punya {self.coins}."
            )
        self.coins -= amount

    def give_reward(self, coins, exp):
        """Beri hadiah Coin + EXP sekaligus. Return jumlah level naik."""
        self.add_coins(coins)
        return self.add_exp(exp)

    # ---------- Status ----------
    def decay_per_cycle(self):
        """Turunkan status bertahap tiap 1 siklus Pomodoro selesai."""
        for stat, amount in self.DECAY_PER_CYCLE.items():
            setattr(self, stat, self._clamp(getattr(self, stat) - amount))

    def decrease_mood(self, amount):
        """Turunkan mood (dipakai saat misi break di-skip)."""
        self.mood = self._clamp(self.mood - amount)

    def restore(self, stat, amount):
        """
        Pulihkan satu status ('hunger' / 'thirst' / 'mood').
        Return jumlah yang benar-benar bertambah (karena batas maks 100).
        """
        if stat not in self.STATUS_NAMES:
            raise ValueError(f"Status tidak dikenal: {stat}")
        before = getattr(self, stat)
        setattr(self, stat, self._clamp(before + amount))
        return getattr(self, stat) - before

    def get_lowest_status(self):
        """Nama status paling rendah (berguna untuk ganti ekspresi pet)."""
        return min(self.STATUS_NAMES, key=lambda s: getattr(self, s))

    def get_expression(self):
        """
        Tentukan ekspresi pet: 'happy', 'hungry', 'thirsty', atau 'sad'.
        Dipakai Anggota 3 untuk memilih gambar sprite.
        """
        lowest = self.get_lowest_status()
        if getattr(self, lowest) >= self.LOW_THRESHOLD:
            return "happy"
        return {"hunger": "hungry", "thirst": "thirsty", "mood": "sad"}[lowest]

    # ---------- Serialisasi (untuk DataManager Anggota 2) ----------
    def to_dict(self):
        return {
            "name": self.name,
            "hunger": self.hunger,
            "thirst": self.thirst,
            "mood": self.mood,
            "exp": self.exp,
            "level": self.level,
            "coins": self.coins,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)

    def __str__(self):
        return (f"{self.name} | Lv {self.level} "
                f"(EXP {self.exp}/{self.exp_to_next_level()}) | "
                f"Coins {self.coins} | Hunger {self.hunger} "
                f"Thirst {self.thirst} Mood {self.mood}")
