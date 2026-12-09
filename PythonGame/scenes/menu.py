import pygame

from engine.settings import TITLE, BG, RED, WHITE, VIRTUAL_WIDTH, VIRTUAL_HEIGHT
from systems.assets import find_image


class Menu:
    ITEMS = (("OYNA", "play"), ("SES AYARLARI", "settings"), ("ÇIKIŞ", "quit"))

    def __init__(self):
        bg = find_image("bgclock")
        self.bg = pygame.transform.smoothscale(bg, (VIRTUAL_WIDTH, VIRTUAL_HEIGHT)) if bg else None
        self.shade = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self.shade.fill((0, 0, 0, 185))
        self.selected = 0
        self.buttons = [pygame.Rect(735, 440 + index * 90, 450, 66) for index in range(len(self.ITEMS))]

    def handle(self, event, position):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.selected = (self.selected - 1) % len(self.ITEMS)
            elif event.key == pygame.K_DOWN:
                self.selected = (self.selected + 1) % len(self.ITEMS)
            elif event.key == pygame.K_RETURN:
                return self.ITEMS[self.selected][1]
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, rect in enumerate(self.buttons):
                if rect.collidepoint(position):
                    self.selected = index
                    return self.ITEMS[index][1]
        return None

    def draw(self, surface, font, small_font):
        surface.fill(BG)
        if self.bg:
            surface.blit(self.bg, (0, 0))
            surface.blit(self.shade, (0, 0))
        pygame.draw.rect(surface, (12, 4, 10), (650, 260, 620, 520), border_radius=16)
        pygame.draw.rect(surface, RED, (650, 260, 620, 520), 2, border_radius=16)
        title = font.render(TITLE, True, WHITE)
        surface.blit(title, title.get_rect(center=(960, 335)))
        for index, (rect, (label, _)) in enumerate(zip(self.buttons, self.ITEMS)):
            if index == self.selected:
                pygame.draw.rect(surface, (65, 16, 24), rect, border_radius=5)
            pygame.draw.rect(surface, RED, rect, 2, border_radius=5)
            text = small_font.render(label, True, WHITE)
            surface.blit(text, text.get_rect(center=rect.center))
