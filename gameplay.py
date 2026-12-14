# Gameplay rules of a level: exit, tokens, spike traps and lives.
# This file only decides WHAT happens (where things are, when you get hurt,
# when you win). It never draws anything: drawing is done by disegno_oggetti.py.
#
# All the data of a level is kept in ONE dictionary, created by create_level():
#   "index"        0, 1 or 2 (level I, II, III)
#   "tile"         size of a cell in pixels
#   "difficulty"   the row of DIFFICULTY used by this level
#   "lives"        lives left
#   "collected"    how many tokens Dante has picked up
#   "time"         seconds since the level started
#   "invulnerable" seconds left without damage after a hit
#   "exit"         (x, y) cell of the exit
#   "tokens"       list of tokens -> {"cell": (x, y), "taken": False}
#   "traps"        list of spikes -> {"cell": (x, y), "phase": seconds}
import random

import pygame


# SETTINGS

# one row for each level (I, II, III)
#   traps: how many spike traps        cycle: every how many seconds the spikes come out
#   up_time: seconds the spikes stay out   lives: lives at the start
#   light: radius of Dante's light     dark: how dark the maze is (0..255)
DIFFICULTY = [
    {"traps": 4, "cycle": 3.0, "up_time": 1.0, "lives": 3, "light": 180, "dark": 180},
    {"traps": 8, "cycle": 2.5, "up_time": 1.0, "lives": 3, "light": 160, "dark": 205},
    {"traps": 12, "cycle": 2.0, "up_time": 1.0, "lives": 3, "light": 140, "dark": 225},
]

TOKEN_COUNT = 3          # tokens hidden in every level
TOKEN_DISTANCE = 12      # tokens try to stay at least this many cells apart
WARNING_TIME = 0.5       # seconds the spikes turn grey before coming out
INVULNERABLE_TIME = 1.5  # seconds without damage after a hit

START = (1, 1)           # Dante always starts in this cell

# the 4 cells next to a cell: right, left, down, up
NEIGHBOR_STEPS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


# CELLS

# rect of a cell in pixels, made smaller by "margin" pixels on each side
# (with a margin Dante has to really step on the cell, not just touch its border)
def cell_rect(cell, margin, tile):
    x = cell[0] * tile + margin
    y = cell[1] * tile + margin
    size = tile - 2 * margin
    return pygame.Rect(x, y, size, size)


