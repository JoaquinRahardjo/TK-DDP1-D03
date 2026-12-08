from __future__ import annotations

import base64
import logging
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Dict, Optional
from xml.sax.saxutils import escape as xml_escape

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ASSETS_DIR = PROJECT_ROOT / "assets"
DEFAULT_SFX_DIR = DEFAULT_ASSETS_DIR / "sfx"
DEFAULT_LOGO_PATH = DEFAULT_ASSETS_DIR / "pet_logo.png"
SFX_EXTENSIONS = (".wav", ".ogg", ".mp3")
SFX_NAMES = ("button", "break", "level_up", "timer_sfx")
WINDOWS_TOAST_APP_ID = (
    r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
)


class Notifier:
    def __init__(
        self,
        app_name: str = "Panda Pet",
        sfx_dir: Optional[Path] = None,
        logo_path: Optional[Path] = None,
        notifications_enabled: bool = True,
        sound_enabled: bool = True,
        volume: float = 0.7,
    ) -> None:
        self.app_name = app_name
        self._custom_sfx_dir = sfx_dir is not None
        self.sfx_dir = Path(sfx_dir) if sfx_dir else DEFAULT_SFX_DIR
        self.logo_path = Path(logo_path) if logo_path else DEFAULT_LOGO_PATH
        self.notifications_enabled = notifications_enabled
        self.sound_enabled = sound_enabled
        self.volume = max(0.0, min(1.0, volume))

        self._mixer_ready: Optional[bool] = None  # None = belum dicoba
        self._sounds: Dict[str, object] = {}

    # ------------------------------------------------------------------
    # Notifikasi desktop
    # ------------------------------------------------------------------
    def notify(
        self,
        title: str,
        message: str,
        timeout: int = 8,
        blocking: bool = False,
        icon_path: Optional[Path] = None,
    ) -> bool:
        if not self.notifications_enabled:
            return False

        resolved_icon = Path(icon_path) if icon_path is not None else self.logo_path
        if blocking:
            return self._send(title, message, timeout, resolved_icon)

        threading.Thread(
            target=self._send,
            args=(title, message, timeout, resolved_icon),
            daemon=True,
        ).start()
        return True

    def _send(
        self,
        title: str,
        message: str,
        timeout: int,
        icon_path: Optional[Path] = None,
    ) -> bool:
        if sys.platform == "win32" and self._send_windows_toast(title, message, icon_path):
            return True

        try:
            from plyer import notification

            kwargs = {
                "title": title,
                "message": message,
                "app_name": self.app_name,
                "timeout": timeout,
            }
            if icon_path is not None and icon_path.is_file():
                try:
                    notification.notify(app_icon=str(icon_path), **kwargs)
                    return True
                except Exception:
                    pass
            notification.notify(**kwargs)
            return True
        except Exception as exc:  # plyer belum ada / backend OS tidak tersedia
            logger.warning("Notifikasi desktop gagal (%s). Isi: [%s] %s", exc, title, message)
            return False

    def _send_windows_toast(
        self,
        title: str,
        message: str,
        icon_path: Optional[Path] = None,
    ) -> bool:
        """Tampilkan Windows toast notification dengan logo PNG di pojok kanan bawah."""
        image_xml = ""
        if icon_path is not None and icon_path.is_file():
            logo_uri = xml_escape(icon_path.resolve().as_uri())
            image_xml = f'<image placement="appLogoOverride" src="{logo_uri}"/>'

        toast_xml = (
            "<toast>"
            "<visual>"
            '<binding template="ToastGeneric">'
            f"{image_xml}"
            f"<text>{xml_escape(title)}</text>"
            f"<text>{xml_escape(message)}</text>"
            "</binding>"
            "</visual>"
            '<audio silent="true"/>'
            "</toast>"
        )
        ps_script = (
            "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null\n"
            "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null\n"
            "$xml = New-Object Windows.Data.Xml.Dom.XmlDocument\n"
            "$xml.LoadXml($env:TOAST_XML)\n"
            "$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)\n"
            "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($env:TOAST_APP_ID).Show($toast)"
        )
        encoded = base64.b64encode(ps_script.encode("utf-16-le")).decode("ascii")
        env = os.environ.copy()
        env["TOAST_XML"] = toast_xml
        env["TOAST_APP_ID"] = WINDOWS_TOAST_APP_ID

        try:
            res = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-WindowStyle",
                    "Hidden",
                    "-EncodedCommand",
                    encoded,
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=8,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if res.returncode == 0:
                return True
            logger.warning("Windows toast gagal (rc=%s): %s", res.returncode, res.stderr.strip())
            return False
        except Exception as exc:
            logger.warning("Windows toast error: %s", exc)
            return False

    def notify_focus_end(self, break_minutes: Optional[float] = None, blocking: bool = False) -> bool:
        """Notifikasi standar saat waktu fokus habis dan break dimulai."""
        if break_minutes is not None:
            mins_text = f"{round(break_minutes, 2):g}"
            text = f"{mins_text} minutes break"
        else:
            text = "Break time!"
        return self.notify(
            "Time to take a break, you deserve it!",
            text,
            blocking=blocking,
            icon_path=self.logo_path,
        )

    def notify_break_end(self, blocking: bool = False) -> bool:
        """Notifikasi standar saat break habis."""
        return self.notify(
            "Break is over!",
            "Back to focus session. Keep going!",
            blocking=blocking,
            icon_path=self.logo_path,
        )

    # ------------------------------------------------------------------
    # Efek suara
    # ------------------------------------------------------------------
    def play_sfx(self, name: str) -> bool:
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

    def to_dict(self) -> Dict[str, object]:
        return {
            "notifications_enabled": self.notifications_enabled,
            "sound_enabled": self.sound_enabled,
            "volume": self.volume,
        }

    def apply_settings(self, data: dict) -> None:
        if not isinstance(data, dict):
            return
        notif = data.get("notifications_enabled")
        if isinstance(notif, bool):
            self.notifications_enabled = notif
        sound = data.get("sound_enabled")
        if isinstance(sound, bool):
            self.sound_enabled = sound
        vol = data.get("volume")
        if isinstance(vol, (int, float)) and not isinstance(vol, bool):
            self.set_volume(float(vol))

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
        search_dirs = [self.sfx_dir]
        if not self._custom_sfx_dir and DEFAULT_ASSETS_DIR not in search_dirs:
            search_dirs.append(DEFAULT_ASSETS_DIR)
        for directory in search_dirs:
            for ext in SFX_EXTENSIONS:
                candidate = directory / f"{name}{ext}"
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
        def on_focus_end() -> None:
            break_minutes = round(timer.break_seconds / 60, 2)
            self.notify_focus_end(break_minutes)
            self.play_sfx("timer_sfx")

        def on_break_end() -> None:
            self.notify_break_end()
            self.play_sfx("timer_sfx")

        timer.subscribe("focus_end", on_focus_end)
        timer.subscribe("break_end", on_break_end)
