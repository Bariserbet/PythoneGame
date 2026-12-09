import json
import os
from pathlib import Path

import pygame

from systems.assets import ASSET_ROOT


TRACKS = {
    "menu": "kalabak iyi son.mp3",
    "game": "ruhumu geriver 3 (1) (online-audio-converter (mp3cut.net).mp3",
}


class Audio:
    def __init__(self, config_path=None):
        config_root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".config")
        self.config_path = config_path or config_root / "GatesJamPython" / "audio.json"
        self.volume = 100
        self.track = None
        try:
            self.set_volume(int(json.loads(self.config_path.read_text(encoding="utf-8"))["volume"]))
        except (OSError, KeyError, TypeError, ValueError):
            pass

    def set_volume(self, volume):
        self.volume = min(100, max(0, volume))
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(self.volume / 100)

    def save(self):
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.config_path.with_suffix(".tmp")
            temp.write_text(json.dumps({"volume": self.volume}), encoding="utf-8")
            temp.replace(self.config_path)
        except OSError:
            pass

    def play(self, track):
        if not pygame.mixer.get_init() or self.track == track:
            return
        path = ASSET_ROOT / "Assets" / "Audio" / "BGM" / TRACKS[track]
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(self.volume / 100)
            pygame.mixer.music.play(loops=-1)
        except (pygame.error, OSError):
            return
        self.track = track
