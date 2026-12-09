import pygame

from engine.settings import BG, FPS, HEIGHT, RED, TITLE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH, WHITE, WIDTH
from scenes.audio_panel import AudioPanel
from scenes.level import LAST_LEVEL, Level, _load_scenery_image
from scenes.menu import Menu
from scenes.tutorial import TUTORIALS, TutorialPopup
from systems.audio import Audio


class Game:
    def __init__(self, audio_config=None):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        self.canvas = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 64, bold=True)
        self.small = pygame.font.SysFont("consolas", 25, bold=True)
        self.audio = Audio(audio_config)
        self.audio.play("menu")
        self.audio_panel = AudioPanel(self.audio)
        self.menu = Menu()
        self.tutorial = None
        self.seen_tutorials = set()
        self.levels = {}
        self._loading_sprites = {}
        self.level = None
        self.level_number = 1
        self.mode = "menu"
        self.running = True

    def run(self):
        try:
            while self.running:
                dt = min(self.clock.tick(FPS) / 1000.0, 0.04)
                self.step(dt, pygame.key.get_pressed(), pygame.event.get())
                if self.running:
                    self._present()
        finally:
            if self.tutorial is not None:
                self.tutorial.close()
            self.audio.save()
            pygame.quit()

    def step(self, dt, keys, events):
        if any(event.type == pygame.QUIT for event in events):
            self.running = False
            return

        if self.mode == "loading":
            self._load_next_level()
        elif self.mode == "tutorial":
            if any(self.tutorial.handle(event, self._pointer(event)) for event in events):
                self.tutorial.close()
                self.tutorial = None
                self.mode = "level"
            else:
                self.tutorial.update(dt)
        elif self.mode in ("paused", "settings"):
            for event in events:
                if self.audio_panel.handle(event, self._pointer(event)):
                    self.audio_panel.dragging = False
                    self.audio.save()
                    self.mode = "level" if self.mode == "paused" else "menu"
                    break
        elif self.mode == "menu":
            for event in events:
                action = self.menu.handle(event, self._pointer(event))
                if action == "play":
                    self.mode = "loading"
                    break
                if action == "settings":
                    self.mode = "settings"
                    break
                if action == "quit":
                    self.running = False
                    return
        elif self.mode == "level":
            if any(event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE for event in events):
                self.mode = "paused"
            else:
                self.level.update(dt, keys, events)
                if self.level.level_complete and not self.level.player.dead and self.level_number < LAST_LEVEL:
                    self._start_level(self.level_number + 1)
                elif not self.level.player.dead:
                    self._check_tutorial()
        self._draw()

    def _check_tutorial(self):
        if self.level_number in self.seen_tutorials or self.level_number not in TUTORIALS:
            return
        center, clip = TUTORIALS[self.level_number]
        trigger = pygame.Rect(0, 0, 200, 200)
        trigger.center = center
        if self.level.player.rect.colliderect(trigger):
            self.seen_tutorials.add(self.level_number)
            self.tutorial = TutorialPopup(clip, self.audio.volume)
            self.mode = "tutorial"

    def _load_next_level(self):
        number = len(self.levels) + 1
        level = Level(number, sprite_cache=self._loading_sprites)
        level.prepare_start(self.canvas, self.font, self.small)
        self.levels[number] = level
        if number == LAST_LEVEL:
            self._loading_sprites.clear()
            _load_scenery_image.cache_clear()
            self._start_level(1)
            self.audio.play("game")

    def _start_level(self, number):
        self.level_number = number
        self.level = self.levels[number]
        self.level.restart()
        self.mode = "level"

    def _draw(self):
        if self.mode in ("level", "paused", "tutorial"):
            self.level.draw(self.canvas, self.font, self.small)
        elif self.mode == "loading":
            self.canvas.fill(BG)
            count = len(self.levels)
            text = self.small.render(f"Bölümler hazırlanıyor  {count}/{LAST_LEVEL}", True, WHITE)
            self.canvas.blit(text, text.get_rect(center=(VIRTUAL_WIDTH // 2, 505)))
            track = pygame.Rect(660, 550, 600, 8)
            pygame.draw.rect(self.canvas, (70, 60, 64), track)
            if count:
                pygame.draw.rect(self.canvas, RED, (track.x, track.y, track.width * count // LAST_LEVEL, track.height))
        else:
            self.menu.draw(self.canvas, self.font, self.small)
        if self.mode == "tutorial":
            self.tutorial.draw(self.canvas, self.small)
        elif self.mode in ("paused", "settings"):
            self.audio_panel.draw(self.canvas, self.font, self.small, paused=self.mode == "paused")

    def _viewport(self):
        width, height = self.window.get_size()
        scale = min(width / VIRTUAL_WIDTH, height / VIRTUAL_HEIGHT)
        size = (max(1, int(VIRTUAL_WIDTH * scale)), max(1, int(VIRTUAL_HEIGHT * scale)))
        return pygame.Rect((0, 0), size).move((width - size[0]) // 2, (height - size[1]) // 2)

    def _pointer(self, event):
        if not hasattr(event, "pos"):
            return None
        viewport = self._viewport()
        x, y = event.pos
        return ((x - viewport.left) * VIRTUAL_WIDTH / viewport.width,
                (y - viewport.top) * VIRTUAL_HEIGHT / viewport.height)

    def _present(self):
        viewport = self._viewport()
        scaled = pygame.transform.smoothscale(self.canvas, viewport.size)
        self.window.fill(BG)
        self.window.blit(scaled, viewport)
        pygame.display.flip()
