# Where the danger comes from: Atalanta, Serie A 2017/18

Where does Atalanta create its chances, where does it concede them, and how does that compare with an average Serie A team? This project answers that with an expected-goals (xG) model built from public Wyscout event data, and then looks at how each shot started and whether the defence has a weak spot.

Everything is in one notebook, [`danger_analysis.ipynb`](danger_analysis.ipynb), which runs from the raw files to the conclusions. GitHub shows it with all the tables and pictures.

This is a personal project. It is not connected to Atalanta or Wyscout.

## What I found

Over 38 league matches Atalanta created 63.2 xG and conceded 33.3. An average Serie A team creates and concedes about 45.8. The ranges below come from resampling the 38 matches 5,000 times.

- **Atalanta creates more and concedes less than an average team:** +17.4 xG created (range +8.8 to +26.4) and 12.5 xG less conceded (range -17.6 to -7.2).
- **The gap is inside the penalty area, mostly the central box.** There Atalanta creates +9.3 xG more (range +3.9 to +14.9) and concedes less, and both gaps stay away from zero. The extra xG looks like more shots in the box, not better shots.
- **It is open play, not set pieces.** Corners and free kicks give 19% of Atalanta's xG, the same as the average team. Most shots start from a recovered ball: Atalanta gets 36.7 xG from them against 26.9 for an average team, and its opponents get 20.9 against 26.9.
- **The style does not show as a different mix of moves.** The share of crosses, through balls, long balls, short play and direct shots is close to the average team's. Atalanta has more of nearly everything.
- **No clear weak spot.** I tested 22 patterns (how the move was played and where the shot was taken, wing crosses by side of the goal, and parts of the match). Atalanta concedes more than the average team in 4, and none is clearly above. The closest lead is crosses from the wing ending at the near post side (12 shots, +0.4 xG, range -0.7 to +1.8), which one season cannot confirm.
- **In the six matches where Atalanta conceded the most xG,** the opponent had more shots (14.0 against 8.9) and more of them inside the box. It was not set pieces, late shots or one kind of play. Atalanta won three of those six.

![Atalanta against the average team, by zone](assets/danger_zones_atalanta_vs_average.png)

![How sure are the zone differences](assets/danger_zones_uncertainty.png)

![Where the ball was won](assets/danger_recoveries_vs_average.png)

![How each shot started](assets/danger_moves_start.png)

![Weak-spot scan](assets/danger_weak_spots.png)

## How it works

1. Pick out every non-penalty shot and describe it by distance, angle, header and free kick.
2. Train a logistic-regression xG model and test it on matches it has never seen (2,330 shots; AUC about 0.79, better than a constant guess on the Brier score).
3. Build a match-by-match table for Atalanta and check it against the real scores (it reproduces every score once penalties are counted).
4. Split the pitch into zones and map where Atalanta's xG comes from and where it is conceded, against an average team.
5. Resample the 38 matches 5,000 times to show how far each difference could move with a different set of matches.
6. For every shot, walk back through the events to find the move that ended in it, and describe how it started (corner, free kick, throw-in, goal kick, goalkeeper, rebound or a recovered ball), what the last ball was, and where it started.
7. Scan patterns for weak spots against the average team, and look at the matches with the most xG conceded.

## Run it

1. Download the Wyscout 2017/18 data from the [figshare collection "Soccer match event dataset"](https://figshare.com/collections/Soccer_match_event_dataset/4415000) and put it in a `data/` folder at the top of the repository (one level above the notebook), like this:
   - `data/teams.json`
   - `data/matches/matches_Italy.json`
   - `data/events/events_<League>.json` for Italy, England, France, Germany and Spain
2. Install the libraries, from this folder: `pip install -r requirements.txt`
3. Open the notebook and choose "Restart and run all". The pictures are saved in the `assets/` folder. The event files are large, so loading them is the slow part.

Developed on Python 3.12. The data is not in this repository because it is large. It is published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), so you can download it from the figshare page above.


## Limits

- The xG model sees only distance, angle, header and free kick. It has no defender, goalkeeper or pressure information, so it describes where shots are taken, not how well the team finished or defended. It slightly over-predicts Serie A goals (about 3%), the same for every team.
- One season, 38 matches, and only Serie A (no European or cup matches). The ranges show how much the differences move with the choice of matches, not whether next season would look the same.
- Wyscout does not mark possessions, so the "moves" are cut out with my own rules (see section 10 of the notebook). Small differences between start types should not be over-read.
- The weak-spot scan tests many patterns on one season, so a few can look clear by chance. A pattern with fewer than about 10 shots cannot be confirmed.
- "Left" and "right" in the zone names rely on an assumption about the direction of Wyscout's y axis.
- The data is from 2017/18, so squads and tactics are out of date.

## What I would do next

With public event data, this project can say where shots are taken and how the moves behind them started. It cannot say why. These are the next steps I would take, roughly in this order:

- **Add context to the xG model.** Use the positions of defenders and the goalkeeper, which needs tracking data or freeze-frame data, so the model can tell a free shot from a crowded one and a finishing signal can be separated from shot quality.
- **Follow the moves before the shot.** Measure what happens before the shot (progression, pressure, speed) and test which kinds of moves lead to the best chances, with a proper possession definition instead of my own rules.
- **Use more than one season.** The ranges here show how much the result moves with the choice of matches. More seasons would show whether the weak-spot scan finds anything that repeats.
- **Turn it into opponent preparation.** Run the same scan on the next opponent, to show where a team creates and concedes its danger and where the usual patterns break, in a one-page brief for the coaching staff.

## Credit

Data: Pappalardo, L., Cintia, P., Rossi, A., Massucco, E., Ferragina, P., Pedreschi, D., Giannotti, F. (2019). *A public data set of spatio-temporal match events in soccer competitions.* Scientific Data 6, 236. https://doi.org/10.1038/s41597-019-0247-7

The data is licensed CC BY 4.0. All analysis, models and pictures here are my own work and use the data without changes to the original files.