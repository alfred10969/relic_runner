"""Entry point: run `python main.py`. Keep this file small.

Display: the whole game is drawn onto an 800x600 canvas (self.screen). Each frame the
canvas is scaled to fit the window, keeping its shape (black bars if the window has a
different shape). This is what makes fullscreen and window resizing work without any
change to the scenes. Mouse positions are converted back to canvas coordinates.

Fullscreen: F11 or Alt+Enter anywhere, or the Settings screen. The choice is saved.
"""
import sys

import pygame

import audio
import save_system
from config import SCREEN_W, SCREEN_H, FPS, TITLE
from scenes.menu import MenuScene


class App:
    def __init__(self):
        audio.pre_init()
        pygame.init()
        audio.init()
        pygame.display.set_caption(TITLE)
        self.save = save_system.load()
        s = self.save["settings"]
        audio.set_volumes(s["music"], s["sfx"])

        self.fullscreen = bool(s.get("fullscreen", False))
        self._windowed_size = (SCREEN_W, SCREEN_H)
        self._view = (0, 0, SCREEN_W, SCREEN_H)       # where the canvas sits inside the window
        self._set_mode()
        self.screen = pygame.Surface((SCREEN_W, SCREEN_H))   # the canvas every scene draws on
        self._layout()

        self.clock = pygame.time.Clock()
        self._fonts = {}
        self.running = True
        self.scene = MenuScene(self)

    # ---- fonts and scenes ---------------------------------------------------
    def font(self, size):
        if size not in self._fonts:
            self._fonts[size] = pygame.font.Font(None, size)   # swap in a pixel font here later
        return self._fonts[size]

    def change_scene(self, scene):
        self.scene = scene

    # ---- display ------------------------------------------------------------
    def _set_mode(self):
        try:
            if self.fullscreen:
                pygame.display.set_mode((0, 0), pygame.FULLSCREEN)      # (0, 0) = use the desktop size
            else:
                pygame.display.set_mode(self._windowed_size, pygame.RESIZABLE)
        except pygame.error:
            self.fullscreen = False                                       # could not go fullscreen: stay windowed
            pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.RESIZABLE)

    def _layout(self):
        """Work out where the canvas goes inside the window (fit, centred, same shape)."""
        win_w, win_h = pygame.display.get_surface().get_size()
        scale = min(win_w / SCREEN_W, win_h / SCREEN_H)
        w, h = max(1, int(SCREEN_W * scale)), max(1, int(SCREEN_H * scale))
        self._view = ((win_w - w) // 2, (win_h - h) // 2, w, h)

    def to_canvas(self, pos):
        """Convert a window position (pixels) to canvas coordinates (0..800, 0..600)."""
        x, y, w, h = self._view
        return (int((pos[0] - x) * SCREEN_W / w), int((pos[1] - y) * SCREEN_H / h))

    def mouse_pos(self):
        return self.to_canvas(pygame.mouse.get_pos())

    def set_fullscreen(self, on):
        if on == self.fullscreen:
            return
        if not self.fullscreen:                                           # remember the window size
            self._windowed_size = pygame.display.get_surface().get_size()
        self.fullscreen = on
        self._set_mode()
        self._layout()
        self.save["settings"]["fullscreen"] = self.fullscreen
        save_system.save(self.save)

    def toggle_fullscreen(self):
        self.set_fullscreen(not self.fullscreen)

    def present(self):
        """Scale the canvas onto the window and show it."""
        # The window can be resized by the user or by Windows (maximize, snap, restore) at any
        # moment, even between the start of this frame and now. So always work out the layout
        # from the window's size RIGHT NOW instead of trusting the one from earlier in the frame.
        self._layout()
        win = pygame.display.get_surface()
        x, y, w, h = self._view
        win_w, win_h = win.get_size()
        if x < 0 or y < 0 or x + w > win_w or y + h > win_h:             # window minimised or mid-resize
            return                                                        # skip this frame; the next one is fine
        if (x, y) != (0, 0):
            win.fill((0, 0, 0))                                           # black bars
        if (w, h) == (SCREEN_W, SCREEN_H):
            win.blit(self.screen, (x, y))
        else:
            try:
                dest = win.subsurface((x, y, w, h))
                if w % SCREEN_W == 0 and h % SCREEN_H == 0:
                    pygame.transform.scale(self.screen, (w, h), dest)     # exact multiple: crisp
                else:
                    pygame.transform.smoothscale(self.screen, (w, h), dest)
            except (ValueError, pygame.error):
                return                                                    # never crash the game over one frame
        pygame.display.flip()

    # ---- main loop ----------------------------------------------------------
    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self._layout()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    continue
                if event.type == pygame.KEYDOWN and (
                        event.key == pygame.K_F11
                        or (event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and event.mod & pygame.KMOD_ALT)):
                    self.toggle_fullscreen()
                    continue
                if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                    data = dict(event.dict)
                    data["pos"] = self.to_canvas(event.pos)
                    event = pygame.event.Event(event.type, data)
                self.scene.handle_event(event)
            self.scene.update(dt)
            self.scene.draw(self.screen)
            self.present()
        pygame.quit()


def selftest():
    """python main.py --selftest   (or  RelicRunner.exe --selftest)
    Checks that levels, sounds and music can be found, then exits. Used to verify a packaged build."""
    from level_loader import level_count, load_level
    problems = []
    total = level_count()
    if total < 5:
        problems.append(f"only {total} level files found (expected at least 5)")
    for i in range(1, total + 1):
        try:
            load_level(i)
        except Exception as exc:
            problems.append(f"level {i}: {exc}")
    for name in audio.SFX_NAMES:
        if not audio._find("sounds", name):
            problems.append(f"missing sound: {name}")
    for name in audio.MUSIC_TRACKS:
        if not audio._find("music", name):
            problems.append(f"missing music: {name}")
    print(f"levels found: {total}")
    print("save file location:", save_system.SAVE_PATH)
    print("SELFTEST FAILED:\n  " + "\n  ".join(problems) if problems else "SELFTEST OK")
    return 1 if problems else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    App().run()
