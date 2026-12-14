"""Gameplay rules of a level: exit, tokens, spike traps and lives.

This file only decides WHAT happens (where things are, when you get hurt,
when you win). It never draws anything: drawing is done by disegno_oggetti.py.

All the data of a level is kept in ONE dictionary, created by create_level():

    level = {
        "index":       0, 1 or 2 (which level: I, II, III)
        "tile":        size of a cell in pixels
        "difficulty":  the row of DIFFICULTY used by this level
        "lives":       lives left
        "collected":   how many tokens Dante has picked up
        "time":        seconds since the level started
        "invulnerable": seconds left without damage after a hit
        "red_flash":   seconds left of the red flash after a hit
        "exit":        (x, y) cell of the exit
        "tokens":      list of tokens  -> {"cell": (x, y), "taken": False, "phase": ...}
        "traps":       list of spikes  -> {"cell": (x, y), "phase": ...}
        "player_pos":  (x, y) center of Dante in pixels
    }

How main.py uses it:
    level = gameplay.create_level(grid, level_index, TILE)   # new maze
    result = gameplay.update(level, player, 1 / FPS)        # every frame
    # result is None, "exit" (level won) or "dead" (level lost)
"""
import random

import pygame


# ------------------------------------------------------------------ SETTINGS

# One row for each level (I, II, III).
#   traps:   how many spike traps
#   cycle:   every how many seconds the spikes come out
#   up_time: for how many seconds the spikes stay out
#   lives:   lives at the start
#   lighting: how dark the maze is. These keys are in Italian because
#             grafica_livello.py reads them with these exact names.
DIFFICULTY = [
    {"traps": 4, "cycle": 3.0, "up_time": 0.9, "lives": 3,
     "lighting": {"ambiente": (92, 80, 98), "luce": 210, "torce": 12}},
    {"traps": 9, "cycle": 2.4, "up_time": 1.0, "lives": 3,
     "lighting": {"ambiente": (64, 56, 72), "luce": 190, "torce": 8}},
    {"traps": 14, "cycle": 2.0, "up_time": 0.9, "lives": 3,
     "lighting": {"ambiente": (40, 35, 48), "luce": 170, "torce": 5}},
]

TOKEN_COUNT = 3          # tokens hidden in every level
WARNING_TIME = 0.45      # seconds the spikes shake before coming out
INVULNERABLE_TIME = 1.3  # seconds without damage after a hit
RED_FLASH_TIME = 0.35    # seconds of red screen after a hit

START = (1, 1)           # Dante always starts in this cell

# The 4 cells next to a cell: right, left, down, up
NEIGHBOR_STEPS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


# ------------------------------------------------------------------ CELLS

def cell_rect(cell, margin, tile):
    """Rect of a cell in pixels, made smaller by `margin` pixels on each side.

    A margin makes collisions fairer: Dante has to really step on the
    cell, not just touch its border.
    """
    x = cell[0] * tile + margin
    y = cell[1] * tile + margin
    size = tile - 2 * margin
    return pygame.Rect(x, y, size, size)


