"""Things placed in a level: collectibles, keys, doors, hiding spots and the exit. (Dev 1)

All drawing uses simple placeholder shapes. To switch to sprites later, replace the
body of each draw() method (the logic does not need to change).
"""
import math

import pygame

from config import TILE, COLORS
from world import World


class Collectible:
    """A relic (required) or a bonus item (optional)."""

    def __init__(self, tile, kind):
        self.tile = tile
        self.kind = kind                     # "relic" or "bonus"
        self.x, self.y = World.tile_center(*tile)
        self.collected = False

    def draw(self, surface, t):
        if self.collected:
            return
        cx, cy = int(self.x), int(self.y + math.sin(t * 3 + self.x) * 2)
        if self.kind == "relic":
            pts = [(cx, cy - 11), (cx + 9, cy), (cx, cy + 11), (cx - 9, cy)]
            pygame.draw.polygon(surface, COLORS["relic"], pts)
            pygame.draw.polygon(surface, (150, 110, 20), pts, 2)
            pygame.draw.circle(surface, (255, 250, 200), (cx - 2, cy - 3), 3)
        else:
            pygame.draw.circle(surface, COLORS["bonus"], (cx, cy), 8)
            pygame.draw.circle(surface, (20, 110, 100), (cx, cy), 8, 2)
            pygame.draw.circle(surface, (220, 255, 250), (cx - 2, cy - 2), 2)


class KeyItem:
    def __init__(self, key_id, tile):
        self.id = key_id
        self.tile = tile
        self.x, self.y = World.tile_center(*tile)
        self.collected = False

    def draw(self, surface, t):
        if self.collected:
            return
        cx, cy = int(self.x), int(self.y + math.sin(t * 3) * 2)
        pygame.draw.circle(surface, COLORS["key"], (cx - 5, cy), 6, 3)
        pygame.draw.rect(surface, COLORS["key"], (cx, cy - 2, 12, 4))
        pygame.draw.rect(surface, COLORS["key"], (cx + 8, cy, 3, 6))


class Door:
    def __init__(self, door_id, tile):
        self.id = door_id
        self.tile = tile
        self.locked = True
        self.rect = pygame.Rect(tile[0] * TILE, tile[1] * TILE, TILE, TILE)

    def draw(self, surface):
        if not self.locked:
            return
        pygame.draw.rect(surface, COLORS["door"], self.rect)
        pygame.draw.rect(surface, COLORS["wall_dark"], self.rect, 3)
        c = self.rect.center
        pygame.draw.circle(surface, COLORS["key"], c, 6)
        pygame.draw.rect(surface, COLORS["wall_dark"], (c[0] - 2, c[1], 4, 7))


class HidingSpot:
    def __init__(self, tile):
        self.tile = tile
        self.center = World.tile_center(*tile)

    def draw(self, surface, occupied=False):
        cx, cy = int(self.center[0]), int(self.center[1])
        pygame.draw.ellipse(surface, COLORS["hide"], (cx - 11, cy - 12, 22, 26))
        pygame.draw.ellipse(surface, COLORS["wall_dark"], (cx - 11, cy - 12, 22, 26), 2)
        pygame.draw.ellipse(surface, COLORS["wall_dark"], (cx - 6, cy - 14, 12, 7))
        if occupied:   # tiny eyes peeking out
            pygame.draw.circle(surface, (255, 255, 255), (cx - 3, cy - 1), 2)
            pygame.draw.circle(surface, (255, 255, 255), (cx + 3, cy - 1), 2)


class Exit:
    def __init__(self, tile):
        self.tile = tile
        self.x, self.y = World.tile_center(*tile)
        self.open = False

    def draw(self, surface, t):
        rect = pygame.Rect(self.tile[0] * TILE + 3, self.tile[1] * TILE + 3, TILE - 6, TILE - 6)
        if self.open:
            glow = int(8 + 4 * math.sin(t * 5))
            pygame.draw.circle(surface, (255, 240, 170), rect.center, 12 + glow // 2, 2)
            pygame.draw.rect(surface, COLORS["exit_open"], rect, border_radius=6)
        else:
            pygame.draw.rect(surface, COLORS["exit_closed"], rect, border_radius=6)
            pygame.draw.rect(surface, COLORS["wall_dark"], rect, 2, border_radius=6)
