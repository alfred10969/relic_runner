"""Headless tests (no window needed):  python tests/smoke_test.py

Checks that every level runs without errors, and that the key stealth rules from
the GDD behave as designed.
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

import save_system
from config import PLAYER_SIZE
from guards import PATROL, CHASE, SEARCH, RETURN, SUSPICIOUS
from level_loader import level_count, load_level
from main import App
from scenes.caught import CaughtScene
from scenes.game import GameScene
from world import World

DT = 1 / 60


class FakeKeys:
    def __init__(self, down=()):
        self.down = set(down)

    def __getitem__(self, key):
        return key in self.down


def press(*keys):
    pygame.key.get_pressed = lambda: FakeKeys(keys)


def new_game(app, index):
    scene = GameScene(app, load_level(index), index)
    app.change_scene(scene)
    return scene


def test_every_level_runs(app):
    press()
    for i in range(1, level_count() + 1):
        game = new_game(app, i)
        for _ in range(600):
            game.update(DT)
            game.draw(app.screen)
            if app.scene is not game:
                break
    print("ok  every level updates and draws without errors")


def test_detection_and_catch(app):
    press()
    game = new_game(app, 1)
    guard = game.guards[0]
    guard.facing = 0
    game.player.x, game.player.y = guard.x + 90, guard.y      # in range, in front, clear line
    for _ in range(60 * 10):
        game.update(DT)
        if isinstance(app.scene, CaughtScene):
            break
    assert isinstance(app.scene, CaughtScene), "guard should catch a player standing in plain view"
    print("ok  seen -> suspicious -> chase -> caught")


def test_walls_block_sight(app):
    press()
    game = new_game(app, 1)
    guard = game.guards[0]
    guard.facing = 0
    game.player.x, game.player.y = World.tile_center(10, 3)    # guard starts at (13,3); put a wall between
    game.world.walls[3][11] = True
    guard.x, guard.y = World.tile_center(13, 3)
    assert not guard.can_see(game.player, game.world), "a wall must block line of sight"
    print("ok  walls block line of sight")


def test_sneaking_is_stealthier(app):
    results = {}
    for label, keys in (("walk", ()), ("sneak", (pygame.K_LSHIFT,))):
        press(*keys)
        game = new_game(app, 1)
        guard = game.guards[0]
        guard.facing = 0
        guard.pause_timer = 99                                  # keep the guard still
        game.player.x, game.player.y = guard.x + 100, guard.y
        for _ in range(30):
            game.update(DT)
        results[label] = guard.alert
    assert results["sneak"] < results["walk"], results
    # Sneaking also shortens the range: at 120px a walking player is seen, a sneaking one is not.
    for label, keys, expected in (("walk", (), True), ("sneak", (pygame.K_LSHIFT,), False)):
        press(*keys)
        game = new_game(app, 1)
        guard = game.guards[0]
        guard.facing = 0
        game.player.x, game.player.y = guard.x + 120, guard.y
        game.player.update(DT, game.world, FakeKeys(keys))
        assert guard.can_see(game.player, game.world) == expected, label
    print("ok  sneaking slows the alert and shortens detection range")


def test_lose_guard_and_return(app):
    press()
    game = new_game(app, 1)
    guard = game.guards[0]
    game.player.x, game.player.y = World.tile_center(3, 14)     # far away, behind walls
    guard.state = CHASE
    guard.last_seen = World.tile_center(13, 9)
    seen_states = set()
    for _ in range(60 * 40):
        game.update(DT)
        seen_states.add(guard.state)
        if guard.state == PATROL and {CHASE, SEARCH, RETURN} <= seen_states:
            break
    assert {SEARCH, RETURN} <= seen_states and guard.state == PATROL, seen_states
    print("ok  chase -> search -> return -> patrol when the player escapes")


def test_hiding(app):
    press()
    game = new_game(app, 3)
    spot = game.hiding_spots[0]
    game.player.x, game.player.y = spot.center
    game.toggle_hide()
    assert game.player.hidden
    guard = game.guards[0]
    guard.facing = 0
    guard.x, guard.y = spot.center[0] - 60, spot.center[1]
    assert not guard.can_see(game.player, game.world), "hidden player must be invisible"
    game.toggle_hide()
    assert not game.player.hidden
    print("ok  hiding spots hide the player")


def test_keys_and_doors(app):
    press()
    game = new_game(app, 4)
    door = game.doors[0]
    assert door.tile in game.world.doors
    game.player.keys.add(door.id)
    # Stand right against the door, like a player walking into it.
    game.player.x, game.player.y = door.rect.left - PLAYER_SIZE / 2, door.rect.centery
    game.update(DT)
    assert door.locked is False and door.tile not in game.world.doors
    print("ok  key opens its door")


def test_stars_and_save(app):
    press()
    game = new_game(app, 1)
    assert game.calculate_stars() == 2          # finished + never chased, bonus missing
    game.bonuses[0].collected = True
    assert game.calculate_stars() == 3
    game.chased = True
    assert game.calculate_stars() == 2
    data = {"unlocked": 1, "stars": {}, "settings": {"music": 70, "sfx": 70}}
    path = "/tmp/test_save.json"
    save_system.save(data, path)
    assert save_system.load(path)["unlocked"] == 1
    with open(path, "w") as f:
        f.write("{ this is not json")
    assert save_system.load(path)["unlocked"] == 1             # damaged file -> defaults, no crash
    assert save_system.load("/tmp/does_not_exist.json")["unlocked"] == 1
    print("ok  star formula, saving, and damaged/missing save files")


def test_broken_level_is_reported(app):
    from level_loader import LevelError
    import level_loader
    original = level_loader.level_path
    level_loader.level_path = lambda i: "/tmp/nope_level.json"
    try:
        load_level(1)
        raise AssertionError("expected LevelError")
    except LevelError:
        pass
    finally:
        level_loader.level_path = original
    print("ok  missing level file gives a clear error")


def test_audio_files_exist_and_load(app):
    import audio
    for name in audio.SFX_NAMES:
        path = audio._find("sounds", name)
        assert path, f"missing sound effect: {name}"
        if audio._enabled:
            assert pygame.mixer.Sound(path).get_length() > 0.05, name
    for name in audio.MUSIC_TRACKS:
        path = audio._find("music", name)
        assert path, f"missing music track: {name}"
        if audio._enabled:
            pygame.mixer.music.load(path)
    print("ok  every sound effect and music track exists and loads")


def test_music_follows_the_scene(app):
    import audio
    from scenes.menu import MenuScene
    if not audio._enabled:
        print("--  (no audio device: music switching not tested)")
        return
    MenuScene(app)
    assert audio.current_track() == "menu"
    new_game(app, 1)
    assert audio.current_track() == "theme"
    MenuScene(app)
    assert audio.current_track() == "menu"
    print("ok  menu music in menus, gameplay music in levels")


def test_gameplay_sounds_are_triggered(app):
    import audio
    played = []
    original = audio.play_sfx
    audio.play_sfx = played.append
    try:
        press()
        game = new_game(app, 1)
        relic = game.relics[0]
        game.player.x, game.player.y = relic.x, relic.y
        game.update(DT)
        assert "pickup" in played
        guard = game.guards[0]
        guard.facing = 0
        game.player.x, game.player.y = guard.x + 90, guard.y
        for _ in range(60 * 10):
            game.update(DT)
            if isinstance(app.scene, CaughtScene):
                break
        for name in ("alert", "spotted", "caught"):
            assert name in played, (name, played)
        assert played.index("alert") < played.index("spotted") < played.index("caught")
    finally:
        audio.play_sfx = original
    print("ok  pickup, alert, spotted and caught sounds play at the right moments")


def test_fullscreen_scaling_and_mouse_mapping(app):
    press()
    app.fullscreen = False
    app._windowed_size = (1600, 900)                 # a 16:9 window: the 4:3 canvas gets side bars
    app._set_mode()
    app._layout()
    x, y, w, h = app._view
    assert (x, y, w, h) == (200, 0, 1200, 900), app._view
    assert app.to_canvas((200, 0)) == (0, 0)
    assert app.to_canvas((800, 450)) == (400, 300)
    assert app.to_canvas((1400, 900)) == (800, 600)
    app.scene.draw(app.screen)
    app.present()                                    # non-integer scale path
    app._windowed_size = (1600, 1200)                # exact 2x
    app._set_mode()
    app._layout()
    assert app._view == (0, 0, 1600, 1200)
    app.present()
    before = app.fullscreen
    app.toggle_fullscreen()
    assert app.fullscreen != before
    app.scene.draw(app.screen)
    app.present()
    app.toggle_fullscreen()
    assert app.fullscreen == before
    app._windowed_size = (800, 600)
    app._set_mode()
    app._layout()
    assert app._view == (0, 0, 800, 600)
    print("ok  fullscreen toggle, letterboxed scaling and mouse position mapping")


def test_window_resized_between_layout_and_present(app):
    """Regression test: the window changes size AFTER the layout was calculated
    (this crashed the .exe with 'subsurface rectangle outside surface area')."""
    press()
    app._windowed_size = (1600, 900)
    app.fullscreen = False
    app._set_mode()
    app._layout()                                          # layout for a big window ...
    pygame.display.set_mode((700, 500), pygame.RESIZABLE)  # ... then the window shrinks
    app.scene.draw(app.screen)
    app.present()                                          # must not raise
    assert app._view[0] + app._view[2] <= 700 and app._view[1] + app._view[3] <= 500
    for size in ((1920, 1080), (300, 200), (801, 601), (2000, 300), (100, 100)):    # many sizes in a row
        pygame.display.set_mode(size, pygame.RESIZABLE)
        app.present()
        x, y, w, h = app._view
        assert x >= 0 and y >= 0 and x + w <= size[0] and y + h <= size[1], (size, app._view)
    app._windowed_size = (800, 600)
    app._set_mode()
    app._layout()
    print("ok  resizing the window at any moment never crashes the game")


def test_settings_fullscreen_row(app):
    from scenes.settings import SettingsScene
    from scenes.menu import MenuScene
    sc = SettingsScene(app)
    app.change_scene(sc)
    sc.draw(app.screen)
    rects = sc.row_rects + [sc.fs_rect, sc.back_rect]
    for i, a in enumerate(rects):
        assert a.bottom <= 600 and a.top >= 0
        for b in rects[i + 1:]:
            assert not a.colliderect(b), "settings rows overlap"
    before = app.fullscreen
    sc.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": sc.fs_rect.center, "button": 1}))
    assert app.fullscreen != before
    sc.selected = 2
    sc.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN, "mod": 0}))
    assert app.fullscreen == before
    sc.selected = 2
    sc.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_DOWN, "mod": 0}))
    assert sc.selected == 3
    sc.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN, "mod": 0}))
    assert isinstance(app.scene, MenuScene)
    print("ok  settings screen has a working fullscreen option")


def test_fullscreen_setting_is_saved_and_loaded(app):
    path = "/tmp/test_save_fs.json"
    data = {"unlocked": 1, "stars": {}, "settings": {"music": 70, "sfx": 70, "fullscreen": True}}
    import json
    with open(path, "w") as f:
        json.dump(data, f)
    assert save_system.load(path)["settings"]["fullscreen"] is True
    with open(path, "w") as f:
        json.dump({"settings": {"fullscreen": "yes please"}}, f)           # bad value -> default
    assert save_system.load(path)["settings"]["fullscreen"] is False
    print("ok  fullscreen setting loads from the save file (bad values ignored)")


def test_how_to_play_fits_on_screen(app):
    from scenes.how_to_play import HowToPlayScene, LINES
    HowToPlayScene(app).draw(app.screen)
    last_text_bottom = 108 + 31 * len(LINES)
    assert last_text_bottom < 600 - 40 - 12, last_text_bottom               # clear of the footer text
    print("ok  how-to-play text fits above the footer")


def test_generated_endless_levels_are_valid(app):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "check_levels", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "check_levels.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for i in range(level_count() + 1, level_count() + 41):
        data = load_level(i)
        opened = set()
        while True:
            seen = mod.reachable(data, opened)
            new = {k for k, pos in data.keys if pos in seen} - opened
            if not new:
                break
            opened |= new
        assert all(d in opened for d, _ in data.doors), f"level {i}: a door can never be opened"
        assert data.exit in seen and all(r in seen for r in data.relics), f"level {i}: unreachable item"
    print("ok  40 generated endless levels are all solvable")



def test_selftest_passes(app):
    from main import selftest
    assert selftest() == 0, "selftest found missing levels or sounds"
    print("ok  selftest (used to verify the packaged .exe) passes")


if __name__ == "__main__":
    app = App()
    # Keep the tests from touching the real save file.
    app.save = {"unlocked": 5, "stars": {}, "settings": {"music": 70, "sfx": 70}}
    save_system.SAVE_PATH = "/tmp/test_save_main.json"
    import scenes.game
    scenes.game.save_system.save = lambda *a, **k: None
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(app)
    print("\nAll tests passed")
