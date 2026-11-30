"""The tile map: collision, line of sight, ray casting and path finding."""
import math
from collections import deque

import pygame

from config import TILE, COLORS


class World:
    def __init__(self, rows):
        self.rows = rows
        self.h = len(rows)
        self.w = len(rows[0])
        self.walls = [[ch == "#" for ch in row] for row in rows]
        self.doors = {}          # (tx, ty) -> locked Door (blocks movement and sight)

    # ---- coordinates --------------------------------------------------------
    @staticmethod
    def tile_center(tx, ty):
        return (tx * TILE + TILE / 2, ty * TILE + TILE / 2)

    @staticmethod
    def pos_to_tile(x, y):
        return (int(x // TILE), int(y // TILE))

    # ---- solidity -----------------------------------------------------------
    def is_solid(self, tx, ty):
        if not (0 <= tx < self.w and 0 <= ty < self.h):
            return True
        return self.walls[ty][tx] or (tx, ty) in self.doors

    def rect_collides(self, rect):
        for ty in range(rect.top // TILE, (rect.bottom - 1) // TILE + 1):
            for tx in range(rect.left // TILE, (rect.right - 1) // TILE + 1):
                if self.is_solid(tx, ty):
                    return True
        return False

    # ---- sight --------------------------------------------------------------
    def line_of_sight(self, a, b):
        """True if no wall or locked door lies on the straight line a -> b."""
        ax, ay = a
        bx, by = b
        steps = max(1, int(math.hypot(bx - ax, by - ay) // 6))
        for i in range(1, steps + 1):
            t = i / steps
            x = ax + (bx - ax) * t
            y = ay + (by - ay) * t
            if self.is_solid(int(x // TILE), int(y // TILE)):
                return False
        return True

    def cast_ray(self, x, y, angle, max_dist, step=4):
        """Walk along a ray until it hits something; used to draw vision cones."""
        dx, dy = math.cos(angle), math.sin(angle)
        last = (x, y)
        d = 0
        while d < max_dist:
            d += step
            px, py = x + dx * d, y + dy * d
            if self.is_solid(int(px // TILE), int(py // TILE)):
                break
            last = (px, py)
        return last

    # ---- path finding (breadth-first search, 4 directions) -------------------
    def find_path(self, start, goal):
        """Return a list of tile-centre positions from start (excluded) to goal, or None."""
        if start == goal:
            return []
        if self.is_solid(*goal):
            return None
        prev = {start: None}
        queue = deque([start])
        while queue:
            cur = queue.popleft()
            if cur == goal:
                break
            cx, cy = cur
            for nxt in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if nxt not in prev and not self.is_solid(*nxt):
                    prev[nxt] = cur
                    queue.append(nxt)
        if goal not in prev:
            return None
        path = []
        node = goal
        while node != start:
            path.append(self.tile_center(*node))
            node = prev[node]
        path.reverse()
        return path

    # ---- drawing ------------------------------------------------------------
    def render(self):
        """Pre-render the static map once (walls and floors)."""
        surf = pygame.Surface((self.w * TILE, self.h * TILE))
        surf.fill(COLORS["bg"])
        floors = (COLORS["floor"], COLORS["floor_alt"], COLORS["floor_alt2"])
        for ty in range(self.h):
            for tx in range(self.w):
                rect = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
                if self.walls[ty][tx]:
                    pygame.draw.rect(surf, COLORS["wall"], rect)
                    pygame.draw.rect(surf, COLORS["wall_top"], (rect.x, rect.y, TILE, 4))
                    pygame.draw.rect(surf, COLORS["wall_dark"], (rect.x, rect.bottom - 4, TILE, 4))
                    pygame.draw.rect(surf, COLORS["wall_dark"], rect, 1)
                else:
                    pygame.draw.rect(surf, floors[(tx * 7 + ty * 13) % 3], rect)
                    pygame.draw.rect(surf, COLORS["floor_alt"], rect, 1)
        return surf
