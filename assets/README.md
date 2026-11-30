# Assets

The game runs with NO asset files (it draws placeholder shapes and plays no sound).
Drop files here and the audio picks them up automatically:

- `sounds/<name>.wav` (or .ogg): `click`, `pickup`, `alert`, `spotted`, `caught`, `complete`, `door`, `hide`
- `music/theme.ogg` (or .mp3 / .wav): looping background music
- `images/`: reserved for sprites. To use them, change the `draw()` methods in
  `player.py`, `guards.py`, `objects.py` and `world.py` (only the drawing code changes).

Add every file you use to `../CREDITS.md`.
