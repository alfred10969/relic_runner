import math
import pygame
from config import *
from world import World

PATROL, SUSPICIOUS, CHASE, SEARCH, RETURN = "patrol", "suspicious", "chase", "search", "return"


def angle_diff(target, current):
    return (target - current + 180) % 360 - 180


class Guard:
    def __init__(self, kind, tile, waypoints=None, angles=None, dwell=1.5, facing=0.0, level=1):
        self.kind = kind
        self.x, self.y = World.tile_center(*tile)
        self.home = (self.x, self.y)
        self.facing = float(facing) % 360
        self.state = PATROL
        self.alert = 0.0
        self.last_seen = None
        self.sees_player = False
        self.lose_timer = 0.0
        self.search_timer = 0.0
        self.arrived_at_search = False
        self.pause_timer = 0.0
        self.path = []
        self.path_goal = None

        step = max(0, level - 1)
        ramp = 1.0 - (0.90 ** step)

        self.walk_speed = GUARD_WALK_SPEED + 45.0 * ramp
        self.alert_mult = 1.0 + 0.75 * ramp
        self.waypoint_pause = max(0.2, WAYPOINT_PAUSE - 0.35 * ramp)
        self.turn_speed = GUARD_TURN_SPEED * (1.0 + 0.45 * ramp)

        if kind == "sentinel":
            self.vision_range = SENTINEL_RANGE + 55.0 * ramp
            self.fov = SENTINEL_FOV + 24.0 * ramp
            self.chase_speed = SENTINEL_CHASE_SPEED + 25.0 * ramp
            self.sentinel_turn_speed = SENTINEL_TURN_SPEED * (1.0 + 0.45 * ramp)
            self.angles = list(angles) if angles else [facing]
            self.angle_index = 0
            self.dwell = max(0.65, dwell * (1.0 - 0.45 * ramp))
            self.dwell_timer = 0.0
            self.waypoints = []
        else:
            self.vision_range = PATROLLER_RANGE + 55.0 * ramp
            self.fov = PATROLLER_FOV + 24.0 * ramp
            self.chase_speed = GUARD_CHASE_SPEED + 8.0 * ramp
            self.waypoints = [World.tile_center(*w) for w in waypoints]
            self.wp_index = 1 % len(self.waypoints)

    @classmethod
    def from_def(cls, d, level=1):
        if d["type"] == "sentinel":
            angles = d.get("angles", [0])
            return cls("sentinel", tuple(d["pos"]), angles=angles, dwell=d.get("dwell", 1.5), facing=angles[0], level=level)
        wps = [tuple(w) for w in d["waypoints"]]
        return cls("patroller", wps[0], waypoints=wps, level=level)

    def effective_range(self, player):
        return self.vision_range * (SNEAK_RANGE_MULT if player.sneaking else 1.0)

    def can_see(self, player, world):
        if player.hidden:
            return False
        dx, dy = player.cx - self.x, player.cy - self.y
        dist = math.hypot(dx, dy)
        if dist > max(self.effective_range(player), PROXIMITY_SENSE):
            return False
        if dist > PROXIMITY_SENSE:
            bearing = math.degrees(math.atan2(dy, dx))
            if abs(angle_diff(bearing, self.facing)) > self.fov / 2:
                return False
        return world.line_of_sight((self.x, self.y), (player.cx, player.cy))

    def update(self, dt, player, world):
        events = []
        self.sees_player = self.can_see(player, world)

        if self.sees_player:
            self.last_seen = (player.cx, player.cy)
            dist = math.hypot(player.cx - self.x, player.cy - self.y)
            closeness = max(0.0, 1.0 - dist / max(1.0, self.effective_range(player)))
            rate = ALERT_FILL_RATE * self.alert_mult * (0.6 + 0.9 * closeness)
            if player.sneaking:
                rate *= SNEAK_ALERT_MULT
            self.alert = min(1.0, self.alert + rate * dt)
        elif self.state != CHASE:
            self.alert = max(0.0, self.alert - ALERT_DRAIN_RATE * dt)

        if self.state == PATROL:
            self._do_patrol(dt, world)
            if self.sees_player:
                self._enter(SUSPICIOUS, events)
        elif self.state == SUSPICIOUS:
            self._turn_toward(self._bearing_to(self.last_seen), dt)
            if self.alert >= 1.0:
                self._enter(CHASE, events)
            elif not self.sees_player and self.alert <= 0.0:
                self._enter(PATROL, events)
        elif self.state == CHASE:
            self._do_chase(dt, player, world, events)
        elif self.state == SEARCH:
            self._do_search(dt, player, world, events)
        elif self.state == RETURN:
            self._do_return(dt, world, events)
        return events

    def _enter(self, new_state, events):
        previous = self.state
        self.state = new_state
        self.path, self.path_goal = [], None
        if new_state == CHASE:
            self.lose_timer = 0.0
            self.alert = 1.0
            events.append("chase_start")
        elif new_state == SEARCH:
            self.search_timer = 0.0
            self.arrived_at_search = False
        elif new_state == SUSPICIOUS and previous in (PATROL, RETURN):
            events.append("alert_start")

    def _do_patrol(self, dt, world):
        if self.kind == "sentinel":
            self._sentinel_sweep(dt)
            return
        if self.pause_timer > 0:
            self.pause_timer -= dt
            return
        if self._move_toward(self.waypoints[self.wp_index], self.walk_speed, dt, world):
            self.wp_index = (self.wp_index + 1) % len(self.waypoints)
            self.pause_timer = self.waypoint_pause

    def _sentinel_sweep(self, dt):
        target = self.angles[self.angle_index]
        diff = angle_diff(target, self.facing)
        step = self.sentinel_turn_speed * dt
        if abs(diff) <= step:
            self.facing = target % 360
            self.dwell_timer += dt
            if self.dwell_timer >= self.dwell:
                self.dwell_timer = 0.0
                self.angle_index = (self.angle_index + 1) % len(self.angles)
        else:
            self.facing = (self.facing + math.copysign(step, diff)) % 360

    def _do_chase(self, dt, player, world, events):
        self.alert = 1.0
        if self.sees_player:
            self.lose_timer = 0.0
            target = (player.cx, player.cy)
        else:
            self.lose_timer += dt
            target = self.last_seen
        self._move_toward(target, self.chase_speed, dt, world)
        if not player.hidden and math.hypot(player.cx - self.x, player.cy - self.y) <= CATCH_RADIUS:
            events.append("caught")
        if self.lose_timer >= LOSE_SIGHT_TIME:
            self._enter(SEARCH, events)

    def _do_search(self, dt, player, world, events):
        if self.sees_player:
            self._enter(CHASE, events)
            return
        if not self.arrived_at_search:
            if self._move_toward(self.last_seen, self.walk_speed * 1.2, dt, world):
                self.arrived_at_search = True
                spot = player.hide_spot
                if player.hidden and spot and math.hypot(spot.center[0] - self.last_seen[0], spot.center[1] - self.last_seen[1]) <= HIDE_CHECK_RADIUS:
                    player.hidden = False
                    player.hide_spot = None
                    self.last_seen = (player.cx, player.cy)
                    self._enter(CHASE, events)
                    events.append("found")
        else:
            self.search_timer += dt
            self.facing = (self.facing + 100 * dt) % 360
            if self.search_timer >= SEARCH_LOOK_TIME:
                self._enter(RETURN, events)

    def _do_return(self, dt, world, events):
        if self.sees_player:
            self._enter(SUSPICIOUS, events)
            return
        target = self.home if self.kind == "sentinel" else self.waypoints[self.wp_index]
        if self._move_toward(target, self.walk_speed, dt, world):
            self._enter(PATROL, events)

    def _bearing_to(self, pos):
        if pos is None:
            return self.facing
        return math.degrees(math.atan2(pos[1] - self.y, pos[0] - self.x))

    def _turn_toward(self, angle, dt):
        diff = angle_diff(angle, self.facing)
        step = self.turn_speed * dt
        self.facing = angle % 360 if abs(diff) <= step else (self.facing + math.copysign(step, diff)) % 360

    def _move_toward(self, target, speed, dt, world):
        if target is None:
            return True
        tx, ty = target
        if math.hypot(tx - self.x, ty - self.y) < 3:
            return True
        my_tile = world.pos_to_tile(self.x, self.y)
        goal_tile = world.pos_to_tile(tx, ty)
        if my_tile == goal_tile:
            wx, wy = tx, ty
        else:
            if self.path_goal != goal_tile or not self.path:
                self.path = world.find_path(my_tile, goal_tile) or []
                self.path_goal = goal_tile
            while self.path and math.hypot(self.path[0][0] - self.x, self.path[0][1] - self.y) < 2:
                self.path.pop(0)
            if not self.path:
                return False
            wx, wy = self.path[0]
        dx, dy = wx - self.x, wy - self.y
        d = math.hypot(dx, dy)
        if d > 0:
            step = min(speed * dt, d)
            self.x += dx / d * step
            self.y += dy / d * step
            self._turn_toward(math.degrees(math.atan2(dy, dx)), dt)
        return False

    def cone_polygon(self, world, rays=18):
        pts = [(self.x, self.y)]
        for i in range(rays + 1):
            a = math.radians(self.facing - self.fov / 2 + self.fov * i / rays)
            pts.append(world.cast_ray(self.x, self.y, a, self.vision_range))
        return pts

    def cone_color(self):
        return CONE_COLORS[self.state]

    def draw(self, surface, font):
        cx, cy = int(self.x), int(self.y)
        color = COLORS["sentinel"] if self.kind == "sentinel" else COLORS["guard"]
        if self.kind == "sentinel":
            pygame.draw.rect(surface, color, (cx - 12, cy - 12, 24, 24), border_radius=4)
            pygame.draw.rect(surface, COLORS["wall_dark"], (cx - 12, cy - 12, 24, 24), 2, border_radius=4)
        else:
            pygame.draw.circle(surface, color, (cx, cy), 12)
            pygame.draw.circle(surface, COLORS["wall_dark"], (cx, cy), 12, 2)
        a = math.radians(self.facing)
        pygame.draw.line(surface, (255, 255, 255), (cx, cy), (cx + math.cos(a) * 14, cy + math.sin(a) * 14), 3)
        if self.alert > 0.02:
            pygame.draw.rect(surface, COLORS["alert_bg"], (cx - 14, cy - 24, 28, 4))
            pygame.draw.rect(surface, (255, 90, 60) if self.alert > 0.7 else (255, 200, 60), (cx - 14, cy - 24, int(28 * self.alert), 4))
        icon = "!" if self.state == CHASE else "?" if self.state in (SUSPICIOUS, SEARCH) else ""
        if icon:
            img = font.render(icon, True, (255, 255, 255))
            surface.blit(img, img.get_rect(center=(cx, cy - 34)))