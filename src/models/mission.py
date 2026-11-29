"""
mission.py - Class BreakMission & BreakMissionManager (Anggota 1)
"""
import random


class BreakMission:
    COIN_REWARD = 5
    EXP_REWARD = 10
    MOOD_PENALTY = 10

    def __init__(self, name):
        self.name = name
        self.status = "pending"  # pending / completed / skipped

    def complete(self, pet):
        """Misi dicentang -> hadiah Coin & EXP. Return dict hadiah."""
        self._ensure_pending()
        self.status = "completed"
        levels = pet.give_reward(self.COIN_REWARD, self.EXP_REWARD)
        return {"coins": self.COIN_REWARD, "exp": self.EXP_REWARD,
                "levels_gained": levels}

    def skip(self, pet):
        """Misi dilewati -> tanpa hadiah, mood pet turun."""
        self._ensure_pending()
        self.status = "skipped"
        pet.decrease_mood(self.MOOD_PENALTY)
        return {"mood_penalty": self.MOOD_PENALTY}

    def _ensure_pending(self):
        if self.status != "pending":
            raise ValueError(f"Misi '{self.name}' sudah {self.status}.")

    def __str__(self):
        return f"({self.status}) {self.name}"


class BreakMissionManager:
    """Katalog misi kesehatan + pemilihan misi acak tiap sesi break."""

    CATALOG = [
        "Minum segelas air",
        "Istirahatkan mata 20 detik (lihat objek jauh)",
        "Peregangan bahu",
        "Berdiri dan jalan sebentar",
        "Putar pergelangan tangan",
        "Tarik napas dalam 5 kali",
        "Regangkan leher ke kiri dan kanan",
    ]

    def __init__(self):
        self.current_missions = []

    def generate_missions(self, count=3):
        """Pilih misi acak untuk sesi break (tanpa duplikat)."""
        count = max(1, min(count, len(self.CATALOG)))
        names = random.sample(self.CATALOG, count)
        self.current_missions = [BreakMission(n) for n in names]
        return self.current_missions

    def pending_missions(self):
        return [m for m in self.current_missions if m.status == "pending"]
