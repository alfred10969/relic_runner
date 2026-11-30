"""Entry point: run `python main.py`. Keep this file small."""
import pygame

import audio
import save_system
from config import SCREEN_W, SCREEN_H, FPS, TITLE
from scenes.menu import MenuScene


class App:
    def __init__(self):
        pygame.init()
        audio.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self._fonts = {}
        self.save = save_system.load()
        audio.set_volumes(self.save["settings"]["music"], self.save["settings"]["sfx"])
        self.running = True
        self.scene = MenuScene(self)

    def font(self, size):
        if size not in self._fonts:
            self._fonts[size] = pygame.font.Font(None, size)   # swap in a pixel font here later
        return self._fonts[size]

    def change_scene(self, scene):
        self.scene = scene

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.scene.handle_event(event)
            self.scene.update(dt)
            self.scene.draw(self.screen)
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    App().run()
