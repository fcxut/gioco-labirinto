
import pygame
import random
import os
import ctypes
import home
import menu_pausa
import grafica_livello
import oggetti_livello
ctypes.windll.user32.SetProcessDPIAware()

TILE = 32  # each tile will be 32x32 pixels
COLUMNS, ROWS = 25, 19
SPEED = 3
FPS = 60


# Ogni muro riceve subito una texture fissa (1, 2 o 3)
grid = [[random.randint(1, 3) for i in range(COLUMNS)] for i in range(ROWS)]

pygame.init()

SCALA = 2

finestra = pygame.display.set_mode((int(TILE * COLUMNS * SCALA), int(TILE * ROWS * SCALA)))
screen = pygame.Surface((TILE * COLUMNS, TILE * ROWS))
clock = pygame.time.Clock()

# TEXTURES (quelle dei muri le carica grafica_livello.py)
player_path = os.path.join("texture", "player", "dante_giu_1.png")
player_img = pygame.image.load(player_path).convert_alpha()  # alpha = keeps the transparency
player_img = pygame.transform.scale(player_img, (TILE, TILE))

# GRAFICA DEL LIVELLO (pavimento, ombre, torce e luce)
grafica = grafica_livello.GraficaLivello(screen.get_size(), TILE)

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

livello = 0      # indice del livello in corso (0 = I, 1 = II, 2 = III)
oggetti = None   # uscita, token e trappole del livello in corso


def disegna_livello():
    grafica.disegna(screen, player, player_img, oggetti)  # immagine centrata sulla hitbox


def nuovo_labirinto():
    """Labirinto nuovo (con uscita, token e trappole) e giocatore di nuovo all'inizio."""
    global walls, oggetti
    for riga in grid:
        for x in range(COLUMNS):
            riga[x] = random.randint(1, 3)
    generate_maze()
    walls = build_walls()
    oggetti = oggetti_livello.OggettiLivello(grid, livello, TILE)
    grafica.prepara(grid, oggetti.d)
    player.center = (1 * TILE + TILE // 2, 1 * TILE + TILE // 2)


def inizia_livello(indice):
    global livello
    livello = indice
    nuovo_labirinto()


def nome_livello():
    dati = home.LIVELLI[livello]
    return f"Livello {dati['numero']}  ·  {dati['difficolta']}"


def vai_alla_home():
    global running
    if home.mostra_home(finestra, screen, disegna_livello, inizia_livello) is None:
        running = False


def esegui(scelta):
    """Fa quello che il giocatore ha scelto in un menu (pausa o fine livello)."""
    global running
    if scelta in ("ricomincia", "riprova", "rigioca"):
        nuovo_labirinto()
    elif scelta == "prossimo":
        prima = screen.copy()  # il portone si chiude sulla schermata di vittoria
        inizia_livello(livello + 1)
        if not home.apri_portone(finestra, screen, home.LIVELLI[livello]["numero"],
                                 lambda dest: dest.blit(prima, (0, 0)), disegna_livello):
            running = False
    elif scelta == "home":
        vai_alla_home()
    elif scelta == "esci":
        running = False


def sali_le_scale():
    """Dante sale le scale dell'uscita e tutto sfuma nel nero. False se si chiude il gioco."""
    partenza = pygame.Vector2(player.center)
    arrivo = pygame.Vector2(oggetti.rect_cella(oggetti.uscita, 0).center)
    nero = pygame.Surface(screen.get_size())
    nero.fill("black")
    t = 0.0
    while t < 1.7:
        dt = clock.tick(FPS) / 1000
        t += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
        oggetti.t += dt  # la polvere d'oro dell'uscita continua a muoversi

        # 1) si mette in mezzo alla scala  2) sale gradino per gradino, rimpicciolisce e svanisce
        posizione = partenza.lerp(arrivo, min(1.0, t / 0.3))
        salita = max(0.0, min(1.0, (t - 0.3) / 0.9))
        posizione.y -= int(salita * 5) * 4  # 5 gradini da 4 pixel
        lato = max(1, int(TILE * (1 - 0.4 * salita)))
        immagine = pygame.transform.scale(player_img, (lato, lato))
        immagine.set_alpha(int(255 * (1 - salita)))
        finto = pygame.Rect(0, 0, 15, 15)
        finto.center = (round(posizione.x), round(posizione.y))
        oggetti.pos_giocatore = finto.center
        grafica.disegna(screen, finto, immagine, oggetti)

        # dissolvenza al nero
        nero.set_alpha(int(255 * max(0.0, min(1.0, (t - 0.7) / 0.9))))
        screen.blit(nero, (0, 0))
        finestra.blit(pygame.transform.scale(screen, finestra.get_size()), (0, 0))
        pygame.display.flip()
    pygame.event.clear()
    return True


def fine_livello(vinto):
    if not vinto:
        disegna_livello()  # se vinci lo schermo e' gia' nero (dissolvenza delle scale)
    if vinto:
        home.registra_risultato(livello, oggetti.raccolti)
        voci = []
        if livello + 1 < len(home.LIVELLI) and home.LIVELLI[livello + 1]["disponibile"]:
            voci.append(("Prossimo livello", "prossimo"))
        voci += [("Rigioca", "rigioca"), ("Torna alla home", "home")]
        raccolti = oggetti.raccolti
        scelta = menu_pausa.apri_menu(
            finestra, screen, nome_livello(), titolo="VITTORIA", voci=voci, esc=None,
            extra=lambda dest, cx, y: oggetti_livello.disegna_riepilogo(dest, cx, y + 16, raccolti),
            altezza_extra=60, aiuto="W/S scegli  ·  INVIO conferma")
    else:
        scelta = menu_pausa.apri_menu(
            finestra, screen, nome_livello(), titolo="SEI CADUTO", esc=None,
            voci=[("Riprova", "riprova"), ("Torna alla home", "home")],
            aiuto="W/S scegli  ·  INVIO conferma")
    esegui(scelta)


# HOME: si sceglie il livello e il portone si apre sul labirinto
vai_alla_home()

# GAME LOOP
while running:
    # 1) EVENTI
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # MENU DI PAUSA (ESC o P)
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p):
            esegui(menu_pausa.apri_menu(finestra, screen, nome_livello()))
            break
    if not running:
        break

    # 2) INPUT (tasti tenuti premuti, ricalcolati a ogni frame)
    keys = pygame.key.get_pressed()
    dx = (keys[pygame.K_d] - keys[pygame.K_a]) * SPEED
    dy = (keys[pygame.K_s] - keys[pygame.K_w]) * SPEED
    if dx != 0:
        dy = 0  # solo 4 direzioni

    # 3) AGGIORNAMENTO
    move(player, dx, dy, walls)
    esito = oggetti.aggiorna(player, 1 / FPS)  # token, trappole, uscita
    if esito == "uscita":
        if sali_le_scale():
            fine_livello(vinto=True)
        else:
            running = False
        continue
    if esito == "morto":
        fine_livello(vinto=False)
        continue

    # 4) DISEGNO
    disegna_livello()

    finestra.blit(pygame.transform.scale(screen, finestra.get_size()), (0, 0))
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
