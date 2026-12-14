# Level graphics: walls, floor and darkness.
# The maze is dark: you only see well inside a circle of light around Dante.
import os

import pygame

COLORE_PAVIMENTO = (58, 52, 56)
COLORE_GIUNTE = (30, 26, 30)


# loads the three wall textures (texture/walls/1.png, 2.png and 3.png)
def carica_muri(tile):
    muri = []
    for numero in range(1, 4):
        percorso = os.path.join("texture", "walls", f"{numero}.png")
        immagine = pygame.image.load(percorso).convert()
        muri.append(pygame.transform.scale(immagine, (tile, tile)))
    return muri


# draws walls and floor only once (they never change during the level)
def crea_sfondo(grid, tile, muri):
    sfondo = pygame.Surface((len(grid[0]) * tile, len(grid) * tile))
    for y in range(len(grid)):
        for x in range(len(grid[0])):
            cella = grid[y][x]
            if cella >= 1:
                sfondo.blit(muri[cella - 1], (x * tile, y * tile))
            else:
                # floor: a stone slab with a darker border
                lastra = pygame.Rect(x * tile, y * tile, tile, tile)
                pygame.draw.rect(sfondo, COLORE_GIUNTE, lastra)
                pygame.draw.rect(sfondo, COLORE_PAVIMENTO, lastra.inflate(-2, -2))
    return sfondo


# covers the maze in black, except for a circle of light around Dante
# buio: 0 = no shadow, 255 = completely black
def disegna_buio(schermo, centro, raggio, buio):
    ombra = pygame.Surface(schermo.get_size(), pygame.SRCALPHA)
    ombra.fill((0, 0, 0, buio))
    # three circles, each more transparent: this way the edge of the light is soft
    pygame.draw.circle(ombra, (0, 0, 0, buio * 2 // 3), centro, raggio)
    pygame.draw.circle(ombra, (0, 0, 0, buio // 3), centro, raggio * 3 // 4)
    pygame.draw.circle(ombra, (0, 0, 0, 0), centro, raggio // 2)
    schermo.blit(ombra, (0, 0))
