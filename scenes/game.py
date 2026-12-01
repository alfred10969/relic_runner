"""The gameplay scene: ties together the world, player, guards and objects. (Dev 1)"""
import math

import pygame

import audio
import save_system
from config import MAP_W, MAP_H, INTERACT_RADIUS, TILE, COLORS
from guards import Guard, CHASE
from hud import HUD
from level_loader import level_count
from objects import Collectible, KeyItem, Door, HidingSpot, Exit
from player import Player
from scenes.base import Scene
from world import World


class GameScene(Scene):
    def __init__(self, app, data, index):
        super().__init__(app)
        self.data, self.index = data, index
        audio.play_music("theme")
        self.world = World(data.rows)
        self.world_surface = self.world.render()
        self.player = Player(data.start)
        self.relics = [Collectible(t, "relic") for t in data.relics]
        self.bonuses = [Collectible(t, "bonus") for t in data.bonuses]
        self.keys = [KeyItem(k, t) for k, t in data.keys]
        self.doors = [Door(k, t) for k, t in data.doors]
        for d in self.doors:
            self.world.doors[d.tile] = d
        self.hiding_spots = [HidingSpot(t) for t in data.hides]
        self.exit = Exit(data.exit)
        self.guards = [Guard.from_def(g, level=index) for g in data.guards]
        self.cone_layer = pygame.Surface((MAP_W, MAP_H), pygame.SRCALPHA)
        self.hud = HUD(app)
        self.time = 0.0
        self.chased = False
        self.done = False

    # ---- helpers ------------------------------------------------------------
    @property
    def name(self):
        return self.data.name

    def snapshot(self):
        return self.app.screen.copy()

    def nearest_hiding_spot(self):
        best, best_d = None, INTERACT_RADIUS
        for s in self.hiding_spots:
            d = math.hypot(s.center[0] - self.player.cx, s.center[1] - self.player.cy)
            if d <= best_d:
                best, best_d = s, d
        return best

    def near_hiding_spot(self):
        return self.nearest_hiding_spot() is not None

    def calculate_stars(self):
        """GDD section I: 1 = finish, +1 = all bonus items, +1 = never chased."""
        stars = 1
        if all(b.collected for b in self.bonuses):
            stars += 1
        if not self.chased:
            stars += 1
        return stars

    # ---- events -------------------------------------------------------------
    def handle_event(self, event):
        if event.type != pygame.KEYDOWN or self.done:
            return
        if event.key == pygame.K_ESCAPE:
            from scenes.pause import PauseScene
            self.app.change_scene(PauseScene(self.app, self, self.snapshot()))
        elif event.key == pygame.K_e:
            self.toggle_hide()

    def toggle_hide(self):
        p = self.player
        if p.hidden:
            p.hidden, p.hide_spot = False, None
            audio.play_sfx("hide")
            return
        spot = self.nearest_hiding_spot()
        if not spot:
            return
        if any(g.state == CHASE and g.sees_player for g in self.guards):
            self.hud.flash("Can't hide while a guard is watching you!")
            return
        p.hidden, p.hide_spot = True, spot
        p.x, p.y = spot.center
        audio.play_sfx("hide")

    # ---- update -------------------------------------------------------------
    def update(self, dt):
        if self.done:
            return
        self.time += dt
        self.hud.update(dt)
        p = self.player
        p.update(dt, self.world, pygame.key.get_pressed())

        for item in self.relics + self.bonuses:
            if not item.collected and math.hypot(item.x - p.cx, item.y - p.cy) < 18:
                item.collected = True
                audio.play_sfx("pickup")
        for k in self.keys:
            if not k.collected and math.hypot(k.x - p.cx, k.y - p.cy) < 18:
                k.collected = True
                p.keys.add(k.id)
                audio.play_sfx("pickup")
                self.hud.flash("Got a key!")
        reach = p.rect.inflate(8, 8)
        for d in self.doors:
            if d.locked and d.id in p.keys and reach.colliderect(d.rect):
                d.locked = False
                del self.world.doors[d.tile]
                audio.play_sfx("door")

        self.exit.open = all(r.collected for r in self.relics)

        caught = False
        for g in self.guards:
            for ev in g.update(dt, p, self.world):
                if ev == "alert_start":
                    audio.play_sfx("alert")
                elif ev == "chase_start":
                    self.chased = True
                    audio.play_sfx("spotted")
                elif ev == "caught":
                    caught = True
        if caught:
            self.done = True
            audio.play_sfx("caught")
            from scenes.caught import CaughtScene
            self.app.change_scene(CaughtScene(self.app, self.index, self.snapshot()))
            return

        if self.exit.open and not p.hidden and math.hypot(self.exit.x - p.cx, self.exit.y - p.cy) < TILE * 0.6:
            self.finish()

    def finish(self):
        self.done = True
        stars = self.calculate_stars()
        save_system.record_completion(self.app.save, self.index, stars, max(level_count(), self.index + 1))
        audio.play_sfx("complete")
        stats = {
            "stars": stars, "time": self.time, "chased": self.chased,
            "bonus_found": sum(b.collected for b in self.bonuses), "bonus_total": len(self.bonuses),
        }
        from scenes.complete import LevelCompleteScene
        self.app.change_scene(LevelCompleteScene(self.app, self.index, stats, self.snapshot()))

    # ---- drawing ------------------------------------------------------------
    def draw(self, surface):
        surface.fill(COLORS["bg"])
        surface.blit(self.world_surface, (0, 0))
        for s in self.hiding_spots:
            s.draw(surface, occupied=self.player.hide_spot is s)
        for d in self.doors:
            d.draw(surface)
        self.exit.draw(surface, self.time)
        for item in self.relics + self.bonuses + self.keys:
            item.draw(surface, self.time)
        self.cone_layer.fill((0, 0, 0, 0))
        for g in self.guards:
            pygame.draw.polygon(self.cone_layer, g.cone_color(), g.cone_polygon(self.world))
        surface.blit(self.cone_layer, (0, 0))
        for g in self.guards:
            g.draw(surface, self.app.font(30))
        self.player.draw(surface)
        self.hud.draw(surface, self)
