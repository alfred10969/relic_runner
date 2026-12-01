import pygame
import audio
import save_system
from config import SCREEN_W, COLORS
from level_loader import level_count, level_title
from scenes.base import Scene
from ui import Button, ButtonList, draw_text

PER_PAGE = 5


class LevelSelectScene(Scene):
    def __init__(self, app, page=None):
        super().__init__(app)
        audio.play_music("menu")
        highest = max(level_count(), app.save["unlocked"])
        self.max_page = (highest - 1) // PER_PAGE
        self.page = self.max_page if page is None else max(0, min(page, self.max_page))

        start = self.page * PER_PAGE + 1
        buttons = []
        for i in range(start, start + PER_PAGE):
            unlocked = save_system.is_unlocked(app.save, i)
            label = f"{i}. {level_title(i)}" if unlocked else f"{i}. Locked"
            stars = save_system.get_stars(app.save, i) if unlocked else None
            buttons.append(Button(label, lambda i=i: self.play(i), enabled=unlocked, stars=stars))

        if self.page > 0:
            buttons.append(Button("Previous Page", lambda: self.go_page(self.page - 1)))
        if self.page < self.max_page:
            buttons.append(Button("Next Page", lambda: self.go_page(self.page + 1)))
        buttons.append(Button("Back", self.back))

        self.buttons = ButtonList(app, buttons, SCREEN_W // 2, 120, width=520, height=44, gap=10)

    def go_page(self, page):
        self.app.change_scene(LevelSelectScene(self.app, page))

    def play(self, index):
        from scenes.flow import start_level
        self.app.change_scene(start_level(self.app, index))

    def back(self):
        from scenes.menu import MenuScene
        self.app.change_scene(MenuScene(self.app))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.back()
                return
            if event.key == pygame.K_LEFT and self.page > 0:
                self.go_page(self.page - 1)
                return
            if event.key == pygame.K_RIGHT and self.page < self.max_page:
                self.go_page(self.page + 1)
                return
        self.buttons.handle_event(event)

    def draw(self, surface):
        surface.fill(COLORS["bg"])
        draw_text(surface, self.app.font(56), "Select Level", COLORS["relic"], center=(SCREEN_W // 2, 58))
        if self.max_page > 0:
            page_text = f"Page {self.page + 1} / {self.max_page + 1}  (Left / Right)"
            draw_text(surface, self.app.font(22), page_text, COLORS["text_dim"], center=(SCREEN_W // 2, 95))
        self.buttons.draw(surface)