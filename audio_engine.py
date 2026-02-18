import ctypes
import threading
import time
from pathlib import Path

from constants import BGM_MELODY

try:
    import winsound
except ImportError:
    winsound = None


class AudioEngine:
    def __init__(self):
        self.music_dir = Path(__file__).resolve().parent / "music"
        self.playlist = sorted(self.music_dir.glob("*.mp3"))

        self.enabled = bool(self.playlist) or winsound is not None
        self.running = False
        self.lock = threading.Lock()
        self.bgm_thread = None
        self._track_alias = "bgmtrack"
        self._mci = ctypes.windll.winmm.mciSendStringW

    def start(self):
        if not self.enabled or self.running:
            return
        self.running = True

        if self.playlist:
            self.bgm_thread = threading.Thread(target=self._playlist_loop, daemon=True)
        else:
            self.bgm_thread = threading.Thread(target=self._bgm_loop, daemon=True)

        self.bgm_thread.start()

    def stop(self):
        self.running = False
        self._close_track()

    def play_sfx(self, event_name):
        if not self.enabled:
            return

        sounds = {
            "start": [(784, 70), (988, 90)],
            "eat": [(988, 45)],
            "item": [(880, 60), (1175, 80)],
            "shield": [(523, 70), (659, 70)],
            "level": [(784, 70), (988, 70), (1175, 90)],
            "game_over": [(392, 120), (330, 120), (262, 180)],
        }

        sequence = sounds.get(event_name)
        if not sequence:
            return

        threading.Thread(target=self._play_sequence, args=(sequence,), daemon=True).start()

    def _bgm_loop(self):
        while self.running:
            for frequency, duration in BGM_MELODY:
                if not self.running:
                    return
                self._safe_beep(frequency, duration)
                time.sleep(0.015)

    def _playlist_loop(self):
        track_index = 0
        while self.running and self.playlist:
            track = self.playlist[track_index % len(self.playlist)]
            track_index += 1
            self._play_track(track)

    def _play_track(self, track_path):
        if not self.running:
            return

        self._close_track()
        safe_path = str(track_path).replace('"', '""')
        self._mci_command(f'open "{safe_path}" type mpegvideo alias {self._track_alias}')
        self._mci_command(f'play {self._track_alias} wait')
        self._close_track()

    def _close_track(self):
        self._mci_command(f'close {self._track_alias}')

    def _mci_command(self, command):
        try:
            self._mci(command, None, 0, None)
        except Exception:
            pass

    def _play_sequence(self, sequence):
        for frequency, duration in sequence:
            if not self.running:
                return
            self._safe_beep(frequency, duration)
            time.sleep(0.01)

    def _safe_beep(self, frequency, duration_ms):
        if not self.enabled:
            return

        with self.lock:
            try:
                winsound.Beep(frequency, duration_ms)
            except RuntimeError:
                time.sleep(duration_ms / 1000)
