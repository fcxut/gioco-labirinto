"""Menu di pausa dentro al livello, nello stesso stile antico della home.

Si apre con ESC (o P). E' una tavola di pietra appesa a due catene che scende
sopra al livello. Uso da main.py:

    scelta = menu_pausa.apri_menu(finestra, screen, "Livello I")
    # scelta: "riprendi", "ricomincia", "home" oppure "esci"

La stessa tavola serve anche per le schermate di fine livello: basta passare
un altro titolo, altre voci e (se serve) una funzione `extra` che disegna
qualcosa sotto al titolo.
"""
import math
import random

import pygame

from home import (FONT_TESTO, FONT_TITOLO, FERRO, FERRO_CHIARO, OMBRA, ORO, ORO_SCURO,
                  PERGAMENA, PIETRA, PIETRA_CHIARA, PIETRA_SCURA, Torcia, bagliore,
                  presenta, testo_inciso)

FPS = 60

VOCI = [
    ("Riprendi", "riprendi"),
    ("Ricomincia", "ricomincia"),
    ("Torna alla home", "home"),
    ("Esci dal gioco", "esci"),
]


def ease_out_back(t):
    """Scende, va un po' oltre e torna su: come una tavola appesa che rimbalza."""
    c = 1.7
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def crea_tavola(size):
    """Tavola di pietra a blocchi con cornice d'oro e decorazioni agli angoli."""
    w, h = size
    s = pygame.Surface(size, pygame.SRCALPHA)
    rng = random.Random(11)

    pygame.draw.rect(s, PIETRA, (0, 0, w, h))
    for _ in range(500):  # pietra "granulosa"
        colore = rng.choice([PIETRA_CHIARA, PIETRA_SCURA, (104, 96, 90), (84, 78, 72)])
        s.fill(colore, (rng.randrange(w), rng.randrange(h), 2, 2))
    # blocchi sfalsati
    for riga, y in enumerate(range(0, h, 34)):
        pygame.draw.line(s, (70, 64, 60), (0, y), (w, y), 2)
        for x in range(-40 if riga % 2 else 0, w, 80):
            pygame.draw.line(s, (70, 64, 60), (x, y), (x, y + 34), 2)

    # pannello interno piu' scuro, dove stanno le scritte
    interno = pygame.Surface((w - 44, h - 44), pygame.SRCALPHA)
    interno.fill((20, 14, 12, 175))
    s.blit(interno, (22, 22))

    # cornici
    pygame.draw.rect(s, OMBRA, (0, 0, w, h), 4)
    pygame.draw.rect(s, ORO_SCURO, (10, 10, w - 20, h - 20), 4)
    pygame.draw.rect(s, ORO, (11, 11, w - 22, h - 22), 2)
    pygame.draw.rect(s, OMBRA, (22, 22, w - 44, h - 44), 2)

    # rosoni agli angoli
    for x, y in ((12, 12), (w - 12, 12), (12, h - 12), (w - 12, h - 12)):
        pygame.draw.circle(s, ORO_SCURO, (x, y), 11)
        pygame.draw.circle(s, ORO, (x, y), 8)
        pygame.draw.polygon(s, OMBRA, [(x, y - 5), (x + 5, y), (x, y + 5), (x - 5, y)])

    # anelli in alto dove si agganciano le catene
    for x in (60, w - 60):
        pygame.draw.circle(s, FERRO_CHIARO, (x, 0), 9, 3)
    return s


def disegna_catena(dest, x, y_inizio, y_fine):
    k = 0
    for y in range(int(y_inizio), int(y_fine), 8):
        rect = pygame.Rect(0, 0, 7, 11) if k % 2 == 0 else pygame.Rect(0, 0, 3, 11)
        rect.center = (x, y)
        pygame.draw.ellipse(dest, FERRO_CHIARO if k % 2 == 0 else FERRO, rect, 2)
        k += 1


