import pygame

from config import SCREEN_W, SCREEN_H, COLORS
from scenes.base import Scene
from ui import draw_text, wrap_text


class ErrorScene(Scene):
    def __init__(self, app, message):
        super().__init__(app)
        self.message = message

    def handle_event(self, event):
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            from scenes.menu import MenuScene
            self.app.change_scene(MenuScene(self.app))

    def draw(self, surface):
        surface.fill(COLORS["bg"])
        draw_text(surface, self.app.font(56), "Oops!", (255, 120, 90), center=(SCREEN_W // 2, 140))
        y = 230
        for part in self.message.split("\n"):
            for line in wrap_text(self.app.font(26), part, SCREEN_W - 120):
                draw_text(surface, self.app.font(26), line, COLORS["text"], center=(SCREEN_W // 2, y))
                y += 32
        draw_text(surface, self.app.font(24), "Press any key to return to the menu", COLORS["text_dim"],
                  center=(SCREEN_W // 2, SCREEN_H - 60))
