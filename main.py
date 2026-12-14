import os
import random
import sys

import pygame

import disegno_oggetti
import gameplay
import grafica_livello
import home
import menu_pausa
from comune import FPS, presenta

# only on Windows: stops the system from enlarging (and blurring) the window
if sys.platform == "win32":
    import ctypes
    ctypes.windll.user32.SetProcessDPIAware()

TILE = 32  # each tile is 32x32 pixels
COLUMNS, ROWS = 25, 19
SPEED = 3  # pixels per frame
SCALE = 2  # the window is SCALE times bigger than the game image

# every wall gets a fixed texture right away (1, 2 or 3); 0 will mean floor
grid = [[random.randint(1, 3) for i in range(COLUMNS)] for i in range(ROWS)]

pygame.init()

window = pygame.display.set_mode((int(TILE * COLUMNS * SCALE), int(TILE * ROWS * SCALE)))
screen = pygame.Surface((TILE * COLUMNS, TILE * ROWS))  # small image, scaled up at the end of each frame
clock = pygame.time.Clock()

# TEXTURES
player_path = os.path.join("texture", "player", "dante_giu_1.png")
player_img = pygame.image.load(player_path).convert_alpha()  # alpha = keeps the transparency
player_img = pygame.transform.scale(player_img, (TILE, TILE))
wall_textures = grafica_livello.carica_muri(TILE)

directions = [(2, 0), (-2, 0), (0, 2), (0, -2)]  # right, left, down, up


# MAZE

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


# turns every cell back into a wall (with a random texture) before a new maze
def reset_grid():
    for row in grid:
        for x in range(COLUMNS):
            row[x] = random.randint(1, 3)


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
            if dx > 0:    # moving right
                player.right = wall.left
            elif dx < 0:  # moving left
                player.left = wall.right

    # Y axis
    player.y += dy
    for wall in walls:
        if player.colliderect(wall):
            if dy > 0:    # moving down
                player.bottom = wall.top
            elif dy < 0:  # moving up
                player.top = wall.bottom


# GAME STATE

# player hitbox: smaller than a cell, placed in the middle of the start cell
player = pygame.Rect(0, 0, 15, 15)
player.center = gameplay.cell_center(gameplay.START, TILE)

# everything that changes while playing is kept in this dictionary.
# Functions can change what is INSIDE a dictionary (game["walls"] = ...)
# without any special keyword: that's why we don't need "global".
game = {
    "running": True,
    "level_index": 0,     # 0 = level I, 1 = level II, 2 = level III
    "walls": [],          # Rects of the walls, for collisions
    "level": None,        # gameplay data: exit, tokens, spikes, lives (see gameplay.py)
    "background": None,   # image of walls and floor of the current maze
}


# new maze (with exit, tokens and spikes) and Dante back at the start
def new_maze():
    reset_grid()
    generate_maze()
    game["walls"] = build_walls()
    game["level"] = gameplay.create_level(grid, game["level_index"], TILE)
    game["background"] = grafica_livello.crea_sfondo(grid, TILE, wall_textures)
    player.center = gameplay.cell_center(gameplay.START, TILE)


def level_name():
    data = home.LIVELLI[game["level_index"]]
    return f"Livello {data['numero']}  -  {data['difficolta']}"


def draw_level(show_dante=True):
    level = game["level"]
    screen.blit(game["background"], (0, 0))
    disegno_oggetti.draw_objects(level, screen, player)
    # after a hit Dante blinks
    blinking = level["invulnerable"] > 0 and int(level["time"] * 10) % 2 == 1
    if show_dante and not blinking:
        screen.blit(player_img, player_img.get_rect(center=player.center))
    difficulty = level["difficulty"]
    grafica_livello.disegna_buio(screen, player.center, difficulty["light"], difficulty["dark"])
    disegno_oggetti.draw_hud(level, screen)


# SCREENS