def fiammella(dest, x, y, t):
    """Piccola fiamma a pixel che indica la voce selezionata."""
    tremolio = math.sin(t * 17) + math.sin(t * 29 + 1)
    altezza = 12 + int(tremolio * 1.5)
    dest.fill((196, 60, 20), (x - 4, y - altezza + 8, 8, altezza - 4))
    dest.fill((255, 156, 40), (x - 3, y - altezza + 4, 6, altezza - 5))
    dest.fill((255, 238, 160), (x - 1 + int(tremolio * 0.5), y - altezza + 2, 3, altezza - 7))
    dest.fill(FERRO, (x - 5, y + 4, 10, 3))


def ornamento(dest, cx, y, mezza_larghezza):
    pygame.draw.line(dest, ORO_SCURO, (cx - mezza_larghezza, y + 1), (cx + mezza_larghezza, y + 1), 2)
    pygame.draw.line(dest, ORO, (cx - mezza_larghezza, y), (cx + mezza_larghezza, y), 1)
    pygame.draw.polygon(dest, ORO, [(cx, y - 6), (cx + 6, y), (cx, y + 6), (cx - 6, y)])
    pygame.draw.polygon(dest, OMBRA, [(cx, y - 2), (cx + 2, y), (cx, y + 2), (cx - 2, y)])


