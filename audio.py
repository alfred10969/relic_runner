"""Tiny audio helper. Safe to use even when no sound files or no sound device exist.

Drop files into assets/sounds/<name>.wav (or .ogg) and assets/music/theme.ogg (or .mp3/.wav).
Sound names used by the game: click, pickup, alert, spotted, caught, complete, door, hide.
"""
import os

import pygame

from config import ASSET_DIR

_enabled = False
_sounds = {}
_music_started = False
_music_vol = 0.7
_sfx_vol = 0.7


def init():
    global _enabled
    try:
        pygame.mixer.init()
        _enabled = True
    except pygame.error:
        _enabled = False


def _find(folder, name):
    for ext in (".wav", ".ogg", ".mp3"):
        path = os.path.join(ASSET_DIR, folder, name + ext)
        if os.path.exists(path):
            return path
    return None


def set_volumes(music_percent, sfx_percent):
    global _music_vol, _sfx_vol
    _music_vol = music_percent / 100
    _sfx_vol = sfx_percent / 100
    if _enabled:
        pygame.mixer.music.set_volume(_music_vol)


def play_sfx(name):
    if not _enabled:
        return
    if name not in _sounds:
        path = _find("sounds", name)
        try:
            _sounds[name] = pygame.mixer.Sound(path) if path else None
        except pygame.error:
            _sounds[name] = None
    sound = _sounds[name]
    if sound:
        sound.set_volume(_sfx_vol)
        sound.play()


def play_music():
    global _music_started
    if not _enabled or _music_started:
        return
    path = _find("music", "theme")
    if path:
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(_music_vol)
            pygame.mixer.music.play(-1)
            _music_started = True
        except pygame.error:
            pass
