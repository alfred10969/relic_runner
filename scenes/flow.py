"""Helpers that start levels safely, so a broken level file shows a message instead of crashing."""
from level_loader import load_level, LevelError


def start_level(app, index, show_intro=True):
    """Return the scene that starts the given level (intro card, game or error)."""
    try:
        data = load_level(index)
    except LevelError as exc:
        from scenes.error import ErrorScene
        return ErrorScene(app, str(exc))
    if show_intro and data.intro:
        from scenes.intro import IntroScene
        return IntroScene(app, data, index)
    from scenes.game import GameScene
    return GameScene(app, data, index)


def restart_level(app, index):
    return start_level(app, index, show_intro=False)
