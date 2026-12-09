from pathlib import Path
from functools import lru_cache
import pygame

ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "assets_original"

@lru_cache(maxsize=None)
def find_image(*needles):
    needles = [n.lower() for n in needles]
    for p in ASSET_ROOT.rglob("*"):
        if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            low = str(p).lower()
            if all(n in low for n in needles):
                try:
                    return pygame.image.load(str(p)).convert_alpha()
                except pygame.error:
                    pass
    return None

def load_frames(folder_parts):
    folder = ASSET_ROOT.joinpath(*folder_parts)
    if not folder.exists():
        return []
    frames = []
    for p in sorted(folder.glob("*.png")):
        try:
            frames.append(pygame.image.load(str(p)).convert_alpha())
        except pygame.error:
            continue
    return frames
