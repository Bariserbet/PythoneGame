import pygame
import math
from collections import OrderedDict
from functools import lru_cache
from entities.player import Player
from engine.settings import VIRTUAL_WIDTH, VIRTUAL_HEIGHT, BG, RED, CYAN, WHITE
from systems.assets import find_image, ASSET_ROOT
from scenes.level1_data import LEVEL1_SPRITES, LEVEL1_FLOORS
from scenes.level2_data import LEVEL2_SPRITES, LEVEL2_FLOORS
from scenes.level3_data import LEVEL3_SPRITES, LEVEL3_FLOORS, LEVEL3_POSITIONS
from scenes.level4_data import LEVEL4_SPRITES, LEVEL4_FLOORS, LEVEL4_POSITIONS
from scenes.level5_data import LEVEL5_SPRITES, LEVEL5_FLOORS, LEVEL5_POSITIONS
from scenes.level6_data import LEVEL6_SPRITES, LEVEL6_FLOORS, LEVEL6_POSITIONS

from scenes.level7_data import LEVEL7_SPRITES, LEVEL7_FLOORS, LEVEL7_POSITIONS

from scenes.level8_data import LEVEL8
from scenes.level9_data import LEVEL9
from scenes.level10_data import LEVEL10

LAST_LEVEL = 10
NEW_LEVELS = {8: LEVEL8, 9: LEVEL9, 10: LEVEL10}
SCENERY_TILE_SIZE = 512
SCENERY_CACHE_LIMIT = 32


@lru_cache(maxsize=12)
def _load_scenery_image(path):
    return pygame.image.load(str(path)).convert_alpha()


