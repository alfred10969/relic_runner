"""Saves and loads progress (unlocked levels, stars, settings) as a small JSON file.

Never crashes: a missing or damaged file simply gives the default values.
"""
import json

from config import SAVE_PATH


def _defaults():
    return {"unlocked": 1, "stars": {}, "settings": {"music": 70, "sfx": 70, "fullscreen": False}}


def load(path=SAVE_PATH):
    data = _defaults()
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            if isinstance(raw.get("unlocked"), int) and raw["unlocked"] >= 1:
                data["unlocked"] = raw["unlocked"]
            if isinstance(raw.get("stars"), dict):
                for k, v in raw["stars"].items():
                    if isinstance(v, int) and 0 <= v <= 3:
                        data["stars"][str(k)] = v
            if isinstance(raw.get("settings"), dict):
                for k in ("music", "sfx"):
                    v = raw["settings"].get(k)
                    if isinstance(v, int) and 0 <= v <= 100:
                        data["settings"][k] = v
                if isinstance(raw["settings"].get("fullscreen"), bool):
                    data["settings"]["fullscreen"] = raw["settings"]["fullscreen"]
    except (OSError, ValueError):
        pass
    return data


def save(data, path=SAVE_PATH):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass


def is_unlocked(data, level):
    return level <= data["unlocked"]


def get_stars(data, level):
    return data["stars"].get(str(level), 0)


def record_completion(data, level, stars, total_levels):
    """Keep the best star count and unlock the next level, then write the file."""
    data["stars"][str(level)] = max(stars, get_stars(data, level))
    data["unlocked"] = max(data["unlocked"], min(level + 1, total_levels))
    save(data)
