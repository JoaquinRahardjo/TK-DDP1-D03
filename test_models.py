"""
test_models.py - Tes logika Anggota 1 via terminal.
Jalankan dari root folder proyek:  python test_models.py
"""
from src.models.pet import Pet, InsufficientCoinsError
from src.models.habit import HabitManager
from src.models.mission import BreakMissionManager
from src.models.shop import Shop


def test_pet():
    pet = Pet()
    # Level up
    assert pet.add_exp(100) == 1 and pet.level == 2 and pet.exp == 0
    # Status tidak boleh lewat 0-100
    pet.decrease_mood(500)
    assert pet.mood == 0
    pet.restore("mood", 500)
    assert pet.mood == 100
    # Decay per siklus
    pet.decay_per_cycle()
    assert (pet.hunger, pet.thirst, pet.mood) == (90, 85, 95)
    # Coin tidak cukup
    try:
        pet.spend_coins(999)
        assert False
    except InsufficientCoinsError:
        pass
    # Ekspresi
    pet.thirst = 10
    assert pet.get_expression() == "thirsty"
    # Save/load
    assert Pet.from_dict(pet.to_dict()).to_dict() == pet.to_dict()
    print("test_pet OK")


def test_habit():
    pet, hm = Pet(), HabitManager()
    for bad in ["", "   "]:
        try:
            hm.add_habit(bad)
            assert False
        except ValueError:
            pass
    for i in range(5):
        hm.add_habit(f"Habit {i}")
    try:
        hm.add_habit("Habit ke-6")
        assert False
    except ValueError:
        pass
    res = hm.complete_habit(0, pet)
    assert pet.coins == res["coins"] and pet.exp == res["exp"]
    try:
        hm.complete_habit(0, pet)  # tidak boleh dobel
        assert False
    except ValueError:
        pass
    hm.remove_habit(1)
    assert len(hm.habits) == 4
    assert HabitManager.from_dict(hm.to_dict()).to_dict() == hm.to_dict()
    print("test_habit OK")


def test_mission():
    pet = Pet()
    mm = BreakMissionManager()
    missions = mm.generate_missions(3)
    assert len(missions) == 3
    missions[0].complete(pet)
    assert pet.coins > 0
    mood_before = pet.mood
    missions[1].skip(pet)
    assert pet.mood < mood_before
    assert len(mm.pending_missions()) == 1
    print("test_mission OK")


def test_shop():
    pet, shop = Pet(hunger=50, thirst=50, mood=50), Shop()
    # Coin kurang
    try:
        shop.buy("Burger", pet)
        assert False
    except InsufficientCoinsError:
        pass
    pet.add_coins(100)
    shop.buy("Nasi Goreng", pet)
    assert pet.coins == 80 and shop.inventory.count("Nasi Goreng") == 1
    gained = shop.use_item("Nasi Goreng", pet)
    assert gained == 30 and pet.hunger == 80
    # Pakai item yang tidak dimiliki
    try:
        shop.use_item("Nasi Goreng", pet)
        assert False
    except ValueError:
        pass
    # Batas maksimal 100
    shop.buy("Burger", pet)
    assert shop.use_item("Burger", pet) == 20 and pet.hunger == 100
    print("test_shop OK")


if __name__ == "__main__":
    test_pet()
    test_habit()
    test_mission()
    test_shop()
    print("\nSemua tes Anggota 1 lolos!")