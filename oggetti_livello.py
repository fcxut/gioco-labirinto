"""Uscita, token, trappole e vite di un livello.

- USCITA: una scala che sale, nella casella piu' lontana dalla partenza.
  E' nascosta nel buio come i token. Salirci sopra completa il livello.
- TOKEN: tre monete d'oro nascoste nei vicoli ciechi. Prenderle tutte = livello al 100%.
  Sono nel buio: si vedono solo quando Dante ci arriva vicino con la torcia.
- TRAPPOLE (tre tipi, mescolati): se ti colpiscono perdi una vita; a zero vite il livello e' perso.
    * spuntoni: escono dal pavimento a ritmo; prima di uscire tremano.
    * bocca di fuoco: una grata che fuma e si arrossa, poi sputa una colonna di fiamme.
    * pavimento che crolla: una lastra crepata; se ci passi sopra trema e dopo poco crolla,
      lasciando un buco per qualche secondo.

La difficolta' (numero di trappole, velocita', buio) dipende dal livello scelto.

Uso da main.py:
    oggetti = oggetti_livello.OggettiLivello(grid, indice_livello, TILE)
    esito = oggetti.aggiorna(player, 1 / FPS)   # None, "uscita" oppure "morto"
"""
import math
import random
from collections import deque

import pygame

from grafica_livello import alone
from home import FONT_TESTO, LIVELLI, ORO, ORO_SCURO, PERGAMENA, disegna_medaglia, testo_inciso

# Una riga per livello (I, II, III)
DIFFICOLTA = [
    # trappole: quante | ciclo: ogni quanti secondi escono | alzate: per quanto restano fuori
    # ambiente/luce/torce: quanto e' buio il labirinto (vedi grafica_livello.py)
    {"trappole": 4, "ciclo": 3.0, "alzate": 0.9, "vite": 3,
     "ambiente": (92, 80, 98), "luce": 210, "torce": 12},
    {"trappole": 9, "ciclo": 2.4, "alzate": 1.0, "vite": 3,
     "ambiente": (64, 56, 72), "luce": 190, "torce": 8},
    {"trappole": 14, "ciclo": 2.0, "alzate": 0.9, "vite": 3,
     "ambiente": (40, 35, 48), "luce": 170, "torce": 5},
]

# I token sono nascosti nel buio: si vedono solo quando Dante e' vicino (in pixel)
TOKEN_VISIBILE = 56     # da qui in poi si vede del tutto
TOKEN_INVISIBILE = 104  # piu' lontano di cosi' non si vede per niente
USCITA_VISIBILE = 64    # lo stesso per l'uscita
USCITA_INVISIBILE = 120

AVVISO = 0.45          # secondi in cui gli spuntoni tremano prima di uscire
AVVISO_FUOCO = 0.6     # secondi in cui la grata fuma prima delle fiamme
CROLLO_CREPA = 0.55    # secondi tra quando ci metti piede e quando crolla
CROLLO_APERTO = 2.2    # secondi in cui il buco resta aperto
TIPI_TRAPPOLA = ("spuntoni", "fuoco", "crollo")
INVULNERABILE = 1.3    # secondi senza danni dopo un colpo
NUMERO_TOKEN = 3

VICINI = ((1, 0), (-1, 0), (0, 1), (0, -1))

CUORE = [".XX.XX.",
         "XXXXXXX",
         "XXXXXXX",
         ".XXXXX.",
         "..XXX..",
         "...X..."]


