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
  Sotto ogni porta compare il record di token raccolti.
- Il livello finisce quando trovi l'**uscita** (una scala nascosta nel buio).
- I **3 token** (monete d'oro) si vedono solo da vicino: prenderli tutti = livello al 100%.
- Hai **3 cuori**. Le trappole sono di tre tipi:
  - **spuntoni**: escono dal pavimento a ritmo; prima tremano
  - **bocca di fuoco**: la grata fuma e si arrossa, poi sputa fiamme
  - **pavimento che crolla**: una lastra crepata che cede poco dopo che ci metti piede

Più alta la difficoltà, più trappole, ritmo più veloce e labirinto più buio.

## Comandi

- **W A S D**: movimento (4 direzioni)
- **ESC** o **P**: menu di pausa (Riprendi, Ricomincia, Torna alla home, Esci)
- Nella home **A/D**, nei menu **W/S** (o il mouse) per scegliere, **INVIO** per confermare

## Struttura

- `main.py`: generazione del labirinto, collisioni, game loop e passaggi tra home, livelli e menu
- `home.py`: schermata iniziale, elenco dei livelli, portone animato e funzioni grafiche comuni (colori, font, torce)
- `menu_pausa.py`: tavola di pietra usata per la pausa e per le schermate di vittoria / sconfitta
- `grafica_livello.py`: aspetto del livello (pavimento, ombre, decorazioni, torce e luce)
- `oggetti_livello.py`: uscita, token, trappole, vite e barra in alto; la tabella `DIFFICOLTA` regola i livelli
- `texture/walls/`: texture dei muri
- `texture/player/`: sprite del giocatore
