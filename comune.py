# Things used by every file of the game: colors, FPS and two drawing functions
import pygame

FPS = 60

# ancient style colors
ORO = (230, 190, 70)
PERGAMENA = (225, 205, 160)
PIETRA = (110, 100, 92)
PIETRA_SCURA = (45, 40, 38)
LEGNO = (90, 56, 30)
LEGNO_SCURO = (50, 30, 15)
FERRO = (40, 40, 44)

# ancient fonts: the first one installed on the computer is used
FONT = "bookantiqua,palatinolinotype,georgia,timesnewroman"

# fonts already created (creating a new one every frame would slow the game down)
font_creati = {}


# writes a text centered on the point "centro"
def scrivi(schermo, testo, grandezza, colore, centro):
    if grandezza not in font_creati:
        font_creati[grandezza] = pygame.font.SysFont(FONT, grandezza, bold=True)
    immagine = font_creati[grandezza].render(testo, True, colore)
    schermo.blit(immagine, immagine.get_rect(center=centro))


# the window is bigger than the game screen: converts the mouse position
# from window pixels to game screen pixels
def posizione_mouse(finestra, schermo, pos):
    x = pos[0] * schermo.get_width() // finestra.get_width()
    y = pos[1] * schermo.get_height() // finestra.get_height()
    return x, y


# scales the game screen up to the window size and shows it
def presenta(finestra, schermo):
    finestra.blit(pygame.transform.scale(schermo, finestra.get_size()), (0, 0))
    pygame.display.flip()
