# Exit, tokens, traps and lives of a level.
# - exit: stairs in the cell farthest from the start, stepping on it ends the level
# - tokens: three gold coins, taking all of them = level completed at 100%
# - traps: spikes that come out of the floor; they turn grey just before coming out
# Exit and tokens can only be seen when Dante is close.
# All the level data is kept in a dictionary created by crea_oggetti().
import random

import pygame

from comune import ORO, PERGAMENA, scrivi

# one row per level: I = Easy, II = Normal, III = Hard
# trappole = how many traps, ciclo = every how many seconds the spikes come out,
# alzate = how many seconds they stay out, luce = radius of Dante's light, buio = 0..255
DIFFICOLTA = [
    {"trappole": 4, "ciclo": 3.0, "alzate": 1.0, "luce": 180, "buio": 180},
    {"trappole": 8, "ciclo": 2.5, "alzate": 1.0, "luce": 160, "buio": 205},
    {"trappole": 12, "ciclo": 2.0, "alzate": 1.0, "luce": 140, "buio": 225},
]

VITE = 3
NUMERO_TOKEN = 3
DISTANZA_TOKEN = 12   # minimum distance between two tokens (in cells)
AVVISO = 0.5          # seconds before the spikes come out (the trap turns grey)
INVULNERABILE = 1.5   # seconds without damage after being hit
DISTANZA_VISTA = 80   # tokens and exit are visible only from closer than this (pixels)


