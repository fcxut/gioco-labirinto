# Home of the game: title, three doors to choose the level
# and the big gate that opens on the maze.
import os

import pygame

from comune import (FERRO, FPS, LEGNO, LEGNO_SCURO, ORO, PERGAMENA, PIETRA, PIETRA_SCURA,
                    posizione_mouse, presenta, scrivi)

# the levels, "record" = the most tokens collected finishing that level (None = never finished)
LIVELLI = [
    {"numero": "I", "difficolta": "Facile", "record": None},
    {"numero": "II", "difficolta": "Normale", "record": None},
    {"numero": "III", "difficolta": "Difficile", "record": None},
]

LARGHEZZA_PORTA = 120
ALTEZZA_PORTA = 160
DISTANZA_PORTE = 200   # from center to center
Y_PORTE = 240

# how long (in seconds) the three parts of the gate animation last
CHIUSURA = 0.4
ATTESA = 0.5
APERTURA = 1.2


# saves the record of the level if this time you took more tokens
def registra_risultato(indice, token):
    livello = LIVELLI[indice]
    if livello["record"] is None or token > livello["record"]:
        livello["record"] = token


# HOME

# stone wall (texture 1 repeated) made darker, so the text is easy to read
def crea_sfondo(size):
    sfondo = pygame.Surface(size)
    pietra = pygame.image.load(os.path.join("texture", "walls", "1.png")).convert()
    pietra = pygame.transform.scale(pietra, (32, 32))
    for x in range(0, size[0], 32):
        for y in range(0, size[1], 32):
            sfondo.blit(pietra, (x, y))
    velo = pygame.Surface(size, pygame.SRCALPHA)
    velo.fill((0, 0, 0, 150))
    sfondo.blit(velo, (0, 0))
    return sfondo


