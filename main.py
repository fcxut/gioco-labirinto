import pygame
import random
import os
import ctypes
import home
import menu_pausa
import grafica_livello
import gameplay
import disegno_oggetti

# Windows: tells the system we handle screen scaling ourselves (sharper window)
ctypes.windll.user32.SetProcessDPIAware()

TILE = 32  # each tile is 32x32 pixels
COLUMNS, ROWS = 25, 19
SPEED = 3  # pixels per frame
FPS = 60
SCALE = 2  # the window is SCALE times bigger than the game image

# Every wall gets a fixed texture right away (1, 2 or 3); 0 will mean floor
grid = [[random.randint(1, 3) for i in range(COLUMNS)] for i in range(ROWS)]

pygame.init()

window = pygame.display.set_mode((int(TILE * COLUMNS * SCALE), int(TILE * ROWS * SCALE)))
screen = pygame.Surface((TILE * COLUMNS, TILE * ROWS))  # small image, scaled up at the end of each frame
clock = pygame.time.Clock()

# TEXTURES (the wall textures are loaded by grafica_livello.py)
player_path = os.path.join("texture", "player", "dante_giu_1.png")
player_img = pygame.image.load(player_path).convert_alpha()  # alpha = keeps the transparency
player_img = pygame.transform.scale(player_img, (TILE, TILE))

# LEVEL GRAPHICS (floor, shadows, torches and light)
graphics = grafica_livello.GraficaLivello(screen.get_size(), TILE)

directions = [(2, 0), (-2, 0), (0, 2), (0, -2)]  # right, left, down, up


# ------------------------------------------------------------------ MAZE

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


def reset_grid():
    """Turns every cell back into a wall (with a random texture) before a new maze."""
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


# ------------------------------------------------------------------ GAME STATE

# Player hitbox: smaller than a cell, placed in the middle of the start cell
player = pygame.Rect(0, 0, 15, 15)
player.center = gameplay.cell_center(gameplay.START, TILE)

# Everything that changes while playing is kept in this dictionary.
# Functions can change what is INSIDE a dictionary (game["walls"] = ...)
# without any special keyword: that's why we don't need `global`.
game = {
    "running": True,
    "level_index": 0,        # 0 = level I, 1 = level II, 2 = level III
    "walls": [],             # Rects of the walls, for collisions
    "level": None,           # gameplay data: exit, tokens, spikes, lives (see gameplay.py)
    "drawing": None,         # draws exit, tokens, spikes and HUD (see disegno_oggetti.py)
    "previous_frame": None,  # copy of the screen, used by the door animation
}


def new_maze():
    """New maze (with exit, tokens and spikes) and Dante back at the start."""
    reset_grid()
    generate_maze()
    game["walls"] = build_walls()
    game["level"] = gameplay.create_level(grid, game["level_index"], TILE)
    game["drawing"] = disegno_oggetti.OggettiDisegno(game["level"], TILE)
    graphics.prepara(grid, game["level"]["difficulty"]["lighting"])
    player.center = gameplay.cell_center(gameplay.START, TILE)


def start_level(index):
    game["level_index"] = index
    new_maze()


def level_name():
    data = home.LIVELLI[game["level_index"]]
    return f"Livello {data['numero']}  ·  {data['difficolta']}"


# ------------------------------------------------------------------ FUNCTIONS GIVEN TO HOME AND MENUS
# home.py and menu_pausa.py receive these functions as arguments (without
# the brackets) and call them when they need to: for example the door
# animation calls draw_level() to show the level behind the door.

def draw_level():
    graphics.disegna(screen, player, player_img, game["drawing"])


def draw_previous_frame(surface):
    surface.blit(game["previous_frame"], (0, 0))


def draw_summary(surface, center_x, y):
    disegno_oggetti.disegna_riepilogo(surface, center_x, y + 16, game["level"]["collected"])


# ------------------------------------------------------------------ SCREENS

def go_home():
    """Shows the home until a level is chosen (and the door opens on it)."""
    chosen = home.mostra_home(window, screen, draw_level, start_level)
    if chosen is None:  # window closed
        game["running"] = False


