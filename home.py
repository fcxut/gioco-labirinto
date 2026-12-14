"""Schermata iniziale (home) in stile antico e animazione del portone.

Uso da main.py:
    import home
    scelta = home.mostra_home(finestra, screen, disegna_livello, prepara_livello)
    # scelta = indice del livello scelto, oppure None se si chiude la finestra

`prepara_livello(indice)` viene chiamata appena si sceglie il livello (crea il labirinto),
`disegna_livello()` lo disegna su `screen`: serve per mostrarlo dietro al portone che si apre.
"""
import math
import os
import random

import pygame

FPS = 60

# COLORI
ORO = (212, 175, 55)
ORO_SCURO = (120, 88, 28)
PERGAMENA = (214, 196, 150)
GRIGIO_SPENTO = (110, 104, 98)
PIETRA = (96, 88, 82)
PIETRA_CHIARA = (138, 128, 116)
PIETRA_SCURA = (46, 42, 40)
PIETRA_SIGILLATA = (62, 58, 56)
LEGNO = (78, 48, 26)
LEGNO_SCURO = (40, 24, 12)
FERRO = (40, 40, 44)
FERRO_CHIARO = (92, 92, 98)
OMBRA = (12, 8, 6)

# LIVELLI: con "disponibile": False la porta e' sigillata con le catene.
# "record" = quanti token (su 3) sono stati raccolti al massimo finendo il livello.
LIVELLI = [
    {"numero": "I", "difficolta": "Facile", "disponibile": True, "record": None},
    {"numero": "II", "difficolta": "Normale", "disponibile": True, "record": None},
    {"numero": "III", "difficolta": "Difficile", "disponibile": True, "record": None},
]


def registra_risultato(indice, token):
    livello = LIVELLI[indice]
    if livello["record"] is None or token > livello["record"]:
        livello["record"] = token


