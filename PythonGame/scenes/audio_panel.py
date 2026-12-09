import pygame

from engine.settings import BG, RED, WHITE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH


class AudioPanel:
    TRACK = pygame.Rect(660, 520, 600, 12)
    CLOSE = pygame.Rect(760, 660, 400, 66)

    def __init__(self, audio):
        self.audio = audio
        self.dragging = False
        self.shade = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self.shade.fill((0, 0, 0, 176))

    def handle(self, event, position):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                return True
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                change = -5 if event.key == pygame.K_LEFT else 5
                self.audio.set_volume(self.audio.volume + change)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.CLOSE.collidepoint(position):
                return True
            self.dragging = self.TRACK.inflate(34, 60).collidepoint(position)
            if self.dragging:
                self._set_from_pointer(position)
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._set_from_pointer(position)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.dragging = False
        return False

    def _set_from_pointer(self, position):
        self.audio.set_volume(round(100 * (position[0] - self.TRACK.left) / self.TRACK.width))

    def draw(self, surface, font, small_font, paused):
        surface.blit(self.shade, (0, 0))
        panel = pygame.Rect(550, 306, 820, 480)
        pygame.draw.rect(surface, BG, panel, border_radius=12)
        pygame.draw.rect(surface, RED, panel, width=2, border_radius=12)
        title = font.render("DURAKLATILDI" if paused else "SES AYARLARI", True, WHITE)
        surface.blit(title, title.get_rect(center=(VIRTUAL_WIDTH // 2, 394)))
        label = small_font.render(f"Genel ses  %{self.audio.volume}", True, WHITE)
        surface.blit(label, (self.TRACK.left, 475))
        pygame.draw.rect(surface, (70, 60, 64), self.TRACK, border_radius=5)
        filled = round(self.TRACK.width * self.audio.volume / 100)
        if filled:
            pygame.draw.rect(surface, RED, (*self.TRACK.topleft, filled, self.TRACK.height), border_radius=5)
        pygame.draw.circle(surface, WHITE, (self.TRACK.left + filled, self.TRACK.centery), 14)
        pygame.draw.rect(surface, RED, self.CLOSE, width=2, border_radius=6)
        close = small_font.render("DEVAM ET  ·  ESC" if paused else "GERİ  ·  ESC", True, WHITE)
        surface.blit(close, close.get_rect(center=self.CLOSE.center))
