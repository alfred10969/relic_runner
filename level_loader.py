import json
import math
import os
import random
from collections import deque

from config import LEVEL_DIR, GRID_W, GRID_H

CAMPAIGN_LEVELS = 5

ENDLESS_ADJECTIVES = (
    "Sunken", "Forgotten", "Shadow", "Obsidian", "Cursed",
    "Silent", "Gilded", "Labyrinth", "Crimson", "Eternal",
)
ENDLESS_PLACES = (
    "Sanctum", "Vault", "Catacombs", "Cloister", "Chamber",
    "Hall", "Reliquary", "Shrine", "Crypt", "Passage",
)


class LevelError(Exception):
    pass


class LevelData:
    pass


def level_path(index):
    return os.path.join(LEVEL_DIR, f"level{index}.json")


def level_count():
    n = 0
    while os.path.exists(level_path(n + 1)):
        n += 1
    return n


def _endless_name(index):
    i = index - CAMPAIGN_LEVELS - 1
    adj = ENDLESS_ADJECTIVES[i % len(ENDLESS_ADJECTIVES)]
    place = ENDLESS_PLACES[(i // len(ENDLESS_ADJECTIVES) + index) % len(ENDLESS_PLACES)]
    return f"The {adj} {place}"


def level_title(index):
    if index > CAMPAIGN_LEVELS and not os.path.exists(level_path(index)):
        return _endless_name(index)
    try:
        with open(level_path(index), encoding="utf-8") as f:
            return str(json.load(f).get("name", f"Level {index}"))
    except Exception:
        return f"Level {index}"


def _bfs_distances(grid, start, blocked=()):
    blocked_set = set(blocked)
    dist = {start: 0}
    queue = deque([start])
    h, w = len(grid), len(grid[0])
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) in dist or (nx, ny) in blocked_set:
                continue
            if 0 <= ny < h and 0 <= nx < w and grid[ny][nx] != "#":
                dist[(nx, ny)] = dist[(x, y)] + 1
                queue.append((nx, ny))
    return dist


def _generate_level(index):
    rng = random.Random(index * 7919 + 104729)
    depth = index - CAMPAIGN_LEVELS

    grid = [["." for _ in range(GRID_W)] for _ in range(GRID_H)]
    for x in range(GRID_W):
        grid[0][x] = "#"
        grid[GRID_H - 1][x] = "#"
    for y in range(GRID_H):
        grid[y][0] = "#"
        grid[y][GRID_W - 1] = "#"

    vx1 = rng.randint(7, 9)
    vx2 = rng.randint(15, 17)
    x_walls = [vx1, vx2]
    x_spans = [(1, vx1 - 1), (vx1 + 1, vx2 - 1), (vx2 + 1, GRID_W - 2)]

    if depth >= 2 and rng.random() < 0.7:
        hy1 = rng.randint(5, 6)
        hy2 = rng.randint(10, 11)
        y_walls = [hy1, hy2]
        y_spans = [(1, hy1 - 1), (hy1 + 1, hy2 - 1), (hy2 + 1, GRID_H - 2)]
    else:
        hy1 = rng.randint(7, 9)
        y_walls = [hy1]
        y_spans = [(1, hy1 - 1), (hy1 + 1, GRID_H - 2)]

    for wx in x_walls:
        for y in range(1, GRID_H - 1):
            grid[y][wx] = "#"
    for wy in y_walls:
        for x in range(1, GRID_W - 1):
            grid[wy][x] = "#"

    rows_n, cols_n = len(y_spans), len(x_spans)
    start_room = (0, rng.choice([0, rows_n - 1]))

    visited = {start_room}
    tree_edges = []
    adj = {(c, r): [] for c in range(cols_n) for r in range(rows_n)}
    frontier = [start_room]
    while frontier:
        cur = rng.choice(frontier)
        c, r = cur
        neighbors = [
            (nc, nr)
            for nc, nr in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1))
            if 0 <= nc < cols_n and 0 <= nr < rows_n and (nc, nr) not in visited
        ]
        if not neighbors:
            frontier.remove(cur)
            continue
        nxt = rng.choice(neighbors)
        visited.add(nxt)
        tree_edges.append((cur, nxt))
        adj[cur].append(nxt)
        adj[nxt].append(cur)
        frontier.append(nxt)

    num_doors = min(1 + depth // 4, 2)
    leaf_rooms = [rm for rm, nbs in adj.items() if len(nbs) == 1 and rm != start_room]
    rng.shuffle(leaf_rooms)
    vault_rooms = set(leaf_rooms[:num_doors])

    def open_doorway(r1, r2, width=1):
        (c1, y1), (c2, y2) = r1, r2
        if c1 != c2:
            wx = x_walls[min(c1, c2)]
            ya, yb = y_spans[y1]
            mid = rng.randint(ya, max(ya, yb - width + 1))
            for dy in range(width):
                grid[mid + dy][wx] = "."
            return (wx, mid)
        wy = y_walls[min(y1, y2)]
        xa, xb = x_spans[c1]
        mid = rng.randint(xa, max(xa, xb - width + 1))
        for dx in range(width):
            grid[wy][mid + dx] = "."
        return (mid, wy)

    door_positions = {}
    for r1, r2 in tree_edges:
        if r1 in vault_rooms or r2 in vault_rooms:
            vroom = r1 if r1 in vault_rooms else r2
            door_positions[vroom] = open_doorway(r1, r2, width=1)
        else:
            open_doorway(r1, r2, width=rng.choice([1, 2]))

    for c in range(cols_n):
        for r in range(rows_n):
            for nc, nr in ((c + 1, r), (c, r + 1)):
                if nc < cols_n and nr < rows_n:
                    r1, r2 = (c, r), (nc, nr)
                    if r2 not in adj[r1] and r1 not in vault_rooms and r2 not in vault_rooms:
                        if rng.random() < 0.75:
                            open_doorway(r1, r2, width=1)

    pillar_budget = min(4 + depth // 2, 10)
    for _ in range(pillar_budget * 3):
        if pillar_budget <= 0:
            break
        px = rng.randint(2, GRID_W - 3)
        py = rng.randint(2, GRID_H - 3)
        if grid[py][px] == "." and all(
            grid[py + dy][px + dx] == "."
            for dx in (-1, 0, 1)
            for dy in (-1, 0, 1)
        ):
            grid[py][px] = "#"
            pillar_budget -= 1

    def room_tiles(rm):
        c, r = rm
        xa, xb = x_spans[c]
        ya, yb = y_spans[r]
        return [(x, y) for y in range(ya, yb + 1) for x in range(xa, xb + 1) if grid[y][x] == "."]

    start = rng.choice(room_tiles(start_room))

    door_ids = "abc"
    raw_doors = []
    vault_tile_sets = {}
    for i, vroom in enumerate(sorted(vault_rooms)):
        did = door_ids[i]
        raw_doors.append((did, door_positions[vroom]))
        vault_tile_sets[did] = set(room_tiles(vroom))

    door_tiles = {pos for _, pos in raw_doors}
    open_dist = _bfs_distances(grid, start, blocked=door_tiles)
    full_dist = _bfs_distances(grid, start)

    exit_pos = max(open_dist.keys(), key=lambda p: open_dist[p])
    used = {start, exit_pos} | door_tiles

    keys, doors = [], []
    key_pool = [p for p in open_dist if p not in used and open_dist[p] >= 4]
    rng.shuffle(key_pool)
    for did, dpos in raw_doors:
        if key_pool:
            kpos = key_pool.pop()
            keys.append((did, kpos))
            doors.append((did, dpos))
            used.add(kpos)

    num_relics = min(5 + (depth - 1) // 3, 7)
    relics = []
    for did, _ in doors:
        vtiles = [p for p in vault_tile_sets[did] if p not in used and p in full_dist]
        if vtiles:
            rpos = rng.choice(vtiles)
            relics.append(rpos)
            used.add(rpos)

    relic_pool = [p for p in open_dist if p not in used and open_dist[p] >= 5]
    rng.shuffle(relic_pool)
    for p in relic_pool:
        if len(relics) >= num_relics:
            break
        if all(math.hypot(p[0] - r[0], p[1] - r[1]) >= 4 for r in relics):
            relics.append(p)
            used.add(p)
    for p in relic_pool:
        if len(relics) >= num_relics:
            break
        if p not in used:
            relics.append(p)
            used.add(p)

    num_bonuses = min(3 + depth // 5, 4)
    bonus_pool = [p for p in full_dist if p not in used and full_dist[p] >= 6]
    rng.shuffle(bonus_pool)
    bonuses = bonus_pool[:num_bonuses]
    used.update(bonuses)

    num_hides = max(2, 4 - depth // 6)
    hides = []
    hide_pool = [p for p in open_dist if p not in used and 4 <= open_dist[p] <= 18]
    rng.shuffle(hide_pool)
    for p in hide_pool:
        if len(hides) >= num_hides:
            break
        if all(math.hypot(p[0] - h[0], p[1] - h[1]) >= 4 for h in hides):
            hides.append(p)
            used.add(p)

    num_patrollers = min(3 + depth // 3, 5)
    num_sentinels = min(2 + (depth + 1) // 3, 4)

    guards = []
    safe_open = [
        p for p in open_dist
        if open_dist[p] >= 6 and math.hypot(p[0] - start[0], p[1] - start[1]) >= 6
    ]
    if len(safe_open) < 4:
        safe_open = [p for p in open_dist if open_dist[p] >= 4]

    used_guard_starts = set()
    for _ in range(num_patrollers):
        candidates = [p for p in safe_open if p not in used_guard_starts]
        if len(candidates) < 2:
            break
        wp0 = rng.choice(candidates)
        used_guard_starts.add(wp0)
        wps = [wp0]
        for _ in range(rng.choice([2, 3])):
            last = wps[-1]
            next_cands = [
                p for p in safe_open
                if p not in wps and 4 <= math.hypot(p[0] - last[0], p[1] - last[1]) <= 10
            ]
            if not next_cands:
                next_cands = [p for p in safe_open if p not in wps]
            if next_cands:
                wps.append(rng.choice(next_cands))
        if len(wps) >= 2:
            guards.append({"type": "patroller", "waypoints": [[x, y] for x, y in wps]})

    sentinel_cands = [p for p in safe_open if p not in used_guard_starts and p not in used]
    rng.shuffle(sentinel_cands)
    dir_angles = ((1, 0, 0), (0, 1, 90), (-1, 0, 180), (0, -1, 270))
    sentinel_count = 0
    for pos in sentinel_cands:
        if sentinel_count >= num_sentinels:
            break
        px, py = pos
        open_angles = [ang for dx, dy, ang in dir_angles if grid[py + dy][px + dx] == "."]
        if not open_angles:
            continue
        base = rng.choice(open_angles)
        angles = [base, (base + 45) % 360, (base - 45) % 360] if len(open_angles) == 1 else open_angles
        guards.append({"type": "sentinel", "pos": [px, py], "angles": angles, "dwell": 1.5})
        used_guard_starts.add(pos)
        sentinel_count += 1

    data = LevelData()
    data.index = index
    data.name = _endless_name(index)
    data.intro = f"Endless Depth {depth}. The wardens grow sharper with every floor—stay unseen and claim the relics."
    data.rows = ["".join(row) for row in grid]
    data.start = start
    data.exit = exit_pos
    data.relics = relics
    data.bonuses = bonuses
    data.hides = hides
    data.keys = keys
    data.doors = doors
    data.guards = guards
    return data


def load_level(index):
    path = level_path(index)
    if index > CAMPAIGN_LEVELS and not os.path.exists(path):
        return _generate_level(index)

    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        raise LevelError(f"Level file not found:\n{path}")
    except (OSError, ValueError) as exc:
        raise LevelError(f"Level {index} could not be read:\n{exc}")

    if not isinstance(raw, dict):
        raise LevelError(f"Level {index}: the file must contain a JSON object.")

    rows = raw.get("grid")
    if not (isinstance(rows, list) and rows and all(isinstance(r, str) for r in rows)):
        raise LevelError(f"Level {index}: 'grid' must be a list of text rows.")
    width = len(rows[0])
    if any(len(r) != width for r in rows):
        raise LevelError(f"Level {index}: all grid rows must have the same length.")
    if width > GRID_W or len(rows) > GRID_H:
        raise LevelError(f"Level {index}: grid is {width}x{len(rows)}, maximum is {GRID_W}x{GRID_H}.")

    data = LevelData()
    data.index = index
    data.name = str(raw.get("name", f"Level {index}"))
    data.intro = str(raw.get("intro", ""))
    data.start = data.exit = None
    data.relics, data.bonuses, data.hides = [], [], []
    data.keys, data.doors = [], []
    clean = []

    for y, row in enumerate(rows):
        out = []
        for x, ch in enumerate(row):
            pos = (x, y)
            if ch == "#":
                out.append("#")
                continue
            out.append(".")
            if ch == ".":
                continue
            if ch == "S":
                if data.start:
                    raise LevelError(f"Level {index}: more than one start 'S' (second at {x},{y}).")
                data.start = pos
            elif ch == "E":
                if data.exit:
                    raise LevelError(f"Level {index}: more than one exit 'E' (second at {x},{y}).")
                data.exit = pos
            elif ch == "R":
                data.relics.append(pos)
            elif ch == "$":
                data.bonuses.append(pos)
            elif ch == "H":
                data.hides.append(pos)
            elif ch in "abc":
                data.keys.append((ch, pos))
            elif ch in "ABC":
                data.doors.append((ch.lower(), pos))
            else:
                raise LevelError(f"Level {index}: unknown symbol '{ch}' at column {x}, row {y}.")
        clean.append("".join(out))
    data.rows = clean

    if not data.start:
        raise LevelError(f"Level {index}: no player start 'S'.")
    if not data.exit:
        raise LevelError(f"Level {index}: no exit 'E'.")
    if not data.relics:
        raise LevelError(f"Level {index}: at least one relic 'R' is required.")

    key_ids = {k for k, _ in data.keys}
    for door_id, pos in data.doors:
        if door_id not in key_ids:
            raise LevelError(f"Level {index}: door at {pos} has no matching key '{door_id}'.")

    data.guards = []
    for i, g in enumerate(raw.get("guards", [])):
        if not isinstance(g, dict) or g.get("type") not in ("patroller", "sentinel"):
            raise LevelError(f"Level {index}: guard #{i + 1} needs type 'patroller' or 'sentinel'.")
        if g["type"] == "patroller":
            pts = g.get("waypoints")
            if not (isinstance(pts, list) and len(pts) >= 2):
                raise LevelError(f"Level {index}: patroller #{i + 1} needs at least 2 waypoints.")
        else:
            pts = [g.get("pos")]
            if not g.get("angles"):
                g["angles"] = [0]
        for p in pts:
            if not (isinstance(p, (list, tuple)) and len(p) == 2):
                raise LevelError(f"Level {index}: guard #{i + 1} has a bad position {p}.")
            px, py = p
            if not (0 <= px < width and 0 <= py < len(rows)) or clean[py][px] == "#":
                raise LevelError(f"Level {index}: guard #{i + 1} position {p} is outside the map or inside a wall.")
        data.guards.append(g)
    return data