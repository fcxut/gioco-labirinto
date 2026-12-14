# Gioco Labirinto

Gioco 2D in Python + Pygame in stile antico: Dante attraversa un labirinto generato casualmente,
raccoglie i token nascosti nel buio, evita le trappole e cerca l'uscita.

## Requisiti

- Python 3
- Pygame: `pip install pygame`
  - con **Python 3.14** pygame non ha ancora i pacchetti pronti: usa `pip install pygame-ce`
    (si importa sempre come `pygame`, il codice non cambia)

## Avvio

Dalla cartella del progetto:

```
python main.py
```

## Come si gioca

- Dalla **home** scegli uno dei tre livelli: **I Facile**, **II Normale**, **III Difficile**.
  Sotto ogni porta c'e' il record di token raccolti.
- Il livello finisce quando trovi l'**uscita** (una scala, si vede solo da vicino).
- I **3 token** (monete d'oro) sono lontani tra loro e si vedono solo da vicino: prenderli tutti = livello al 100%.
- Hai **3 vite**. Le **trappole** sono spuntoni che escono dal pavimento a ritmo:
  quando diventano grigi stanno per uscire.

Piu' alta la difficolta', piu' trappole, ritmo piu' veloce e labirinto piu' buio.

## Comandi

- **W A S D**: movimento (4 direzioni)
- **ESC** o **P**: menu di pausa (Riprendi, Ricomincia, Torna alla home, Esci)
- Nella home **A / D**, nei menu **W / S** (oppure il **mouse**) per scegliere, **INVIO** (o un **clic**) per confermare

## Struttura

- `main.py`: generazione del labirinto, collisioni, game loop e passaggi tra home, livelli e menu
- `home.py`: schermata iniziale con le tre porte, record dei livelli e animazione del portone
- `menu_pausa.py`: il menu usato per la pausa e per le schermate di vittoria e sconfitta
- `grafica_livello.py`: muri, pavimento e buio attorno a Dante
- `oggetti_livello.py`: uscita, token, trappole, vite e barra in alto; la tabella `DIFFICOLTA` regola i livelli
- `comune.py`: colori, FPS e le funzioni `scrivi` e `presenta` usate da tutti
- `texture/walls/`: texture dei muri
- `texture/player/`: sprite del giocatore
