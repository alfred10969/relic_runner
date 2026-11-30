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
