# Relic Runner (working title)

A 2D top-down stealth maze game made with Python and Pygame. You are a treasure thief
sneaking through ancient temples: avoid the wardens, collect the relics, escape.
This code implements the Game Design Document (GDD).

## Run it

```
pip install -r requirements.txt
python main.py
```

Needs Python 3.9+ and Pygame 2.5+.

## Controls

| Key | Action |
|---|---|
| WASD / arrows | Move |
| Hold SHIFT | Sneak (slower, harder to notice) |
| E | Hide / leave a hiding spot (next to an urn or alcove) |
| ESC | Pause |

## Project layout and ownership (GDD section L2)

| File | What it does | Owner |
|---|---|---|
| `main.py` | Window, main loop, scene switching | Shared (change rarely) |
| `config.py` | ALL tunable numbers and colours | Shared (announce changes) |
| `player.py` | Movement, sneaking, collisions | Dev 1 |
| `guards.py` | Guard AI: Patrol, Suspicious, Chase, Search, Return; patroller and sentinel | Dev 1 |
| `world.py` | Tile map, collision, line of sight, path finding | Dev 1 |
| `objects.py` | Relics, bonus items, keys, doors, hiding spots, exit | Dev 1 |
| `level_loader.py` | Reads and validates level files | Dev 1 |
| `scenes/game.py` | The gameplay scene that ties everything together | Dev 1 |
| `scenes/` (the rest) | Menu, level select, how to play, settings, pause, caught, complete, intro, error | Dev 2 |
| `hud.py`, `ui.py` | HUD, buttons, text helpers | Dev 2 |
| `save_system.py` | Progress and settings file | Dev 2 |
| `audio.py`, `assets/` | Sound, music and art integration | Dev 2 |
| `levels/` | One JSON file per level | Shared |
| `tools/check_levels.py`, `tests/smoke_test.py` | Level validator and automatic tests | Shared |

### How screens talk to the game (the "interface agreement")

- Dev 1's `GameScene` decides when a level is **won** or **lost** and switches to
  `LevelCompleteScene(app, index, stats, snapshot)` or `CaughtScene(app, index, snapshot)`.
- `stats` is a dict: `stars`, `time`, `chased`, `bonus_found`, `bonus_total`.
- Dev 2's screens start levels only through `scenes/flow.py` (`start_level`, `restart_level`),
  which also catches broken level files.
- Progress is saved only through `save_system.record_completion(...)`.

## The stealth rules in the code

- **Detection** (`Guard.can_see`): in range AND inside the field of view AND clear line of sight.
- **Alert meter** (per guard, the HUD shows the highest): fills faster when you are close,
  and at 40% speed while sneaking. Drains when unseen.
- **Sneaking**: 50% speed, 40% alert speed, only 60% of the detection range.
- **Guard states**: Patrol -> Suspicious -> Chase -> Search -> Return -> Patrol.
  Losing sight for 2 seconds ends a chase. Touching a chasing guard = caught.
- **Hiding**: cannot hide while a chasing guard sees you. A searching guard only checks a
  hiding spot that is at the exact spot where it last saw you.
- **Sentinels** rotate on a timer and chase more slowly.
- **Stars**: 1 = finish, +1 = all bonus items, +1 = never chased.

All numbers (speeds, ranges, timers) are in `config.py`.

## Level file format (`levels/levelN.json`)

Each level is a JSON file. Add `level6.json` and the game finds it automatically.

```
name    : shown on the level select and intro card
intro   : two or three lines of story text
grid    : list of text rows (max 25 columns x 17 rows), all the same length
guards  : list of guards (see below)
```

Grid symbols:

| Symbol | Meaning |
|---|---|
| `#` | wall |
| `.` | floor |
| `S` | player start (exactly one) |
| `E` | exit (exactly one) |
| `R` | relic (at least one) |
| `$` | bonus item |
| `H` | hiding spot |
| `a` `b` `c` | keys |
| `A` `B` `C` | locked doors (`A` is opened by `a`, and so on) |

Guards use tile coordinates `[column, row]` (counting from 0, top-left):

- Patroller: `{"type": "patroller", "waypoints": [[x, y], [x, y], ...]}` (at least 2).
  It starts on the first waypoint. Waypoints do not need a straight line between them; guards find their way.
- Sentinel: `{"type": "sentinel", "pos": [x, y], "angles": [180, 135, 225], "dwell": 1.5}`.
  Angles are degrees: 0 = east, 90 = south, 180 = west, 270 = north.

**After editing a level, run `python tools/check_levels.py`.** It reports format errors and
anything unreachable (relics, exit, doors without reachable keys, bad waypoints).

## Testing

```
python tests/smoke_test.py       # automatic checks of the stealth rules and every level
python tools/check_levels.py     # level validator
```

The tests run without opening a window. Run both before opening a pull request.

## Git workflow (GDD section L5)

1. `main` always runs. Never commit directly to it.
2. Branch from an up-to-date `main`: `feature/guard-states`, `feature/hud`, `fix/wall-collision`, `art/player-sprites`.
3. Commit small and often, with clear messages (`Add Search state to guard AI`).
4. Before a pull request: pull the latest `main` into your branch, run the game and the tests.
5. Open a pull request; your partner reviews and runs it, then approves.
6. Merge, delete the branch, and both pull the new `main`.
7. Tag each milestone (for example `v0.1-M1`).

## Status against the GDD

Implemented (Must and Should): movement, sneak tradeoff, vision cones with line of sight,
alert meter, all five guard states, patroller and sentinel, relics, bonus items, keys and doors,
hiding spots, five levels, stars, save file, level select, intro cards, how to play, settings,
pause, caught and complete screens, level files with validation, sound hooks.

Not implemented yet: pixel art and animations (placeholder shapes are used), sound and music
files (hooks are ready, see `assets/README.md`), spike traps, hunter guard, unlockable skins.
Those are Should and Could items for the next milestones.
