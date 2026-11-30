import pygame

from config import SCREEN_W, COLORS
from scenes.base import OverlayScene
from ui import Button, ButtonList, draw_text


class PauseScene(OverlayScene):
    def __init__(self, app, game, snapshot):
        super().__init__(app, snapshot)
        self.game = game
        self.buttons = ButtonList(app, [
            Button("Resume", self.resume),
            Button("Restart Level", self.restart),
            Button("Main Menu", self.menu),
        ], SCREEN_W // 2, 250)

    def resume(self):
        self.app.change_scene(self.game)

    def restart(self):
        from scenes.flow import restart_level
        self.app.change_scene(restart_level(self.app, self.game.index))

    def menu(self):
        from scenes.menu import MenuScene
        self.app.change_scene(MenuScene(self.app))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.resume()
            return
        self.buttons.handle_event(event)

    def draw(self, surface):
        self.draw_background(surface)
        draw_text(surface, self.app.font(70), "PAUSED", COLORS["text"], center=(SCREEN_W // 2, 160))
        self.buttons.draw(surface)
