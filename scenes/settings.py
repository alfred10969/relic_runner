import pygame
import audio
import save_system
from config import SCREEN_W, COLORS
from scenes.base import Scene
from ui import draw_text


class SettingsScene(Scene):
    SLIDERS = (
        ("music", "Music Volume"),
        ("sfx", "Effects Volume"),
    )

    def __init__(self, app):
        super().__init__(app)
        self.selected = 0
        self.dragging = None
        self._dirty = False
        self._hold_dir = 0
        self._hold_timer = 0.0

        s = self.app.save["settings"]
        self._last_nonzero = {
            "music": s["music"] if s["music"] > 0 else 70,
            "sfx": s["sfx"] if s["sfx"] > 0 else 70,
        }

        row_w, row_h, gap = 540, 82, 18
        row_x = (SCREEN_W - row_w) // 2
        self.row_rects = [
            pygame.Rect(row_x, 135 + i * (row_h + gap), row_w, row_h)
            for i in range(len(self.SLIDERS))
        ]
        self.bar_rects = [
            pygame.Rect(r.x + 22, r.y + 48, r.width - 44, 16)
            for r in self.row_rects
        ]
        self.fs_rect = pygame.Rect(row_x, 335, row_w, 60)
        self.back_rect = pygame.Rect((SCREEN_W - 240) // 2, 420, 240, 46)

    def _set_volume(self, index, value, save_now=False, play_preview=False):
        key = self.SLIDERS[index][0]
        s = self.app.save["settings"]
        clamped = max(0, min(100, int(round(value))))
        if clamped == s[key]:
            return
        if clamped > 0:
            self._last_nonzero[key] = clamped
        s[key] = clamped
        audio.set_volumes(s["music"], s["sfx"])
        if save_now:
            save_system.save(self.app.save)
            self._dirty = False
        else:
            self._dirty = True
        if play_preview and key == "sfx":
            audio.play_sfx("click")

    def _set_from_mouse(self, index, mouse_x):
        bar = self.bar_rects[index]
        ratio = (mouse_x - bar.x) / bar.width
        self._set_volume(index, ratio * 100, save_now=False)

    def _nudge(self, index, delta, save_now=False):
        key = self.SLIDERS[index][0]
        current = self.app.save["settings"][key]
        self._set_volume(index, current + delta, save_now=save_now, play_preview=True)

    def _toggle_mute(self, index):
        key = self.SLIDERS[index][0]
        current = self.app.save["settings"][key]
        target = 0 if current > 0 else self._last_nonzero.get(key, 70)
        self._set_volume(index, target, save_now=True, play_preview=True)

    def _toggle_fullscreen(self):
        audio.play_sfx("click")
        self.app.toggle_fullscreen()

    def _flush_save(self):
        if self._dirty:
            save_system.save(self.app.save)
            self._dirty = False

    def back(self):
        self._flush_save()
        from scenes.menu import MenuScene
        self.app.change_scene(MenuScene(self.app))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                audio.play_sfx("click")
                self.back()
                return
            if event.key in (pygame.K_UP, pygame.K_w):
                self._hold_dir = 0
                self._flush_save()
                self.selected = (self.selected - 1) % 4
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self._hold_dir = 0
                self._flush_save()
                self.selected = (self.selected + 1) % 4
            elif event.key in (pygame.K_LEFT, pygame.K_a) and self.selected in (0, 1):
                self._nudge(self.selected, -10)
                self._hold_dir = -1
                self._hold_timer = 0.35
            elif event.key in (pygame.K_RIGHT, pygame.K_d) and self.selected in (0, 1):
                self._nudge(self.selected, 10)
                self._hold_dir = 1
                self._hold_timer = 0.35
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d) and self.selected == 2:
                self._toggle_fullscreen()
            elif event.key == pygame.K_m and self.selected in (0, 1):
                self._toggle_mute(self.selected)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                if self.selected == 2:
                    self._toggle_fullscreen()
                elif self.selected == 3:
                    audio.play_sfx("click")
                    self.back()

        elif event.type == pygame.KEYUP:
            if event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                self._hold_dir = 0
                self._flush_save()

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                for i, (row, bar) in enumerate(zip(self.row_rects, self.bar_rects)):
                    if bar.inflate(16, 22).collidepoint(event.pos) or row.collidepoint(event.pos):
                        self.selected = i
                        self.dragging = i
                        self._set_from_mouse(i, event.pos[0])
                        return
                if self.fs_rect.collidepoint(event.pos):
                    self.selected = 2
                    self._toggle_fullscreen()
                    return
                if self.back_rect.collidepoint(event.pos):
                    audio.play_sfx("click")
                    self.back()
            elif event.button == 3:
                for i, row in enumerate(self.row_rects):
                    if row.collidepoint(event.pos):
                        self.selected = i
                        self._toggle_mute(i)
                        return

        elif event.type == pygame.MOUSEMOTION:
            if self.dragging is not None:
                self._set_from_mouse(self.dragging, event.pos[0])
                return
            for i, row in enumerate(self.row_rects):
                if row.collidepoint(event.pos):
                    self.selected = i
                    return
            if self.fs_rect.collidepoint(event.pos):
                self.selected = 2
            elif self.back_rect.collidepoint(event.pos):
                self.selected = 3

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging is not None:
                idx = self.dragging
                self.dragging = None
                self._flush_save()
                if idx == 1:
                    audio.play_sfx("click")

        elif event.type == pygame.MOUSEWHEEL:
            pos = self.app.mouse_pos()
            target = next((i for i, r in enumerate(self.row_rects) if r.collidepoint(pos)), None)
            if target is None and self.selected in (0, 1):
                target = self.selected
            if target is not None:
                self.selected = target
                self._nudge(target, event.y * 5, save_now=True)

    def update(self, dt):
        if self._hold_dir != 0 and self.selected in (0, 1):
            self._hold_timer -= dt
            if self._hold_timer <= 0:
                self._nudge(self.selected, self._hold_dir * 5, save_now=False)
                self._hold_timer = 0.07

    def draw(self, surface):
        surface.fill(COLORS["bg"])
        draw_text(surface, self.app.font(56), "Settings", COLORS["relic"], center=(SCREEN_W // 2, 75))

        s = self.app.save["settings"]
        label_font = self.app.font(26)
        hint_font = self.app.font(21)

        for i, ((key, label), row, bar) in enumerate(zip(self.SLIDERS, self.row_rects, self.bar_rects)):
            active = (i == self.selected)
            panel_color = COLORS["button_sel"] if active else COLORS["panel"]
            pygame.draw.rect(surface, panel_color, row, border_radius=10)
            pygame.draw.rect(surface, COLORS["wall_dark"], row, 2, border_radius=10)

            val = s[key]
            val_text = "Muted (0%)" if val == 0 else f"{val}%"
            draw_text(surface, label_font, label, COLORS["text"], topleft=(row.x + 22, row.y + 12))
            val_w = label_font.size(val_text)[0]
            draw_text(surface, label_font, val_text, COLORS["text"], topleft=(row.right - 22 - val_w, row.y + 12))

            pygame.draw.rect(surface, COLORS["alert_bg"], bar, border_radius=8)
            fill_w = int(bar.width * val / 100)
            if fill_w > 0:
                pygame.draw.rect(surface, COLORS["relic"], (bar.x, bar.y, fill_w, bar.height), border_radius=8)
            pygame.draw.rect(surface, COLORS["wall_dark"], bar, 2, border_radius=8)

            knob_x = bar.x + fill_w
            knob_r = 11 if (active or self.dragging == i) else 9
            pygame.draw.circle(surface, COLORS["text"], (knob_x, bar.centery), knob_r)
            pygame.draw.circle(surface, COLORS["wall_dark"], (knob_x, bar.centery), knob_r, 2)

        fs_active = self.selected == 2
        pygame.draw.rect(surface, COLORS["button_sel"] if fs_active else COLORS["panel"], self.fs_rect, border_radius=10)
        pygame.draw.rect(surface, COLORS["wall_dark"], self.fs_rect, 2, border_radius=10)
        draw_text(surface, label_font, "Fullscreen  (F11)", COLORS["text"], midleft=(self.fs_rect.x + 22, self.fs_rect.centery))
        state = "On" if self.app.fullscreen else "Off"
        state_w = label_font.size(state)[0]
        draw_text(surface, label_font, state, COLORS["relic"] if self.app.fullscreen else (COLORS["text"] if fs_active else COLORS["text_dim"]),
                  midleft=(self.fs_rect.right - 22 - state_w, self.fs_rect.centery))

        back_color = COLORS["button_sel"] if self.selected == 3 else COLORS["button"]
        pygame.draw.rect(surface, back_color, self.back_rect, border_radius=8)
        pygame.draw.rect(surface, COLORS["wall_dark"], self.back_rect, 2, border_radius=8)
        draw_text(surface, self.app.font(28), "Back", COLORS["text"], center=self.back_rect.center)

        draw_text(
            surface,
            hint_font,
            "Click or drag bar  |  Scroll wheel  |  Right-click or M: Mute",
            COLORS["text_dim"],
            center=(SCREEN_W // 2, 505),
        )
        draw_text(surface, hint_font, "F11 or Alt+Enter toggles fullscreen from anywhere", COLORS["text_dim"],
                  center=(SCREEN_W // 2, 532))