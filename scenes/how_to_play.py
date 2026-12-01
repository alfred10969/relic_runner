import pygame

from config import SCREEN_W, SCREEN_H, COLORS
from scenes.base import Scene
from ui import draw_text

LINES = [
    ("Move", "WASD or arrow keys"),
    ("Sneak", "Hold SHIFT: slower, but guards notice you later and only from closer"),
    ("Hide", "Press E next to an urn or alcove (not while a guard is watching you)"),
    ("Pause", "ESC"),
    ("Screen", "F11 or Alt+Enter: fullscreen on / off"),
    ("", ""),
    ("Goal", "Collect every RELIC to unlock the glowing exit, then escape."),
    ("Bonus", "Teal bonus items are optional but earn a star."),
    ("Keys", "Pick up a key to open the matching locked door."),
    ("", ""),
    ("Guards", "Yellow cone: patrolling.  Orange '?': suspicious or searching."),
    ("", "Red '!': chasing you. Break line of sight for 2 seconds to lose them."),
    ("", "If a guard touches you, you are caught."),
    ("Stars", "1: finish.  2: also collect all bonus items.  3: also never get chased."),
]


class HowToPlayScene(Scene):
    def handle_event(self, event):
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            from scenes.menu import MenuScene
            self.app.change_scene(MenuScene(self.app))

    def draw(self, surface):
        surface.fill(COLORS["bg"])
        draw_text(surface, self.app.font(56), "How to Play", COLORS["relic"], center=(SCREEN_W // 2, 60))
        y = 108
        for head, text in LINES:
            if head:
                draw_text(surface, self.app.font(26), head, COLORS["relic"], topleft=(50, y))
            draw_text(surface, self.app.font(24), text, COLORS["text"], topleft=(150, y + 2))
            y += 31
        draw_text(surface, self.app.font(24), "Press any key to go back", COLORS["text_dim"],
                  center=(SCREEN_W // 2, SCREEN_H - 40))
