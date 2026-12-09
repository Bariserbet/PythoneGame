import io
import json
import zipfile

import pygame

from engine.settings import RED, WHITE, VIRTUAL_WIDTH, VIRTUAL_HEIGHT
from systems.assets import ASSET_ROOT


# World-space tutorial triggers.
TUTORIALS = {
    1: ((956, 748), "movement"),
    3: ((755, 484), "shadow_parry"),
    5: ((699, 369), "spike_parry"),
    7: ((1740, 307), "parry_dash"),
}


class TutorialPopup:
    VIDEO = pygame.Rect(320, 125, 1280, 720)
    SKIP = pygame.Rect(795, 879, 330, 62)

    def __init__(self, clip, volume):
        folder = ASSET_ROOT / "Assets" / "Video" / "Tutorials"
        self.archive = zipfile.ZipFile(folder / f"{clip}.zip")
        with self.archive.open("video.json") as manifest:
            meta = json.load(manifest)
        self.fps = meta["fps"]
        self.frame_count = meta["frames"]
        self.elapsed = 0.0
        self.frame_number = None
        self.image = None
        self.shade = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self.shade.fill((0, 0, 0, 217))
        self.sound = self.channel = None
        if pygame.mixer.get_init() and "audio.wav" in self.archive.namelist():
            try:
                self.sound = pygame.mixer.Sound(file=io.BytesIO(self.archive.read("audio.wav")))
                self.sound.set_volume(volume / 100)
                self.channel = self.sound.play()
            except pygame.error:
                pass

    def update(self, dt):
        self.elapsed += dt
        duration = self.frame_count / self.fps
        if self.elapsed >= duration:
            self.elapsed %= duration
            if self.channel is not None:
                self.channel.play(self.sound)

    def handle(self, event, position):
        return (
            event.type == pygame.KEYDOWN and event.key in (pygame.K_z, pygame.K_ESCAPE)
        ) or (
            event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
            and self.SKIP.collidepoint(position)
        )

    def close(self):
        if self.sound is not None:
            self.sound.stop()
        self.archive.close()

    def draw(self, surface, small_font):
        surface.blit(self.shade, (0, 0))
        frame = min(self.frame_count - 1, int(self.elapsed * self.fps))
        if frame != self.frame_number:
            filename = f"{frame + 1:05d}.jpg"
            image = pygame.image.load(io.BytesIO(self.archive.read(filename)), filename)
            scale = min(self.VIDEO.width / image.get_width(), self.VIDEO.height / image.get_height())
            size = tuple(round(dimension * scale) for dimension in image.get_size())
            self.image = pygame.transform.smoothscale(image, size)
            self.frame_number = frame
        surface.blit(self.image, self.image.get_rect(center=self.VIDEO.center))
        pygame.draw.rect(surface, (0, 0, 0), self.SKIP, border_radius=6)
        pygame.draw.rect(surface, RED, self.SKIP, width=2, border_radius=6)
        label = small_font.render("GEÇ  ·  Z", True, WHITE)
        surface.blit(label, label.get_rect(center=self.SKIP.center))
