from config import SCREEN_W, COLORS
from scenes.base import OverlayScene
from ui import Button, ButtonList, draw_text, draw_star


class LevelCompleteScene(OverlayScene):
    def __init__(self, app, index, stats, snapshot):
        super().__init__(app, snapshot)
        self.index, self.stats = index, stats
        buttons = [
            Button("Next Level", self.next_level),
            Button("Replay", self.replay),
            Button("Level Select", self.level_select),
        ]
        self.buttons = ButtonList(app, buttons, SCREEN_W // 2, 400)

    def next_level(self):
        from scenes.flow import start_level
        self.app.change_scene(start_level(self.app, self.index + 1))

    def replay(self):
        from scenes.flow import restart_level
        self.app.change_scene(restart_level(self.app, self.index))

    def level_select(self):
        from scenes.level_select import LevelSelectScene
        self.app.change_scene(LevelSelectScene(self.app))

    def handle_event(self, event):
        self.buttons.handle_event(event)

    def draw(self, surface):
        self.draw_background(surface)
        s = self.stats
        draw_text(surface, self.app.font(70), "LEVEL COMPLETE", COLORS["relic"], center=(SCREEN_W // 2, 70))
        for i in range(3):
            draw_star(surface, (SCREEN_W // 2 - 80 + i * 80, 150), 30, filled=i < s["stars"])
        f = self.app.font(26)
        rows = [
            (True, "Finished the level"),
            (s["bonus_found"] == s["bonus_total"], f"Bonus items: {s['bonus_found']}/{s['bonus_total']}"),
            (not s["chased"], "Never chased by a guard"),
        ]
        y = 220
        for ok, text in rows:
            color = COLORS["text"] if ok else COLORS["text_dim"]
            draw_text(surface, f, ("[x] " if ok else "[ ] ") + text, color, center=(SCREEN_W // 2, y))
            y += 34
        mins, secs = divmod(int(s["time"]), 60)
        draw_text(surface, f, f"Time: {mins}:{secs:02d}", COLORS["text_dim"], center=(SCREEN_W // 2, y + 10))
        self.buttons.draw(surface)