def do_choice(choice):
    """Does what the player chose in a menu (pause or end of level).

    The choices are Italian words because they come from menu_pausa.py.
    "riprendi" (resume) needs nothing: the game just goes on.
    """
    if choice == "ricomincia" or choice == "riprova" or choice == "rigioca":
        new_maze()
    elif choice == "prossimo":
        game["previous_frame"] = screen.copy()  # the door closes on the victory screen
        start_level(game["level_index"] + 1)
        number = home.LIVELLI[game["level_index"]]["numero"]
        door_opened = home.apri_portone(window, screen, number, draw_previous_frame, draw_level)
        if not door_opened:  # window closed during the animation
            game["running"] = False
    elif choice == "home":
        go_home()
    elif choice == "esci":
        game["running"] = False


def climb_stairs():
    """Dante walks to the exit, climbs the stairs and everything fades to black.

    Returns False if the window is closed during the animation.
    Times (in seconds from the start of the animation):
      0.0 - 0.3  Dante slides to the middle of the stairs
      0.3 - 1.2  he climbs 5 steps, gets smaller and disappears
      0.7 - 1.6  the screen fades to black
    """
    level = game["level"]
    start_x, start_y = player.center
    exit_x, exit_y = gameplay.cell_center(level["exit"], TILE)
    black = pygame.Surface(screen.get_size())
    black.fill("black")

    t = 0.0
    while t < 1.7:
        dt = clock.tick(FPS) / 1000
        t += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
        level["time"] += dt  # so the gold dust of the exit keeps moving

        # 1) slide to the middle of the stairs: walk goes from 0 to 1 in 0.3 seconds
        walk = min(1.0, t / 0.3)
        x = start_x + (exit_x - start_x) * walk
        y = start_y + (exit_y - start_y) * walk

        # 2) climb: goes from 0 to 1 between 0.3 and 1.2 seconds
        climb = max(0.0, min(1.0, (t - 0.3) / 0.9))
        y -= int(climb * 5) * 4  # 5 steps of 4 pixels
        size = max(1, int(TILE * (1 - 0.4 * climb)))
        image = pygame.transform.scale(player_img, (size, size))
        image.set_alpha(int(255 * (1 - climb)))  # fades away while climbing

        fake_player = pygame.Rect(0, 0, 15, 15)
        fake_player.center = (round(x), round(y))
        level["player_pos"] = fake_player.center
        graphics.disegna(screen, fake_player, image, game["drawing"])

        # 3) fade to black
        black.set_alpha(int(255 * max(0.0, min(1.0, (t - 0.7) / 0.9))))
        screen.blit(black, (0, 0))
        window.blit(pygame.transform.scale(screen, window.get_size()), (0, 0))
        pygame.display.flip()
    pygame.event.clear()
    return True


def end_level(won):
    """Victory or defeat screen, then does what the player chooses."""
    if won:
        # the screen is already black (stairs animation)
        home.registra_risultato(game["level_index"], game["level"]["collected"])
        choices = []
        next_index = game["level_index"] + 1
        if next_index < len(home.LIVELLI) and home.LIVELLI[next_index]["disponibile"]:
            choices.append(("Prossimo livello", "prossimo"))
        choices.append(("Rigioca", "rigioca"))
        choices.append(("Torna alla home", "home"))
        choice = menu_pausa.apri_menu(
            window, screen, level_name(), titolo="VITTORIA", voci=choices, esc=None,
            extra=draw_summary, altezza_extra=60, aiuto="W/S scegli  ·  INVIO conferma")
    else:
        draw_level()  # the menu appears over the level
        choices = [("Riprova", "riprova"), ("Torna alla home", "home")]
        choice = menu_pausa.apri_menu(
            window, screen, level_name(), titolo="SEI CADUTO", voci=choices, esc=None,
            aiuto="W/S scegli  ·  INVIO conferma")
    do_choice(choice)


# ------------------------------------------------------------------ GAME LOOP

def handle_events():
    """1) EVENTS: closing the window and the pause menu (ESC or P)."""
    pause = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            game["running"] = False
        if event.type == pygame.KEYDOWN and (event.key == pygame.K_ESCAPE or event.key == pygame.K_p):
            pause = True
    if pause and game["running"]:
        do_choice(menu_pausa.apri_menu(window, screen, level_name()))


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
        if climb_stairs():
            end_level(won=True)
        else:
            game["running"] = False
        return  # this frame ends here: the level is over
    if result == "dead":
        end_level(won=False)
        return

    # 4) DRAW
    draw_level()
    window.blit(pygame.transform.scale(screen, window.get_size()), (0, 0))
    pygame.display.flip()
    clock.tick(FPS)


# HOME: choose a level, the door opens on the maze
go_home()

while game["running"]:
    handle_events()
    if game["running"]:
        play_one_frame()

pygame.quit()
