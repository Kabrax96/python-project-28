# METROMAPS

A 90s arcade-style game about the Paris metro. The player sees a map of Paris, is asked to draw a
metro line from memory ("Draw line 12") with the mouse, and gets an accuracy score from 0 to 100 %.
Each game has 16 stages: the 16 Paris metro lines in a random order.

Python project for the *Python* course of the MSc in Data Sciences & Business Analytics
(ESSEC & CentraleSupélec). It only uses the topics of the course: data structures, files and modules,
functions, classes, Tkinter, numpy, pandas and matplotlib.

## Status

**V1** – first playable version: map of Paris, drawing with the mouse, scoring and a simple
high-score list. Still missing: player profiles, statistics, light/dark screen, zoom, tests.

## Roadmap

| Stage | Content |
|---|---|
| V0 | Folder structure, README, `.gitignore`, `requirements.txt` |
| V1 | Metro data, data model, scoring, game rules, basic Tkinter interface, scores in CSV |
| V2 | Arcade interface (light/dark, zoom, help options), player profiles and ranks, statistics, tests |

## Repository structure

```
metromaps/
├── README.md
├── .gitignore
├── requirements.txt
├── main.py            starts the game
├── metro_model.py     Station, MetroLine, MetroNetwork (reads the JSON data)
├── scoring.py         compares a drawing with the real line (numpy)
├── game.py            rounds and results
├── gui.py             Tkinter interface
├── stats.py           scores.csv and high scores
├── data/
│   └── cities/        paris.json: stations, lines, colours, map layers
├── tools/
└── docs/
```

## Run

```bash
pip install -r requirements.txt
python main.py
```

## How the game works

1. The game asks for a line, for example *Draw line 12*, with its official colour.
2. The player draws it on the map of Paris (20 arrondissements, the Seine).
3. The drawing is compared with the real line:
   - **precision**: how close the drawing stays to the real line,
   - **coverage**: how much of the real line the drawing covers.
4. The score (0–100 %) is the harmonic mean of the two; 100 % gives 1000 points.
5. After 16 lines the game shows the final score, the rank and the high scores.

## Requirements

- Python 3.10 or later, with Tkinter (included in the python.org installers)
- numpy

```bash
git clone https://github.com/Kabrax96/python-project-28.git
cd python-project-28
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Data sources

- Paris arrondissements: Paris Open Data (ODbL)
- Communes and departments of Île-de-France: IGN Admin Express, via the france-geojson project (Licence Ouverte)
- Rivers: Natural Earth (public domain)

## Team

- Alejandro Morales