def disegna_medaglia(dest, centro, raggio, piena):
    """Moneta antica d'oro (piena) oppure il suo posto vuoto."""
    x, y = int(centro[0]), int(centro[1])
    if piena:
        pygame.draw.circle(dest, OMBRA, (x + 1, y + 1), raggio)
        pygame.draw.circle(dest, ORO_SCURO, (x, y), raggio)
        pygame.draw.circle(dest, ORO, (x, y), raggio - 1)
        pygame.draw.circle(dest, ORO_SCURO, (x, y), max(1, raggio // 2), 1)
        dest.fill((255, 244, 190), (x - raggio // 2, y - raggio // 2, 2, 2))
    else:
        pygame.draw.circle(dest, (30, 22, 18), (x, y), raggio)
        pygame.draw.circle(dest, (90, 76, 56), (x, y), raggio, 1)

# Font in stile antico (il primo installato viene usato)
FONT_TITOLO = "perpetuatitling,castellar,trajanpro,bookantiqua,goudyoldstyle,georgia,timesnewroman"
FONT_TESTO = "bookantiqua,palatinolinotype,garamond,georgia,timesnewroman"


# ---------------------------------------------------------------- UTILITA'

def presenta(finestra, base, offset=(0, 0)):
    """Scala la superficie di gioco sulla finestra (con eventuale scossa)."""
    scala = finestra.get_width() / base.get_width()
    finestra.fill(OMBRA)
    finestra.blit(pygame.transform.scale(base, finestra.get_size()),
                  (int(offset[0] * scala), int(offset[1] * scala)))
    pygame.display.flip()


def ease_in(t):
    return t * t


def ease_in_out(t):
    return t * t * (3 - 2 * t)


def bagliore(raggio, colore):
    """Cerchio sfumato da sommare all'immagine (BLEND_RGB_ADD) per fare luce."""
    s = pygame.Surface((raggio * 2, raggio * 2))
    for r in range(raggio, 0, -2):
        k = (1 - r / raggio) ** 2
        pygame.draw.circle(s, tuple(int(c * k) for c in colore), (raggio, raggio), r)
    return s


def testo_inciso(dest, testo, font, colore, centro, ombra=3):
    """Testo con ombra e riflesso, come se fosse inciso nella pietra."""
    scuro = font.render(testo, True, OMBRA)
    luce = font.render(testo, True, tuple(min(255, c + 60) for c in colore))
    principale = font.render(testo, True, colore)
    rect = principale.get_rect(center=centro)
    dest.blit(scuro, rect.move(ombra, ombra))
    dest.blit(luce, rect.move(-1, -1))
    dest.blit(principale, rect)
    return rect


def forma_arco(dest, rect, colore):
    """Rettangolo con la parte alta a semicerchio (forma di una porta ad arco)."""
    raggio = rect.width // 2
    pygame.draw.circle(dest, colore, (rect.centerx, rect.top + raggio), raggio)
    pygame.draw.rect(dest, colore, (rect.left, rect.top + raggio, rect.width, rect.height - raggio))


def carica_muri(tile):
    muri = []
    for i in range(1, 6):
        img = pygame.image.load(os.path.join("texture", "walls", f"{i}.png")).convert()
        muri.append(pygame.transform.scale(img, (tile, tile)))
    return muri


def crea_sfondo(size, muri):
    """Muro di mattoni (come nel labirinto), scurito e con vignettatura."""
    w, h = size
    tile = muri[0].get_width()
    rng = random.Random(7)
    s = pygame.Surface(size)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            # ogni tanto un teschio o un mattone rovinato
            s.blit(muri[rng.choice([0, 0, 1, 1, 2, 2, 4])], (x, y))

    buio = pygame.Surface(size, pygame.SRCALPHA)
    buio.fill((10, 6, 4, 150))
    s.blit(buio, (0, 0))

    vignetta = pygame.Surface(size, pygame.SRCALPHA)
    bordo = 140
    for i in range(0, bordo, 4):
        alpha = int(190 * (1 - i / bordo) ** 2)
        pygame.draw.rect(vignetta, (0, 0, 0, alpha), (i, i, w - 2 * i, h - 2 * i), 4)
    s.blit(vignetta, (0, 0))
    return s


# ---------------------------------------------------------------- TORCE

class Torcia:
    def __init__(self, x, y, luce):
        self.x, self.y = x, y
        self.luce = luce
        self.t = random.random() * 10
        self.particelle = []  # [x, y, vx, vy, durata, eta]

    def aggiorna(self, dt):
        self.t += dt
        for _ in range(3):
            self.particelle.append([self.x + random.uniform(-3, 3), self.y,
                                    random.uniform(-8, 8), random.uniform(-70, -40),
                                    random.uniform(0.3, 0.55), 0.0])
        for p in self.particelle:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[5] += dt
        self.particelle = [p for p in self.particelle if p[5] < p[4]]

    def disegna(self, dest):
        # supporto di ferro e manico di legno
        pygame.draw.rect(dest, FERRO, (self.x - 12, self.y + 26, 24, 5))
        pygame.draw.rect(dest, LEGNO, (self.x - 3, self.y + 4, 6, 30))
        pygame.draw.polygon(dest, FERRO, [(self.x - 8, self.y), (self.x + 8, self.y),
                                          (self.x + 5, self.y + 9), (self.x - 5, self.y + 9)])

        # luce tremolante
        tremolio = 0.88 + 0.08 * math.sin(self.t * 13) + 0.05 * math.sin(self.t * 31)
        lato = int(self.luce.get_width() * tremolio)
        luce = pygame.transform.scale(self.luce, (lato, lato))
        dest.blit(luce, luce.get_rect(center=(self.x, self.y - 8)), special_flags=pygame.BLEND_RGB_ADD)

        # fiamma a "pixel"
        for p in self.particelle:
            k = p[5] / p[4]
            if k < 0.3:
                colore = (255, 238, 160)
            elif k < 0.6:
                colore = (255, 156, 40)
            else:
                colore = (196, 60, 20)
            lato = max(1, int(6 * (1 - k)) + 1)
            dest.fill(colore, (int(p[0]) - lato // 2, int(p[1]) - lato // 2, lato, lato))


# ---------------------------------------------------------------- HOME

class Home:
    LARGHEZZA_PORTA = 130
    ALTEZZA_PORTA = 180
    SPAZIO = 60

    def __init__(self, size):
        self.w, self.h = size
        self.sfondo = crea_sfondo(size, carica_muri(32))
        luce_torcia = bagliore(70, (150, 80, 20))
        self.luce_scelta = bagliore(120, (90, 70, 20))

        self.font_titolo = pygame.font.SysFont(FONT_TITOLO, 62, bold=True)
        self.font_motto = pygame.font.SysFont(FONT_TESTO, 20, italic=True)
        self.font_numero = pygame.font.SysFont(FONT_TITOLO, 28, bold=True)
        self.font_etichetta = pygame.font.SysFont(FONT_TESTO, 22, bold=True)
        self.font_aiuto = pygame.font.SysFont(FONT_TESTO, 16)

        self.torce = [Torcia(64, 70, luce_torcia), Torcia(self.w - 64, 70, luce_torcia),
                      Torcia(64, 330, luce_torcia), Torcia(self.w - 64, 330, luce_torcia)]

        # ceneri che salgono lente nell'aria
        self.ceneri = [[random.uniform(0, self.w), random.uniform(0, self.h),
                        random.uniform(8, 22), random.uniform(0, 6.28)] for _ in range(40)]

        n = len(LIVELLI)
        totale = n * self.LARGHEZZA_PORTA + (n - 1) * self.SPAZIO
        x0 = (self.w - totale) // 2
        self.porte = [pygame.Rect(x0 + i * (self.LARGHEZZA_PORTA + self.SPAZIO), 236,
                                  self.LARGHEZZA_PORTA, self.ALTEZZA_PORTA) for i in range(n)]
        self.selezionato = 0
        self.sollevamento = [0.0] * n
        self.scossa = [0.0] * n
        self.t = 0.0

    # --- input
    def gestisci_evento(self, evento, pos):
        """Ritorna l'indice del livello scelto, oppure None."""
        n = len(LIVELLI)
        if evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_LEFT, pygame.K_a):
                self.selezionato = (self.selezionato - 1) % n
            elif evento.key in (pygame.K_RIGHT, pygame.K_d):
                self.selezionato = (self.selezionato + 1) % n
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.prova_a_entrare(self.selezionato)
        elif evento.type == pygame.MOUSEMOTION:
            for i, porta in enumerate(self.porte):
                if porta.collidepoint(pos):
                    self.selezionato = i
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for i, porta in enumerate(self.porte):
                if porta.collidepoint(pos):
                    self.selezionato = i
                    return self.prova_a_entrare(i)
        return None

    def prova_a_entrare(self, i):
        if LIVELLI[i]["disponibile"]:
            return i
        self.scossa[i] = 0.35  # livello sigillato: la porta trema
        return None

    # --- logica
    def aggiorna(self, dt):
        self.t += dt
        for torcia in self.torce:
            torcia.aggiorna(dt)
        for c in self.ceneri:
            c[1] -= c[2] * dt
            c[3] += dt
            if c[1] < -4:
                c[0], c[1] = random.uniform(0, self.w), self.h + 4
        for i in range(len(LIVELLI)):
            obiettivo = 6 if i == self.selezionato else 0
            self.sollevamento[i] += (obiettivo - self.sollevamento[i]) * min(1, dt * 12)
            self.scossa[i] = max(0.0, self.scossa[i] - dt)

    # --- disegno
    def disegna(self, dest):
        dest.blit(self.sfondo, (0, 0))

        for c in self.ceneri:
            x = int(c[0] + math.sin(c[3] * 1.5) * 6)
            dest.fill((150, 80, 30), (x, int(c[1]), 2, 2))

        for torcia in self.torce:
            torcia.disegna(dest)

        # titolo e motto
        testo_inciso(dest, "IL LABIRINTO", self.font_titolo, ORO, (self.w // 2, 78), ombra=4)
        self.disegna_ornamento(dest, self.w // 2, 124)
        testo_inciso(dest, "« Lasciate ogne speranza, voi ch'intrate »", self.font_motto,
                     PERGAMENA, (self.w // 2, 156), ombra=2)

        for i in range(len(LIVELLI)):
            self.disegna_porta(dest, i)

        # istruzioni in basso (lampeggiano piano)
        alpha = int(150 + 80 * math.sin(self.t * 2.5))
        aiuto = self.font_aiuto.render("A / D  oppure  mouse  per scegliere      ·      INVIO  per entrare",
                                       True, PERGAMENA)
        aiuto.set_alpha(alpha)
        dest.blit(aiuto, aiuto.get_rect(center=(self.w // 2, self.h - 40)))

    def disegna_ornamento(self, dest, cx, y):
        pygame.draw.line(dest, ORO_SCURO, (cx - 210, y + 1), (cx + 210, y + 1), 2)
        pygame.draw.line(dest, ORO, (cx - 210, y), (cx + 210, y), 1)
        for dx in (-210, 210):
            pygame.draw.circle(dest, ORO, (cx + dx, y), 3)
        pygame.draw.polygon(dest, ORO, [(cx, y - 8), (cx + 8, y), (cx, y + 8), (cx - 8, y)])
        pygame.draw.polygon(dest, OMBRA, [(cx, y - 3), (cx + 3, y), (cx, y + 3), (cx - 3, y)])

    def disegna_porta(self, dest, i):
        livello = LIVELLI[i]
        aperto = livello["disponibile"]
        scelta = i == self.selezionato
        tremito = int(math.sin(self.t * 70) * 4 * self.scossa[i] / 0.35) if self.scossa[i] else 0
        r = self.porte[i].move(tremito, -int(self.sollevamento[i]))
        cx = r.centerx
        raggio = r.width // 2
        centro_arco = r.top + raggio

        if scelta:
            pulsazione = 0.8 + 0.2 * math.sin(self.t * 4)
            lato = int(self.luce_scelta.get_width() * pulsazione)
            luce = pygame.transform.scale(self.luce_scelta, (lato, lato))
            dest.blit(luce, luce.get_rect(center=r.center), special_flags=pygame.BLEND_RGB_ADD)

        # ombra a terra
        pygame.draw.ellipse(dest, OMBRA, (r.left - 4, self.porte[i].bottom - 6, r.width + 8, 16))

        # arco di pietra con i conci
        pietra = PIETRA if aperto else PIETRA_SIGILLATA
        forma_arco(dest, r, pietra)
        for angolo in range(0, 181, 30):
            a = math.radians(angolo)
            pygame.draw.line(dest, PIETRA_SCURA,
                             (cx + math.cos(a) * (raggio - 16), centro_arco - math.sin(a) * (raggio - 16)),
                             (cx + math.cos(a) * raggio, centro_arco - math.sin(a) * raggio), 2)
        for y in range(centro_arco + 20, r.bottom, 22):
            pygame.draw.line(dest, PIETRA_SCURA, (r.left, y), (r.left + 16, y), 2)
            pygame.draw.line(dest, PIETRA_SCURA, (r.right - 16, y), (r.right - 1, y), 2)

        # chiave di volta
        pygame.draw.polygon(dest, PIETRA_CHIARA if aperto else PIETRA,
                            [(cx - 11, r.top - 3), (cx + 11, r.top - 3), (cx + 7, r.top + 18), (cx - 7, r.top + 18)])
        pygame.draw.polygon(dest, PIETRA_SCURA,
                            [(cx - 11, r.top - 3), (cx + 11, r.top - 3), (cx + 7, r.top + 18), (cx - 7, r.top + 18)], 2)

        # interno: porta di legno (aperto) o buio con catene (sigillato)
        interno = pygame.Rect(r.left + 16, r.top + 16, r.width - 32, r.height - 16)
        r_int = interno.width // 2
        forma_arco(dest, interno, LEGNO if aperto else (22, 16, 14))
        if aperto:
            for x in range(interno.left + 14, interno.right, 14):
                y_top = centro_arco - math.sqrt(max(0, r_int ** 2 - (x - cx) ** 2))
                pygame.draw.line(dest, LEGNO_SCURO, (x, y_top + 2), (x, interno.bottom - 1), 2)
            for y in (interno.top + 58, interno.bottom - 26):
                pygame.draw.rect(dest, FERRO, (interno.left, y, interno.width, 7))
                for x in range(interno.left + 7, interno.right, 16):
                    pygame.draw.circle(dest, FERRO_CHIARO, (x, y + 3), 2)

        # targa con il numero romano
        targa = pygame.Rect(0, 0, 70, 40)
        targa.center = (cx, interno.top + int(interno.height * 0.52))
        pygame.draw.rect(dest, PIETRA_CHIARA if aperto else PIETRA, targa)
        pygame.draw.rect(dest, PIETRA_SCURA, targa, 2)
        testo_inciso(dest, livello["numero"], self.font_numero, ORO if aperto else GRIGIO_SPENTO,
                     targa.center, ombra=2)

        if not aperto:
            self.disegna_catene(dest, interno, targa)

        # cornice dorata quando e' selezionata
        if scelta:
            colore = ORO if aperto else GRIGIO_SPENTO
            pygame.draw.arc(dest, colore, (r.left - 3, r.top - 3, r.width + 6, r.width + 6), 0, math.pi, 3)
            pygame.draw.line(dest, colore, (r.left - 3, centro_arco), (r.left - 3, r.bottom + 2), 3)
            pygame.draw.line(dest, colore, (r.right + 1, centro_arco), (r.right + 1, r.bottom + 2), 3)

        nome = f"Livello {livello['numero']}" if aperto else "Sigillato"
        colore_nome = (ORO if scelta else PERGAMENA) if aperto else GRIGIO_SPENTO
        testo_inciso(dest, nome, self.font_etichetta, colore_nome, (cx, self.porte[i].bottom + 26), ombra=2)
        if aperto:
            testo_inciso(dest, livello["difficolta"], self.font_aiuto, PERGAMENA,
                         (cx, self.porte[i].bottom + 50), ombra=1)
            for k in range(3):  # token migliori raccolti in questo livello
                piena = livello["record"] is not None and k < livello["record"]
                disegna_medaglia(dest, (cx - 18 + k * 18, self.porte[i].bottom + 72), 6, piena)

    def disegna_catene(self, dest, interno, targa):
        for (x1, y1), (x2, y2) in (((interno.left + 2, interno.top + 40), (interno.right - 2, interno.bottom - 12)),
                                   ((interno.right - 2, interno.top + 40), (interno.left + 2, interno.bottom - 12))):
            anelli = 11
            for k in range(anelli + 1):
                x = x1 + (x2 - x1) * k / anelli
                y = y1 + (y2 - y1) * k / anelli
                rect = pygame.Rect(0, 0, 10, 7) if k % 2 else pygame.Rect(0, 0, 7, 10)
                rect.center = (x, y)
                pygame.draw.ellipse(dest, FERRO_CHIARO, rect, 2)
        # lucchetto
        corpo = pygame.Rect(0, 0, 22, 18)
        corpo.center = (targa.centerx, targa.bottom + 22)
        pygame.draw.arc(dest, FERRO_CHIARO, (corpo.left + 4, corpo.top - 10, 14, 18), 0, math.pi, 3)
        pygame.draw.rect(dest, (150, 120, 50), corpo)
        pygame.draw.rect(dest, ORO_SCURO, corpo, 2)
        pygame.draw.rect(dest, OMBRA, (corpo.centerx - 1, corpo.centery - 3, 3, 7))


# ---------------------------------------------------------------- PORTONE

PILASTRO = 52    # larghezza dei pilastri di pietra ai lati del portone
ARCHITRAVE = 64  # altezza della trave di pietra in alto


def blocchi_di_pietra(s, area, rng, blocco=(64, 32)):
    """Blocchi di pietra puliti e sfalsati, con lo spigolo in alto chiaro e quello in basso scuro."""
    area = pygame.Rect(area)
    for riga, y in enumerate(range(area.top, area.bottom, blocco[1])):
        sfalsato = blocco[0] // 2 if riga % 2 else 0
        for x in range(area.left - sfalsato, area.right, blocco[0]):
            r = pygame.Rect(x, y, blocco[0], blocco[1]).clip(area)
            if r.width <= 0 or r.height <= 0:
                continue
            v = rng.randint(-5, 5)
            s.fill((96 + v, 88 + v, 82 + v), r)
            s.fill((124 + v, 116 + v, 108 + v), (r.x, r.y, r.width, 1))
            s.fill((124 + v, 116 + v, 108 + v), (r.x, r.y, 1, r.height))
            s.fill((56, 50, 48), (r.x, r.bottom - 1, r.width, 1))
            s.fill((56, 50, 48), (r.right - 1, r.y, 1, r.height))
    for _ in range(area.width * area.height // 70):
        v = rng.choice((-14, 12))
        x, y = rng.randrange(area.left, area.right), rng.randrange(area.top, area.bottom)
        c = s.get_at((x, y))
        s.set_at((x, y), (max(0, min(255, c[0] + v)), max(0, min(255, c[1] + v)), max(0, min(255, c[2] + v))))


def crea_cornice(size, numero, font):
    """Pilastri, architrave e targa: resta ferma mentre le ante si muovono."""
    w, h = size
    s = pygame.Surface(size, pygame.SRCALPHA)
    rng = random.Random(5)
    blocchi_di_pietra(s, (0, 0, PILASTRO, h), rng)
    blocchi_di_pietra(s, (w - PILASTRO, 0, PILASTRO, h), rng)
    blocchi_di_pietra(s, (0, 0, w, ARCHITRAVE), rng, (80, 32))

    # capitelli e basi dei pilastri
    for x in (0, w - PILASTRO - 8):
        for y, alto in ((ARCHITRAVE, 10), (h - 18, 18)):
            s.fill(PIETRA_CHIARA, (x, y, PILASTRO + 8, alto))
            s.fill((150, 140, 128), (x, y, PILASTRO + 8, 1))
            s.fill(PIETRA_SCURA, (x, y + alto - 2, PILASTRO + 8, 2))

    # ombra che la cornice proietta sulle ante
    for i in range(10):
        alpha = int(150 * (1 - i / 10) ** 2)
        s.fill((0, 0, 0, alpha), (PILASTRO + i, ARCHITRAVE, 1, h - ARCHITRAVE))
        s.fill((0, 0, 0, alpha), (w - PILASTRO - 1 - i, ARCHITRAVE, 1, h - ARCHITRAVE))
        s.fill((0, 0, 0, alpha), (PILASTRO, ARCHITRAVE + i, w - 2 * PILASTRO, 1))

    # fregio d'oro e targa con il numero del livello
    s.fill(ORO_SCURO, (0, ARCHITRAVE - 7, w, 2))
    s.fill(ORO, (0, ARCHITRAVE - 8, w, 1))
    targa = pygame.Rect(0, 0, 230, 38)
    targa.center = (w // 2, ARCHITRAVE // 2 - 3)
    s.fill(OMBRA, targa.move(3, 3))
    s.fill((34, 24, 18), targa)
    pygame.draw.rect(s, ORO_SCURO, targa, 3)
    pygame.draw.rect(s, ORO, targa.inflate(-8, -8), 1)
    testo_inciso(s, f"LIVELLO {numero}", font, ORO, targa.center, ombra=2)
    return s


def crea_ante(size, numero, font):
    """Le due ante del portone: legno pulito, pannelli intarsiati e un grande emblema d'oro."""
    w, h = size
    s = pygame.Surface(size)
    cx, cy = w // 2, (h + ARCHITRAVE) // 2

    # assi verticali con una sfumatura morbida (piu' chiare al centro dell'asse)
    asse = 32
    for i, x in enumerate(range(0, w, asse)):
        base = (72, 45, 25) if i % 2 else (66, 41, 23)
        for dx in range(asse):
            k = 1 - abs(dx - asse / 2) / (asse / 2)
            pygame.draw.line(s, tuple(int(c + 9 * k) for c in base), (x + dx, 0), (x + dx, h))
        pygame.draw.line(s, (36, 21, 11), (x, 0), (x, h))

    # pannelli incassati, uguali sulle due ante
    for lato in (-1, 1):
        for alto, basso in ((ARCHITRAVE + 44, cy - 104), (cy + 104, h - 62)):
            r = pygame.Rect(0, alto, 248, basso - alto)
            r.right = cx - 44 if lato < 0 else cx + 44 + 248
            s.fill((50, 30, 16), r)
            s.fill((30, 17, 8), (r.x, r.y, r.width, 3))
            s.fill((30, 17, 8), (r.x, r.y, 3, r.height))
            s.fill((100, 66, 38), (r.x, r.bottom - 2, r.width, 2))
            s.fill((100, 66, 38), (r.right - 2, r.y, 2, r.height))
            interno = r.inflate(-18, -18)
            s.fill((68, 42, 23), interno)
            pygame.draw.rect(s, ORO_SCURO, interno.inflate(-10, -10), 1)
            for x, y in (interno.inflate(-10, -10).topleft, interno.inflate(-10, -10).topright,
                         interno.inflate(-10, -10).bottomleft, interno.inflate(-10, -10).bottomright):
                pygame.draw.polygon(s, ORO, [(x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)])

    # fasce di metallo con borchie d'ottone
    for y in (ARCHITRAVE + 12, h - 46):
        s.fill((34, 32, 36), (0, y, w, 16))
        s.fill((70, 68, 74), (0, y, w, 1))
        s.fill((16, 15, 18), (0, y + 15, w, 1))
        for x in range(asse // 2, w, asse):
            pygame.draw.circle(s, ORO_SCURO, (x, y + 8), 3)
            s.fill(ORO, (x - 1, y + 6, 1, 1))

    # emblema d'oro diviso tra le due ante
    pygame.draw.circle(s, OMBRA, (cx + 3, cy + 4), 88)
    pygame.draw.circle(s, ORO_SCURO, (cx, cy), 88)
    pygame.draw.circle(s, ORO, (cx, cy), 84)
    pygame.draw.circle(s, (176, 138, 40), (cx, cy), 84, 2)
    pygame.draw.circle(s, (48, 29, 15), (cx, cy), 72)
    pygame.draw.circle(s, ORO_SCURO, (cx, cy), 64, 2)
    for k in range(12):
        a = k * math.tau / 12
        x, y = cx + math.cos(a) * 78, cy + math.sin(a) * 78
        pygame.draw.polygon(s, ORO_SCURO, [(x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)])
    testo_inciso(s, numero, font, ORO, (cx, cy), ombra=4)

    # maniglie ad anello
    for dx in (-52, 52):
        piastra = pygame.Rect(0, 0, 20, 28)
        piastra.center = (cx + dx, cy + 128)
        pygame.draw.rect(s, ORO_SCURO, piastra, border_radius=4)
        pygame.draw.rect(s, (48, 29, 15), piastra.inflate(-8, -8), border_radius=2)
        pygame.draw.circle(s, ORO_SCURO, (cx + dx, cy + 152), 15, 4)
        pygame.draw.arc(s, ORO, (cx + dx - 15, cy + 137, 30, 30), math.radians(100), math.radians(200), 2)

    # fessura centrale
    s.fill((10, 6, 3), (cx - 1, 0, 3, h))
    s.fill((104, 70, 40), (cx + 2, 0, 1, h))

    return s.subsurface((0, 0, cx, h)).copy(), s.subsurface((cx, 0, w - cx, h)).copy()


def crea_fascio(altezza, larghezza=160):
    """Lama di luce verticale (da sommare con BLEND_RGB_ADD): filtra dalla fessura del portone."""
    s = pygame.Surface((larghezza, altezza))
    meta = larghezza / 2
    for x in range(larghezza):
        k = max(0.0, 1 - abs(x - meta) / meta) ** 2.4
        pygame.draw.line(s, (int(255 * k), int(206 * k), int(120 * k)), (x, 0), (x, altezza))
    return s


class Portone:
    """Il portone si chiude, l'emblema brilla, poi si spalanca e lo si attraversa verso il livello."""
    CHIUSURA = 0.55
    ATTESA = 0.8
    APERTURA = 1.5

    def __init__(self, size, numero, disegna_sfondo, disegna_livello):
        self.w, self.h = size
        self.disegna_sfondo = disegna_sfondo  # cosa si vede mentre le ante si chiudono
        self.disegna_livello = disegna_livello
        self.sinistra, self.destra = crea_ante(size, numero, pygame.font.SysFont(FONT_TITOLO, 72, bold=True))
        self.cornice = crea_cornice(size, numero, pygame.font.SysFont(FONT_TITOLO, 24, bold=True))
        self.fascio = crea_fascio(self.h)
        self.luce_emblema = bagliore(150, (110, 84, 24))
        luce = bagliore(60, (150, 80, 20))
        self.torce = [Torcia(PILASTRO // 2, 200, luce), Torcia(self.w - PILASTRO // 2, 200, luce)]
        self.strato = pygame.Surface(size, pygame.SRCALPHA)  # ante + cornice
        self.velo = pygame.Surface(size, pygame.SRCALPHA)
        self.centro = (self.w // 2, (self.h + ARCHITRAVE) // 2)
        self.t = 0.0
        self.chiuso = False
        self.polvere = []  # [x, y, vx, vy, durata, eta]
        self.offset = (0, 0)

    @property
    def finito(self):
        return self.t >= self.CHIUSURA + self.ATTESA + self.APERTURA

    def aggiorna(self, dt):
        self.t += dt
        for torcia in self.torce:
            torcia.aggiorna(dt)
        if self.t >= self.CHIUSURA and not self.chiuso:
            self.chiuso = True
            for _ in range(36):  # un filo di polvere a terra quando le ante si toccano
                self.polvere.append([self.w / 2 + random.uniform(-4, 4), self.h - random.uniform(2, 30),
                                     random.uniform(-70, 70), random.uniform(-20, 0),
                                     random.uniform(0.4, 0.8), 0.0])
        for p in self.polvere:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= 0.93
            p[5] += dt
        self.polvere = [p for p in self.polvere if p[5] < p[4]]

        dopo = self.t - self.CHIUSURA
        if 0 <= dopo < 0.2:  # piccolo sussulto quando le ante si chiudono
            forza = 3 * (1 - dopo / 0.2)
            self.offset = (random.uniform(-forza, forza), random.uniform(-forza, forza))
        else:
            self.offset = (0, 0)

    def disegna_strato(self, x_sinistra, x_destra, larghezza, alpha_cornice=255):
        """Ante + cornice + torce sullo strato trasparente.

        `larghezza` e' quanto e' larga ogni anta: meta' schermo quando e' chiusa,
        meno quando ruota per aprirsi (e allora diventa anche piu' scura).
        """
        meta = self.w // 2
        strato = self.strato
        strato.fill((0, 0, 0, 0))
        if larghezza > 0:
            ombra = 255 - int(150 * (1 - larghezza / meta))
            for anta, x in ((self.sinistra, x_sinistra), (self.destra, x_destra)):
                if larghezza != meta:
                    anta = pygame.transform.scale(anta, (larghezza, self.h))
                    anta.fill((ombra, ombra, ombra), special_flags=pygame.BLEND_RGB_MULT)
                strato.blit(anta, (int(x), 0))
        self.cornice.set_alpha(alpha_cornice)
        strato.blit(self.cornice, (0, 0))
        if alpha_cornice > 200:
            for torcia in self.torce:
                torcia.disegna(strato)

    def disegna(self, dest):
        meta = self.w // 2
        t_attesa = self.t - self.CHIUSURA
        t_apertura = t_attesa - self.ATTESA

        if self.t < self.CHIUSURA:
            # 1) le ante entrano dai lati e la cornice compare
            k = self.t / self.CHIUSURA
            self.disegna_sfondo(dest)
            self.velo.fill((0, 0, 0, int(170 * k)))
            dest.blit(self.velo, (0, 0))
            e = ease_in(k)
            self.disegna_strato(-meta + meta * e, self.w - meta * e, meta, int(255 * min(1, k * 1.6)))
            dest.blit(self.strato, (0, 0))

        elif t_apertura < 0:
            # 2) portone chiuso: l'emblema si illumina, un riflesso lo attraversa,
            #    poi dalla fessura filtra una lama di luce
            k = t_attesa / self.ATTESA
            self.disegna_strato(0, meta, meta)
            dest.blit(self.strato, (0, 0))
            lato = int(self.luce_emblema.get_width() * (0.6 + 0.4 * k))
            luce = pygame.transform.scale(self.luce_emblema, (lato, lato))
            dest.blit(luce, luce.get_rect(center=self.centro), special_flags=pygame.BLEND_RGB_ADD)
            self.disegna_riflesso(dest, (k - 0.1) / 0.5)
            if k > 0.55:
                self.disegna_fascio(dest, 6 + 18 * (k - 0.55) / 0.45, (k - 0.55) / 0.45)

        else:
            # 3) le ante si spalancano e il portone ci viene incontro e svanisce: lo attraversiamo
            e = ease_in_out(min(1, t_apertura / self.APERTURA))
            self.disegna_livello()
            self.velo.fill((0, 0, 0, int(230 * (1 - e))))
            dest.blit(self.velo, (0, 0))

            larghezza = int(meta * (1 - e))
            self.disegna_strato(0, self.w - larghezza, larghezza)
            zoom = 1 + 0.4 * ease_in(e)
            alpha = 255 if e < 0.55 else int(255 * (1 - (e - 0.55) / 0.45))
            if zoom > 1.001:
                grande = pygame.transform.scale(self.strato, (int(self.w * zoom), int(self.h * zoom)))
            else:
                grande = self.strato
            grande.set_alpha(alpha)
            dest.blit(grande, grande.get_rect(center=(self.w // 2, self.h // 2)))
            apertura = (self.w - 2 * larghezza) * zoom
            self.disegna_fascio(dest, apertura + 50, 1 - e)

        for p in self.polvere:
            k = p[5] / p[4]
            colore = tuple(int(c * (1 - k) + 30 * k) for c in (160, 140, 112))
            dest.fill(colore, (int(p[0]), int(p[1]), 2, 2))

    def disegna_riflesso(self, dest, k):
        """Una striscia di luce che scorre in diagonale sull'emblema."""
        if not 0 <= k <= 1:
            return
        cx, cy = self.centro
        x0 = cx - 110 + 220 * k
        for dy in range(-84, 85, 2):
            x = int(x0 + dy * 0.45)
            for dx in range(0, 6, 2):
                if (x + dx - cx) ** 2 + dy ** 2 < 84 ** 2:
                    dest.fill((90, 80, 50), (x + dx, cy + dy, 2, 2), special_flags=pygame.BLEND_RGB_ADD)

    def disegna_fascio(self, dest, larghezza, intensita):
        if intensita <= 0 or larghezza <= 0:
            return
        fascio = pygame.transform.scale(self.fascio, (max(2, int(larghezza)), self.h))
        v = int(255 * max(0.0, min(1.0, intensita)))
        fascio.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
        dest.blit(fascio, fascio.get_rect(center=(self.w // 2, self.h // 2)), special_flags=pygame.BLEND_RGB_ADD)


# ---------------------------------------------------------------- CICLI

def a_coordinate_base(finestra, base, pos):
    scala = base.get_width() / finestra.get_width()
    return int(pos[0] * scala), int(pos[1] * scala)


def mostra_home(finestra, base, disegna_livello, prepara_livello=None):
    """Mostra la home finche' il giocatore sceglie un livello.

    Ritorna l'indice del livello scelto (dopo l'apertura del portone)
    oppure None se la finestra viene chiusa.
    """
    pygame.display.set_caption("Il Labirinto")
    clock = pygame.time.Clock()
    home = Home(base.get_size())

    while True:
        dt = clock.tick(FPS) / 1000
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return None
            pos = a_coordinate_base(finestra, base, evento.pos) if hasattr(evento, "pos") else (0, 0)
            scelta = home.gestisci_evento(evento, pos)
            if scelta is not None:
                if prepara_livello is not None:
                    prepara_livello(scelta)
                if apri_portone(finestra, base, LIVELLI[scelta]["numero"], home.disegna, disegna_livello,
                                home.aggiorna):
                    return scelta
                return None
        home.aggiorna(dt)
        home.disegna(base)
        presenta(finestra, base)


def apri_portone(finestra, base, numero, disegna_sfondo, disegna_livello, aggiorna_sfondo=None):
    """Il portone si chiude su `disegna_sfondo` e si apre sul livello. False se si chiude il gioco."""
    clock = pygame.time.Clock()
    portone = Portone(base.get_size(), numero, disegna_sfondo, disegna_livello)
    while not portone.finito:
        dt = clock.tick(FPS) / 1000
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return False
        portone.aggiorna(dt)
        if portone.t < portone.CHIUSURA and aggiorna_sfondo is not None:
            aggiorna_sfondo(dt)
        portone.disegna(base)
        presenta(finestra, base, portone.offset)
    pygame.event.clear()  # niente tasti "rimasti in coda" all'inizio del livello
    return True
