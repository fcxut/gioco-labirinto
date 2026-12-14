import os
import random
import sys

import pygame

import grafica_livello
import home
import menu_pausa
import oggetti_livello
from comune import FPS, presenta

# only on Windows: stops the system from enlarging (and blurring) the window
if sys.platform == "win32":
    import ctypes
    ctypes.windll.user32.SetProcessDPIAware()

TILE = 32  # each tile will be 32x32 pixels
COLUMNS, ROWS = 25, 19
SPEED = 3


# every wall gets a fixed texture right away (1, 2 or 3)
grid = [[random.randint(1, 3) for i in range(COLUMNS)] for i in range(ROWS)]

pygame.init()

SCALA = 2

finestra = pygame.display.set_mode((int(TILE * COLUMNS * SCALA), int(TILE * ROWS * SCALA)))
screen = pygame.Surface((TILE * COLUMNS, TILE * ROWS))
clock = pygame.time.Clock()

# TEXTURES
player_path = os.path.join("texture", "player", "dante_giu_1.png")
player_img = pygame.image.load(player_path).convert_alpha()  # alpha = keeps the transparency
player_img = pygame.transform.scale(player_img, (TILE, TILE))

# wall textures (used by grafica_livello.crea_sfondo)
muri = grafica_livello.carica_muri(TILE)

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
            if dx > 0:    # I was going right
                player.right = wall.left
            elif dx < 0:  # I was going left
                player.left = wall.right

    # Y axis
    player.y += dy
    for wall in walls:
        if player.colliderect(wall):
            if dy > 0:    # I was going down
                player.bottom = wall.top
            elif dy < 0:  # I was going up
                player.top = wall.bottom


# SETUP: first I generate the maze, THEN I build the walls for the collisions
generate_maze()
walls = build_walls()

# player hitbox: smaller than the cell, in the center of cell (1, 1)
player = pygame.Rect(0, 0, 15, 15)
player.center = (1 * TILE + TILE // 2, 1 * TILE + TILE // 2)

livello = 0      # index of the current level (0 = I, 1 = II, 2 = III)
oggetti = None   # exit, tokens, traps and lives of the current level (a dictionary)
sfondo = None    # image of walls and floor of the current maze


def disegna_livello(mostra_dante=True):
    screen.blit(sfondo, (0, 0))
    oggetti_livello.disegna(oggetti, screen, player)
    # after a hit Dante blinks
    lampeggia = oggetti["invulnerabile"] > 0 and int(oggetti["tempo"] * 10) % 2 == 1
    if mostra_dante and not lampeggia:
        screen.blit(player_img, player_img.get_rect(center=player.center))
    difficolta = oggetti["difficolta"]
    grafica_livello.disegna_buio(screen, player.center, difficolta["luce"], difficolta["buio"])
    oggetti_livello.disegna_hud(oggetti, screen)


# new maze (with exit, tokens and traps) and player back at the start
def nuovo_labirinto():
    global walls, oggetti, sfondo
    for riga in grid:
        for x in range(COLUMNS):
            riga[x] = random.randint(1, 3)
    generate_maze()
    walls = build_walls()
    oggetti = oggetti_livello.crea_oggetti(grid, livello, TILE)
    sfondo = grafica_livello.crea_sfondo(grid, TILE, muri)
    player.center = (1 * TILE + TILE // 2, 1 * TILE + TILE // 2)


def nome_livello():
    dati = home.LIVELLI[livello]
    return f"Livello {dati['numero']}  -  {dati['difficolta']}"


# creates the level and shows it with the gate opening
def entra_nel_livello(indice):
    global livello, running
    prima = screen.copy()      # what is on the screen now (home or victory)
    livello = indice
    nuovo_labirinto()
    disegna_livello()
    dopo = screen.copy()       # the new level
    if not home.apri_portone(finestra, screen, home.LIVELLI[livello]["numero"], prima, dopo):
        running = False


def vai_alla_home():
    global running
    scelta = home.mostra_home(finestra, screen)
    if scelta is None:
        running = False
    else:
        entra_nel_livello(scelta)


# does what the player chose in a menu (pause, victory or defeat)
def esegui(azione):
    global running
    if azione in ("ricomincia", "riprova", "rigioca"):
        nuovo_labirinto()
    elif azione == "prossimo":
        entra_nel_livello(livello + 1)
    elif azione == "home":
        vai_alla_home()
    elif azione == "esci":
        running = False


# Dante disappears on the stairs and the screen fades to black, False if the game is closed
def dissolvenza():
    disegna_livello(mostra_dante=False)
    immagine = screen.copy()
    nero = pygame.Surface(screen.get_size())
    for alpha in range(0, 256, 6):
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
        nero.set_alpha(alpha)
        screen.blit(immagine, (0, 0))
        screen.blit(nero, (0, 0))
        presenta(finestra, screen)
    return True


def fine_livello(vinto):
    if vinto:
        home.registra_risultato(livello, oggetti["raccolti"])
        percentuale = oggetti["raccolti"] * 100 // oggetti_livello.NUMERO_TOKEN
        righe = [nome_livello(), f"Token: {oggetti['raccolti']}/3  ({percentuale}%)"]
        voci = []
        if livello + 1 < len(home.LIVELLI):
            voci.append(("Prossimo livello", "prossimo"))
        voci.append(("Rigioca", "rigioca"))
        voci.append(("Torna alla home", "home"))
        azione = menu_pausa.apri_menu(finestra, screen, "VITTORIA", righe, voci)
    else:
        disegna_livello()
        voci = [("Riprova", "riprova"), ("Torna alla home", "home")]
        azione = menu_pausa.apri_menu(finestra, screen, "SEI CADUTO", [nome_livello()], voci)
    esegui(azione)


VOCI_PAUSA = [("Riprendi", "riprendi"), ("Ricomincia", "ricomincia"),
              ("Torna alla home", "home"), ("Esci dal gioco", "esci")]

# HOME: you choose the level and the gate opens on the maze
vai_alla_home()

# GAME LOOP
while running:
    # 1) EVENTS
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # PAUSE MENU (ESC or P)
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p):
            esegui(menu_pausa.apri_menu(finestra, screen, "PAUSA", [nome_livello()], VOCI_PAUSA,
                                        esc="riprendi"))
            break
    if not running:
        break

    # 2) INPUT (keys held down, checked again every frame)
    keys = pygame.key.get_pressed()
    dx = (keys[pygame.K_d] - keys[pygame.K_a]) * SPEED
    dy = (keys[pygame.K_s] - keys[pygame.K_w]) * SPEED
    if dx != 0:
        dy = 0  # only 4 directions

    # 3) UPDATE
    move(player, dx, dy, walls)
    esito = oggetti_livello.aggiorna(oggetti, player, 1 / FPS)  # tokens, traps, exit
    if esito == "uscita":
        if dissolvenza():
            fine_livello(vinto=True)
        else:
            running = False
        continue
    if esito == "morto":
        fine_livello(vinto=False)
        continue

    # 4) DRAWING
    disegna_livello()
    presenta(finestra, screen)
    clock.tick(FPS)

pygame.quit()
