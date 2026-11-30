import pygame

from config import SCREEN_W, SCREEN_H, COLORS
from scenes.base import Scene
from ui import draw_text, wrap_text


class IntroScene(Scene):
    """Short story card shown before each level (GDD section B4)."""

    def __init__(self, app, data, index):
        super().__init__(app)
        self.data, self.index = data, index

    def handle_event(self, event):
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            from scenes.game import GameScene
            self.app.change_scene(GameScene(self.app, self.data, self.index))

    def draw(self, surface):
        surface.fill(COLORS["bg"])
        draw_text(surface, self.app.font(30), f"Level {self.index}", COLORS["text_dim"], center=(SCREEN_W // 2, 150))
        draw_text(surface, self.app.font(60), self.data.name, COLORS["relic"], center=(SCREEN_W // 2, 210))
        y = 300
        for line in wrap_text(self.app.font(30), self.data.intro, SCREEN_W - 200):
            draw_text(surface, self.app.font(30), line, COLORS["text"], center=(SCREEN_W // 2, y))
            y += 38
        draw_text(surface, self.app.font(24), "Press any key to begin", COLORS["text_dim"],
                  center=(SCREEN_W // 2, SCREEN_H - 70))
