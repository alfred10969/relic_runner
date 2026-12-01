import pygame

import audio
from config import SCREEN_W, TITLE, COLORS
from scenes.base import Scene
from ui import Button, ButtonList, draw_text


class MenuScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.buttons = ButtonList(app, [
            Button("Play", self.play),
            Button("How to Play", self.how_to_play),
            Button("Settings", self.settings),
            Button("Quit", self.quit),
        ], SCREEN_W // 2, 270)
        audio.play_music("menu")

    def play(self):
        from scenes.level_select import LevelSelectScene
        self.app.change_scene(LevelSelectScene(self.app))

    def how_to_play(self):
        from scenes.how_to_play import HowToPlayScene
        self.app.change_scene(HowToPlayScene(self.app))

    def settings(self):
        from scenes.settings import SettingsScene
        self.app.change_scene(SettingsScene(self.app))

    def quit(self):
        pygame.event.post(pygame.event.Event(pygame.QUIT))

    def handle_event(self, event):
        self.buttons.handle_event(event)

    def draw(self, surface):
        surface.fill(COLORS["bg"])
        draw_text(surface, self.app.font(96), TITLE.upper(), COLORS["relic"], center=(SCREEN_W // 2, 130))
        draw_text(surface, self.app.font(30), "A stealth heist through the ancient temples", COLORS["text_dim"],
                  center=(SCREEN_W // 2, 195))
        self.buttons.draw(surface)