# center of a cell in pixels
def cell_center(cell, tile):
    return (cell[0] * tile + tile // 2, cell[1] * tile + tile // 2)


# True if the cell is inside the maze and is floor (0), not wall
def is_free(grid, cell):
    x, y = cell
    inside = 0 <= x < len(grid[0]) and 0 <= y < len(grid)
    return inside and grid[y][x] == 0


# list of the floor cells next to "cell" (at most 4)
def free_neighbors(grid, cell):
    neighbors = []
    for step_x, step_y in NEIGHBOR_STEPS:
        neighbor = (cell[0] + step_x, cell[1] + step_y)
        if is_free(grid, neighbor):
            neighbors.append(neighbor)
    return neighbors


# True if the cell is a straight piece of corridor (no turns, no crossings):
# exactly 2 free neighbors, on the same row or on the same column
def is_straight_corridor(grid, cell):
    neighbors = free_neighbors(grid, cell)
    if len(neighbors) != 2:
        return False
    same_column = neighbors[0][0] == neighbors[1][0]
    same_row = neighbors[0][1] == neighbors[1][1]
    return same_column or same_row


# distance between two cells counting only horizontal and vertical moves
def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# BFS

# how many steps you need to reach every floor cell from "start"
# returns a dictionary {cell: steps}, for example {(1, 1): 0, (2, 1): 1, ...}
# it works like a wave that spreads from the start, one step at a time:
# - "queue" is the list of cells still to visit, in the order we found them
# - "index" points to the next cell of "queue" to visit
# - when we visit a cell we look at its free neighbors: the ones never seen
#   get "steps of this cell + 1" and go at the end of the queue
def distances_from(grid, start):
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


# the cell with the highest number of steps (the farthest from the start)
def farthest_cell(steps):
    best_cell = None
    best_steps = -1
    for cell in steps:
        if steps[cell] > best_steps:
            best_cell = cell
            best_steps = steps[cell]
    return best_cell


# PLACING THINGS

# True if "cell" is at least "min_distance" away from every cell in "others"
def is_far_from_all(cell, others, min_distance):
    for other in others:
        if manhattan(cell, other) < min_distance:
            return False
    return True


# takes up to "how_many" cells from "candidates", keeping them far apart
# (and far from the cells in "avoid")
def pick_far_apart(candidates, how_many, min_distance, avoid):
    chosen = []
    for cell in candidates:
        if len(chosen) < how_many and is_far_from_all(cell, chosen + avoid, min_distance):
            chosen.append(cell)
    return chosen


# chooses the cells of the tokens: dead ends first, then any other cell
def place_tokens(grid, steps, exit_cell):
    dead_ends = []
    others = []
    for cell in steps:
        if steps[cell] >= 5 and cell != exit_cell:
            if len(free_neighbors(grid, cell)) == 1:   # 1 way out = dead end
                dead_ends.append(cell)
            else:
                others.append(cell)
    random.shuffle(dead_ends)
    random.shuffle(others)
    candidates = dead_ends + others   # dead ends are tried first

    # tokens far apart; if there is no room, the distance gets smaller
    min_distance = TOKEN_DISTANCE
    chosen = pick_far_apart(candidates, TOKEN_COUNT, min_distance, [exit_cell, START])
    while len(chosen) < TOKEN_COUNT and min_distance > 1:
        min_distance -= 2
        chosen = pick_far_apart(candidates, TOKEN_COUNT, min_distance, [exit_cell, START])

    tokens = []
    for cell in chosen:
        tokens.append({"cell": cell, "taken": False})
    return tokens


# chooses the cells of the spikes: straight corridors, far from start, tokens and exit
def place_traps(grid, steps, tokens, exit_cell, how_many):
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


# creates the dictionary with all the data of a new level (see the top of the file)
def create_level(grid, index, tile):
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
        "exit": exit_cell,
        "tokens": tokens,
        "traps": traps,
    }


# SPIKES

# where a spike trap is in its cycle:
#   "down"    -> spikes hidden, safe
#   "warning" -> spikes about to come out (they turn grey)
#   "up"      -> spikes out, DANGER
# "%" (remainder of the division) turns the time into "seconds since the cycle
# restarted": with a 3 second cycle, 7.5 % 3 = 1.5 -> 1.5 seconds into the cycle
def trap_state(level, trap):
    cycle = level["difficulty"]["cycle"]
    up_time = level["difficulty"]["up_time"]
    moment = (level["time"] + trap["phase"]) % cycle
    if moment < cycle - up_time - WARNING_TIME:
        return "down"
    if moment < cycle - up_time:
        return "warning"
    return "up"


# EVERY FRAME

# updates the level by "dt" seconds, returns None, "exit" or "dead"
def update(level, player, dt):
    tile = level["tile"]
    level["time"] += dt
    level["invulnerable"] = max(0.0, level["invulnerable"] - dt)

    # TOKENS: picked up when Dante steps on them
    for token in level["tokens"]:
        if not token["taken"] and player.colliderect(cell_rect(token["cell"], 8, tile)):
            token["taken"] = True
            level["collected"] += 1

    # SPIKES: hurt only when they are "up" and Dante is not invulnerable
    # (after a hit "invulnerable" is > 0, so other spikes can't hurt in the same frame)
    for trap in level["traps"]:
        if (level["invulnerable"] <= 0 and trap_state(level, trap) == "up"
                and player.colliderect(cell_rect(trap["cell"], 5, tile))):
            level["lives"] -= 1
            level["invulnerable"] = INVULNERABLE_TIME
            if level["lives"] <= 0:
                return "dead"

    # EXIT: the level is won as soon as Dante steps on it
    if player.colliderect(cell_rect(level["exit"], 6, tile)):
        return "exit"
    return None
