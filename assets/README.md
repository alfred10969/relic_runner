# Assets

Everything here is optional: the game runs without these files (it just stays silent).

- `sounds/<name>.wav` (or .ogg / .mp3): `click`, `pickup`, `alert`, `spotted`, `caught`, `complete`, `door`, `hide`
- `music/<name>.ogg` (or .wav / .mp3): `menu` (menus), `theme` (during a level)
- `images/`: reserved for sprites. To use them, change the `draw()` methods in
  `player.py`, `guards.py`, `objects.py` and `world.py` (only the drawing code changes).

The current sounds and music were created by `../tools/generate_audio.py`.
Replace any file with your own of the same name. Add every file you use to `../CREDITS.md`.