def cell_center(cell, tile):
    """Center of a cell in pixels."""
    return (cell[0] * tile + tile // 2, cell[1] * tile + tile // 2)


def is_free(grid, cell):
    """True if the cell is inside the maze and is floor (0), not wall."""
    x, y = cell
    inside = 0 <= x < len(grid[0]) and 0 <= y < len(grid)
    return inside and grid[y][x] == 0


def free_neighbors(grid, cell):
    """List of the floor cells next to `cell` (at most 4)."""
    neighbors = []
    for step_x, step_y in NEIGHBOR_STEPS:
        neighbor = (cell[0] + step_x, cell[1] + step_y)
        if is_free(grid, neighbor):
            neighbors.append(neighbor)
    return neighbors


def is_straight_corridor(grid, cell):
    """True if the cell is a straight piece of corridor (no turns, no crossings).

    A straight corridor has exactly 2 free neighbors, on the same row
    (left and right) or on the same column (up and down).
    """
    neighbors = free_neighbors(grid, cell)
    if len(neighbors) != 2:
        return False
    same_column = neighbors[0][0] == neighbors[1][0]
    same_row = neighbors[0][1] == neighbors[1][1]
    return same_column or same_row


def manhattan(a, b):
    """Distance between two cells counting only horizontal and vertical moves."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ------------------------------------------------------------------ BFS

def distances_from(grid, start):
    """BFS: how many steps you need to reach every floor cell from `start`.

    Returns a dictionary {cell: steps}, for example {(1, 1): 0, (2, 1): 1, ...}.

    How it works: like a wave that spreads from the start, one step at a time.
    - `queue` is the list of cells still to visit, in the order we found them.
    - `index` points to the next cell of `queue` to visit.
    - Every time we visit a cell, we look at its free neighbors: the ones we
      have never seen get "steps of this cell + 1" and go at the end of the queue.
    Because cells are visited in the order they were found, all the cells
    at 1 step are visited before the ones at 2 steps, and so on:
    so the first number we write for a cell is always the shortest path.
    """
    steps = {start: 0}
    queue = [start]
    index = 0
    while index < len(queue):
        cell = queue[index]
        index += 1
        for neighbor in free_neighbors(grid, cell):
            if neighbor not in steps:          # never seen before
                steps[neighbor] = steps[cell] + 1
                queue.append(neighbor)
    return steps


def farthest_cell(steps):
    """The cell with the highest number of steps (the farthest from the start)."""
    best_cell = None
    best_steps = -1
    for cell in steps:
        if steps[cell] > best_steps:
            best_cell = cell
            best_steps = steps[cell]
    return best_cell


# ------------------------------------------------------------------ PLACING THINGS

def is_far_from_all(cell, others, min_distance):
    """True if `cell` is at least `min_distance` away from every cell in `others`."""
    for other in others:
        if manhattan(cell, other) < min_distance:
            return False
    return True


def pick_far_apart(candidates, how_many, min_distance, avoid):
    """Takes up to `how_many` cells from `candidates`, keeping them far apart.

    A candidate is taken only if it is far enough from the cells already
    taken AND from the cells in `avoid`.
    """
    chosen = []
    for cell in candidates:
        if len(chosen) < how_many and is_far_from_all(cell, chosen + avoid, min_distance):
            chosen.append(cell)
    return chosen


def place_tokens(grid, steps, exit_cell):
    """Chooses the cells of the tokens: dead ends first, then any other cell."""
    dead_ends = []
    others = []
    for cell in steps:
        far_enough = steps[cell] >= 5 and cell != START and cell != exit_cell
        if far_enough:
            if len(free_neighbors(grid, cell)) == 1:   # 1 way out = dead end
                dead_ends.append(cell)
            else:
                others.append(cell)
    random.shuffle(dead_ends)
    random.shuffle(others)
    candidates = dead_ends + others   # dead ends are tried first

    # Try to keep tokens 7 cells apart; if there is no room, try 5, then 3, then 1.
    min_distance = 7
    chosen = pick_far_apart(candidates, TOKEN_COUNT, min_distance, [exit_cell, START])
    while len(chosen) < TOKEN_COUNT and min_distance > 1:
        min_distance -= 2
        chosen = pick_far_apart(candidates, TOKEN_COUNT, min_distance, [exit_cell, START])

    tokens = []
    for cell in chosen:
        # "phase" only makes every coin bounce at a different moment (graphics)
        tokens.append({"cell": cell, "taken": False, "phase": random.uniform(0, 6.28)})
    return tokens


def place_traps(grid, steps, tokens, exit_cell, how_many):
    """Chooses the cells of the spikes: straight corridors, far from start, tokens and exit."""
    token_cells = []
    for token in tokens:
        token_cells.append(token["cell"])

    candidates = []
    for cell in steps:
        if (steps[cell] >= 4 and is_straight_corridor(grid, cell)
                and is_far_from_all(cell, token_cells + [exit_cell], 2)):
            candidates.append(cell)
    random.shuffle(candidates)
    chosen = pick_far_apart(candidates, how_many, 3, [])

    traps = []
    for cell in chosen:
        # "phase" shifts the timing, so the spikes don't all come out together
        traps.append({"cell": cell, "phase": random.uniform(0, 4)})
    return traps


def create_level(grid, index, tile):
    """Creates the dictionary with all the data of a new level (see the top of the file)."""
    difficulty = DIFFICULTY[index]
    steps = distances_from(grid, START)
    exit_cell = farthest_cell(steps)
    tokens = place_tokens(grid, steps, exit_cell)
    traps = place_traps(grid, steps, tokens, exit_cell, difficulty["traps"])
    return {
        "index": index,
        "tile": tile,
        "difficulty": difficulty,
        "lives": difficulty["lives"],
        "collected": 0,
        "time": 0.0,
        "invulnerable": 0.0,
        "red_flash": 0.0,
        "exit": exit_cell,
        "tokens": tokens,
        "traps": traps,
        "player_pos": cell_center(START, tile),
    }


# ------------------------------------------------------------------ SPIKES

def trap_state(level, trap):
    """Where a spike trap is in its cycle. Returns two values: (state, progress).

    state:    "down"    -> spikes hidden, safe
              "warning" -> spikes shaking, about to come out
              "up"      -> spikes out, DANGER
    progress: from 0.0 (state just started) to 1.0 (state about to end)

    The cycle repeats forever. `%` (remainder of the division) turns the
    ever-growing time into "how many seconds since the cycle restarted":
    with a 3 second cycle, 7.5 % 3 = 1.5 -> 1.5 seconds into the cycle.

        0 ........ warning_start ...... up_start ...... cycle
        |   down        |    warning       |     up       |
    """
    cycle = level["difficulty"]["cycle"]
    up_time = level["difficulty"]["up_time"]
    moment = (level["time"] + trap["phase"]) % cycle
    warning_start = cycle - up_time - WARNING_TIME
    up_start = cycle - up_time

    if moment < warning_start:
        return "down", moment / warning_start
    if moment < up_start:
        return "warning", (moment - warning_start) / WARNING_TIME
    return "up", (moment - up_start) / up_time


# ------------------------------------------------------------------ EVERY FRAME

def update(level, player, dt):
    """Updates the level by `dt` seconds. Returns None, "exit" or "dead"."""
    tile = level["tile"]
    level["time"] += dt
    level["player_pos"] = player.center

    # timers that go down to 0 and stop there
    level["invulnerable"] = max(0.0, level["invulnerable"] - dt)
    level["red_flash"] = max(0.0, level["red_flash"] - dt)

    # TOKENS: picked up when Dante steps on them
    for token in level["tokens"]:
        if not token["taken"] and player.colliderect(cell_rect(token["cell"], 8, tile)):
            token["taken"] = True
            level["collected"] += 1

    # SPIKES: hurt only when they are "up" and Dante is not invulnerable.
    # After a hit "invulnerable" is > 0, so the other spikes can't hurt in the same frame.
    for trap in level["traps"]:
        state, progress = trap_state(level, trap)
        if (level["invulnerable"] <= 0 and state == "up"
                and player.colliderect(cell_rect(trap["cell"], 5, tile))):
            level["lives"] -= 1
            level["invulnerable"] = INVULNERABLE_TIME
            level["red_flash"] = RED_FLASH_TIME
            if level["lives"] <= 0:
                return "dead"

    # EXIT: the level is won as soon as Dante steps on it
    if player.colliderect(cell_rect(level["exit"], 6, tile)):
        return "exit"
    return None
