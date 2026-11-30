"""Checks every level file: valid format, and everything reachable.

Run from the project folder:   python tools/check_levels.py
Use it every time you add or edit a level.
"""
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from level_loader import level_count, load_level, LevelError


def reachable(data, open_doors):
    """Tiles the player can reach from the start. Doors in open_doors are passable."""
    blocked = {pos for door_id, pos in data.doors if door_id not in open_doors}
    seen = {data.start}
    queue = deque([data.start])
    while queue:
        x, y = queue.popleft()
        for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            nx, ny = nxt
            if nxt in seen or nxt in blocked:
                continue
            if 0 <= ny < len(data.rows) and 0 <= nx < len(data.rows[0]) and data.rows[ny][nx] != "#":
                seen.add(nxt)
                queue.append(nxt)
    return seen


def check(index):
    data = load_level(index)
    problems = []
    # Open doors one at a time as their keys become reachable.
    opened = set()
    while True:
        seen = reachable(data, opened)
        new = {k for k, pos in data.keys if pos in seen} - opened
        if not new:
            break
        opened |= new
    for door_id, pos in data.doors:
        if door_id not in opened:
            problems.append(f"key '{door_id}' can never be reached, so door at {pos} stays locked")
    for label, tiles in (("relic", data.relics), ("bonus item", data.bonuses), ("hiding spot", data.hides),
                         ("exit", [data.exit])):
        for t in tiles:
            if t not in seen:
                problems.append(f"{label} at {t} is unreachable")
    for n, g in enumerate(data.guards, 1):
        pts = g["waypoints"] if g["type"] == "patroller" else [g["pos"]]
        for p in pts:
            if tuple(p) not in seen:
                problems.append(f"guard #{n} waypoint {p} is not reachable from the player start")
    summary = (f"Level {index} '{data.name}': {len(data.relics)} relics, {len(data.bonuses)} bonus, "
               f"{len(data.guards)} guards, {len(data.hides)} hiding spots, {len(data.doors)} doors")
    return summary, problems


if __name__ == "__main__":
    failed = False
    total = level_count()
    if total == 0:
        print("No level files found in levels/")
        sys.exit(1)
    for i in range(1, total + 1):
        try:
            summary, problems = check(i)
        except LevelError as exc:
            print(f"Level {i}: FORMAT ERROR - {exc}")
            failed = True
            continue
        print(summary)
        for p in problems:
            print("   PROBLEM:", p)
            failed = True
    print("\nAll levels OK" if not failed else "\nSome levels have problems")
    sys.exit(1 if failed else 0)
