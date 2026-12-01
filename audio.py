import os
import pygame
from config import ASSET_DIR

SFX_NAMES = ("click", "pickup", "alert", "spotted", "caught", "complete", "door", "hide")
MUSIC_TRACKS = ("menu", "theme")

MUSIC_GAIN = 0.55

_enabled = False
_sounds = {}
_current_track = None
_music_vol = 0.7
_sfx_vol = 0.7


def pre_init():

    try:
        pygame.mixer.pre_init(44100, -16, 2, 512)
    except pygame.error:
        pass


def init():
    global _enabled
    try:
        pygame.mixer.init()
        pygame.mixer.set_num_channels(16)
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
        pygame.mixer.music.set_volume(_music_vol * MUSIC_GAIN)


def play_sfx(name):
    if not _enabled or _sfx_vol <= 0:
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


def play_music(name="theme"):
   
    global _current_track
    if not _enabled or _current_track == name:
        return
    path = _find("music", name)
    if not path:
        return
    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(_music_vol * MUSIC_GAIN)
        pygame.mixer.music.play(-1, fade_ms=700)
        _current_track = name
    except pygame.error:
        pass


def current_track():
    return _current_track
