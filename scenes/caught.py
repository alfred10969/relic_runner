from config import SCREEN_W, COLORS
from scenes.base import OverlayScene
from ui import Button, ButtonList, draw_text


class CaughtScene(OverlayScene):
    def __init__(self, app, index, snapshot):
        super().__init__(app, snapshot)
        self.index = index
        self.buttons = ButtonList(app, [
            Button("Retry", self.retry),
            Button("Level Select", self.level_select),
            Button("Main Menu", self.menu),
        ], SCREEN_W // 2, 300)

    def retry(self):
        from scenes.flow import restart_level
        self.app.change_scene(restart_level(self.app, self.index))

    def level_select(self):
        from scenes.level_select import LevelSelectScene
        self.app.change_scene(LevelSelectScene(self.app))

    def menu(self):
        from scenes.menu import MenuScene
        self.app.change_scene(MenuScene(self.app))

    def handle_event(self, event):
        self.buttons.handle_event(event)

    def draw(self, surface):
        self.draw_background(surface)
        draw_text(surface, self.app.font(90), "CAUGHT!", (255, 100, 80), center=(SCREEN_W // 2, 160))
        draw_text(surface, self.app.font(28), "The wardens got you. Try a different route!", COLORS["text"],
                  center=(SCREEN_W // 2, 235))
        self.buttons.draw(surface)