def rect_porta(i, larghezza_schermo):
    centro_x = larghezza_schermo // 2 + (i - 1) * DISTANZA_PORTE
    return pygame.Rect(centro_x - LARGHEZZA_PORTA // 2, Y_PORTE, LARGHEZZA_PORTA, ALTEZZA_PORTA)


# the whole door with the arch on top (used for the mouse)
def area_porta(i, larghezza_schermo):
    porta = rect_porta(i, larghezza_schermo)
    raggio = LARGHEZZA_PORTA // 2
    return pygame.Rect(porta.left, porta.top - raggio, porta.width, porta.height + raggio)


def disegna_porta(schermo, i, scelta):
    livello = LIVELLI[i]
    porta = rect_porta(i, schermo.get_width())
    raggio = LARGHEZZA_PORTA // 2

    # stone arch around the door (a circle on top + a rectangle)
    pygame.draw.circle(schermo, PIETRA, (porta.centerx, porta.top), raggio + 10)
    pygame.draw.rect(schermo, PIETRA, porta.inflate(20, 10).move(0, -5))
    # wooden arched door, with the planks
    pygame.draw.circle(schermo, LEGNO, (porta.centerx, porta.top), raggio)
    pygame.draw.rect(schermo, LEGNO, porta)
    for x in range(porta.left + 20, porta.right, 20):
        pygame.draw.line(schermo, LEGNO_SCURO, (x, porta.top - raggio + 10), (x, porta.bottom), 2)
    scrivi(schermo, livello["numero"], 30, ORO, porta.center)

    # gold frame around the chosen door
    if i == scelta:
        r = raggio + 12
        arco = pygame.Rect(porta.centerx - r, porta.top - r, 2 * r, 2 * r)
        pygame.draw.arc(schermo, ORO, arco, 0, 3.1416, 3)                     # half circle on top
        pygame.draw.line(schermo, ORO, (arco.left, porta.top), (arco.left, porta.bottom), 3)
        pygame.draw.line(schermo, ORO, (arco.right - 2, porta.top), (arco.right - 2, porta.bottom), 3)

    # name, difficulty and record under the door
    colore = ORO if i == scelta else PERGAMENA
    scrivi(schermo, f"Livello {livello['numero']}", 22, colore, (porta.centerx, porta.bottom + 25))
    scrivi(schermo, livello["difficolta"], 16, PERGAMENA, (porta.centerx, porta.bottom + 50))
    if livello["record"] is None:
        record = "Record: -"
    else:
        record = f"Record: {livello['record']}/3 token"
    scrivi(schermo, record, 14, PERGAMENA, (porta.centerx, porta.bottom + 72))


def disegna_home(schermo, sfondo, scelta):
    larghezza, altezza = schermo.get_size()
    schermo.blit(sfondo, (0, 0))
    scrivi(schermo, "IL LABIRINTO", 56, ORO, (larghezza // 2, 80))
    scrivi(schermo, "Lasciate ogne speranza, voi ch'intrate", 18, PERGAMENA, (larghezza // 2, 130))
    for i in range(len(LIVELLI)):
        disegna_porta(schermo, i, scelta)
    scrivi(schermo, "A / D  o mouse  per scegliere     -     INVIO  o clic  per entrare", 16, PERGAMENA,
           (larghezza // 2, altezza - 30))


# shows the home, returns the index of the chosen level (None if the game is closed)
def mostra_home(finestra, schermo):
    pygame.display.set_caption("Il Labirinto")
    clock = pygame.time.Clock()
    sfondo = crea_sfondo(schermo.get_size())
    scelta = 0

    while True:
        clock.tick(FPS)
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return None
            if evento.type == pygame.KEYDOWN:
                if evento.key in (pygame.K_a, pygame.K_LEFT):
                    scelta = (scelta - 1) % len(LIVELLI)
                elif evento.key in (pygame.K_d, pygame.K_RIGHT):
                    scelta = (scelta + 1) % len(LIVELLI)
                elif evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return scelta
            # mouse: moving over a door selects it, clicking on it enters
            if evento.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                mouse = posizione_mouse(finestra, schermo, evento.pos)
                for i in range(len(LIVELLI)):
                    if area_porta(i, schermo.get_width()).collidepoint(mouse):
                        scelta = i
                        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                            return scelta
        disegna_home(schermo, sfondo, scelta)
        presenta(finestra, schermo)


# GATE

# the two wings of the gate, aperto: 0 = closed, 1 = completely open
def disegna_ante(schermo, numero, aperto):
    larghezza, altezza = schermo.get_size()
    meta = larghezza // 2
    spostamento = int(meta * aperto)
    sinistra = pygame.Rect(-spostamento, 0, meta, altezza)
    destra = pygame.Rect(meta + spostamento, 0, meta, altezza)
    for anta in (sinistra, destra):
        pygame.draw.rect(schermo, LEGNO, anta)
        for x in range(anta.left, anta.right, 40):          # wooden planks
            pygame.draw.line(schermo, LEGNO_SCURO, (x, 0), (x, altezza), 3)
        for y in (100, altezza - 120):                       # iron bands
            pygame.draw.rect(schermo, FERRO, (anta.left, y, meta, 16))
        pygame.draw.rect(schermo, LEGNO_SCURO, anta, 4)
    if aperto == 0:
        # plate with the level number (only when the gate is closed)
        targa = pygame.Rect(0, 0, 240, 50)
        targa.center = (meta, altezza // 2)
        pygame.draw.rect(schermo, PIETRA_SCURA, targa)
        pygame.draw.rect(schermo, ORO, targa, 3)
        scrivi(schermo, f"LIVELLO {numero}", 28, ORO, targa.center)


# the gate closes over the image "prima", then opens and shows "dopo" (the level)
# returns False if the player closes the game during the animation
def apri_portone(finestra, schermo, numero, prima, dopo):
    clock = pygame.time.Clock()
    t = 0.0
    while t < CHIUSURA + ATTESA + APERTURA:
        t += clock.tick(FPS) / 1000
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return False

        if t < CHIUSURA:                       # 1) the wings close
            schermo.blit(prima, (0, 0))
            aperto = 1 - t / CHIUSURA
        elif t < CHIUSURA + ATTESA:            # 2) they stay closed for a moment
            aperto = 0
        else:                                  # 3) they open on the level
            schermo.blit(dopo, (0, 0))
            aperto = min(1, (t - CHIUSURA - ATTESA) / APERTURA)
        disegna_ante(schermo, numero, aperto)
        presenta(finestra, schermo)

    pygame.event.clear()  # no keys left in the queue at the start of the level
    return True
