import pygame
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
import math
from systems.assets import load_frames
from engine.settings import VIRTUAL_WIDTH, VIRTUAL_HEIGHT

@dataclass
class ShadowFollower:
    pos: pygame.Vector2
    delay_frames: int
    facing: int = 1
    anim: str = "idle"
    anim_frame: int = 0
    anim_elapsed: float = 0.0
    spawn_immunity: float = 3.0
    parry_immunity: float = 0.0
    contact_timer: float = 0.0
    override_timer: float = 0.0
    last_anim: str | None = None

    @property
    def rect(self):
        rect = pygame.Rect(0, 0, 48, 52)
        rect.center = (round(self.pos.x), round(self.pos.y))
        return rect


class Player:
    SPEED = 250.0
    JUMP_FORCE = 520.0
    GRAVITY = 830.0
    COYOTE_TIME = 0.12
    JUMP_BUFFER = 0.10
    DASH_SPEED = 700.0
    DASH_DURATION = 0.20
    DASH_COOLDOWN = 0.5
    DASH_CHARGE_WINDOW = 2.0  # A successful parry grants dash for two seconds only.
    PARRY_STARTUP_FRAMES = 2
    PARRY_ACTIVE = 0.15
    PARRY_COOLDOWN = 0.2
    PARRY_BUFFER = 0.12
    PARRY_LAUNCH_Y = 550.0
    SHOCKWAVE_DURATION = 0.35

    ANIM_FPS = {"idle": 18.0, "walk": 16.0, "jump": 18.0, "parry": 22.0}
    ANIM_LOOP = {"idle": True, "walk": True, "jump": False, "parry": False}

    def __init__(self, x, y, shadow_delays=(100,)):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2()
        self.rect = pygame.Rect(0, 0, 56, 57)
        self.rect.center = (round(x), round(y))
        self.on_floor = False
        self.was_on_floor = False
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.facing = 1
        self.parry_state = "none"
        self.parry_timer = 0.0
        self.shockwave_time = 0.0
        self.shockwave_origin = self.pos.copy()
        self.parry_startup = 0
        self.parry_buffer = 0.0
        self.dash_charge = False
        self.dash_charge_timer = 0.0
        self.dashing = False
        self.dash_timer = 0.0
        self.dash_cooldown = 0.0
        self.dead = False
        self.anim = "idle"
        self.anim_frame = 0
        self.anim_elapsed = 0.0
        self.frames, self.shadow_frames = self._load_animation_frames()
        self.shadows = [ShadowFollower(self.pos.copy(), delay) for delay in shadow_delays]
        self.shadow_history = deque(maxlen=max(240, max(shadow_delays) + 1))
        for _ in range(max(shadow_delays)):
            self.shadow_history.append((self.pos.copy(), 1, "idle"))
        self.shadow_sample_accum = 0.0
        self._scaled_frames = {}

    @classmethod
    @lru_cache(maxsize=1)
    def _load_animation_frames(cls):
        player_animations = {"idle": "idle2", "jump": "jump", "parry": "parry"}
        shadow_animations = {
            "idle": "idlegolge", "jump": "golgejump",
            "parry": "golgeparry", "parried": "golgewhenweparry",
        }

        def load(character, animations):
            raw = {}
            for animation, folder in animations.items():
                frames = load_frames(["Assets", "Sprites", "Characters", character, folder])
                # Keep enough pixels for the largest in-game zoom.
                raw[animation] = [
                    pygame.transform.smoothscale(frame, tuple(round(size * 0.3) for size in frame.get_size()))
                    for frame in frames
                ]
            return cls._normalize_frames(raw)

        return load("geik", player_animations), load("shadowgeik", shadow_animations)

    @staticmethod
    def _normalize_frames(raw):
        # Keep the original frame canvas and scale only once at draw time.
        # Some source PNGs have slightly different opaque-content anchors even
        # though their canvas dimensions match. Align each animation's opaque
        # bounds to a shared visual center to prevent frame-to-frame screen shake.
        normalized = {}
        for name, frames in raw.items():
            if not frames:
                normalized[name] = []
                continue
            bounds = [frame.get_bounding_rect(min_alpha=1) for frame in frames]
            valid = [r for r in bounds if r.width > 0 and r.height > 0]
            if not valid:
                normalized[name] = [f.copy() for f in frames]
                continue
            anchor_x = sum(r.centerx for r in valid) / len(valid)
            anchor_y = sum(r.centery for r in valid) / len(valid)
            aligned = []
            for frame, rect in zip(frames, bounds):
                if rect.width == 0 or rect.height == 0:
                    aligned.append(frame.copy())
                    continue
                dx = round(anchor_x - rect.centerx)
                dy = round(anchor_y - rect.centery)
                canvas = pygame.Surface(frame.get_size(), pygame.SRCALPHA)
                canvas.blit(frame, (dx, dy))
                aligned.append(canvas)
            normalized[name] = aligned
        return normalized

    def request_jump(self):
        self.jump_buffer = self.JUMP_BUFFER

    def request_parry(self):
        self.parry_buffer = self.PARRY_BUFFER

    def request_dash(self):
        if self.on_floor or not self.dash_charge or self.dash_charge_timer <= 0 or self.dash_cooldown > 0:
            return
        self.dashing = True
        self.dash_timer = self.DASH_DURATION
        self.dash_cooldown = self.DASH_COOLDOWN
        self.dash_charge = False
        self.dash_charge_timer = 0.0
        self.vel.x = self.facing * self.DASH_SPEED
        self.vel.y = 0

    def parry_success(self):
        if self.parry_state == "success":
            return
        self.parry_state = "success"
        self.parry_timer = 0.30
        self.shockwave_time = self.SHOCKWAVE_DURATION
        self.shockwave_origin = self.pos.copy()
        self._update_animation(0.0)
        self.vel.y = -self.PARRY_LAUNCH_Y
        self.dash_charge = True
        self.dash_charge_timer = self.DASH_CHARGE_WINDOW

    def _move_and_collide(self, dt, platforms):
        # Horizontal axis
        old = self.rect.copy()
        self.pos.x += self.vel.x * dt
        self.rect.centerx = round(self.pos.x)
        for p in platforms:
            if self.rect.colliderect(p):
                if self.vel.x > 0 and old.right <= p.left + 2:
                    self.rect.right = p.left
                    self.pos.x = self.rect.centerx
                elif self.vel.x < 0 and old.left >= p.right - 2:
                    self.rect.left = p.right
                    self.pos.x = self.rect.centerx
        # Vertical axis
        old = self.rect.copy()
        self.pos.y += self.vel.y * dt
        self.rect.centery = round(self.pos.y)
        self.on_floor = False
        for p in platforms:
            if self.vel.y >= 0 and self.rect.bottom == p.top and self.rect.left < p.right and self.rect.right > p.left:
                self.pos.y = self.rect.centery
                self.vel.y = 0
                self.on_floor = True
                continue
            if not self.rect.colliderect(p):
                continue
            if self.vel.y > 0 and old.bottom <= p.top + 3:
                self.rect.bottom = p.top
                self.pos.y = self.rect.centery
                self.vel.y = 0
                self.on_floor = True
            elif self.vel.y < 0 and old.top >= p.bottom - 3:
                self.rect.top = p.bottom
                self.pos.y = self.rect.centery
                self.vel.y = 0

    def _update_animation(self, dt):
        # Walking animation is intentionally disabled: while grounded the
        # character always displays one fixed idle frame, regardless of input.
        if self.on_floor and self.parry_state != "success":
            self.anim = "idle"
            self.anim_frame = 0
            self.anim_elapsed = 0.0
            return
        target = "parry" if self.parry_state == "success" else "jump"
        if target != self.anim:
            self.anim = target
            self.anim_frame = 0
            self.anim_elapsed = 0.0
            return
        frames = self.frames.get(self.anim, [])
        if len(frames) <= 1:
            return
        self.anim_elapsed += dt
        frame_time = 1.0 / self.ANIM_FPS[self.anim]
        while self.anim_elapsed >= frame_time:
            self.anim_elapsed -= frame_time
            if self.ANIM_LOOP[self.anim]:
                self.anim_frame = (self.anim_frame + 1) % len(frames)
            else:
                self.anim_frame = min(self.anim_frame + 1, len(frames) - 1)
                if self.anim_frame == len(frames) - 1:
                    self.anim_elapsed = 0.0
                    break

    def update(self, dt, keys, platforms):
        if self.dead:
            return
        self.dash_cooldown = max(0.0, self.dash_cooldown - dt)
        if self.dash_charge:
            self.dash_charge_timer = max(0.0, self.dash_charge_timer - dt)
            if self.dash_charge_timer <= 0.0:
                # An expired charge is discarded until another successful parry.
                self.dash_charge = False
        self.parry_buffer = max(0.0, self.parry_buffer - dt)
        if self.parry_state == "none" and self.parry_buffer > 0:
            self.parry_buffer = 0
            self.parry_state = "startup"
            self.parry_startup = self.PARRY_STARTUP_FRAMES
        elif self.parry_state == "startup":
            self.parry_startup -= 1
            if self.parry_startup <= 0:
                self.parry_state = "active"
                self.parry_timer = self.PARRY_ACTIVE
        elif self.parry_state in ("active", "success", "cooldown"):
            self.parry_timer -= dt
            if self.parry_timer <= 0:
                if self.parry_state == "active":
                    self.parry_state = "cooldown"
                    self.parry_timer = self.PARRY_COOLDOWN
                else:
                    self.parry_state = "none"

        direction = int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        if direction:
            self.facing = 1 if direction > 0 else -1

        if self.dashing:
            self.dash_timer -= dt
            self.vel.x = self.facing * self.DASH_SPEED
            self.vel.y = 0
            if self.dash_timer <= 0:
                self.dashing = False
                self.vel.x = self.facing * self.SPEED * 0.5
        else:
            if self.parry_state != "success":
                if not self.on_floor:
                    self.vel.y += self.GRAVITY * dt
                if self.was_on_floor and not self.on_floor:
                    self.coyote = self.COYOTE_TIME
                elif self.on_floor:
                    self.coyote = self.COYOTE_TIME
                else:
                    self.coyote = max(0, self.coyote - dt)
                self.vel.x = direction * self.SPEED
                if self.jump_buffer > 0 and (self.on_floor or self.coyote > 0):
                    self.vel.y = -self.JUMP_FORCE
                    self.coyote = 0
                    self.jump_buffer = 0
            else:
                self.vel.y += self.GRAVITY * dt * 0.5

        self.was_on_floor = self.on_floor
        self._move_and_collide(dt, platforms)
        self.shockwave_time = max(0.0, self.shockwave_time - dt)
        self._update_animation(dt)
        self._update_shadow(dt)

    def _update_shadow(self, dt):
        # Record the trail at a fixed 60 Hz.
        self.shadow_sample_accum += dt
        sample_step = 1.0 / 60.0
        while self.shadow_sample_accum >= sample_step:
            self.shadow_sample_accum -= sample_step
            self.shadow_history.append((self.pos.copy(), self.facing, self.anim))

        for shadow in self.shadows:
            self._update_shadow_follower(dt, shadow)

    def _update_shadow_follower(self, dt, shadow):
        shadow.spawn_immunity = max(0.0, shadow.spawn_immunity - dt)
        shadow.parry_immunity = max(0.0, shadow.parry_immunity - dt)
        shadow.override_timer = max(0.0, shadow.override_timer - dt)

        delay_frames = shadow.delay_frames
        if len(self.shadow_history) > delay_frames:
            target_pos, target_facing, target_anim = self.shadow_history[-delay_frames]
            # Ease the follower toward each delayed sample.
            blend = 1.0 - math.exp(-dt / 0.3) if dt > 0 else 0.0
            shadow.pos += (target_pos - shadow.pos) * blend
            shadow.facing = target_facing
            if shadow.override_timer <= 0:
                shadow.anim = target_anim if target_anim in self.shadow_frames else "idle"

        if shadow.override_timer > 0:
            shadow.anim = "parried"

        # The original shadow is a hazard: an active parry defeats it; otherwise
        # sustained contact kills the player. Initial spawn immunity is 3 seconds.
        if shadow.spawn_immunity <= 0 and shadow.parry_immunity <= 0 and not self.dead:
            if self.rect.colliderect(shadow.rect):
                if self.parry_state == "active":
                    self.parry_success()
                    shadow.override_timer = 0.45
                    shadow.parry_immunity = 0.5
                    shadow.contact_timer = 0.0
                else:
                    shadow.contact_timer += dt
                    if shadow.contact_timer >= 0.1:
                        self.dead = True
            else:
                shadow.contact_timer = 0.0

        # Advance the follower's copied animation independently.
        shadow_anim = shadow.anim
        shadow_list = self.shadow_frames.get(shadow_anim, [])
        if shadow_list:
            fps = 18.0 if shadow_anim == "parried" else self.ANIM_FPS.get(shadow_anim, 8.0)
            shadow.anim_elapsed += dt
            frame_time = 1.0 / fps
            while shadow.anim_elapsed >= frame_time:
                shadow.anim_elapsed -= frame_time
                if shadow_anim == "parried":
                    shadow.anim_frame = min(shadow.anim_frame + 1, len(shadow_list) - 1)
                else:
                    shadow.anim_frame = (shadow.anim_frame + 1) % len(shadow_list)
        if shadow.anim != shadow.last_anim:
            shadow.anim = shadow_anim
            shadow.anim_frame = 0
            shadow.anim_elapsed = 0.0
            shadow.last_anim = shadow_anim

    def _scaled_frame(self, frame, facing, zoom):
        key = (id(frame), facing, zoom)
        image = self._scaled_frames.get(key)
        if image is None:
            source = pygame.transform.flip(frame, True, False) if facing < 0 else frame
            size = tuple(max(1, round(dimension * 0.5 * zoom)) for dimension in source.get_size())
            image = self._scaled_frames[key] = pygame.transform.smoothscale(source, size)
        return image

    def draw_shadow(self, surface, camera, zoom=1.0):
        for shadow in reversed(self.shadows):
            frames = self.shadow_frames.get(shadow.anim) or self.shadow_frames.get("idle") or []
            if not frames:
                continue
            frame = frames[min(shadow.anim_frame, len(frames) - 1)]
            image = self._scaled_frame(frame, shadow.facing, zoom)
            sx = (shadow.pos.x - camera.x) * zoom
            sy = (shadow.pos.y - camera.y) * zoom
            surface.blit(image, (round(sx-image.get_width()/2), round(sy-image.get_height()/2)))

    def draw(self, surface, camera, zoom=1.0):
        frames = self.frames.get(self.anim) or self.frames.get("idle") or []
        if frames:
            frame = frames[min(self.anim_frame, len(frames)-1)]
            image = self._scaled_frame(frame, self.facing, zoom)
            screen_x = (self.pos.x - camera.x) * zoom
            screen_y = (self.pos.y - camera.y) * zoom
            surface.blit(image, (round(screen_x - image.get_width()/2), round(screen_y - image.get_height()/2)))
        else:
            pygame.draw.rect(surface, (240, 230, 230), pygame.Rect(round((self.rect.x-camera.x)*zoom), round((self.rect.y-camera.y)*zoom), round(self.rect.w*zoom), round(self.rect.h*zoom)), border_radius=8)
        if self.shockwave_time > 0:
            self._draw_shockwave(surface, camera, zoom)

    def _draw_shockwave(self, surface, camera, zoom):
        progress = 1.0 - self.shockwave_time / self.SHOCKWAVE_DURATION
        radius = (10 + 240 * (1 - (1 - progress) ** 2)) * zoom
        width = round(25 * (1 - math.sin(progress * math.pi / 2)) * zoom)
        alpha = round(255 * (1 - math.sqrt(1 - (1 - progress) ** 2)))
        if width < 1 or alpha < 1:
            return
        outer = max(1, round(radius + width / 2))
        effect = pygame.Surface((outer * 2, outer * 2), pygame.SRCALPHA)
        pygame.draw.circle(effect, (255, 255, 255, alpha), (outer, outer), outer, width)
        center = (self.shockwave_origin - camera) * zoom
        surface.blit(effect, effect.get_rect(center=(round(center.x), round(center.y))))
