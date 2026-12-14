"""Disegno di uscita, token, spuntoni, scintille e barra in alto (HUD).

E' il codice grafico che prima stava in oggetti_livello.py, spostato qui senza
cambiare l'aspetto. Le regole del gioco NON sono qui: sono in gameplay.py.
Questa classe legge soltanto i dati del dizionario `level` creato da gameplay.py.

grafica_livello.py la usa chiamando: disegna, visibile, luci, disegna_sopra, disegna_hud.
"""
import math
import random

import pygame

import gameplay
from grafica_livello import alone
from home import FONT_TESTO, LIVELLI, ORO, ORO_SCURO, PERGAMENA, disegna_medaglia, testo_inciso

# I token e l'uscita sono nel buio: si vedono solo quando Dante e' vicino (in pixel)
TOKEN_VISIBILE = 56     # da qui in poi si vede del tutto
TOKEN_INVISIBILE = 104  # piu' lontano di cosi' non si vede per niente
USCITA_VISIBILE = 64
USCITA_INVISIBILE = 120

CUORE = [".XX.XX.",
         "XXXXXXX",
         "XXXXXXX",
         ".XXXXX.",
         "..XXX..",
         "...X..."]


def disegna_cuore(dest, x, y, pieno):
    for riga, linea in enumerate(CUORE):
        for colonna, pixel in enumerate(linea):
            if pixel == "X":
                if pieno:
                    colore = (255, 140, 140) if (riga, colonna) in ((1, 1), (1, 2)) else (200, 32, 44)
                else:
                    colore = (64, 34, 36)
                dest.fill(colore, (x + colonna * 2, y + riga * 2, 2, 2))


