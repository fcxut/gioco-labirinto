# Menu inside the level: pause, victory and defeat all use the same function
import pygame

from comune import FPS, ORO, PERGAMENA, PIETRA_SCURA, posizione_mouse, presenta, scrivi

LARGHEZZA = 340


# shows the menu over the stopped level and returns the action of the chosen item
# righe = texts under the title (for example the level name)
# voci = list of (text, action)
# esc = action of the ESC key (None = ESC does nothing)
# if the player closes the window it returns "esci"
def apri_menu(finestra, schermo, titolo, righe, voci, esc=None):
    livello = schermo.copy()   # the level stays still behind the menu
    velo = pygame.Surface(schermo.get_size(), pygame.SRCALPHA)
    velo.fill((0, 0, 0, 160))

    altezza = 120 + len(righe) * 24 + len(voci) * 44
    pannello = pygame.Rect(0, 0, LARGHEZZA, altezza)
    pannello.center = (schermo.get_width() // 2, schermo.get_height() // 2)

    # rectangle of every item (used to draw them and for the mouse)
    rect_voci = []
    y = pannello.top + 96 + len(righe) * 24
    for i in range(len(voci)):
        rect = pygame.Rect(0, 0, LARGHEZZA - 40, 40)
        rect.center = (pannello.centerx, y + i * 44)
        rect_voci.append(rect)

    clock = pygame.time.Clock()
    scelta = 0
    while True:
        clock.tick(FPS)
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return "esci"
            if evento.type == pygame.KEYDOWN:
                if evento.key in (pygame.K_w, pygame.K_UP):
                    scelta = (scelta - 1) % len(voci)
                elif evento.key in (pygame.K_s, pygame.K_DOWN):
                    scelta = (scelta + 1) % len(voci)
                elif evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                    pygame.event.clear()
                    return voci[scelta][1]
                elif evento.key == pygame.K_ESCAPE and esc is not None:
                    pygame.event.clear()
                    return esc
            # mouse: moving over an item selects it, clicking on it chooses it
            if evento.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                mouse = posizione_mouse(finestra, schermo, evento.pos)
                for i in range(len(voci)):
                    if rect_voci[i].collidepoint(mouse):
                        scelta = i
                        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                            pygame.event.clear()
                            return voci[scelta][1]

        # drawing: darker level, panel, title, lines and items
        schermo.blit(livello, (0, 0))
        schermo.blit(velo, (0, 0))
        pygame.draw.rect(schermo, PIETRA_SCURA, pannello)
        pygame.draw.rect(schermo, ORO, pannello, 3)
        scrivi(schermo, titolo, 40, ORO, (pannello.centerx, pannello.top + 40))
        y = pannello.top + 80
        for riga in righe:
            scrivi(schermo, riga, 18, PERGAMENA, (pannello.centerx, y))
            y += 24
        for i in range(len(voci)):
            testo = voci[i][0]
            if i == scelta:
                scrivi(schermo, f"> {testo} <", 24, ORO, rect_voci[i].center)
            else:
                scrivi(schermo, testo, 24, PERGAMENA, rect_voci[i].center)
        scrivi(schermo, "W / S  o mouse  scegli   -   INVIO  o clic  conferma", 14, PERGAMENA,
               (pannello.centerx, pannello.bottom - 20))
        presenta(finestra, schermo)
