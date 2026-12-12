"""Central configuration.

Tweak numbers here instead of hunting through the game code. Every value in the
"stealth tuning" section is a STARTING VALUE from the GDD: expect to adjust it
during playtesting.
"""
import os
import sys

# When the game is packaged into an .exe (PyInstaller), the levels and assets are unpacked
# next to the program, and the save file must go to the user's own folder (the program
# folder may be read-only, for example on a school computer or a locked flash drive).
FROZEN = getattr(sys, "frozen", False)
BASE_DIR = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
LEVEL_DIR = os.path.join(BASE_DIR, "levels")
ASSET_DIR = os.path.join(BASE_DIR, "assets")


def _save_path():
    if FROZEN:
        root = os.environ.get("APPDATA") or os.path.expanduser("~")        # Windows: %APPDATA%
        folder = os.path.join(root, "RelicRunner")
        try:
            os.makedirs(folder, exist_ok=True)
            return os.path.join(folder, "save.json")
        except OSError:
            pass
    return os.path.join(BASE_DIR, "save.json")


SAVE_PATH = _save_path()

TITLE = "Relic Runner"          # working title, see GDD section A1
TILE = 32                       # tile size in pixels
GRID_W, GRID_H = 25, 17         # maximum level size in tiles
MAP_W, MAP_H = GRID_W * TILE, GRID_H * TILE
HUD_H = 56
SCREEN_W, SCREEN_H = MAP_W, MAP_H + HUD_H   # 800 x 600
FPS = 60

# ---- Player -----------------------------------------------------------------
PLAYER_SIZE = 20                # collision box (px)
PLAYER_WALK_SPEED = 160         # px / second
PLAYER_SNEAK_SPEED = 80
INTERACT_RADIUS = TILE * 0.9    # how close you must be to a hiding spot

# ---- Stealth tuning (GDD sections C3, C4, E) ---------------------------------
SNEAK_ALERT_MULT = 0.4          # alert fills at 40% speed while sneaking
SNEAK_RANGE_MULT = 0.6          # guards only notice you within 60% of their range
ALERT_FILL_RATE = 0.8           # alert per second (before distance/sneak modifiers)
ALERT_DRAIN_RATE = 0.25         # alert per second when the player is not seen
LOSE_SIGHT_TIME = 2.0           # seconds without line of sight before a chase ends
SEARCH_LOOK_TIME = 3.0          # seconds a guard looks around at the last known spot
WAYPOINT_PAUSE = 0.6            # seconds a patroller pauses at each waypoint
CATCH_RADIUS = 20               # guard touches player within this distance = caught
PROXIMITY_SENSE = 28            # guards always notice you this close (if no wall between)
HIDE_CHECK_RADIUS = TILE * 0.9  # searching guard finds a hidden player this close to last known spot

# ---- Guards -----------------------------------------------------------------
GUARD_WALK_SPEED = 90
GUARD_CHASE_SPEED = 150         # NOTE: GDD E1 said "a bit faster than walking" (>160).
                                # Set slightly SLOWER so escaping a chase is possible
                                # without hiding. Raise it if the game feels too easy.
GUARD_TURN_SPEED = 360          # degrees / second
PATROLLER_RANGE = 160
PATROLLER_FOV = 90
SENTINEL_RANGE = 200
SENTINEL_FOV = 70
SENTINEL_TURN_SPEED = 90
SENTINEL_CHASE_SPEED = 110      # sentinels chase slower (GDD D3)

# ---- Colours (placeholder art; Dev 2 can replace drawing with sprites) -------
COLORS = {
    "bg": (28, 22, 16),
    "floor": (214, 190, 140), "floor_alt": (205, 180, 130), "floor_alt2": (221, 198, 152),
    "wall": (96, 72, 52), "wall_top": (146, 112, 80), "wall_dark": (58, 43, 32),
    "text": (245, 235, 210), "text_dim": (175, 160, 135),
    "panel": (46, 35, 26),
    "button": (88, 64, 44), "button_sel": (160, 116, 62), "button_off": (54, 46, 40),
    "player": (236, 196, 124), "hat": (122, 72, 42),
    "guard": (104, 128, 170), "sentinel": (150, 150, 160),
    "relic": (255, 210, 60), "bonus": (80, 220, 200), "key": (205, 140, 60),
    "door": (112, 82, 60), "exit_closed": (52, 42, 62), "exit_open": (255, 230, 120),
    "hide": (134, 92, 62),
    "alert_bg": (66, 46, 34),
    "star": (255, 215, 70), "star_empty": (116, 100, 74),
}
CONE_COLORS = {
    "patrol": (255, 240, 130, 70),
    "return": (255, 240, 130, 70),
    "suspicious": (255, 170, 40, 95),
    "search": (255, 140, 60, 85),
    "chase": (255, 60, 60, 105),
}