class MenuPausa:
    LARGHEZZA = 360
    APERTURA = 0.45
    CHIUSURA = 0.25

    def __init__(self, size, sottotitolo, titolo="PAUSA", voci=VOCI, extra=None, altezza_extra=0,
                 esc="riprendi", aiuto="W/S scegli  ·  INVIO conferma  ·  ESC riprendi"):
        self.w, self.h = size
        self.titolo = titolo
        self.sottotitolo = sottotitolo
        self.voci = voci
        self.extra = extra
        self.esc = esc        # cosa succede premendo ESC (None = niente)
        self.aiuto = aiuto
        self.inizio_voci = 160 + altezza_extra
        self.altezza = self.inizio_voci + (len(voci) - 1) * 48 + 76
        self.tavola = crea_tavola((self.LARGHEZZA, self.altezza))
        self.x = (self.w - self.LARGHEZZA) // 2
        self.y_finale = (self.h - self.altezza) // 2 + 10

        dimensione = 44  # il titolo si rimpicciolisce se non ci sta
        self.font_titolo = pygame.font.SysFont(FONT_TITOLO, dimensione, bold=True)
        while self.font_titolo.size(titolo)[0] > self.LARGHEZZA - 70:
            dimensione -= 2
            self.font_titolo = pygame.font.SysFont(FONT_TITOLO, dimensione, bold=True)
        self.font_sotto = pygame.font.SysFont(FONT_TESTO, 18, italic=True)
        self.font_voce = pygame.font.SysFont(FONT_TESTO, 26, bold=True)
        self.font_aiuto = pygame.font.SysFont(FONT_TESTO, 14)

        luce = bagliore(55, (150, 80, 20))
        self.torce = [Torcia(self.x - 34, self.y_finale + 70, luce),
                      Torcia(self.x + self.LARGHEZZA + 34, self.y_finale + 70, luce)]
        self.luce_voce = bagliore(90, (80, 60, 18))

        self.selezionato = 0
        self.t = 0.0
        self.tempo_chiusura = None  # quando parte la chiusura
        self.azione = None

    # posizione delle voci (nella stessa posizione in cui vengono disegnate)
    def rect_voce(self, i, y_tavola):
        r = pygame.Rect(0, 0, self.LARGHEZZA - 80, 40)
        r.center = (self.w // 2, int(y_tavola) + self.inizio_voci + i * 48)
        return r

    @property
    def y_tavola(self):
        if self.tempo_chiusura is not None:
            k = min(1, (self.t - self.tempo_chiusura) / self.CHIUSURA)
            e = k * k
        else:
            k = min(1, self.t / self.APERTURA)
            e = 1 - ease_out_back(k)
        return self.y_finale - e * (self.y_finale + self.altezza + 20)

    @property
    def chiuso(self):
        return self.tempo_chiusura is not None and self.t - self.tempo_chiusura >= self.CHIUSURA

    def chiudi(self, azione):
        if self.tempo_chiusura is None:
            self.azione = azione
            self.tempo_chiusura = self.t

    def gestisci_evento(self, evento, pos):
        if self.tempo_chiusura is not None:
            return
        n = len(self.voci)
        if evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_ESCAPE, pygame.K_p):
                if self.esc is not None:
                    self.chiudi(self.esc)
            elif evento.key in (pygame.K_UP, pygame.K_w):
                self.selezionato = (self.selezionato - 1) % n
            elif evento.key in (pygame.K_DOWN, pygame.K_s):
                self.selezionato = (self.selezionato + 1) % n
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.chiudi(self.voci[self.selezionato][1])
        elif evento.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            for i in range(n):
                if self.rect_voce(i, self.y_tavola).collidepoint(pos):
                    self.selezionato = i
                    if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                        self.chiudi(self.voci[i][1])

    def aggiorna(self, dt):
        self.t += dt
        for torcia in self.torce:
            torcia.aggiorna(dt)

    def disegna(self, dest, livello):
        dest.blit(livello, (0, 0))

        # il livello si scurisce
        if self.tempo_chiusura is not None:
            buio = 1 - min(1, (self.t - self.tempo_chiusura) / self.CHIUSURA)
        else:
            buio = min(1, self.t / 0.25)
        velo = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        velo.fill((8, 4, 2, int(175 * buio)))
        dest.blit(velo, (0, 0))

        # le torce compaiono quando la tavola e' arrivata
        if self.tempo_chiusura is None and self.t > self.APERTURA * 0.7:
            for torcia in self.torce:
                torcia.disegna(dest)

        y = self.y_tavola
        cx = self.w // 2
        for x in (self.x + 60, self.x + self.LARGHEZZA - 60):
            disegna_catena(dest, x, -4, y)
        dest.blit(self.tavola, (self.x, int(y)))

        testo_inciso(dest, self.titolo, self.font_titolo, ORO, (cx, int(y) + 62), ombra=3)
        ornamento(dest, cx, int(y) + 94, 110)
        testo_inciso(dest, self.sottotitolo, self.font_sotto, PERGAMENA, (cx, int(y) + 116), ombra=2)
        if self.extra is not None:
            self.extra(dest, cx, int(y) + 140)

        for i, (testo, _) in enumerate(self.voci):
            r = self.rect_voce(i, y)
            if i == self.selezionato:
                dest.blit(self.luce_voce, self.luce_voce.get_rect(center=r.center),
                          special_flags=pygame.BLEND_RGB_ADD)
                testo_r = testo_inciso(dest, testo, self.font_voce, ORO, r.center, ombra=2)
                fiammella(dest, testo_r.left - 22, r.centery, self.t)
                fiammella(dest, testo_r.right + 22, r.centery, self.t + 0.7)
            else:
                testo_inciso(dest, testo, self.font_voce, PERGAMENA, r.center, ombra=2)

        aiuto = self.font_aiuto.render(self.aiuto, True, PERGAMENA)
        aiuto.set_alpha(170)
        dest.blit(aiuto, aiuto.get_rect(center=(cx, int(y) + self.altezza - 40)))


def apri_menu(finestra, base, sottotitolo, **opzioni):
    """Mette in pausa il livello e ritorna la voce scelta.

    `opzioni` sono quelle di MenuPausa (titolo, voci, extra, altezza_extra, esc, aiuto).
    """
    livello = base.copy()  # il livello resta fermo dietro al menu
    menu = MenuPausa(base.get_size(), sottotitolo, **opzioni)
    clock = pygame.time.Clock()
    scala = base.get_width() / finestra.get_width()

    while not menu.chiuso:
        dt = clock.tick(FPS) / 1000
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return "esci"
            pos = (int(evento.pos[0] * scala), int(evento.pos[1] * scala)) if hasattr(evento, "pos") else (0, 0)
            menu.gestisci_evento(evento, pos)
        menu.aggiorna(dt)
        menu.disegna(base, livello)
        presenta(finestra, base)

    pygame.event.clear()
    return menu.azione
