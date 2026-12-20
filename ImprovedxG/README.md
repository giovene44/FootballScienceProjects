# Does seeing the defenders improve expected goals?

**The football question.** An expected-goals (xG) model says how likely a shot is to be a goal. A simple one only knows where the shot was taken. But a shot is also harder when defenders are in the way and the goalkeeper is well placed. Do those details make the model better?

**What this project does.** It uses StatsBomb's free event data for the Bundesliga 2023/24 (34 matches, Bayer Leverkusen's season) and builds two xG models: one that knows only the position and type of the shot, and one that also reads the *freeze frame*, the positions of the players around the shot. Both are tested on matches they have not seen, and compared with StatsBomb's own xG.

I wrote the notebook step by step, with an AI assistant (Claude) as a tutor. I can explain every step.

The notebook is `xg_defenders.ipynb`: it has the explanations and all the results.

## What I found

There are 908 shots (penalties removed) and only 102 goals, so every result comes with its range of uncertainty. The ranges come from replaying the 34 matches 1,000 times, drawing matches with replacement.

| model | AUC | log loss |
|---|---|---|
| always say the average | | 0.351 |
| shot position and type (distance, angle, header, free kick) | 0.749 | 0.314 |
| + freeze frame (defenders in the way, closest defender, goalkeeper off his line) | 0.751 | 0.303 |
| StatsBomb's own xG | 0.787 | 0.289 |

(AUC: take one goal and one non-goal at random; it is the chance that the goal has the higher xG. 0.5 is a coin toss. Log loss punishes confident wrong predictions: lower is better.)

**1. The freeze frame helps a little, but I cannot show that it is real.**
The log loss improves by 0.011, with a 95% range from -0.002 to +0.024. The range includes zero. The AUC does not change (+0.002, range -0.026 to +0.028). With 102 goals the data is too small to tell.

**2. The goalkeeper's position carries the gain. The defenders do not.**

| added to the position model | AUC | log loss |
|---|---|---|
| defenders in the way (inside the triangle between the shot and the posts) | 0.742 | 0.315 |
| distance to the closest defender | 0.746 | 0.311 |
| goalkeeper's distance from his goal line | 0.756 | 0.303 |

![Gain in log loss over the position model](assets/xg_freeze_frame_gains.png)

**Four shots and the freeze frame.** Each shot is picked by a fixed rule (the biggest chance not scored, a goal from the smallest chance, and the shots where the freeze frame raises and lowers my xG the most). Under each shot: my xG with position only, with the freeze frame, and StatsBomb's. The shot of Frimpong (minute 93) shows the weak point of my goalkeeper feature, see Limits.

![Four shots with their freeze frames](assets/xg_four_shots.png)

**Shots from the same spot.** Each row has two shots from almost the same spot (within 1.5 yards, same body part), so the position model gives them nearly the same xG. The freeze frame separates them, and my freeze-frame model and StatsBomb's rank each pair the same way. These pairs are picked for the largest difference in StatsBomb's xG out of 1,169 pairs: they show what the freeze frame can do, not what it does on average.

![Pairs of shots from the same spot](assets/xg_same_spot_pairs.png)

**3. StatsBomb's own xG is clearly better than mine.**
Their log loss is better than my freeze-frame model by 0.014 (range +0.003 to +0.024) and their AUC by 0.035 (range +0.012 to +0.062). That is not surprising: they train on far more shots and use more information. This project does not test which of those matters most.

## Limits

- **Few goals.** 102 goals in one league season. The gains I measure are of the same size as the noise.
- **One team's season.** The open data contains Leverkusen's matches, so most shots are theirs (and their opponents' shots against them).
- **The freeze frame shows only the players the camera sees.** The count of defenders in the way is a lower bound.
- **The goalkeeper feature is too simple.** I measure how far the goalkeeper stands from his goal line. When a goalkeeper runs out to close the shooter down, that reads as "badly placed": my model gives 0.68 to a shot that StatsBomb rates at 0.10 (the Frimpong shot above). A better measure would use the distance between the goalkeeper and the shooter.
- **The "defenders in the way" measure is crude.** It counts defenders inside a triangle. It knows nothing about pressure, body position or who is marking whom.
- **One choice made after looking at the results.** One goalkeeper stands 81 yards off his line. I cut that distance at 15 yards so that a single case cannot pull a straight-line model. Without the cut, the freeze-frame model scores slightly better (log loss 0.300).
- **Simple models.** Logistic regression with no tuning. A more flexible model might use the freeze frame better.

## What I would do next

- Replace the goalkeeper feature with the distance between the goalkeeper and the shooter, and test it on matches that were not used to choose it.
- Use more data: other seasons and competitions in StatsBomb's open data that have freeze frames, to see if the gain from the freeze frame becomes clear with more goals.
- Try a model that can capture how the effect of the goalkeeper depends on where the shot comes from.

## How to run

```
pip install -r requirements.txt
python download_data.py          # about 110 MB, to ../data/statsbomb/
jupyter notebook xg_defenders.ipynb
```

## Data and credit

Data: **StatsBomb**, [StatsBomb Open Data](https://github.com/statsbomb/open-data). Use of the data is under StatsBomb's user agreement. This is a personal project and is not connected to StatsBomb or any club.

![StatsBomb](assets/statsbomb_logo.png)