# distance between two cells: horizontal steps + vertical steps
def distanza(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# chooses where to put exit, tokens and traps in a new maze
def crea_oggetti(grid, livello, tile):
    difficolta = DIFFICOLTA[livello]
    partenza = (1, 1)

    # all the free cells (floor), except the starting one
    libere = []
    for y in range(len(grid)):
        for x in range(len(grid[0])):
            if grid[y][x] == 0 and (x, y) != partenza:
                libere.append((x, y))

    # exit: the cell farthest from the start
    uscita = libere[0]
    for cella in libere:
        if distanza(cella, partenza) > distanza(uscita, partenza):
            uscita = cella

    # tokens and traps: random cells at least 5 steps away from the start
    lontane = []
    for cella in libere:
        if cella != uscita and distanza(cella, partenza) >= 5:
            lontane.append(cella)
    random.shuffle(lontane)

    # tokens: a cell is good only if it is far from the tokens already chosen
    token = []
    for cella in lontane:
        lontana_dagli_altri = True
        for altro in token:
            if distanza(cella, altro) < DISTANZA_TOKEN:
                lontana_dagli_altri = False
        if lontana_dagli_altri:
            token.append(cella)
        if len(token) == NUMERO_TOKEN:
            break

    trappole = []
    for cella in lontane:
        if cella not in token and len(trappole) < difficolta["trappole"]:
            # every trap has a different delay, so they don't all come out together
            trappole.append({"cella": cella, "ritardo": random.uniform(0, difficolta["ciclo"])})

    return {
        "tile": tile,
        "difficolta": difficolta,
        "uscita": uscita,
        "token": token,            # cells of the tokens still to take
        "trappole": trappole,
        "vite": VITE,
        "raccolti": 0,             # tokens taken
        "tempo": 0.0,              # seconds spent in the level
        "invulnerabile": 0.0,      # seconds left before you can be hit again
    }


# the rectangle of a cell, made smaller by "margine" pixels on each side
def rect_cella(oggetti, cella, margine=0):
    tile = oggetti["tile"]
    rect = pygame.Rect(cella[0] * tile, cella[1] * tile, tile, tile)
    return rect.inflate(-2 * margine, -2 * margine)


# "su" = spikes out (they hurt), "avviso" = about to come out, "giu" = harmless
def stato_trappola(oggetti, trappola):
    difficolta = oggetti["difficolta"]
    momento = (oggetti["tempo"] + trappola["ritardo"]) % difficolta["ciclo"]
    if momento < difficolta["alzate"]:
        return "su"
    if momento > difficolta["ciclo"] - AVVISO:
        return "avviso"
    return "giu"


# called every frame, returns "uscita", "morto" or None
def aggiorna(oggetti, player, dt):
    oggetti["tempo"] += dt
    oggetti["invulnerabile"] -= dt

    # tokens: the touched ones are collected, the others stay in the list
    rimasti = []
    for cella in oggetti["token"]:
        if player.colliderect(rect_cella(oggetti, cella, 8)):
            oggetti["raccolti"] += 1
        else:
            rimasti.append(cella)
    oggetti["token"] = rimasti

    # traps: they take away a life (then for a while you can't be hit)
    if oggetti["invulnerabile"] <= 0:
        for trappola in oggetti["trappole"]:
            toccata = player.colliderect(rect_cella(oggetti, trappola["cella"], 6))
            if toccata and stato_trappola(oggetti, trappola) == "su":
                oggetti["vite"] -= 1
                oggetti["invulnerabile"] = INVULNERABILE
                if oggetti["vite"] <= 0:
                    return "morto"
                break

    # exit: as soon as you step on it
    if player.colliderect(rect_cella(oggetti, oggetti["uscita"], 6)):
        return "uscita"
    return None


# True if Dante is close enough to see the cell
def vicino(oggetti, player, cella):
    centro = rect_cella(oggetti, cella).center
    return abs(player.centerx - centro[0]) + abs(player.centery - centro[1]) < DISTANZA_VISTA


# DRAWING

# draws exit, traps and tokens on the floor
def disegna(oggetti, schermo, player):
    if vicino(oggetti, player, oggetti["uscita"]):
        disegna_uscita(oggetti, schermo)
    for trappola in oggetti["trappole"]:
        disegna_trappola(oggetti, schermo, trappola)
    for cella in oggetti["token"]:
        if vicino(oggetti, player, cella):
            disegna_token(oggetti, schermo, cella)


# stairs going up: four steps, lighter at the top
def disegna_uscita(oggetti, schermo):
    rect = rect_cella(oggetti, oggetti["uscita"], 2)
    pygame.draw.rect(schermo, (20, 16, 14), rect)
    for gradino in range(4):
        chiaro = 150 - gradino * 25
        pygame.draw.rect(schermo, (chiaro, chiaro - 10, chiaro - 25),
                         (rect.x + 2, rect.y + 2 + gradino * 7, rect.width - 4, 5))
    pygame.draw.rect(schermo, ORO, rect, 1)


# a slab with four holes, when the trap goes off the spikes come out
def disegna_trappola(oggetti, schermo, trappola):
    rect = rect_cella(oggetti, trappola["cella"], 4)
    stato = stato_trappola(oggetti, trappola)
    pygame.draw.rect(schermo, (40, 36, 38), rect)
    for dx, dy in ((7, 8), (17, 8), (7, 18), (17, 18)):
        x, y = rect.x + dx, rect.y + dy
        if stato == "su":
            pygame.draw.polygon(schermo, (210, 210, 220), [(x, y - 7), (x - 4, y + 3), (x + 4, y + 3)])
        elif stato == "avviso":
            pygame.draw.circle(schermo, (150, 140, 130), (x, y), 3)
        else:
            pygame.draw.circle(schermo, (10, 8, 8), (x, y), 3)


# a gold coin
def disegna_token(oggetti, schermo, cella):
    centro = rect_cella(oggetti, cella).center
    pygame.draw.circle(schermo, ORO, centro, 7)
    pygame.draw.circle(schermo, (150, 110, 30), centro, 7, 2)


# the bar in the top left corner with lives and tokens
def disegna_hud(oggetti, schermo):
    pygame.draw.rect(schermo, (20, 16, 14), (6, 6, 210, 26))
    pygame.draw.rect(schermo, ORO, (6, 6, 210, 26), 1)
    testo = f"Vite: {oggetti['vite']}     Token: {oggetti['raccolti']}/{NUMERO_TOKEN}"
    scrivi(schermo, testo, 16, PERGAMENA, (111, 19))
