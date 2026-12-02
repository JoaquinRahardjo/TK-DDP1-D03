from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SFX_DIR = PROJECT_ROOT / "assets" / "sfx"
SFX_EXTENSIONS = (".wav", ".ogg", ".mp3")
SFX_NAMES = ("button", "break", "level_up")


class Notifier:
    def __init__(
        self,
        app_name: str = "Healthy Pomodoro Pet",
        sfx_dir: Optional[Path] = None,
        notifications_enabled: bool = True,
        sound_enabled: bool = True,
        volume: float = 0.7,
    ) -> None:
        self.app_name = app_name
        self.sfx_dir = Path(sfx_dir) if sfx_dir else DEFAULT_SFX_DIR
        self.notifications_enabled = notifications_enabled
        self.sound_enabled = sound_enabled
        self.volume = max(0.0, min(1.0, volume))

        self._mixer_ready: Optional[bool] = None  # None = belum dicoba
        self._sounds: Dict[str, object] = {}

    # ------------------------------------------------------------------
    # Notifikasi desktop
    # ------------------------------------------------------------------
    def notify(self, title: str, message: str, timeout: int = 8, blocking: bool = False) -> bool:
        """Munculkan notifikasi pop-up di desktop.

        Dikirim lewat thread terpisah supaya game loop tidak tersendat
        (di beberapa OS plyer menunggu sampai notifikasi hilang).

        Args:
            blocking: True untuk menunggu pengiriman selesai (dipakai di tes).

        Returns:
            True jika notifikasi berhasil dikirim, False jika gagal/dimatikan.
            Dengan blocking=False, hasilnya selalu True bila fitur aktif
            (pengiriman sebenarnya berjalan di belakang layar).
        """
        if not self.notifications_enabled:
            return False

        if blocking:
            return self._send(title, message, timeout)

        threading.Thread(
            target=self._send, args=(title, message, timeout), daemon=True
        ).start()
        return True

    def _send(self, title: str, message: str, timeout: int) -> bool:
        try:
            from plyer import notification

            notification.notify(
                title=title,
                message=message,
                app_name=self.app_name,
                timeout=timeout,
            )
            return True
        except Exception as exc:  # plyer belum ada / backend OS tidak tersedia
            logger.warning("Notifikasi desktop gagal (%s). Isi: [%s] %s", exc, title, message)
            return False

    def notify_focus_end(self, break_minutes: Optional[float] = None, blocking: bool = False) -> bool:
        """Notifikasi standar saat waktu fokus habis dan break dimulai."""
        if break_minutes:
            text = f"Waktunya break {break_minutes:g} menit. Buka petmu dan selesaikan misi kesehatan!"
        else:
            text = "Waktunya istirahat. Buka petmu dan selesaikan misi kesehatan!"
        return self.notify("Fokus selesai! 🎉", text, blocking=blocking)

    def notify_break_end(self, blocking: bool = False) -> bool:
        """Notifikasi standar saat break habis."""
        return self.notify(
            "Break selesai",
            "Siap lanjut nugas? Mulai sesi fokus berikutnya.",
            blocking=blocking,
        )

    # ------------------------------------------------------------------
    # Efek suara
    # ------------------------------------------------------------------
    def play_sfx(self, name: str) -> bool:
        """Mainkan efek suara ``name`` ("button", "break", "level_up").

        Returns:
            True jika suara dimainkan, False jika dimatikan / file tidak ada /
            audio tidak tersedia.
        """
        if not self.sound_enabled:
            return False
        if not self._init_mixer():
            return False

        sound = self._load_sound(name)
        if sound is None:
            return False
        try:
            sound.set_volume(self.volume)
            sound.play()
            return True
        except Exception as exc:
            logger.warning("Gagal memutar SFX %r: %s", name, exc)
            return False

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, volume))

    def _init_mixer(self) -> bool:
        if self._mixer_ready is None:
            try:
                import pygame

                if not pygame.mixer.get_init():
                    pygame.mixer.init()
                self._mixer_ready = True
            except Exception as exc:  # pygame belum ada / tidak ada perangkat audio
                logger.warning("Audio tidak tersedia, SFX dimatikan: %s", exc)
                self._mixer_ready = False
        return bool(self._mixer_ready)

    def _find_sfx_file(self, name: str) -> Optional[Path]:
        for ext in SFX_EXTENSIONS:
            candidate = self.sfx_dir / f"{name}{ext}"
            if candidate.is_file():
                return candidate
        return None

    def _load_sound(self, name: str):
        if name in self._sounds:
            return self._sounds[name]
        path = self._find_sfx_file(name)
        if path is None:
            logger.info("File SFX %r tidak ditemukan di %s", name, self.sfx_dir)
            return None
        try:
            import pygame

            sound = pygame.mixer.Sound(str(path))
        except Exception as exc:
            logger.warning("Gagal memuat SFX %s: %s", path, exc)
            return None
        self._sounds[name] = sound
        return sound

    # ------------------------------------------------------------------
    # Integrasi dengan PomodoroTimer
    # ------------------------------------------------------------------
    def connect_timer(self, timer) -> None:
        """Sambungkan ke PomodoroTimer: notifikasi + SFX otomatis.

        - focus_end : notifikasi pop-up + SFX "break"
        - break_end : notifikasi pop-up
        """

        def on_focus_end() -> None:
            break_minutes = timer.break_seconds / 60
            self.notify_focus_end(break_minutes if timer.auto_start_break else None)
            self.play_sfx("break")

        def on_break_end() -> None:
            self.notify_break_end()

        timer.subscribe("focus_end", on_focus_end)
        timer.subscribe("break_end", on_break_end)