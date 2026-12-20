# Football Science Projects

Football data projects built on public event and tracking data. Each project lives in its own folder with its own README, notebook, requirements and pictures, so it can be read and run on its own.

These are personal projects. They are not connected to any club, to Wyscout, SkillCorner or StatsBomb.

## Projects

| Project | Question | Data | Main finding |
|---|---|---|---|
| [DangerAnalysis](DangerAnalysis/) | Where does Atalanta create and concede its chances, and how does that compare with an average Serie A team? | Wyscout 2017/18 (public) | Atalanta created +17.4 xG and conceded 12.5 xG less than an average team over 38 matches, mostly in the central box and in open play. No clear defensive weak spot was found. |
| [PitchControl](PitchControl/) | Which team controls the space when a pass is played, and what does that say about the pass? | SkillCorner open tracking, 20 A-League matches 2024/25 | The control of the receiver's spot tells completed passes from lost ones (AUC 0.795 on 15,991 passes, against 0.623 for pass length). Passes into more dangerous areas fail more often, even when the receiver looks free. SkillCorner's own pass model is stronger (0.903). |
| [ImprovedxG](ImprovedxG/) | Does seeing the defenders and the goalkeeper improve an expected-goals model? | StatsBomb open data, Bundesliga 2023/24 (34 matches, 908 shots) | The freeze frame lowers the log loss a little (0.314 to 0.303), but with 102 goals the gain could be noise. The goalkeeper's position carries it. StatsBomb's own xG is clearly better (0.289). |

## Data

The data is not in this repository.

**DangerAnalysis** uses the public Wyscout 2017/18 event data from the [figshare collection "Soccer match event dataset"](https://figshare.com/collections/Soccer_match_event_dataset/4415000), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Put it in a `data/` folder at the top of this repository:

```
data/
  teams.json
  matches/matches_Italy.json
  events/events_Italy.json    (and England, France, Germany, Spain)
```

**PitchControl** uses the [SkillCorner open data](https://github.com/SkillCorner/opendata) (MIT licence). Run `python download_data.py` in the `PitchControl/` folder. It saves the files in `data/skillcorner/`, in the same `data/` folder.

**ImprovedxG** uses the [StatsBomb Open Data](https://github.com/statsbomb/open-data), under StatsBomb's user agreement. Run `python download_data.py` in the `ImprovedxG/` folder. It saves the files in `data/statsbomb/`, in the same `data/` folder.

## Run a project

```
pip install -r DangerAnalysis/requirements.txt
pip install -r PitchControl/requirements.txt
pip install -r ImprovedxG/requirements.txt
```

Then open the notebook of the project (see its README for the data) in the project folder and choose "Restart and run all". Developed on Python 3.12.

## Credit

Pappalardo, L., Cintia, P., Rossi, A., Massucco, E., Ferragina, P., Pedreschi, D., Giannotti, F. (2019). *A public data set of spatio-temporal match events in soccer competitions.* Scientific Data 6, 236. https://doi.org/10.1038/s41597-019-0247-7

SkillCorner open data: https://github.com/SkillCorner/opendata

StatsBomb open data: https://github.com/statsbomb/open-data