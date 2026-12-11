# Where does the danger come from? (Serie A 2017/18)

Football question: where does Atalanta's own danger come from, and which opponents and
players create the most danger against them? The goal is a one-page match-preparation brief
for one opponent.

This is a personal project. No club has used it.

## Data

Public Wyscout 2017/18 dataset (Pappalardo et al., Scientific Data, 2019), published on figshare
(search for "Soccer match event dataset"). Check its licence and credit it when you publish.
Download these files into `data/`:

- `events_Italy.json`
- `matches_Italy.json`
- `teams.json`
- `players.json`

`data/` is ignored by git on purpose.

## Setup

```
pip install -r requirements.txt
PYTHONPATH=src pytest -q
```

## What exists so far

- `src/danger/data.py`: loads the JSON files.
- `src/danger/shots.py`: turns events into a table of shots with distance, angle, header and free-kick flags.
- `src/danger/xg.py`: logistic-regression xG, a split by match, metrics and a calibration table.
- `tests/`: tests that run on small synthetic events, not on the real data.

## What is still to do

1. Run the loader and `extract_shots` on the real files. Check the assumptions listed at the top of `shots.py`.
2. Train xG on the real shots. Report the metrics and the calibration table. Say what the model cannot see (no goalkeeper or defender positions).
3. Danger map for Atalanta: by zone, open play versus set pieces, and the players involved.
4. The same for opponents. Rank teams and players by xG and chances created per 90 minutes.
5. One-page brief for one opponent.
6. Dashboard, Docker image, CI and an Azure deployment.

## Limits

The data is from the 2017/18 season, so the squads are out of date. The xG model uses shot location and type only.