class OggettiDisegno:
    def __init__(self, level, tile):
        self.level = level
        self.tile = tile
        self.font_hud = pygame.font.SysFont(FONT_TESTO, 15, bold=True)
        self.luce_uscita = alone(80, (170, 130, 50))
        self.luce_token = alone(36, (150, 115, 35))
        self.scintille = []      # [x, y, vx, vy, durata, eta]
        self.festeggiati = []    # celle dei token gia' raccolti per cui sono partite le scintille
        self.ultimo_tempo = level["time"]

    def rect_cella(self, cella, margine):
        return gameplay.cell_rect(cella, margine, self.tile)

    @property
    def visibile(self):
        """Dopo un colpo Dante lampeggia."""
        return self.level["invulnerable"] <= 0 or int(self.level["time"] * 14) % 2 == 0

    def aggiorna_scintille(self):
        """Muove le scintille e ne fa partire di nuove per i token appena raccolti."""
        dt = self.level["time"] - self.ultimo_tempo
        self.ultimo_tempo = self.level["time"]
        for s in self.scintille:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[3] += 60 * dt
            s[5] += dt
        self.scintille = [s for s in self.scintille if s[5] < s[4]]

        for token in self.level["tokens"]:
            if token["taken"] and token["cell"] not in self.festeggiati:
                self.festeggiati.append(token["cell"])
                cx, cy = self.rect_cella(token["cell"], 0).center
                for _ in range(26):
                    a = random.uniform(0, math.tau)
                    v = random.uniform(30, 90)
                    self.scintille.append([cx, cy, math.cos(a) * v, math.sin(a) * v - 30,
                                           random.uniform(0.4, 0.8), 0.0])

    # ------------------------------------------------------------ DISEGNO

    def disegna(self, dest):
        """Oggetti sul pavimento (vengono illuminati dalle torce come il resto)."""
        self.aggiorna_scintille()
        self.disegna_uscita(dest)
        for trappola in self.level["traps"]:
            self.disegna_spuntoni(dest, trappola)
        for token in self.level["tokens"]:
            if not token["taken"]:
                self.disegna_token(dest, token)

    def disegna_uscita(self, dest):
        visibilita = self.visibilita_uscita()
        if visibilita <= 0:
            return
        T = self.tile
        s = pygame.Surface((T, T), pygame.SRCALPHA)
        s.fill((14, 10, 10), (1, 1, T - 2, T - 2))
        # gradini che salgono verso l'alto: piu' in alto, piu' luce
        for i in range(6):
            y = 4 + i * 4
            v = 100 - i * 15
            s.fill((v, v - 8, v - 14), (5, y, T - 10, 4))
            s.fill((min(255, v + 40), v + 24, v + 6), (5, y, T - 10, 1))
        s.fill((30, 24, 24), (3, 3, 2, T - 6))
        s.fill((30, 24, 24), (T - 5, 3, 2, T - 6))
        pygame.draw.rect(s, ORO_SCURO, (1, 1, T - 2, T - 2), 2)
        for x, y in ((2, 2), (T - 4, 2), (2, T - 4), (T - 4, T - 4)):
            s.fill(ORO, (x, y, 2, 2))
        s.set_alpha(int(255 * visibilita))
        uscita = self.level["exit"]
        dest.blit(s, (uscita[0] * T, uscita[1] * T))

    def disegna_spuntoni(self, dest, trappola):
        T = self.tile
        px, py = trappola["cell"][0] * T, trappola["cell"][1] * T
        stato, k = gameplay.trap_state(self.level, trappola)
        dest.fill((24, 22, 26), (px + 3, py + 3, T - 6, T - 6))
        dest.fill((46, 44, 50), (px + 4, py + 4, T - 8, T - 8))
        tremito = random.choice((-1, 0, 1)) if stato == "warning" else 0
        for i in range(3):
            for j in range(3):
                hx, hy = px + 9 + i * 7, py + 9 + j * 7
                dest.fill((10, 8, 10), (hx - 2, hy - 1, 4, 3))
                if stato == "warning":
                    dest.fill((170, 170, 178), (hx + tremito, hy - 2, 1, 2))
                elif stato == "up":
                    altezza = int(8 * min(1, k * 8)) if k < 0.85 else int(8 * (1 - (k - 0.85) / 0.15))
                    if altezza > 0:
                        pygame.draw.polygon(dest, (120, 120, 128), [(hx, hy - altezza), (hx + 3, hy + 1), (hx, hy + 1)])
                        pygame.draw.polygon(dest, (200, 200, 208), [(hx, hy - altezza), (hx - 3, hy + 1), (hx, hy + 1)])

    def visibilita_cella(self, cella, vicino, lontano):
        """0 = invisibile (lontano da Dante), 1 = si vede del tutto."""
        cx, cy = self.rect_cella(cella, 0).center
        pos = self.level["player_pos"]
        d = math.hypot(cx - pos[0], cy - pos[1])
        return max(0.0, min(1.0, (lontano - d) / (lontano - vicino)))

    def visibilita_token(self, token):
        return self.visibilita_cella(token["cell"], TOKEN_VISIBILE, TOKEN_INVISIBILE)

    def visibilita_uscita(self):
        return self.visibilita_cella(self.level["exit"], USCITA_VISIBILE, USCITA_INVISIBILE)

    def disegna_token(self, dest, token):
        visibilita = self.visibilita_token(token)
        if visibilita <= 0:
            return
        salto = math.sin(self.level["time"] * 3 + token["phase"]) * 2
        moneta = pygame.Surface((20, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(moneta, (10, 6, 6), (4, 19, 12, 4))
        disegna_medaglia(moneta, (10, 10 + salto), 7, True)
        moneta.set_alpha(int(255 * visibilita))
        cx, cy = self.rect_cella(token["cell"], 0).center
        dest.blit(moneta, (cx - 10, cy - 12))

    def luci(self):
        """Luci in piu' per grafica_livello: [(superficie, centro)]."""
        pulsazione = 1 + 0.12 * math.sin(self.level["time"] * 3)
        luci = []
        visibilita = self.visibilita_uscita()
        if visibilita > 0:
            lato = int(self.luce_uscita.get_width() * pulsazione)
            luce = pygame.transform.scale(self.luce_uscita, (lato, lato))
            v = int(255 * visibilita)
            luce.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
            luci.append((luce, self.rect_cella(self.level["exit"], 0).center))
        for token in self.level["tokens"]:
            visibilita = 0 if token["taken"] else self.visibilita_token(token)
            if visibilita > 0:
                luce = self.luce_token.copy()
                v = int(255 * visibilita)
                luce.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
                luci.append((luce, self.rect_cella(token["cell"], 0).center))
        return luci

    def disegna_sopra(self, dest):
        """Cose luminose disegnate sopra al buio: brillii dei token, polvere d'oro dell'uscita."""
        t = self.level["time"]
        for token in self.level["tokens"]:
            if (not token["taken"] and self.visibilita_token(token) > 0.6
                    and math.sin(t * 2 + token["phase"]) > 0.93):
                cx, cy = self.rect_cella(token["cell"], 0).center
                dest.fill((255, 250, 220), (cx - 5, cy - 7, 1, 5))
                dest.fill((255, 250, 220), (cx - 7, cy - 5, 5, 1))
        ux, uy = self.rect_cella(self.level["exit"], 0).center
        for i in range(5 if self.visibilita_uscita() > 0.6 else 0):
            k = (t * 0.5 + i / 5) % 1
            x = ux + math.sin(t * 2 + i * 1.7) * 9
            dest.fill((255, 214, 120), (int(x), int(uy + 10 - k * 26), 1, 1))
        for s in self.scintille:
            k = s[5] / s[4]
            dest.fill((255, int(240 - 80 * k), int(160 - 120 * k)), (int(s[0]), int(s[1]), 2, 2))

    def disegna_hud(self, dest):
        w = dest.get_width()
        vite_max = self.level["difficulty"]["lives"]
        # targa a sinistra: vite e token
        targa = pygame.Rect(6, 5, 20 + vite_max * 18 + gameplay.TOKEN_COUNT * 18 + 12, 22)
        pygame.draw.rect(dest, (22, 16, 14), targa)
        pygame.draw.rect(dest, ORO_SCURO, targa, 2)
        x = targa.left + 8
        for v in range(vite_max):
            disegna_cuore(dest, x, targa.top + 5, v < self.level["lives"])
            x += 18
        x += 10
        for k in range(gameplay.TOKEN_COUNT):
            disegna_medaglia(dest, (x + 6, targa.centery), 6, k < self.level["collected"])
            x += 18

        # targa a destra: nome del livello
        livello = LIVELLI[self.level["index"]]
        testo = self.font_hud.render(f"Livello {livello['numero']}  ·  {livello['difficolta']}", True, PERGAMENA)
        targa = pygame.Rect(0, 5, testo.get_width() + 20, 22)
        targa.right = w - 6
        pygame.draw.rect(dest, (22, 16, 14), targa)
        pygame.draw.rect(dest, ORO_SCURO, targa, 2)
        dest.blit(testo, testo.get_rect(center=targa.center))

        lampo = self.level["red_flash"]
        if lampo > 0:
            velo = pygame.Surface(dest.get_size(), pygame.SRCALPHA)
            velo.fill((180, 20, 20, int(110 * lampo / gameplay.RED_FLASH_TIME)))
            dest.blit(velo, (0, 0))


def disegna_riepilogo(dest, cx, y, raccolti):
    """Monete raccolte e percentuale, per la schermata di fine livello."""
    totale = gameplay.TOKEN_COUNT
    for k in range(totale):
        disegna_medaglia(dest, (cx - 34 + k * 34, y), 11, k < raccolti)
    font = pygame.font.SysFont(FONT_TESTO, 19, bold=True)
    percento = round(100 * raccolti / totale)
    testo = "Completato al 100%!" if raccolti == totale else f"Completato al {percento}%"
    testo_inciso(dest, testo, font, ORO if raccolti == totale else PERGAMENA, (cx, y + 30), ombra=2)
