
import pygame
import random
import os
import sys

# Solo su Windows: impedisce al sistema di ingrandire (e sfocare) la finestra
# quando il ridimensionamento dello schermo è al 125%/150%.
# Su Mac/Linux ctypes.windll non esiste e il gioco andrebbe in errore.
if sys.platform == "win32":
    import ctypes
    ctypes.windll.user32.SetProcessDPIAware()

TILE = 32  # each tile will be 32x32 pixels
# Labirinto 19x15 (devono restare DISPARI per il generatore):
# 19*32*2 = 1216 x 15*32*2 = 960 -> entra in uno schermo Full HD con zoom intero x2
COLUMNS, ROWS = 19, 15
SPEED = 3
FPS = 60


# Ogni muro riceve subito una texture fissa (1, 2 o 3)
grid = [[random.randint(1, 3) for i in range(COLUMNS)] for i in range(ROWS)]

pygame.init()

# Zoom della finestra: DEVE essere un numero intero (2, 3...).
# Con 1.5 alcuni pixel diventano larghi 1 e altri 2 -> immagine "sgranata".
SCALA = 2

finestra = pygame.display.set_mode((int(TILE * COLUMNS * SCALA), int(TILE * ROWS * SCALA)))
screen = pygame.Surface((TILE * COLUMNS, TILE * ROWS))
clock = pygame.time.Clock()

# TEXTURES
wall_textures = []
for i in range(1, 4):
    walls_path = os.path.join("texture", "walls", f"{i}.png")
    wall_img = pygame.image.load(walls_path).convert()
    wall_textures.append(pygame.transform.scale(wall_img, (TILE, TILE)))

player_path = os.path.join("texture", "player", "dante_giu_1.png")
player_img = pygame.image.load(player_path).convert_alpha()  # alpha = keeps the transparency
player_img = pygame.transform.scale(player_img, (TILE, TILE))

running = True
directions = [(2, 0), (-2, 0), (0, 2), (0, -2)]  # right, left, down, up


def generate_maze():
    stack = [(1, 1)]
    grid[stack[0][1]][stack[0][0]] = 0

    while stack:
        neighbors = []
        p = random.randint(0, 1)
        if p == 1:
            prob = -1
        else:
            prob = random.randrange(len(stack))

        for direction_x, direction_y in directions:
            candidate_x = stack[prob][0] + direction_x
            candidate_y = stack[prob][1] + direction_y
            # >= 1 because walls are 1, 2, 3
            if 1 <= candidate_x <= COLUMNS - 2 and 1 <= candidate_y <= ROWS - 2 and grid[candidate_y][candidate_x] >= 1:
                neighbors.append((candidate_x, candidate_y))

        if neighbors:
            neighbor_chosen = random.choice(neighbors)
            mid_cell = (int((neighbor_chosen[0] + stack[prob][0]) / 2), int((neighbor_chosen[1] + stack[prob][1]) / 2))
            grid[neighbor_chosen[1]][neighbor_chosen[0]] = 0
            grid[mid_cell[1]][mid_cell[0]] = 0
            stack.append(neighbor_chosen)
        else:
            stack.pop(prob)


def draw_walls():
    for position_row, value_row in enumerate(grid):
        for position_column, value_column in enumerate(value_row):
            if value_column >= 1:
                texture = wall_textures[value_column - 1]
                screen.blit(texture, (TILE * position_column, TILE * position_row))


def build_walls():
    rects = []
    for row_index, row in enumerate(grid):
        for col_index, cell in enumerate(row):
            if cell >= 1:
                rects.append(pygame.Rect(col_index * TILE, row_index * TILE, TILE, TILE))
    return rects


def move(player, dx, dy, walls):
    # X axis
    player.x += dx
    for wall in walls:
        if player.colliderect(wall):
            if dx > 0:    # andavo a destra
                player.right = wall.left
            elif dx < 0:  # andavo a sinistra
                player.left = wall.right

    # Y axis
    player.y += dy
    for wall in walls:
        if player.colliderect(wall):
            if dy > 0:    # andavo in giù
                player.bottom = wall.top
            elif dy < 0:  # andavo in su
                player.top = wall.bottom


# SETUP: prima genero il labirinto, POI costruisco i muri per le collisioni
generate_maze()
walls = build_walls()

# Hitbox del giocatore: più piccola della cella, al centro della cella (1, 1)
player = pygame.Rect(0, 0, 15, 15)
player.center = (1 * TILE + TILE // 2, 1 * TILE + TILE // 2)

# GAME LOOP
while running:
    # 1) EVENTI
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # 2) INPUT (tasti tenuti premuti, ricalcolati a ogni frame)
    keys = pygame.key.get_pressed()
    dx = (keys[pygame.K_d] - keys[pygame.K_a]) * SPEED
    dy = (keys[pygame.K_s] - keys[pygame.K_w]) * SPEED
    if dx != 0:
        dy = 0  # solo 4 direzioni

    # 3) AGGIORNAMENTO
    move(player, dx, dy, walls)

    # 4) DISEGNO
    screen.fill("Black")
    draw_walls()

    player_rect = player_img.get_rect(center=player.center)  # immagine centrata sulla hitbox
    screen.blit(player_img, player_rect)

    finestra.blit(pygame.transform.scale(screen, finestra.get_size()), (0, 0))
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()