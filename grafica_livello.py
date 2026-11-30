"""Grafica del livello in stile antico.

- pavimento di lastre di pietra (con crepe, sassi, ossa e ragnatele)
- ombre dei muri sul pavimento e bordi dei muri piu' definiti
- torce appese ai muri
- luce: il labirinto e' in penombra, la torcia di Dante e quelle sui muri lo illuminano

Uso da main.py:
    grafica = grafica_livello.GraficaLivello(screen.get_size(), TILE)
    grafica.prepara(grid, difficolta)      # ogni volta che si crea un labirinto nuovo
    grafica.disegna(screen, player, player_img, oggetti)   # a ogni frame

`difficolta` (facoltativa) puo' cambiare ambiente, luce di Dante e numero di torce;
`oggetti` (facoltativo) e' l'OggettiLivello con uscita, token e trappole.
"""
import math
import os
import random

import pygame



def alone(raggio, colore):
    """Cerchio di luce che sfuma dolcemente fino al bordo (da sommare con BLEND_RGB_ADD)."""
    s = pygame.Surface((raggio * 2, raggio * 2))
    for r in range(raggio, 0, -2):
        k = 1 - r / raggio
        k = k * k * (3 - 2 * k)
        pygame.draw.circle(s, tuple(int(c * k) for c in colore), (raggio, raggio), r)
    return s

# LUCE: alzare AMBIENTE per un labirinto meno buio (255, 255, 255 = nessuna ombra)
AMBIENTE = (80, 70, 88)
LUCE_DANTE = (255, 190, 120)
LUCE_TORCE = (175, 105, 45)
RAGGIO_LUCE_DANTE = 200
RAGGIO_LUCE_TORCE = 80
NUMERO_TORCE = 10

# dove si trova la fiamma della torcia nello sprite di Dante (rispetto al centro)
FIAMMA_DANTE = (-10, -11)

GIUNTA = (16, 13, 15)
CREPA = (14, 11, 13)


def sfumatura(larghezza, altezza, verticale, alpha_max):
    """Striscia d'ombra che sfuma: serve per l'ombra dei muri sul pavimento."""
    s = pygame.Surface((larghezza, altezza), pygame.SRCALPHA)
    lunghezza = altezza if verticale else larghezza
    for i in range(lunghezza):
        alpha = int(alpha_max * (1 - i / lunghezza) ** 1.6)
        if verticale:
            pygame.draw.line(s, (0, 0, 0, alpha), (0, i), (larghezza, i))
        else:
            pygame.draw.line(s, (0, 0, 0, alpha), (i, 0), (i, altezza))
    return s


