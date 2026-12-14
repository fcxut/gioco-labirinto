# Drawing of exit, tokens, spikes and the bar at the top (HUD).
# The rules of the game are NOT here: they are in gameplay.py.
# These functions only read the "level" dictionary created by gameplay.py.
import pygame

import gameplay
from comune import ORO, PERGAMENA, scrivi

SEE_DISTANCE = 80   # tokens and exit are visible only from closer than this (pixels)


# True if Dante is close enough to see the cell
def is_near(level, player, cell):
    center = gameplay.cell_center(cell, level["tile"])
    return abs(player.centerx - center[0]) + abs(player.centery - center[1]) < SEE_DISTANCE


# draws exit, spikes and tokens on the floor
def draw_objects(level, screen, player):
    if is_near(level, player, level["exit"]):
        draw_exit(level, screen)
    for trap in level["traps"]:
        draw_trap(level, screen, trap)
    for token in level["tokens"]:
        if not token["taken"] and is_near(level, player, token["cell"]):
            draw_token(level, screen, token)


# stairs going up: four steps, lighter at the top
def draw_exit(level, screen):
    rect = gameplay.cell_rect(level["exit"], 2, level["tile"])
    pygame.draw.rect(screen, (20, 16, 14), rect)
    for step in range(4):
        light = 150 - step * 25
        pygame.draw.rect(screen, (light, light - 10, light - 25),
                         (rect.x + 2, rect.y + 2 + step * 7, rect.width - 4, 5))
    pygame.draw.rect(screen, ORO, rect, 1)


# a slab with four holes, when the trap goes off the spikes come out
def draw_trap(level, screen, trap):
    rect = gameplay.cell_rect(trap["cell"], 4, level["tile"])
    state = gameplay.trap_state(level, trap)
    pygame.draw.rect(screen, (40, 36, 38), rect)
    for dx, dy in ((7, 8), (17, 8), (7, 18), (17, 18)):
        x, y = rect.x + dx, rect.y + dy
        if state == "up":
            pygame.draw.polygon(screen, (210, 210, 220), [(x, y - 7), (x - 4, y + 3), (x + 4, y + 3)])
        elif state == "warning":
            pygame.draw.circle(screen, (150, 140, 130), (x, y), 3)
        else:
            pygame.draw.circle(screen, (10, 8, 8), (x, y), 3)


# a gold coin
def draw_token(level, screen, token):
    center = gameplay.cell_center(token["cell"], level["tile"])
    pygame.draw.circle(screen, ORO, center, 7)
    pygame.draw.circle(screen, (150, 110, 30), center, 7, 2)


# the bar in the top left corner with lives and tokens
def draw_hud(level, screen):
    pygame.draw.rect(screen, (20, 16, 14), (6, 6, 210, 26))
    pygame.draw.rect(screen, ORO, (6, 6, 210, 26), 1)
    text = f"Vite: {level['lives']}     Token: {level['collected']}/{gameplay.TOKEN_COUNT}"
    scrivi(screen, text, 16, PERGAMENA, (111, 19))
