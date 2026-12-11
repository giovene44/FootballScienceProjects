# Football Science Projects

Football data projects built on public event data. Each project lives in its own folder with its own README, notebook, requirements and pictures, so it can be read and run on its own.

These are personal projects. They are not connected to any club or to Wyscout.

## Projects

| Project | Question | Data | Main finding |
|---|---|---|---|
| [DangerAnalysis](DangerAnalysis/) | Where does Atalanta create and concede its chances, and how does that compare with an average Serie A team? | Wyscout 2017/18 (public) | Atalanta created +17.4 xG and conceded 12.5 xG less than an average team over 38 matches, mostly in the central box and in open play. No clear defensive weak spot was found. |

## Data

The data is not in this repository. The projects use the public Wyscout 2017/18 event data from the [figshare collection "Soccer match event dataset"](https://figshare.com/collections/Soccer_match_event_dataset/4415000). It is licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Put it in a `data/` folder at the top of this repository, so that all projects can use the same files:

```
data/
  teams.json
  matches/matches_Italy.json
  events/events_Italy.json    (and England, France, Germany, Spain)
```

## Run a project

```
pip install -r DangerAnalysis/requirements.txt
```

Then open the notebook in the project folder and choose "Restart and run all". Developed on Python 3.12.

## Credit

Pappalardo, L., Cintia, P., Rossi, A., Massucco, E., Ferragina, P., Pedreschi, D., Giannotti, F. (2019). *A public data set of spatio-temporal match events in soccer competitions.* Scientific Data 6, 236. https://doi.org/10.1038/s41597-019-0247-7