class Fiamma:
    """Fiamma a pixel (per le torce sui muri e per la torcia di Dante)."""

    def __init__(self, grandezza=4, quantita=2):
        self.grandezza = grandezza
        self.quantita = quantita
        self.particelle = []  # [x, y, vx, vy, durata, eta]

    def aggiorna(self, dt, x, y):
        for _ in range(self.quantita):
            self.particelle.append([x + random.uniform(-1.5, 1.5), y, random.uniform(-5, 5),
                                    random.uniform(-38, -22), random.uniform(0.2, 0.38), 0.0])
        for p in self.particelle:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[5] += dt
        self.particelle = [p for p in self.particelle if p[5] < p[4]]

    def disegna(self, dest):
        for p in self.particelle:
            k = p[5] / p[4]
            colore = (255, 236, 160) if k < 0.3 else (255, 150, 40) if k < 0.65 else (190, 56, 20)
            lato = max(1, int(self.grandezza * (1 - k)) + 1)
            dest.fill(colore, (int(p[0]) - lato // 2, int(p[1]) - lato // 2, lato, lato))


class GraficaLivello:
    def __init__(self, size, tile):
        self.w, self.h = size
        self.tile = tile
        self.muri = []
        for i in range(1, 6):
            img = pygame.image.load(os.path.join("texture", "walls", f"{i}.png")).convert()
            self.muri.append(pygame.transform.scale(img, (tile, tile)))

        self.statico = pygame.Surface(size)   # tutto quello che non si muove
        self.luce = pygame.Surface(size)      # mappa della luce, rifatta a ogni frame
        self.luce_dante = alone(RAGGIO_LUCE_DANTE, LUCE_DANTE)
        self.luce_torcia = alone(RAGGIO_LUCE_TORCE, LUCE_TORCE)
        self.ombra_sopra = sfumatura(tile, 12, True, 150)
        self.ombra_sinistra = sfumatura(8, tile, False, 110)
        self.vignetta = self.crea_vignetta()

        self.torce = []          # [(x, y), Fiamma, fase]
        self.fiamma_dante = Fiamma(grandezza=3, quantita=1)
        self.braci = []          # scintille che salgono dalla torcia di Dante
        self.ultimo = pygame.time.get_ticks()
        self.ambiente = AMBIENTE
        self.numero_torce = NUMERO_TORCE

    def crea_vignetta(self):
        s = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        bordo = 70
        for i in range(0, bordo, 3):
            alpha = int(110 * (1 - i / bordo) ** 2)
            pygame.draw.rect(s, (0, 0, 0, alpha), (i, i, self.w - 2 * i, self.h - 2 * i), 3)
        return s

    # ------------------------------------------------------------ PREPARAZIONE

    def prepara(self, grid, difficolta=None):
        """Disegna una volta sola tutta la parte fissa del labirinto."""
        d = difficolta or {}
        self.ambiente = d.get("ambiente", AMBIENTE)
        self.numero_torce = d.get("torce", NUMERO_TORCE)
        raggio = d.get("luce", RAGGIO_LUCE_DANTE)
        if self.luce_dante.get_width() != raggio * 2:
            self.luce_dante = alone(raggio, LUCE_DANTE)
        T = self.tile
        righe, colonne = len(grid), len(grid[0])
        rng = random.Random()

        def muro(x, y):
            return not (0 <= x < colonne and 0 <= y < righe) or grid[y][x] >= 1

        s = self.statico
        for y in range(righe):
            for x in range(colonne):
                if muro(x, y):
                    texture = self.muri[grid[y][x] - 1]
                    if rng.random() < 0.03:          # ogni tanto un teschio nel muro
                        texture = self.muri[4]
                    s.blit(texture, (x * T, y * T))
                else:
                    self.disegna_lastra(s, x * T, y * T, rng)

        # ombre dei muri sul pavimento
        for y in range(righe):
            for x in range(colonne):
                if not muro(x, y):
                    if muro(x, y - 1):
                        s.blit(self.ombra_sopra, (x * T, y * T))
                    if muro(x - 1, y):
                        s.blit(self.ombra_sinistra, (x * T, y * T))

        # bordi dei muri: scuri verso il pavimento, chiari dove arriva la luce dall'alto
        for y in range(righe):
            for x in range(colonne):
                if not muro(x, y):
                    continue
                px, py = x * T, y * T
                if not muro(x, y + 1):
                    s.fill((24, 16, 18), (px, py + T - 4, T, 4))      # faccia del muro in ombra
                    s.fill((60, 42, 44), (px, py + T - 5, T, 1))
                if not muro(x, y - 1):
                    s.fill((150, 118, 112), (px, py, T, 1))           # spigolo illuminato
                if not muro(x - 1, y):
                    s.fill((22, 14, 16), (px, py, 2, T))
                if not muro(x + 1, y):
                    s.fill((22, 14, 16), (px + T - 2, py, 2, T))

        # decorazioni sul pavimento (non sulla casella di partenza)
        for y in range(righe):
            for x in range(colonne):
                if muro(x, y) or (x, y) == (1, 1):
                    continue
                px, py = x * T, y * T
                if muro(x - 1, y) and muro(x, y - 1) and rng.random() < 0.45:
                    self.disegna_ragnatela(s, px, py, 1, rng)
                elif muro(x + 1, y) and muro(x, y - 1) and rng.random() < 0.3:
                    self.disegna_ragnatela(s, px + T, py, -1, rng)
                caso = rng.random()
                if caso < 0.10:
                    self.disegna_crepa(s, px, py, rng)
                elif caso < 0.22:
                    self.disegna_sassi(s, px, py, rng)
                elif caso < 0.26:
                    self.disegna_ossa(s, px, py, rng)
                elif caso < 0.28:
                    self.disegna_teschio(s, px + rng.randint(10, 22), py + rng.randint(12, 22))

        # torce sui muri: muro con il pavimento sotto, lontane tra loro
        candidati = [(x, y) for y in range(1, righe - 1) for x in range(colonne)
                     if muro(x, y) and not muro(x, y + 1)]
        rng.shuffle(candidati)
        scelte = []
        for x, y in candidati:
            if all(abs(x - a) + abs(y - b) >= 6 for a, b in scelte):
                scelte.append((x, y))
            if len(scelte) >= self.numero_torce:
                break
        self.torce = []
        for x, y in scelte:
            cx, base = x * T + T // 2, (y + 1) * T - 6
            s.fill((36, 36, 40), (cx - 5, base, 10, 3))          # supporto di ferro
            s.fill((96, 62, 32), (cx - 1, base - 9, 3, 10))      # manico
            s.fill((30, 30, 34), (cx - 3, base - 11, 7, 3))      # coppa
            self.torce.append(((cx, base - 12), Fiamma(), random.uniform(0, 6.28)))

    def disegna_lastra(self, s, px, py, rng):
        """Quattro lastre di pietra per casella, con giunte e granuli."""
        T = self.tile
        meta = T // 2
        s.fill(GIUNTA, (px, py, T, T))
        base = rng.randint(32, 40)
        for ox in (0, meta):
            for oy in (0, meta):
                v = base + rng.randint(-5, 5)
                colore = (v, v - 4, v - 1)
                s.fill(colore, (px + ox + 1, py + oy + 1, meta - 2, meta - 2))
                s.fill((v + 8, v + 4, v + 6), (px + ox + 1, py + oy + 1, meta - 2, 1))
        for _ in range(7):
            v = base + rng.choice([-10, -7, 9, 12])
            s.fill((v, v - 4, v - 1), (px + rng.randint(1, T - 3), py + rng.randint(1, T - 3), 1, 1))

    def disegna_crepa(self, s, px, py, rng):
        punti = [(px + rng.randint(4, 12), py + rng.randint(4, 12))]
        for _ in range(3):
            x, y = punti[-1]
            punti.append((min(px + 30, x + rng.randint(2, 8)), min(py + 30, y + rng.randint(-3, 8))))
        pygame.draw.lines(s, CREPA, False, punti, 1)

    def disegna_sassi(self, s, px, py, rng):
        for _ in range(rng.randint(2, 4)):
            x, y = px + rng.randint(4, 26), py + rng.randint(6, 26)
            s.fill((70, 64, 64), (x, y, 3, 2))
            s.fill((95, 88, 86), (x, y, 2, 1))
            s.fill((18, 14, 16), (x, y + 2, 3, 1))

    def disegna_ossa(self, s, px, py, rng):
        x, y = px + rng.randint(6, 14), py + rng.randint(10, 22)
        dx, dy = rng.choice([(10, 2), (9, -3), (8, 5)])
        pygame.draw.line(s, (40, 34, 32), (x + 1, y + 1), (x + dx + 1, y + dy + 1), 2)
        pygame.draw.line(s, (196, 186, 162), (x, y), (x + dx, y + dy), 2)
        for ex, ey in ((x, y), (x + dx, y + dy)):
            s.fill((214, 204, 180), (ex - 1, ey - 1, 3, 3))

    def disegna_teschio(self, s, x, y):
        pygame.draw.circle(s, (40, 34, 32), (x + 1, y + 1), 4)
        pygame.draw.circle(s, (206, 196, 172), (x, y), 4)
        s.fill((206, 196, 172), (x - 2, y + 2, 5, 3))
        s.fill((30, 22, 22), (x - 2, y - 1, 2, 2))
        s.fill((30, 22, 22), (x + 1, y - 1, 2, 2))
        s.fill((30, 22, 22), (x, y + 2, 1, 1))

    def disegna_ragnatela(self, s, x, y, verso, rng):
        rete = pygame.Surface((14, 14), pygame.SRCALPHA)
        colore = (170, 170, 176, 95)
        for fine in ((13, 3), (10, 10), (3, 13), (13, 0), (0, 13)):
            pygame.draw.line(rete, colore, (0, 0), fine)
        for r in (5, 9):
            pygame.draw.arc(rete, colore, (-r, -r, 2 * r, 2 * r), -math.pi / 2, 0)
        if verso < 0:
            rete = pygame.transform.flip(rete, True, False)
            x -= 14
        s.blit(rete, (x, y))

    # ------------------------------------------------------------ OGNI FRAME

    def disegna(self, dest, giocatore, immagine, oggetti=None):
        ora = pygame.time.get_ticks()
        dt = min(0.05, (ora - self.ultimo) / 1000)
        self.ultimo = ora
        t = ora / 1000

        dest.blit(self.statico, (0, 0))
        if oggetti is not None:
            oggetti.disegna(dest)
        if oggetti is None or oggetti.visibile:
            dest.blit(immagine, immagine.get_rect(center=giocatore.center))

        # mappa della luce: penombra + cerchi di luce, poi moltiplicata sull'immagine
        self.luce.fill(self.ambiente)
        if oggetti is not None:
            for luce, centro in oggetti.luci():
                self.luce.blit(luce, luce.get_rect(center=centro), special_flags=pygame.BLEND_RGB_ADD)
        fx, fy = giocatore.centerx + FIAMMA_DANTE[0], giocatore.centery + FIAMMA_DANTE[1]
        tremolio = 1 + 0.04 * math.sin(t * 11) + 0.025 * math.sin(t * 27)
        lato = int(self.luce_dante.get_width() * tremolio)
        luce = pygame.transform.scale(self.luce_dante, (lato, lato))
        self.luce.blit(luce, luce.get_rect(center=(fx + 6, fy + 8)), special_flags=pygame.BLEND_RGB_ADD)
        for (x, y), _, fase in self.torce:
            tremolio = 1 + 0.06 * math.sin(t * 9 + fase) + 0.04 * math.sin(t * 23 + fase)
            lato = int(self.luce_torcia.get_width() * tremolio)
            luce = pygame.transform.scale(self.luce_torcia, (lato, lato))
            self.luce.blit(luce, luce.get_rect(center=(x, y + 10)), special_flags=pygame.BLEND_RGB_ADD)
        dest.blit(self.luce, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

        # fiamme e braci sopra la luce (cosi' restano brillanti)
        for (x, y), fiamma, _ in self.torce:
            fiamma.aggiorna(dt, x, y)
            fiamma.disegna(dest)
        self.fiamma_dante.aggiorna(dt, fx, fy)
        self.fiamma_dante.disegna(dest)

        if random.random() < 0.25:
            self.braci.append([fx, fy, random.uniform(-10, 10), random.uniform(-30, -15),
                               random.uniform(0.6, 1.2), 0.0])
        for b in self.braci:
            b[0] += (b[2] + math.sin(t * 5 + b[4] * 10) * 8) * dt
            b[1] += b[3] * dt
            b[5] += dt
        self.braci = [b for b in self.braci if b[5] < b[4]]
        for b in self.braci:
            k = b[5] / b[4]
            dest.fill((255, int(170 - 110 * k), 40), (int(b[0]), int(b[1]), 1, 1))

        if oggetti is not None:
            oggetti.disegna_sopra(dest)

        dest.blit(self.vignetta, (0, 0))
        if oggetti is not None:
            oggetti.disegna_hud(dest)
