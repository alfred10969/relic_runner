"""Heads-up display drawn under the map. (Dev 2)"""
import pygame

from config import MAP_W, MAP_H, HUD_H, COLORS
from ui import draw_text


class HUD:
    def __init__(self, app):
        self.app = app
        self.message = ""
        self.message_timer = 0.0

    def flash(self, text, seconds=2.0):
        self.message = text
        self.message_timer = seconds

    def update(self, dt):
        if self.message_timer > 0:
            self.message_timer -= dt

    def draw(self, surface, game):
        font = self.app.font(26)
        small = self.app.font(20)
        bar = pygame.Rect(0, MAP_H, MAP_W, HUD_H)
        pygame.draw.rect(surface, COLORS["panel"], bar)
        pygame.draw.line(surface, COLORS["wall_top"], (0, MAP_H), (MAP_W, MAP_H), 2)
        cy = MAP_H + HUD_H // 2

        got = sum(r.collected for r in game.relics)
        draw_text(surface, font, f"Relics {got}/{len(game.relics)}", COLORS["relic"], midleft=(16, cy))
        if game.bonuses:
            b = sum(r.collected for r in game.bonuses)
            draw_text(surface, font, f"Bonus {b}/{len(game.bonuses)}", COLORS["bonus"], midleft=(170, cy))
        if game.player.keys:
            draw_text(surface, font, f"Keys {len(game.player.keys)}", COLORS["key"], midleft=(320, cy))
        status = "HIDDEN" if game.player.hidden else "SNEAKING" if game.player.sneaking else ""
        if status:
            draw_text(surface, small, status, COLORS["text_dim"], midleft=(420, cy))

        alert = max([g.alert for g in game.guards] or [0.0])
        draw_text(surface, small, "ALERT", COLORS["text"], midleft=(560, cy))
        meter = pygame.Rect(630, cy - 9, 150, 18)
        pygame.draw.rect(surface, COLORS["alert_bg"], meter, border_radius=4)
        if alert > 0:
            fill = meter.copy()
            fill.width = int(meter.width * alert)
            pygame.draw.rect(surface, (255, 90, 60) if alert > 0.7 else (255, 200, 60), fill, border_radius=4)
        pygame.draw.rect(surface, COLORS["wall_dark"], meter, 2, border_radius=4)

        if self.message_timer > 0:
            self._banner(surface, self.message)
        elif game.player.hidden:
            self._banner(surface, "E: leave hiding spot")
        elif game.near_hiding_spot():
            self._banner(surface, "E: hide")

    def _banner(self, surface, text):
        font = self.app.font(24)
        img = font.render(text, True, COLORS["text"])
        rect = img.get_rect(center=(MAP_W // 2, MAP_H - 24))
        bg = rect.inflate(20, 10)
        shade = pygame.Surface(bg.size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        surface.blit(shade, bg)
        surface.blit(img, rect)