# creates the level and shows it with the door opening
def start_level(index):
    before = screen.copy()   # what is on the screen now (home or victory)
    game["level_index"] = index
    new_maze()
    draw_level()
    after = screen.copy()    # the new level
    number = home.LIVELLI[index]["numero"]
    if not home.apri_portone(window, screen, number, before, after):
        game["running"] = False   # window closed during the animation


# shows the home until a level is chosen
def go_home():
    chosen = home.mostra_home(window, screen)
    if chosen is None:  # window closed
        game["running"] = False
    else:
        start_level(chosen)


# does what the player chose in a menu (pause or end of level)
# the choices are Italian words because they come from menu_pausa.py,
# "riprendi" (resume) needs nothing: the game just goes on
def do_choice(choice):
    if choice == "ricomincia" or choice == "riprova" or choice == "rigioca":
        new_maze()
    elif choice == "prossimo":
        start_level(game["level_index"] + 1)
    elif choice == "home":
        go_home()
    elif choice == "esci":
        game["running"] = False


# Dante disappears on the stairs and the screen fades to black
# returns False if the window is closed during the animation
def fade_to_black():
    draw_level(show_dante=False)
    image = screen.copy()
    black = pygame.Surface(screen.get_size())
    for alpha in range(0, 256, 6):
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
        black.set_alpha(alpha)
        screen.blit(image, (0, 0))
        screen.blit(black, (0, 0))
        presenta(window, screen)
    return True


# victory or defeat screen, then does what the player chooses
def end_level(won):
    level = game["level"]
    if won:
        # the screen is already black (fade animation)
        home.registra_risultato(game["level_index"], level["collected"])
        percent = level["collected"] * 100 // gameplay.TOKEN_COUNT
        lines = [level_name(), f"Token: {level['collected']}/{gameplay.TOKEN_COUNT}  ({percent}%)"]
        choices = []
        if game["level_index"] + 1 < len(home.LIVELLI):
            choices.append(("Prossimo livello", "prossimo"))
        choices.append(("Rigioca", "rigioca"))
        choices.append(("Torna alla home", "home"))
        choice = menu_pausa.apri_menu(window, screen, "VITTORIA", lines, choices)
    else:
        draw_level()  # the menu appears over the level
        choices = [("Riprova", "riprova"), ("Torna alla home", "home")]
        choice = menu_pausa.apri_menu(window, screen, "SEI CADUTO", [level_name()], choices)
    do_choice(choice)


# GAME LOOP

PAUSE_CHOICES = [("Riprendi", "riprendi"), ("Ricomincia", "ricomincia"),
                 ("Torna alla home", "home"), ("Esci dal gioco", "esci")]


# 1) EVENTS: closing the window and the pause menu (ESC or P)
def handle_events():
    pause = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            game["running"] = False
        if event.type == pygame.KEYDOWN and (event.key == pygame.K_ESCAPE or event.key == pygame.K_p):
            pause = True
    if pause and game["running"]:
        choice = menu_pausa.apri_menu(window, screen, "PAUSA", [level_name()], PAUSE_CHOICES,
                                      esc="riprendi")
        do_choice(choice)


def play_one_frame():
    # 2) INPUT (keys held down, read again every frame)
    keys = pygame.key.get_pressed()
    dx = (keys[pygame.K_d] - keys[pygame.K_a]) * SPEED
    dy = (keys[pygame.K_s] - keys[pygame.K_w]) * SPEED
    if dx != 0:
        dy = 0  # only 4 directions

    # 3) UPDATE
    move(player, dx, dy, game["walls"])
    result = gameplay.update(game["level"], player, 1 / FPS)  # tokens, spikes, exit
    if result == "exit":
        if fade_to_black():
            end_level(won=True)
        else:
            game["running"] = False
        return  # this frame ends here: the level is over
    if result == "dead":
        end_level(won=False)
        return

    # 4) DRAW
    draw_level()
    presenta(window, screen)
    clock.tick(FPS)


# HOME: choose a level, the door opens on the maze
go_home()

while game["running"]:
    handle_events()
    if game["running"]:
        play_one_frame()

pygame.quit()
