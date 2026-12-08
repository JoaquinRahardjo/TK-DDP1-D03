from __future__ import annotations

import logging
import math
import time
from enum import Enum
from typing import Callable, Dict, List, Optional

logger = logging.getLogger(__name__)

Callback = Callable[[], None]


class PomodoroState(Enum):
    IDLE = "idle"
    FOCUS = "focus"
    BREAK = "break"


class PomodoroTimer:
    DEFAULT_FOCUS_MINUTES = 25
    DEFAULT_BREAK_MINUTES = 5
    MAX_FOCUS_MINUTES = 180
    MAX_BREAK_MINUTES = 60
    MIN_SECONDS = 1.0
    FAST_FORWARD_SPEED = 60.0
    EVENTS = ("focus_end", "break_start", "break_end")

    def __init__(
        self,
        focus_minutes: float = DEFAULT_FOCUS_MINUTES,
        break_minutes: float = DEFAULT_BREAK_MINUTES,
        auto_start_break: bool = True,
        auto_start_focus: bool = True,
    ) -> None:
        """
        Args:
            focus_minutes: durasi sesi fokus (menit, boleh desimal).
            break_minutes: durasi sesi break (menit, boleh desimal).
            auto_start_break: setelah fokus habis, langsung masuk break.
            auto_start_focus: setelah break habis, langsung mulai fokus lagi.
                Default True agar siklus Pomodoro berjalan berulang sampai dihentikan.
        """
        self.auto_start_break = auto_start_break
        self.auto_start_focus = auto_start_focus

        self.state: PomodoroState = PomodoroState.IDLE
        self.paused: bool = False
        self.completed_focus_sessions: int = 0

        self.focus_seconds: float = 0.0
        self.break_seconds: float = 0.0
        self.set_durations(focus_minutes, break_minutes)

        self._remaining: float = 0.0
        self._speed: float = 1.0
        self._last_real: Optional[float] = None
        self._listeners: Dict[str, List[Callback]] = {e: [] for e in self.EVENTS}

    # ------------------------------------------------------------------
    # Pengaturan
    # ------------------------------------------------------------------
    def set_durations(self, focus_minutes: float, break_minutes: float) -> None:
        """Atur durasi fokus & break (menit). Berlaku mulai fase berikutnya.

        Raises:
            ValueError: jika durasi di luar batas yang wajar.
        """
        focus = float(focus_minutes) * 60
        brk = float(break_minutes) * 60
        if not (math.isfinite(focus) and math.isfinite(brk)):
            raise ValueError("Durasi fokus dan break harus berupa angka valid.")
        if focus < self.MIN_SECONDS or brk < self.MIN_SECONDS:
            raise ValueError("Durasi fokus dan break harus lebih dari 0.")
        if focus > self.MAX_FOCUS_MINUTES * 60:
            raise ValueError(f"Durasi fokus maksimal {self.MAX_FOCUS_MINUTES} menit.")
        if brk > self.MAX_BREAK_MINUTES * 60:
            raise ValueError(f"Durasi break maksimal {self.MAX_BREAK_MINUTES} menit.")
        self.focus_seconds = focus
        self.break_seconds = brk

    def set_fast_forward(self, enabled: bool, speed: Optional[float] = None) -> None:
        """Aktifkan/matikan mode fast-forward untuk demo.

        Args:
            enabled: True untuk mempercepat timer.
            speed: pengali kecepatan (default 60x: 1 detik asli = 1 menit).
        """
        if not enabled:
            self._speed = 1.0
            return
        speed = self.FAST_FORWARD_SPEED if speed is None else float(speed)
        if speed <= 0:
            raise ValueError("Kecepatan fast-forward harus lebih dari 0.")
        self._speed = speed

    @property
    def fast_forward(self) -> bool:
        return self._speed != 1.0

    @property
    def speed(self) -> float:
        return self._speed

    # ------------------------------------------------------------------
    # Event / callback
    # ------------------------------------------------------------------
    def subscribe(self, event: str, callback: Callback) -> None:
        """Daftarkan callback untuk sebuah event (lihat ``EVENTS``)."""
        if event not in self._listeners:
            raise ValueError(f"Event tidak dikenal: {event!r}. Pilihan: {self.EVENTS}")
        self._listeners[event].append(callback)

    def _emit(self, event: str) -> None:
        for callback in list(self._listeners[event]):
            try:
                callback()
            except Exception:  # callback UI yang error tidak boleh mematikan timer
                logger.exception("Callback untuk event %r gagal", event)

    # ------------------------------------------------------------------
    # Kontrol
    # ------------------------------------------------------------------
    def start_focus(self) -> None:
        """Mulai sesi fokus dari awal."""
        self._enter(PomodoroState.FOCUS)

    def start_break(self) -> None:
        """Mulai sesi break secara manual."""
        self._enter(PomodoroState.BREAK)

    def pause(self) -> None:
        if self.state != PomodoroState.IDLE:
            self.paused = True

    def resume(self) -> None:
        if self.state != PomodoroState.IDLE:
            self.paused = False
            self._last_real = None  # jangan hitung waktu saat pause

    def toggle_pause(self) -> None:
        if self.paused:
            self.resume()
        else:
            self.pause()

    def reset(self) -> None:
        """Hentikan timer dan kembali ke IDLE."""
        self.state = PomodoroState.IDLE
        self.paused = False
        self._remaining = 0.0

    def skip(self) -> None:
        """Langsung selesaikan fase saat ini (berguna untuk demo/testing)."""
        if self.state != PomodoroState.IDLE:
            self._finish_phase()

    # ------------------------------------------------------------------
    # Update (dipanggil tiap frame)
    # ------------------------------------------------------------------
    def update(self, dt: Optional[float] = None) -> None:
        """Majukan timer.

        Args:
            dt: detik asli sejak update terakhir. Jika None, dihitung otomatis
                dari ``time.monotonic()``.
        """
        now = time.monotonic()
        if dt is None:
            dt = 0.0 if self._last_real is None else now - self._last_real
        self._last_real = now
        dt = max(0.0, float(dt))

        if not self.is_running:
            return

        self._remaining -= dt * self._speed
        if self._remaining <= 0:
            self._finish_phase()

    # ------------------------------------------------------------------
    # Info untuk UI
    # ------------------------------------------------------------------
    @property
    def is_running(self) -> bool:
        return self.state != PomodoroState.IDLE and not self.paused

    @property
    def phase_total_seconds(self) -> float:
        if self.state == PomodoroState.FOCUS:
            return self.focus_seconds
        if self.state == PomodoroState.BREAK:
            return self.break_seconds
        return 0.0

    @property
    def remaining_seconds(self) -> float:
        return max(0.0, self._remaining)

    @property
    def progress(self) -> float:
        """Progres fase saat ini, 0.0 (baru mulai) sampai 1.0 (selesai)."""
        total = self.phase_total_seconds
        if total <= 0:
            return 0.0
        return min(1.0, max(0.0, 1.0 - self._remaining / total))

    @property
    def remaining_text(self) -> str:
        """Sisa waktu dalam format MM:SS (dibulatkan ke atas)."""
        if self.state == PomodoroState.IDLE:
            return self.format_time(self.focus_seconds)
        return self.format_time(self.remaining_seconds)

    @staticmethod
    def format_time(seconds: float) -> str:
        total = int(seconds) if seconds == int(seconds) else int(seconds) + 1
        minutes, secs = divmod(total, 60)
        return f"{minutes:02d}:{secs:02d}"

    # ------------------------------------------------------------------
    # Simpan / muat pengaturan (dipakai DataManager)
    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "focus_minutes": self.focus_seconds / 60,
            "break_minutes": self.break_seconds / 60,
            "completed_focus_sessions": self.completed_focus_sessions,
        }

    def apply_settings(self, data: dict) -> None:
        """Terapkan pengaturan dari dict hasil ``to_dict``. Nilai rusak diabaikan."""
        if not isinstance(data, dict):
            return
        focus_min = data.get("focus_minutes", self.focus_seconds / 60)
        break_min = data.get("break_minutes", self.break_seconds / 60)
        if isinstance(focus_min, bool) or isinstance(break_min, bool):
            logger.warning("Pengaturan durasi tidak valid, memakai nilai saat ini.")
        else:
            try:
                self.set_durations(focus_min, break_min)
            except (ValueError, TypeError):
                logger.warning("Pengaturan durasi tidak valid, memakai nilai saat ini.")
        sessions = data.get("completed_focus_sessions")
        if isinstance(sessions, int) and not isinstance(sessions, bool) and sessions >= 0:
            self.completed_focus_sessions = sessions

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _enter(self, state: PomodoroState) -> None:
        self.state = state
        self.paused = False
        self._remaining = self.focus_seconds if state == PomodoroState.FOCUS else self.break_seconds
        self._last_real = None

    def _finish_phase(self) -> None:
        if self.state == PomodoroState.FOCUS:
            self.completed_focus_sessions += 1
            if self.auto_start_break:
                self._enter(PomodoroState.BREAK)
                self._emit("focus_end")
                self._emit("break_start")
            else:
                self.reset()
                self._emit("focus_end")
        elif self.state == PomodoroState.BREAK:
            if self.auto_start_focus:
                self._enter(PomodoroState.FOCUS)
            else:
                self.reset()
            self._emit("break_end")


if __name__ == "__main__":
    # Demo singkat di terminal: python -m src.systems.pomodoro
    logging.basicConfig(level=logging.INFO)
    demo = PomodoroTimer(focus_minutes=5 / 60, break_minutes=3 / 60, auto_start_focus=False)
    demo.subscribe("focus_end", lambda: print("\n>> fokus selesai"))
    demo.subscribe("break_start", lambda: print(">> break dimulai"))
    demo.subscribe("break_end", lambda: print("\n>> break selesai"))
    demo.start_focus()
    last = time.monotonic()
    while demo.state != PomodoroState.IDLE:
        time.sleep(0.1)
        current = time.monotonic()
        demo.update(current - last)
        last = current
        print(f"\r[{demo.state.value}] {demo.remaining_text}", end="", flush=True)