def distanza(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def scegli_lontane(candidati, quante, distanza_minima, da_evitare):
    """Prende fino a `quante` caselle, lontane tra loro e da quelle da evitare."""
    scelte = []
    for c in candidati:
        if len(scelte) >= quante:
            break
        if c in scelte:
            continue
        if all(distanza(c, altra) >= distanza_minima for altra in scelte + da_evitare):
            scelte.append(c)
    return scelte


def disegna_cuore(dest, x, y, pieno):
    for riga, linea in enumerate(CUORE):
        for colonna, pixel in enumerate(linea):
            if pixel == "X":
                if pieno:
                    colore = (255, 140, 140) if (riga, colonna) in ((1, 1), (1, 2)) else (200, 32, 44)
                else:
                    colore = (64, 34, 36)
                dest.fill(colore, (x + colonna * 2, y + riga * 2, 2, 2))


class OggettiLivello:
    def __init__(self, grid, indice, tile):
        self.indice = indice
        self.d = DIFFICOLTA[indice]
        self.tile = tile
        self.vite = self.d["vite"]
        self.raccolti = 0
        self.t = 0.0
        self.invulnerabile = 0.0
        self.lampo_rosso = 0.0
        self.scintille = []   # [x, y, vx, vy, durata, eta]
        self.pos_giocatore = (1 * tile + tile // 2, 1 * tile + tile // 2)
        self.font_hud = pygame.font.SysFont(FONT_TESTO, 15, bold=True)
        self.luce_uscita = alone(80, (170, 130, 50))
        self.luce_token = alone(36, (150, 115, 35))
        self.luce_fuoco = alone(70, (230, 110, 30))
        self.luce_brace = alone(30, (130, 40, 10))
        self.fiamme = []      # particelle delle bocche di fuoco: [x, y, vx, vy, durata, eta, tipo]
        self.detriti = []     # pezzi di pavimento che cadono nei buchi

        righe, colonne = len(grid), len(grid[0])

        def libero(c):
            return 0 <= c[0] < colonne and 0 <= c[1] < righe and grid[c[1]][c[0]] == 0

        def vicini(c):
            return [(c[0] + dx, c[1] + dy) for dx, dy in VICINI if libero((c[0] + dx, c[1] + dy))]

        # distanza (in passi) di ogni casella dalla partenza
        partenza = (1, 1)
        passi = {partenza: 0}
        coda = deque([partenza])
        while coda:
            c = coda.popleft()
            for n in vicini(c):
                if n not in passi:
                    passi[n] = passi[c] + 1
                    coda.append(n)
        celle = list(passi)
        rng = random.Random()

        # uscita: la casella piu' lontana dalla partenza
        self.uscita = max(celle, key=passi.get)

        # token: prima i vicoli ciechi lontani, poi (se non bastano) caselle qualsiasi
        vicoli = [c for c in celle if len(vicini(c)) == 1 and passi[c] >= 5
                  and c not in (partenza, self.uscita)]
        rng.shuffle(vicoli)
        vicoli.sort(key=passi.get, reverse=True)
        altre = [c for c in celle if passi[c] >= 5 and c != self.uscita]
        rng.shuffle(altre)
        token = []
        for distanza_minima in (7, 5, 3, 1):
            token = scegli_lontane(vicoli + altre, NUMERO_TOKEN, distanza_minima, [self.uscita, partenza])
            if len(token) == NUMERO_TOKEN:
                break
        self.token = [{"cella": c, "preso": False, "fase": rng.uniform(0, 6.28)} for c in token]

        # trappole: nei corridoi dritti, lontano dalla partenza, dai token e dall'uscita
        def corridoio(c):
            v = vicini(c)
            return len(v) == 2 and (v[0][0] == v[1][0] or v[0][1] == v[1][1])

        candidati = [c for c in celle if corridoio(c) and passi[c] >= 4
                     and all(distanza(c, x) >= 2 for x in token + [self.uscita])]
        rng.shuffle(candidati)
        trappole = scegli_lontane(candidati, self.d["trappole"], 3, [])
        tipi = [TIPI_TRAPPOLA[i % len(TIPI_TRAPPOLA)] for i in range(len(trappole))]
        rng.shuffle(tipi)
        self.trappole = []
        for c, tipo in zip(trappole, tipi):
            crepe = []  # crepe leggere della lastra che crolla (sempre uguali per quella lastra)
            for _ in range(3):
                x, y = rng.randint(6, 26), rng.randint(6, 26)
                crepe.append([(x, y), (x + rng.randint(-7, 7), y + rng.randint(-7, 7)),
                              (x + rng.randint(-10, 10), y + rng.randint(-10, 10))])
            self.trappole.append({"cella": c, "tipo": tipo, "fase": rng.uniform(0, 4),
                                  "stato": "intatto", "timer": 0.0, "crepe": crepe})

    # ------------------------------------------------------------ LOGICA

    def rect_cella(self, cella, margine):
        T = self.tile
        return pygame.Rect(cella[0] * T, cella[1] * T, T, T).inflate(-2 * margine, -2 * margine)

    def stato_trappola(self, trappola):
        """Stato e avanzamento 0..1 della fase.

        spuntoni e fuoco: "giu" | "avviso" | "su"
        crollo: "intatto" | "crepa" | "aperto"
        """
        if trappola["tipo"] == "crollo":
            durata = {"intatto": 1, "crepa": CROLLO_CREPA, "aperto": CROLLO_APERTO}[trappola["stato"]]
            return trappola["stato"], min(1.0, trappola["timer"] / durata)
        if trappola["tipo"] == "fuoco":
            ciclo, su, avviso = self.d["ciclo"] * 1.25, self.d["alzate"] * 1.2, AVVISO_FUOCO
        else:
            ciclo, su, avviso = self.d["ciclo"], self.d["alzate"], AVVISO
        m = (self.t + trappola["fase"]) % ciclo
        inizio_avviso = ciclo - su - avviso
        if m < inizio_avviso:
            return "giu", m / inizio_avviso
        if m < ciclo - su:
            return "avviso", (m - inizio_avviso) / avviso
        return "su", (m - (ciclo - su)) / su

    def pericolosa(self, trappola):
        stato, _ = self.stato_trappola(trappola)
        return stato in ("su", "aperto")

    def aggiorna_trappole(self, giocatore, dt):
        for tr in self.trappole:
            cx, cy = self.rect_cella(tr["cella"], 0).center
            if tr["tipo"] == "crollo":
                tr["timer"] += dt
                if tr["stato"] == "intatto" and giocatore.colliderect(self.rect_cella(tr["cella"], 8)):
                    tr["stato"], tr["timer"] = "crepa", 0.0
                elif tr["stato"] == "crepa" and tr["timer"] >= CROLLO_CREPA:
                    tr["stato"], tr["timer"] = "aperto", 0.0
                    for _ in range(14):
                        self.detriti.append([cx + random.uniform(-11, 11), cy + random.uniform(-11, 11),
                                             random.uniform(0.5, 0.9), 0.0, random.choice((2, 3))])
                elif tr["stato"] == "aperto" and tr["timer"] >= CROLLO_APERTO:
                    tr["stato"], tr["timer"] = "intatto", 0.0
            elif tr["tipo"] == "fuoco":
                stato, _ = self.stato_trappola(tr)
                if stato == "su":
                    for _ in range(5):
                        self.fiamme.append([cx + random.uniform(-9, 9), cy + random.uniform(-2, 9),
                                            random.uniform(-12, 12), random.uniform(-95, -55),
                                            random.uniform(0.22, 0.42), 0.0, "fuoco"])
                elif stato == "avviso" and random.random() < 0.35:
                    self.fiamme.append([cx + random.uniform(-6, 6), cy + random.uniform(-2, 4),
                                        random.uniform(-6, 6), random.uniform(-30, -15),
                                        random.uniform(0.5, 0.9), 0.0, "fumo"])
        for f in self.fiamme:
            f[0] += f[2] * dt
            f[1] += f[3] * dt
            f[5] += dt
        self.fiamme = [f for f in self.fiamme if f[5] < f[4]]
        for d in self.detriti:
            d[3] += dt
        self.detriti = [d for d in self.detriti if d[3] < d[2]]

    @property
    def visibile(self):
        """Dopo un colpo Dante lampeggia."""
        return self.invulnerabile <= 0 or int(self.t * 14) % 2 == 0

    @property
    def percentuale(self):
        return round(100 * self.raccolti / NUMERO_TOKEN)

    def aggiorna(self, giocatore, dt):
        self.t += dt
        self.pos_giocatore = giocatore.center
        self.invulnerabile = max(0.0, self.invulnerabile - dt)
        self.lampo_rosso = max(0.0, self.lampo_rosso - dt)

        for s in self.scintille:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[3] += 60 * dt
            s[5] += dt
        self.scintille = [s for s in self.scintille if s[5] < s[4]]

        for token in self.token:
            if not token["preso"] and giocatore.colliderect(self.rect_cella(token["cella"], 8)):
                token["preso"] = True
                self.raccolti += 1
                cx, cy = self.rect_cella(token["cella"], 0).center
                for _ in range(26):
                    a = random.uniform(0, math.tau)
                    v = random.uniform(30, 90)
                    self.scintille.append([cx, cy, math.cos(a) * v, math.sin(a) * v - 30,
                                           random.uniform(0.4, 0.8), 0.0])

        self.aggiorna_trappole(giocatore, dt)
        if self.invulnerabile <= 0:
            for trappola in self.trappole:
                margine = 8 if trappola["tipo"] == "crollo" else 5
                if self.pericolosa(trappola) and giocatore.colliderect(self.rect_cella(trappola["cella"], margine)):
                    self.vite -= 1
                    self.invulnerabile = INVULNERABILE
                    self.lampo_rosso = 0.35
                    if self.vite <= 0:
                        return "morto"
                    break

        if giocatore.colliderect(self.rect_cella(self.uscita, 6)):  # appena ci metti piede
            return "uscita"
        return None

    # ------------------------------------------------------------ DISEGNO

    def disegna(self, dest):
        """Oggetti sul pavimento (vengono illuminati dalle torce come il resto)."""
        self.disegna_uscita(dest)
        for trappola in self.trappole:
            self.disegna_trappola(dest, trappola)
        for token in self.token:
            if not token["preso"]:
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
        dest.blit(s, (self.uscita[0] * T, self.uscita[1] * T))

    def disegna_trappola(self, dest, trappola):
        if trappola["tipo"] == "fuoco":
            self.disegna_bocca_di_fuoco(dest, trappola)
        elif trappola["tipo"] == "crollo":
            self.disegna_crollo(dest, trappola)
        else:
            self.disegna_spuntoni(dest, trappola)

    def disegna_bocca_di_fuoco(self, dest, trappola):
        T = self.tile
        px, py = trappola["cella"][0] * T, trappola["cella"][1] * T
        cx, cy = px + T // 2, py + T // 2
        stato, k = self.stato_trappola(trappola)
        dest.fill((24, 20, 20), (px + 3, py + 3, T - 6, T - 6))
        dest.fill((52, 44, 40), (px + 4, py + 4, T - 8, T - 8))
        pygame.draw.circle(dest, (96, 66, 34), (cx, cy), 11)     # anello di bronzo
        pygame.draw.circle(dest, (140, 100, 50), (cx - 1, cy - 1), 11, 1)
        if stato == "su":
            bocca = (255, 190, 80)
        elif stato == "avviso":
            bocca = (int(60 + 160 * k), int(20 + 40 * k), 10)   # la grata si arrossa
        else:
            bocca = (14, 10, 8)
        pygame.draw.circle(dest, bocca, (cx, cy), 8)
        for dx in (-4, 0, 4):                                    # grata
            dest.fill((60, 44, 26), (cx + dx - 1, cy - 7, 2, 14))

    def disegna_crollo(self, dest, trappola):
        T = self.tile
        px, py = trappola["cella"][0] * T, trappola["cella"][1] * T
        stato, k = self.stato_trappola(trappola)
        if stato == "aperto":
            dest.fill((52, 46, 48), (px + 1, py + 1, T - 2, T - 2))   # bordo del buco
            dest.fill((14, 10, 12), (px + 3, py + 3, T - 6, T - 6))
            dest.fill((0, 0, 0), (px + 6, py + 6, T - 12, T - 12))
            for d in self.detriti:                                    # pezzi che cadono e spariscono
                if pygame.Rect(px, py, T, T).collidepoint(d[0], d[1]):
                    scala = 1 - d[3] / d[2]
                    lato = max(1, int(d[4] * scala))
                    v = int(80 * scala)
                    dest.fill((v, max(0, v - 6), max(0, v - 4)), (int(d[0]), int(d[1]), lato, lato))
            return
        tremito = random.choice((-1, 0, 1)) if stato == "crepa" else 0
        colore = (22, 17, 19) if stato == "intatto" else (10, 7, 8)
        for crepa in trappola["crepe"][: 1 if stato == "intatto" else 3]:
            punti = [(px + x + tremito, py + y) for x, y in crepa]
            pygame.draw.lines(dest, colore, False, punti, 1)
        if stato == "crepa":
            for _ in range(2):  # polvere che cade dalle crepe
                dest.fill((90, 80, 76), (px + random.randint(4, T - 5), py + random.randint(4, T - 5), 1, 1))

    def disegna_spuntoni(self, dest, trappola):
        T = self.tile
        px, py = trappola["cella"][0] * T, trappola["cella"][1] * T
        stato, k = self.stato_trappola(trappola)
        dest.fill((24, 22, 26), (px + 3, py + 3, T - 6, T - 6))
        dest.fill((46, 44, 50), (px + 4, py + 4, T - 8, T - 8))
        tremito = random.choice((-1, 0, 1)) if stato == "avviso" else 0
        for i in range(3):
            for j in range(3):
                hx, hy = px + 9 + i * 7, py + 9 + j * 7
                dest.fill((10, 8, 10), (hx - 2, hy - 1, 4, 3))
                if stato == "avviso":
                    dest.fill((170, 170, 178), (hx + tremito, hy - 2, 1, 2))
                elif stato == "su":
                    altezza = int(8 * min(1, k * 8)) if k < 0.85 else int(8 * (1 - (k - 0.85) / 0.15))
                    if altezza > 0:
                        pygame.draw.polygon(dest, (120, 120, 128), [(hx, hy - altezza), (hx + 3, hy + 1), (hx, hy + 1)])
                        pygame.draw.polygon(dest, (200, 200, 208), [(hx, hy - altezza), (hx - 3, hy + 1), (hx, hy + 1)])

    def visibilita_cella(self, cella, vicino, lontano):
        """0 = invisibile (lontano da Dante), 1 = si vede del tutto."""
        cx, cy = self.rect_cella(cella, 0).center
        d = math.hypot(cx - self.pos_giocatore[0], cy - self.pos_giocatore[1])
        return max(0.0, min(1.0, (lontano - d) / (lontano - vicino)))

    def visibilita_token(self, token):
        return self.visibilita_cella(token["cella"], TOKEN_VISIBILE, TOKEN_INVISIBILE)

    def visibilita_uscita(self):
        return self.visibilita_cella(self.uscita, USCITA_VISIBILE, USCITA_INVISIBILE)

    def disegna_token(self, dest, token):
        visibilita = self.visibilita_token(token)
        if visibilita <= 0:
            return
        salto = math.sin(self.t * 3 + token["fase"]) * 2
        moneta = pygame.Surface((20, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(moneta, (10, 6, 6), (4, 19, 12, 4))
        disegna_medaglia(moneta, (10, 10 + salto), 7, True)
        moneta.set_alpha(int(255 * visibilita))
        cx, cy = self.rect_cella(token["cella"], 0).center
        dest.blit(moneta, (cx - 10, cy - 12))

    def luci(self):
        """Luci in piu' per grafica_livello: [(superficie, centro)]."""
        T = self.tile
        pulsazione = 1 + 0.12 * math.sin(self.t * 3)
        luci = []
        visibilita = self.visibilita_uscita()
        if visibilita > 0:
            lato = int(self.luce_uscita.get_width() * pulsazione)
            luce = pygame.transform.scale(self.luce_uscita, (lato, lato))
            v = int(255 * visibilita)
            luce.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
            luci.append((luce, self.rect_cella(self.uscita, 0).center))
        for trappola in self.trappole:
            if trappola["tipo"] == "fuoco":
                stato, k = self.stato_trappola(trappola)
                centro = self.rect_cella(trappola["cella"], 0).center
                if stato == "su":
                    tremolio = 0.9 + 0.1 * math.sin(self.t * 30 + trappola["fase"])
                    lato = int(self.luce_fuoco.get_width() * tremolio)
                    luci.append((pygame.transform.scale(self.luce_fuoco, (lato, lato)), (centro[0], centro[1] - 8)))
                elif stato == "avviso":
                    luce = self.luce_brace.copy()
                    v = int(255 * k)
                    luce.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
                    luci.append((luce, centro))
        for token in self.token:
            visibilita = 0 if token["preso"] else self.visibilita_token(token)
            if visibilita > 0:
                luce = self.luce_token.copy()
                v = int(255 * visibilita)
                luce.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
                luci.append((luce, self.rect_cella(token["cella"], 0).center))
        return luci

    def disegna_sopra(self, dest):
        """Cose luminose disegnate sopra al buio: brillii dei token, polvere d'oro dell'uscita."""
        for token in self.token:
            if (not token["preso"] and self.visibilita_token(token) > 0.6
                    and math.sin(self.t * 2 + token["fase"]) > 0.93):
                cx, cy = self.rect_cella(token["cella"], 0).center
                dest.fill((255, 250, 220), (cx - 5, cy - 7, 1, 5))
                dest.fill((255, 250, 220), (cx - 7, cy - 5, 5, 1))
        ux, uy = self.rect_cella(self.uscita, 0).center
        for i in range(5 if self.visibilita_uscita() > 0.6 else 0):
            k = (self.t * 0.5 + i / 5) % 1
            x = ux + math.sin(self.t * 2 + i * 1.7) * 9
            dest.fill((255, 214, 120), (int(x), int(uy + 10 - k * 26), 1, 1))
        for s in self.scintille:
            k = s[5] / s[4]
            dest.fill((255, int(240 - 80 * k), int(160 - 120 * k)), (int(s[0]), int(s[1]), 2, 2))
        for f in self.fiamme:
            k = f[5] / f[4]
            if f[6] == "fumo":
                v = int(70 * (1 - k))
                dest.fill((v + 20, v + 10, v + 6), (int(f[0]), int(f[1]), 2, 2))
                continue
            colore = (255, 240, 170) if k < 0.25 else (255, 160, 40) if k < 0.6 else (200, 60, 20)
            lato = max(1, int(6 * (1 - k)) + 1)
            dest.fill(colore, (int(f[0]) - lato // 2, int(f[1]) - lato // 2, lato, lato))

    def disegna_hud(self, dest):
        w = dest.get_width()
        # targa a sinistra: vite e token
        targa = pygame.Rect(6, 5, 20 + self.d["vite"] * 18 + NUMERO_TOKEN * 18 + 12, 22)
        pygame.draw.rect(dest, (22, 16, 14), targa)
        pygame.draw.rect(dest, ORO_SCURO, targa, 2)
        x = targa.left + 8
        for v in range(self.d["vite"]):
            disegna_cuore(dest, x, targa.top + 5, v < self.vite)
            x += 18
        x += 10
        for k in range(NUMERO_TOKEN):
            disegna_medaglia(dest, (x + 6, targa.centery), 6, k < self.raccolti)
            x += 18

        # targa a destra: nome del livello
        livello = LIVELLI[self.indice]
        testo = self.font_hud.render(f"Livello {livello['numero']}  ·  {livello['difficolta']}", True, PERGAMENA)
        targa = pygame.Rect(0, 5, testo.get_width() + 20, 22)
        targa.right = w - 6
        pygame.draw.rect(dest, (22, 16, 14), targa)
        pygame.draw.rect(dest, ORO_SCURO, targa, 2)
        dest.blit(testo, testo.get_rect(center=targa.center))

        if self.lampo_rosso > 0:
            velo = pygame.Surface(dest.get_size(), pygame.SRCALPHA)
            velo.fill((180, 20, 20, int(110 * self.lampo_rosso / 0.35)))
            dest.blit(velo, (0, 0))


def disegna_riepilogo(dest, cx, y, raccolti):
    """Monete raccolte e percentuale, per la schermata di fine livello."""
    for k in range(NUMERO_TOKEN):
        disegna_medaglia(dest, (cx - 34 + k * 34, y), 11, k < raccolti)
    font = pygame.font.SysFont(FONT_TESTO, 19, bold=True)
    percento = round(100 * raccolti / NUMERO_TOKEN)
    testo = "Completato al 100%!" if raccolti == NUMERO_TOKEN else f"Completato al {percento}%"
    testo_inciso(dest, testo, font, ORO if raccolti == NUMERO_TOKEN else PERGAMENA, (cx, y + 30), ombra=2)
