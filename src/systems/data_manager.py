from __future__ import annotations

import dataclasses
import json
import logging
import os
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)

SAVE_VERSION = 1
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SAVE_PATH = PROJECT_ROOT / "data" / "save_data.json"


@dataclass
class GameData:
    # Hasil "DataManager.load_game"

    pet: Any
    habits: List[Any] = field(default_factory=list)
    inventory: Dict[str, int] = field(default_factory=dict)
    coins: int = 0
    settings: Dict[str, Any] = field(default_factory=dict)
    previous_open_date: Optional[str] = None  # tanggal terakhir game disimpan (ISO)
    loaded_from_file: bool = False
    warnings: List[str] = field(default_factory=list)

    @property
    def is_new_day(self) -> bool:
        # True jika game terakhir dibuka di hari yang berbeda dengan hari ini.
        return self.previous_open_date != date.today().isoformat()


def _to_plain(obj: Any) -> Any:
    # Ubah objek model menjadi dict/list biasa yang bisa di-JSON-kan.
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    if isinstance(obj, dict):
        return obj
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return dataclasses.asdict(obj)
    raise TypeError(
        f"Objek bertipe {type(obj).__name__} tidak punya to_dict() dan bukan dict/dataclass."
    )


class DataManager:
    def __init__(self, path: Optional[Path] = None, autosave_interval: float = 30.0) -> None:
        """
        Args:
            path: lokasi file save. Default ``data/save_data.json``.
            autosave_interval: jeda autosave (detik) untuk ``autosave_tick``.
        """
        self.path = Path(path) if path else DEFAULT_SAVE_PATH
        self.autosave_interval = autosave_interval
        self._since_save = 0.0

    # ------------------------------------------------------------------
    # Save
    # ------------------------------------------------------------------
    def save_game(
        self,
        pet: Any,
        habits: Any,
        inventory: Any = None,
        coins: int = 0,
        settings: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Simpan seluruh progres ke JSON.

        Penulisan bersifat atomik (tulis ke file sementara, lalu ganti), jadi
        file save lama tidak rusak walau aplikasi mati di tengah penyimpanan.

        Returns:
            True jika berhasil, False jika gagal (error dicatat di log).
        """
        habit_list = getattr(habits, "habits", habits)  # terima list ATAU tracker
        try:
            plain_inventory = _to_plain(inventory) if inventory is not None else {}
            if (
                isinstance(plain_inventory, dict)
                and set(plain_inventory.keys()) == {"items"}
                and isinstance(plain_inventory["items"], dict)
            ):
                plain_inventory = plain_inventory["items"]

            payload = {
                "version": SAVE_VERSION,
                "saved_at": datetime.now().isoformat(timespec="seconds"),
                "last_open_date": date.today().isoformat(),
                "pet": _to_plain(pet),
                "habits": [_to_plain(h) for h in habit_list],
                "inventory": plain_inventory,
                "coins": int(coins),
                "settings": dict(settings) if settings else {},
            }
            # Serialisasi dulu: kalau gagal, file lama belum tersentuh.
            text = json.dumps(payload, indent=2, ensure_ascii=False)
        except (TypeError, ValueError) as exc:
            logger.error("Gagal menyiapkan data untuk disimpan: %s", exc)
            return False

        tmp_path = self.path.with_name(self.path.name + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, self.path)
        except OSError as exc:
            logger.error("Gagal menulis file save %s: %s", self.path, exc)
            try:
                tmp_path.unlink()
            except OSError:
                pass
            return False

        self._since_save = 0.0
        return True

    def autosave_tick(self, dt: float, snapshot_fn: Callable[[], Dict[str, Any]]) -> bool:
        """Panggil tiap frame; menyimpan otomatis tiap ``autosave_interval`` detik.

        Args:
            dt: detik sejak frame sebelumnya.
            snapshot_fn: fungsi tanpa argumen yang mengembalikan kwargs untuk
                ``save_game`` (pet, habits, inventory, coins, settings).

        Returns:
            True jika pada tick ini terjadi penyimpanan yang berhasil.
        """
        self._since_save += max(0.0, dt)
        if self._since_save < self.autosave_interval:
            return False
        saved = self.save_game(**snapshot_fn())
        if not saved:
            self._since_save = 0.0  # coba lagi setelah satu interval
        return saved

    # ------------------------------------------------------------------
    # Load
    # ------------------------------------------------------------------
    def load_game(self, pet_cls: Any, habit_cls: Any) -> GameData:
        """Muat progres dari JSON dan pulihkan menjadi objek Pet & Habit.

        Fungsi ini tidak pernah melempar error karena file hilang / rusak:
        kalau tidak bisa dimuat, dikembalikan game baru (Pet() + habit kosong)
        dan alasannya dicatat di ``GameData.warnings``.
        """
        game = GameData(pet=pet_cls())
        raw = self._read_raw(game)
        if raw is None:
            return game

        game.loaded_from_file = True
        game.previous_open_date = raw.get("last_open_date")

        version = raw.get("version", 1)
        if isinstance(version, int) and version > SAVE_VERSION:
            self._warn(game, f"Versi save ({version}) lebih baru dari aplikasi ({SAVE_VERSION}).")

        # Pet
        pet_data = raw.get("pet")
        if pet_data is not None:
            try:
                game.pet = pet_cls.from_dict(pet_data)
            except Exception as exc:
                self._warn(game, f"Data pet tidak bisa dipulihkan, memakai pet baru ({exc!r}).")

        # Habit (satu habit rusak tidak menggagalkan yang lain)
        habits_data = raw.get("habits", [])
        if isinstance(habits_data, list):
            for index, item in enumerate(habits_data):
                try:
                    game.habits.append(habit_cls.from_dict(item))
                except Exception as exc:
                    self._warn(game, f"Habit #{index + 1} dilewati karena rusak ({exc!r}).")
        else:
            self._warn(game, "Daftar habit tidak valid, diabaikan.")

        # Inventory (mendukung dict {nama: qty} maupun hasil Inventory.to_dict() {"items": ...})
        inventory_data = raw.get("inventory", {})
        if (
            isinstance(inventory_data, dict)
            and set(inventory_data.keys()) == {"items"}
            and isinstance(inventory_data["items"], dict)
        ):
            inventory_data = inventory_data["items"]

        if isinstance(inventory_data, dict):
            for key, qty in inventory_data.items():
                if isinstance(qty, int) and not isinstance(qty, bool) and qty >= 0:
                    game.inventory[str(key)] = qty
                else:
                    self._warn(game, f"Jumlah item {key!r} tidak valid, dilewati.")
        else:
            self._warn(game, "Inventory tidak valid, diabaikan.")

        # Coins
        if "coins" in raw:
            coins = raw["coins"]
            if isinstance(coins, int) and not isinstance(coins, bool) and coins >= 0:
                game.coins = coins
            else:
                self._warn(game, "Jumlah coin tidak valid, diset ke 0.")
        else:
            pet_coins = getattr(game.pet, "coins", 0)
            if isinstance(pet_coins, int) and not isinstance(pet_coins, bool) and pet_coins >= 0:
                game.coins = pet_coins

        if isinstance(pet_data, dict) and "coins" not in pet_data and hasattr(game.pet, "coins"):
            game.pet.coins = game.coins

        # Settings
        settings = raw.get("settings", {})
        if isinstance(settings, dict):
            game.settings = settings
        else:
            self._warn(game, "Pengaturan tidak valid, diabaikan.")

        return game

    def has_save(self) -> bool:
        return self.path.is_file()

    def delete_save(self) -> bool:
        """Hapus file save (untuk fitur 'mulai game baru'). True jika ada yang terhapus."""
        try:
            self.path.unlink()
            return True
        except FileNotFoundError:
            return False
        except OSError as exc:
            logger.error("Gagal menghapus file save: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _read_raw(self, game: GameData) -> Optional[Dict[str, Any]]:
        if not self.path.is_file():
            return None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                raise ValueError("isi file save bukan objek JSON")
            return raw
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
            backup = self._backup_corrupt_file()
            where = f" File disalin ke {backup.name}." if backup else ""
            self._warn(game, f"File save rusak ({exc}), memulai game baru.{where}")
        except OSError as exc:
            self._warn(game, f"File save tidak bisa dibaca ({exc}), memulai game baru.")
        return None

    def _backup_corrupt_file(self) -> Optional[Path]:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = self.path.with_name(f"{self.path.stem}.corrupt-{stamp}{self.path.suffix}")
        try:
            os.replace(self.path, backup)
            return backup
        except OSError:
            return None

    @staticmethod
    def _warn(game: GameData, message: str) -> None:
        logger.warning(message)
        game.warnings.append(message)
