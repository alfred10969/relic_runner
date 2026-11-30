"""The player character. (Dev 1)"""
import pygame

from config import PLAYER_SIZE, PLAYER_WALK_SPEED, PLAYER_SNEAK_SPEED, COLORS
from world import World


class Player:
    def __init__(self, tile):
        self.x, self.y = World.tile_center(*tile)
        self.size = PLAYER_SIZE
        self.sneaking = False
        self.hidden = False
        self.hide_spot = None
        self.keys = set()
        self.facing = (1, 0)

    @property
    def cx(self):
        return self.x

    @property
    def cy(self):
        return self.y

    def rect_at(self, x, y):
        s = self.size
        return pygame.Rect(int(x - s / 2), int(y - s / 2), s, s)

    @property
    def rect(self):
        return self.rect_at(self.x, self.y)

    def update(self, dt, world, pressed):
        self.sneaking = bool(pressed[pygame.K_LSHIFT] or pressed[pygame.K_RSHIFT])
        if self.hidden:
            return
        dx = int(bool(pressed[pygame.K_d] or pressed[pygame.K_RIGHT])) - int(bool(pressed[pygame.K_a] or pressed[pygame.K_LEFT]))
        dy = int(bool(pressed[pygame.K_s] or pressed[pygame.K_DOWN])) - int(bool(pressed[pygame.K_w] or pressed[pygame.K_UP]))
        if dx == 0 and dy == 0:
            return
        if dx and dy:                      # keep diagonal speed equal to straight speed
            dx *= 0.7071
            dy *= 0.7071
        self.facing = (dx, dy)
        speed = PLAYER_SNEAK_SPEED if self.sneaking else PLAYER_WALK_SPEED
        # Move one axis at a time so the player slides along walls instead of sticking.
        nx = self.x + dx * speed * dt
        if not world.rect_collides(self.rect_at(nx, self.y)):
            self.x = nx
        ny = self.y + dy * speed * dt
        if not world.rect_collides(self.rect_at(self.x, ny)):
            self.y = ny

    def draw(self, surface):
        if self.hidden:
            return
        cx, cy = int(self.x), int(self.y)
        body = tuple(int(c * 0.75) for c in COLORS["player"]) if self.sneaking else COLORS["player"]
        pygame.draw.circle(surface, body, (cx, cy), 10)
        pygame.draw.circle(surface, COLORS["wall_dark"], (cx, cy), 10, 2)
        pygame.draw.ellipse(surface, COLORS["hat"], (cx - 11, cy - 11, 22, 9))      # explorer hat brim
        pygame.draw.circle(surface, COLORS["hat"], (cx, cy - 8), 6)
        fx, fy = self.facing
        pygame.draw.circle(surface, COLORS["wall_dark"], (int(cx + fx * 5), int(cy + fy * 5)), 2)