class Level:
    def __init__(self, level_number=1, *, sprite_cache=None):
        self.level_number = level_number
        scene_data = NEW_LEVELS.get(level_number)
        if scene_data is not None:
            sprite_data, floor_data = scene_data["sprites"], scene_data["floors"]
            positions = scene_data["positions"]
            player_start = positions["Player"]
            button_start = positions["Button_Both"]
            goal_start = positions["LevelGoal"]
        elif level_number == 7:
            sprite_data, floor_data = LEVEL7_SPRITES, LEVEL7_FLOORS
            player_start = LEVEL7_POSITIONS["Player"]
            button_start = LEVEL7_POSITIONS["Button_Both"]
            goal_start = LEVEL7_POSITIONS["LevelGoal"]
        elif level_number == 6:
            sprite_data, floor_data = LEVEL6_SPRITES, LEVEL6_FLOORS
            player_start = LEVEL6_POSITIONS["Player"]
            button_start = LEVEL6_POSITIONS["Button_Both"]
            goal_start = LEVEL6_POSITIONS["LevelGoal"]
        elif level_number == 5:
            sprite_data, floor_data = LEVEL5_SPRITES, LEVEL5_FLOORS
            player_start = LEVEL5_POSITIONS["Player"]
            button_start = LEVEL5_POSITIONS["Button_Both"]
            goal_start = LEVEL5_POSITIONS["LevelGoal"]
        elif level_number == 4:
            sprite_data, floor_data = LEVEL4_SPRITES, LEVEL4_FLOORS
            player_start = LEVEL4_POSITIONS["Player"]
            button_start = LEVEL4_POSITIONS["Button_Both"]
            goal_start = LEVEL4_POSITIONS["LevelGoal"]
        elif level_number == 3:
            sprite_data, floor_data = LEVEL3_SPRITES, LEVEL3_FLOORS
            player_start = LEVEL3_POSITIONS.get("Player", (1202, 549))
            button_start = LEVEL3_POSITIONS.get("Button_Both", (353, 334))
            goal_start = LEVEL3_POSITIONS.get("LevelGoal", (124, 280))
        elif level_number == 2:
            sprite_data, floor_data = LEVEL2_SPRITES, LEVEL2_FLOORS
            player_start = (1202, 549)
            button_start = (1382, 446)
            goal_start = (614, 524)
        else:
            sprite_data, floor_data = LEVEL1_SPRITES, LEVEL1_FLOORS
            player_start = (1005, 547)
            button_start = (404, 835)
            goal_start = (230, 776)
        self.player_start = player_start
        self.camera = pygame.Vector2()
        # Zoom in to the playable room; the previous 1920x1080 view exposed
        # large areas outside the level. The visible world is ~1067x600.
        self.camera_zoom = 1.0 if level_number == 8 else 1.3 if scene_data is not None else 1.8
        self.platforms = [pygame.Rect(round(p["x"]), round(p["y"]), max(1, round(p["w"])), max(1, round(p["h"]))) for p in floor_data]
        # Camera limits follow the actual room collision bounds, not arbitrary
        # hard-coded offsets. A small inset keeps the outside void off-screen.
        self.level_bounds = pygame.Rect(
            min(p.left for p in self.platforms), min(p.top for p in self.platforms),
            max(p.right for p in self.platforms) - min(p.left for p in self.platforms),
            max(p.bottom for p in self.platforms) - min(p.top for p in self.platforms),
        )
        self.button_pos = pygame.Vector2(button_start)
        self.goal_pos = pygame.Vector2(goal_start)
        kill_pos = {
            5: LEVEL5_POSITIONS["KillZone"],
            6: LEVEL6_POSITIONS["KillZone"],
            7: LEVEL7_POSITIONS["KillZone"],
        }.get(level_number, (359, 652))
        if scene_data is not None:
            self.kill_zones = [pygame.Rect(round(z["x"]), round(z["y"]), round(z["w"]), round(z["h"]))
                               for z in scene_data["zones"]]
        elif level_number in (4, 5, 6, 7):
            self.kill_zones = [pygame.Rect(round(kill_pos[0]-1000), round(kill_pos[1]-20), 2000, 40)]
        else:
            self.kill_zones = []
        self.parry_spike_positions = []
        if scene_data is not None:
            self.parry_spike_positions = [pygame.Vector2(pos) for pos in scene_data["spikes"]]
        elif level_number == 5:
            self.parry_spike_positions = [pygame.Vector2(LEVEL5_POSITIONS["ParrySpike1"])]
        elif level_number == 6:
            self.parry_spike_positions = [pygame.Vector2(LEVEL6_POSITIONS[k]) for k in ("ParrySpike1", "ParrySpike2") if k in LEVEL6_POSITIONS]
        elif level_number == 7:
            self.parry_spike_positions = [pygame.Vector2(LEVEL7_POSITIONS["ParrySpike2"])]
        self.parry_spike_pos = self.parry_spike_positions[0] if self.parry_spike_positions else None
        self.parry_spike_image = find_image("diken1 (1).png") if self.parry_spike_positions else None
        if self.parry_spike_image is not None:
            bounds = self.parry_spike_image.get_bounding_rect(min_alpha=8)
            if bounds:
                self.parry_spike_image = self.parry_spike_image.subsurface(bounds)
        self._scaled_props = {}
        self.portal_closed = find_image("kapi.png")
        self.portal_eye = find_image("goz1.png")
        self.lever_closed = find_image("closed_lever.png")
        self.lever_open = find_image("open_lever.png")
        sprite_cache = {} if sprite_cache is None else sprite_cache
        self.level_sprites = []
        solid_image_bounds = {}
        self._zoomed_sprite_cache = {}
        self._scenery_tiles = OrderedDict()
        self._start_tiles = {}
        for item in sprite_data:
            path = ASSET_ROOT / item["path"]
            key = (level_number >= 6, item["path"], round(item["sx"],4), round(item["sy"],4), round(item["rotation"],4), item["modulate"])
            cached = sprite_cache.get(key)
            if cached is None:
                try:
                    image = _load_scenery_image(path)
                    sx, sy = abs(item["sx"]), abs(item["sy"])
                    w = max(1, round(image.get_width()*sx)); h = max(1, round(image.get_height()*sy))
                    # Keep very large scenery assets memory-safe while retaining their proportions.
                    world_w, world_h = w, h
                    cap = 2600 / max(w, h)
                    if cap < 1: w=max(1,round(w*cap)); h=max(1,round(h*cap))
                    image = pygame.transform.smoothscale(image,(w,h))
                    if item["sx"] < 0: image = pygame.transform.flip(image,True,False)
                    if item["sy"] < 0: image = pygame.transform.flip(image,False,True)
                    angle = item["rotation"]
                    if abs(angle) > 0.001:
                        image = pygame.transform.rotate(image, -math.degrees(angle))
                        cos_angle, sin_angle = abs(math.cos(angle)), abs(math.sin(angle))
                        world_w, world_h = (
                            round(world_w * cos_angle + world_h * sin_angle),
                            round(world_w * sin_angle + world_h * cos_angle),
                        )
                    r, g, b, a = item["modulate"]
                    if path.stem.lower().startswith(("bg", "wallredcorner")):
                        r, g, b = r * 0.28, g * 0.28, b * 0.28
                    if (r,g,b,a) != (1,1,1,1):
                        tint = pygame.Surface(image.get_size(), pygame.SRCALPHA)
                        tint.fill((max(0,min(255,int(r*255))),max(0,min(255,int(g*255))),max(0,min(255,int(b*255))),max(0,min(255,int(a*255)))))
                        image.blit(tint,(0,0),special_flags=pygame.BLEND_RGBA_MULT)
                    world_size = (world_w, world_h) if level_number >= 6 and cap < 1 else image.get_size()
                    cached = sprite_cache[key] = (image, world_size)
                except (pygame.error, OSError):
                    continue
            image, world_size = cached
            name = item.get("name", "")
            is_background = name.startswith("Bg") or (
                level_number == 6 and name in {"Bgkid", "Bgkid2", "Bgkid3", "Muntar3", "Muntar4"}
            )
            if level_number == 7:
                is_background = name.startswith("Wallredcorner") or name in {"Muntar3", "Muntar4"}
            is_background = item.get("behind", is_background)
            if path.stem.lower() == "yerduz3 (1)" and id(image) not in solid_image_bounds:
                solid_image_bounds[id(image)] = image.get_bounding_rect(min_alpha=128)
            self.level_sprites.append((image, item["x"], item["y"], is_background, world_size))
        self._scenery = []
        for image, x, y, _, world_size in sorted(
            self.level_sprites, key=lambda item: (not item[3], id(item[0]) not in solid_image_bounds)
        ):
            screen_size = tuple(max(1, round(size * self.camera_zoom)) for size in world_size)
            rect = pygame.Rect((0, 0), screen_size)
            rect.center = (round(x * self.camera_zoom), round(y * self.camera_zoom))
            if id(image) in solid_image_bounds:
                bounds = solid_image_bounds[id(image)]
                if bounds:
                    sx, sy = rect.width / image.get_width(), rect.height / image.get_height()
                    left = math.floor(rect.left + bounds.left * sx)
                    top = math.floor(rect.top + bounds.top * sy)
                    right = math.ceil(rect.left + bounds.right * sx)
                    bottom = math.ceil(rect.top + bounds.bottom * sy)
                    # Extend the opaque rectangles enough to cover the trim between neighbors.
                    fill = pygame.Rect(left, top, right - left, bottom - top).inflate(6, 6)
                    self._scenery.append((None, fill, False))
            else:
                self._scenery.append((image, rect, world_size != image.get_size()))
        self.restart()

    def _update_camera(self):
        view_w = VIRTUAL_WIDTH / self.camera_zoom
        view_h = VIRTUAL_HEIGHT / self.camera_zoom
        desired_x = self.player.pos.x - view_w / 2
        desired_y = self.player.pos.y - view_h / 2

        if self.level_bounds.width <= view_w:
            cam_x = self.level_bounds.centerx - view_w / 2
        else:
            cam_x = max(self.level_bounds.left, min(desired_x, self.level_bounds.right - view_w))
        if self.level_bounds.height <= view_h:
            cam_y = self.level_bounds.centery - view_h / 2
        else:
            cam_y = max(self.level_bounds.top, min(desired_y, self.level_bounds.bottom - view_h))
        self.camera.update(cam_x, cam_y)

    def update(self, dt, keys, events):
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_z: self.player.request_jump()
                if e.key == pygame.K_x: self.player.request_parry()
                if e.key == pygame.K_c: self.player.request_dash()
                if e.key == pygame.K_r:
                    self.restart()
                    return
        self.player.update(dt, keys, self.platforms)
        self.run_time += dt
        # First-level pressure plate: the player alone can activate it.
        button_rect = pygame.Rect(round(self.button_pos.x - 34), round(self.button_pos.y - 18), 68, 36)
        button_occupied = self.player.rect.colliderect(button_rect)
        if self.level_number >= 8:
            button_occupied |= any(shadow.rect.colliderect(button_rect) for shadow in self.player.shadows)
        if not self.button_pressed and button_occupied:
            self.button_pressed = True
            self.gate_unlocked = True
        # The exit only completes the prototype level after the plate is pressed.
        gate_rect = pygame.Rect(round(self.goal_pos.x - 30), round(self.goal_pos.y - 48), 60, 96)
        if self.gate_unlocked and self.player.rect.colliderect(gate_rect):
            self.level_complete = True
        if self.player.rect.collidelist(self.kill_zones) >= 0:
            self.player.dead = True
        # Level 5 ParrySpike: contact is lethal after 0.1s, unless an active
        # parry connects; a successful parry launches the player and grants dash.
        if self.level_number >= 8:
            self._update_spikes(dt)
        elif self.parry_spike_pos is not None:
            self.spike_cooldown = max(0.0, self.spike_cooldown - dt)
            spike_rect = pygame.Rect(0, 0, 59, 59)
            spike_rect.center = (round(self.parry_spike_pos.x), round(self.parry_spike_pos.y))
            touching_spike = self.player.rect.colliderect(spike_rect)
            if touching_spike and self.spike_cooldown <= 0:
                if self.player.parry_state == "active":
                    self.player.parry_success()
                    self.spike_cooldown = 0.5
                    self.spike_contact_timer = 0.0
                else:
                    self.spike_contact_timer += dt
                    if self.spike_contact_timer >= 0.1:
                        self.player.dead = True
            else:
                self.spike_contact_timer = 0.0
        if self.level_number == 6 and len(self.parry_spike_positions) > 1:
            for extra_spike in self.parry_spike_positions[1:]:
                hazard = pygame.Rect(0, 0, 59, 59); hazard.center = (round(extra_spike.x), round(extra_spike.y))
                if self.player.rect.colliderect(hazard):
                    if self.player.parry_state == "active": self.player.parry_success()
                    else: self.player.dead = True
        if self.level_number in (2, 3) or self.level_number >= 5:
            outside_level = (
                self.player.rect.top > self.level_bounds.bottom + 500
                or self.player.rect.right < self.level_bounds.left - 500
                or self.player.rect.left > self.level_bounds.right + 500
            )
        else:
            outside_level = self.player.rect.top > 2600 or self.player.rect.left < -1900 or self.player.rect.right > 2200
        if outside_level:
            self.player.dead = True
        if self.player.dead: self.dead_timer += dt
        self._update_camera()

    def _update_spikes(self, dt):
        for index, pos in enumerate(self.parry_spike_positions):
            if self.spike_cooldowns[index] > 0:
                self.spike_cooldowns[index] -= dt
                continue
            rect = pygame.Rect(0, 0, 59, 59)
            rect.center = (round(pos.x), round(pos.y))
            if not self.player.rect.colliderect(rect):
                self.spike_timers[index] = 0.0
            elif self.player.parry_state == "active":
                self.player.parry_success()
                self.spike_cooldowns[index] = 0.5
                self.spike_timers[index] = 0.0
            else:
                self.spike_timers[index] += dt
                if self.spike_timers[index] >= 0.1:
                    self.player.dead = True

    def restart(self):
        shadow_delays = (100, 200) if self.level_number == 10 else (100,)
        self.player = Player(*self.player_start, shadow_delays=shadow_delays)
        if self.level_number >= 5:
            self.player.SPEED = 300.0
            self.player.PARRY_LAUNCH_Y = 620.0
            self.player.PARRY_COOLDOWN = 0.1
            self.player.PARRY_BUFFER = 0.6
        self.dead_timer = 0.0
        self.run_time = 0.0
        self.button_pressed = False
        self.gate_unlocked = False
        self.level_complete = False
        self.spike_contact_timer = 0.0
        self.spike_cooldown = 0.0
        self.spike_timers = [0.0] * len(self.parry_spike_positions)
        self.spike_cooldowns = [0.0] * len(self.parry_spike_positions)
        self._update_camera()

    def prepare_start(self, surface, font, small_font):
        self.draw(surface, font, small_font)
        self._start_tiles = dict(self._scenery_tiles)
        if self.lever_open is not None:
            self._scaled_prop(self.lever_open, 0.25)
        if self.portal_closed is not None:
            self._scaled_prop(self.portal_closed, 0.4)


    def _paint_scenery(self, surface, area):
        surface.fill(BG)
        for image, rect, reduced in self._scenery:
            visible = rect.clip(area)
            if not visible:
                continue
            if image is None:
                surface.fill(BG, visible.move(-area.x, -area.y))
                continue
            if reduced:
                sx = image.get_width() / rect.width
                sy = image.get_height() / rect.height
                left = math.floor((visible.left - rect.left) * sx)
                top = math.floor((visible.top - rect.top) * sy)
                right = min(image.get_width(), math.ceil((visible.right - rect.left) * sx))
                bottom = min(image.get_height(), math.ceil((visible.bottom - rect.top) * sy))
                crop = image.subsurface((left, top, right - left, bottom - top))
                scaled = pygame.transform.smoothscale(crop, visible.size)
                destination = visible
            else:
                cache_key = id(image)
                scaled = self._zoomed_sprite_cache.get(cache_key)
                if scaled is None:
                    scaled = pygame.transform.smoothscale(image, rect.size)
                    self._zoomed_sprite_cache[cache_key] = scaled
                destination = rect
            surface.blit(scaled, (destination.x - area.x, destination.y - area.y))

    def _draw_scenery(self, surface):
        view = surface.get_rect(topleft=(round(self.camera.x * self.camera_zoom),
                                         round(self.camera.y * self.camera_zoom)))
        if self.level_number < 6:
            self._paint_scenery(surface, view)
            return
        size = SCENERY_TILE_SIZE
        for y in range(view.top // size, (view.bottom - 1) // size + 1):
            for x in range(view.left // size, (view.right - 1) // size + 1):
                key = (x, y)
                tile = self._start_tiles.get(key)
                origin = (x * size, y * size)
                if tile is not None:
                    surface.blit(tile, (origin[0] - view.x, origin[1] - view.y))
                    continue
                tile = self._scenery_tiles.get(key)
                if tile is None:
                    tile = pygame.Surface((size, size)).convert()
                    self._paint_scenery(tile, pygame.Rect(origin, (size, size)))
                    self._scenery_tiles[key] = tile
                    if len(self._scenery_tiles) > SCENERY_CACHE_LIMIT:
                        self._scenery_tiles.popitem(last=False)
                else:
                    self._scenery_tiles.move_to_end(key)
                surface.blit(tile, (origin[0] - view.x, origin[1] - view.y))

    def _scaled_prop(self, image, scale):
        size = tuple(max(1, round(length * scale * self.camera_zoom)) for length in image.get_size())
        return self._scaled_prop_at_size(image, size)

    def _scaled_prop_at_size(self, image, size):
        key = (id(image), size)
        scaled = self._scaled_props.get(key)
        if scaled is None:
            scaled = self._scaled_props[key] = pygame.transform.smoothscale(image, size)
        return scaled

    def draw(self, surface, font, small_font):
        self._draw_scenery(surface)
        # Pressure plate and portal.
        z = self.camera_zoom
        bx,by=round((self.button_pos.x-self.camera.x)*z),round((self.button_pos.y-self.camera.y)*z)
        lever = self.lever_open if self.button_pressed else self.lever_closed
        if lever is not None:
            lever_img = self._scaled_prop(lever, 0.25)
            surface.blit(lever_img, lever_img.get_rect(center=(bx+round(2.375*z), by-round(27.625*z))))
        else:
            pygame.draw.circle(surface,(28,20,34),(bx,by),round(22*z))
        gx,gy=round((self.goal_pos.x-self.camera.x)*z),round((self.goal_pos.y-self.camera.y)*z)
        if self.portal_closed is not None:
            if self.gate_unlocked:
                portal = self._scaled_prop(self.portal_closed, 0.4)
                surface.blit(portal, portal.get_rect(center=(gx-round(7*z),gy-round(9*z))))
            if not self.gate_unlocked and self.portal_eye is not None:
                eye = self._scaled_prop(self.portal_eye, 0.075)
                surface.blit(eye, eye.get_rect(center=(gx+round(8*z),gy-round(14*z))))
        else:
            pygame.draw.ellipse(surface,(10,5,18),(gx-round(28*z),gy-round(45*z),round(56*z),round(90*z)),max(1,round(5*z)))
        # Level 5's original spike hazard, with a soft breathing pulse.
        if self.parry_spike_pos is not None:
            pulse = 1.0 + 0.08 * math.sin(self.run_time * 1.5 * math.tau / 2.0)
            spike_img = self.parry_spike_image
            for spike_pos in self.parry_spike_positions:
                sx = round((spike_pos.x-self.camera.x)*z)
                sy = round((spike_pos.y-self.camera.y)*z)
                if spike_img is not None:
                    side = max(1, round(min(spike_img.get_size()) * 0.30 * z * pulse))
                    scaled_spike = self._scaled_prop_at_size(spike_img, (side, side))
                    surface.blit(scaled_spike, scaled_spike.get_rect(center=(sx-round(16*z), sy+round(12*z))))
                else:
                    pygame.draw.circle(surface, (220, 70, 90), (sx, sy), round(18*z))
        # Delayed shadow is drawn behind the player, matching the original follower.
        self.player.draw_shadow(surface, self.camera, self.camera_zoom)
        self.player.draw(surface, self.camera, self.camera_zoom)
        # Minimal HUD with only the active movement controls.
        cs = int(self.run_time * 100)
        time_text = f"{cs // 6000:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}"
        surface.blit(small_font.render(time_text, True, WHITE), (VIRTUAL_WIDTH-180, 34))
        surface.blit(small_font.render("A/D: hareket   Z: zıpla   X: parry   C: dash", True, WHITE), (34, VIRTUAL_HEIGHT-48))
        if self.level_complete:
            overlay = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0,0,0,150)); surface.blit(overlay,(0,0))
            title = font.render(f"LEVEL {self.level_number} COMPLETE", True, CYAN)
            hint_text = "R: yeniden başlat   ESC: duraklat"
            hint = small_font.render(hint_text, True, WHITE)
            surface.blit(title, title.get_rect(center=(VIRTUAL_WIDTH//2,VIRTUAL_HEIGHT//2-25)))
            surface.blit(hint, hint.get_rect(center=(VIRTUAL_WIDTH//2,VIRTUAL_HEIGHT//2+45)))
        if self.player.dead:
            overlay = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0,0,0,175)); surface.blit(overlay,(0,0))
            title = font.render("SIGNAL LOST", True, RED)
            hint = small_font.render("R: yeniden başlat   ESC: duraklat", True, WHITE)
            surface.blit(title, title.get_rect(center=(VIRTUAL_WIDTH//2,VIRTUAL_HEIGHT//2-25)))
            surface.blit(hint, hint.get_rect(center=(VIRTUAL_WIDTH//2,VIRTUAL_HEIGHT//2+45)))
