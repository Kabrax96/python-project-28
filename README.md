# METROMAPS

A 90s arcade-style Tkinter game (dark or light screen): the player sees a map of Paris, is asked
to draw a metro line (e.g. "Draw line 12") with the mouse, and gets an accuracy score from 0 to 100 %.
Every game has 16 stages: the 16 metro lines in a random order.
Scores are saved to `scores.csv` and summarised with pandas and matplotlib.

## Run

```bash
pip install numpy pandas matplotlib     # tkinter ships with Python
python main.py
```

`python stats.py` prints a summary of all saved scores and saves a chart (`stats.png`).

## Versions

The final game is the one at the root of the repository. The earlier versions are kept in
`versions/`, each one runs on its own:

| Version | Folder | What it has |
|---|---|---|
| V0 | `versions/v0` | Minimum that runs: random line, draw it, check, score |
| V1 | `versions/v1` | First full game: start screen, 16 lines, total points, high scores in CSV |
| V2 | root | Final version: arcade interface, light/dark, zoom, help options, player profiles, ranks, statistics, tests |

```bash
cd versions/v0 && python main.py     # or versions/v1
```

## Controls

| Action | Mouse / key |
|---|---|
| Draw (several strokes allowed, e.g. for branches) | Hold left button and drag |
| Clear drawing | CLEAR button or C |
| Check the drawing (score + real line) | NEXT LINE button or Enter |
| Go to the next line | NEXT LINE button or Enter again |
| Undo last stroke | Z |
| Zoom in / out on the map | Mouse wheel or trackpad scroll, + / − keys, ZOOM buttons (0 = reset) |
| Move the zoomed map | Right-button drag (two-finger click on a Mac trackpad) |
| Switch dark / light screen | T (or SCREEN on the start page) |
| After the last line | PLAY AGAIN (new game, same player) or BACK (start screen) |

## Files

| File | Role |
|---|---|
| `main.py` | Entry point, loads the data and starts the app |
| `metro_model.py` | `Station`, `MetroLine`, `MetroNetwork`, `MetroDataError`; reads the JSON file |
| `scoring.py` | Compares the drawing with the real line using numpy |
| `game.py` | `GameSession` and `RoundResult`: rounds and results, no interface code |
| `gui.py` | Tkinter interface: start screen, game screen, statistics window |
| `backend.py` | Back end interface (`Backend`) and its local version (`LocalBackend`): high scores, ranks, profiles |
| `players.py` | Player profiles (`Player`, `PlayerStore`) saved in `players.json` |
| `stats.py` | Scores in `scores.csv` (one row per round, with city); statistics and chart with pandas and matplotlib |
| `data/cities/paris.json` | Paris: 321 stations, 16 lines (with branches), colours, map layers |
| `test_metromaps.py` | 14 automatic checks of data, scoring, game rules and back end (`python test_metromaps.py`) |
| `tools/update_stations.py` | Replaces station coordinates with the official IDFM ones (see below) |

## Look and feel

Neon vector graphics on a black CRT screen with scanlines, a HUD (1UP, STAGE, SCORE, HI),
letter grades (S, A, B, C, D), a counting score, a HIGH SCORES table and a blinking GAME OVER.
Each round is worth up to 1000 points (100 % = 1000).

### Fonts

The logo and the interface use a pixel font. The game picks the most "arcade" font installed. For the full effect, install the free
[Press Start 2P](https://fonts.google.com/specimen/Press+Start+2P) font; otherwise it uses
Fixedsys, Monaco, Consolas or Courier.

## Back end

Everything stored about players and scores goes through `backend.py`:

- `scores.csv`: one row per round (date, player, city, line, score, precision, coverage, deviation)
- `players.json`: one profile per player and city (games, best game, total points, best score per line)
- `LocalBackend.record_game()` saves a finished game and returns its rank, whether it is a new high score
  and whether it is a personal best (shown on the GAME OVER screen)
- the start screen shows the profile of the name being typed: best score, games played and the 3 lines to practice

Files are written safely (temporary file, then `os.replace`), an old `scores.csv` without a city column is
migrated automatically, an empty `scores.csv` is treated as "no scores yet", and a damaged `players.json` is set aside instead of crashing the game.
The GUI only uses the `Backend` methods, so an online version (shared leaderboard on a server) can be
plugged in later with the same methods.

## Map and hints

The map is zoomed on Paris (20 arrondissements, the Seine and the two woods); the suburbs stay plain grey.
Lines that leave Paris are scored only on the part visible on the whole-Paris map.
You can zoom up to x8; zooming never changes the score.

HELP options (remembered in `settings.json`): SHOW TERMINI, PLACE NAMES, OTHER LINES (EASY).

## Scoring

1. Drawing and real line are resampled with one point every 30 m.
2. **Precision**: how close each drawn point is to the real line.
   **Coverage**: how much of the real line is covered by the drawing.
3. A distance `d` becomes a mark `exp(-d² / 2σ²)` with σ = 450 m.
4. Score = harmonic mean (F1) of precision and coverage.

Reference values: drawing 150 m away from the line gives about 95 %, 400 m about 67 %,
and drawing only half of the line about 76 %.

## Score view
METROMAPS uses an arcade-style player name rather than a login system. Players enter a name before starting, and their scores are saved locally under that name. The leaderboard displays the highest scores alongside player names. Accounts and passwords are unnecessary for this local game; names identify score records but do not authenticate users.

## Course topics used

| Session | Topic | Where |
|---|---|---|
| 1 | Variables, branching, loops, functions | everywhere; `verdict()` in `scoring.py` |
| 2 | Lists, tuples, dicts, sets, comprehensions | `metro_model.py` (stations dict, `stations` property uses a set) |
| 3 | Files (JSON, CSV), modules, exceptions | `MetroNetwork.from_json`, `stats.save_session`, `MetroDataError` |
| 4 | Scopes, closures, copies | keyboard shortcuts in `MetroApp` (closure), `list(ids)` copy in `game.py` |
| 5 | Classes, inheritance, Tkinter, callbacks | `StartScreen`/`GameScreen` inherit `tk.Frame`; `Command` callable class |
| 6 | numpy, pandas, matplotlib | broadcasting in `scoring.nearest_distances`; `stats.py` |

## Data

Each city is one JSON file in `data/cities/` (stations, lines, line order, map centre, map layers),
listed in `CITIES` in `metro_model.py`. Only Paris for now; adding a city means adding its file.

Map layers (already processed into `data/cities/paris.json`, no download at run time):

- Paris arrondissements: Paris Open Data, via the click_that_hood project (ODbL)
- Communes and departments of Île-de-France: france-geojson project, from IGN Admin Express (Licence Ouverte)
- Seine and Marne outside Paris: Natural Earth 10 m (public domain); inside Paris the Seine is the border between the two banks' arrondissements


Station coordinates are approximate (about 100–200 m), compiled for the game.
To use the official ones, download the Île-de-France Mobilités dataset "Emplacement des gares IDF"
(CSV or GeoJSON) from https://prim.iledefrance-mobilites.fr and run:

    python tools/update_stations.py emplacement-des-gares-idf.csv           # report only
    python tools/update_stations.py emplacement-des-gares-idf.csv --write   # update paris.json (backup kept)

## Team

- Alejandro Morales
- Paul Derouane
- Fernando Tato Pereira
