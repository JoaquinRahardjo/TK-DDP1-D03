"""
shop.py - Class Item, Inventory & Shop (Anggota 1)
"""
from src.models.pet import Pet


class Item:
    # kategori -> status yang dipulihkan
    CATEGORY_TO_STAT = {"food": "hunger", "drink": "thirst", "toy": "mood"}

    def __init__(self, name, category, price, effect):
        if category not in self.CATEGORY_TO_STAT:
            raise ValueError("Kategori harus 'food', 'drink', atau 'toy'.")
        if price < 0 or effect < 0:
            raise ValueError("Harga dan efek tidak boleh negatif.")
        self.name = name
        self.category = category
        self.price = price
        self.effect = effect

    @property
    def target_stat(self):
        return self.CATEGORY_TO_STAT[self.category]

    def __str__(self):
        return (f"{self.name} [{self.category}] - {self.price} coin "
                f"(+{self.effect} {self.target_stat})")


class Inventory:
    """Penyimpanan item milik pemain: {nama_item: jumlah}."""

    def __init__(self, items=None):
        self.items = items if items is not None else {}

    def add(self, name, qty=1):
        self.items[name] = self.items.get(name, 0) + qty

    def remove(self, name, qty=1):
        if self.items.get(name, 0) < qty:
            raise ValueError(f"Kamu tidak punya '{name}'.")
        self.items[name] -= qty
        if self.items[name] == 0:
            del self.items[name]

    def count(self, name):
        return self.items.get(name, 0)

    def to_dict(self):
        return {"items": dict(self.items)}

    @classmethod
    def from_dict(cls, data):
        return cls(dict(data.get("items", {})))


class Shop:
    def __init__(self, inventory=None):
        self.catalog = self._default_catalog()
        self.inventory = inventory if inventory is not None else Inventory()

    @staticmethod
    def _default_catalog():
        items = [
            # Makanan -> Hunger
            Item("Apel", "food", 10, 15),
            Item("Nasi Goreng", "food", 20, 30),
            Item("Burger", "food", 35, 50),
            # Minuman -> Thirst
            Item("Air Putih", "drink", 5, 15),
            Item("Teh Manis", "drink", 10, 25),
            Item("Jus Jeruk", "drink", 20, 40),
            # Mainan -> Mood
            Item("Bola", "toy", 15, 15),
            Item("Boneka", "toy", 30, 30),
            Item("Konsol Mini", "toy", 50, 50),
        ]
        return {i.name: i for i in items}

    def get_item(self, name):
        if name not in self.catalog:
            raise ValueError(f"Item '{name}' tidak ada di Shop.")
        return self.catalog[name]

    def list_items(self, category=None):
        return [i for i in self.catalog.values()
                if category is None or i.category == category]

    def buy(self, name, pet: Pet):
        """
        Beli item pakai Coin -> masuk inventory.
        Lempar InsufficientCoinsError jika Coin kurang.
        """
        item = self.get_item(name)
        pet.spend_coins(item.price)  # validasi Coin ada di sini
        self.inventory.add(item.name)
        return item

    def use_item(self, name, pet: Pet):
        """
        Pakai item dari inventory ke pet.
        Return jumlah status yang benar-benar naik (maks 100).
        """
        item = self.get_item(name)
        if self.inventory.count(name) < 1:
            raise ValueError(f"Kamu belum punya '{name}'. Beli dulu di Shop.")
        self.inventory.remove(name)
        return pet.restore(item.target_stat, item.effect)
