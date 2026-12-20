# Which team controls the space, and what does it say about a pass?

**The football question.** When a player passes, the receiver stands somewhere with opponents around him. How likely is it that his team gets to that spot first? And are the passes that move the ball into more dangerous areas also the ones that are more likely to fail?

**What this project does.** It builds a *pitch control* model from SkillCorner's open tracking data (20 A-League matches, 2024/25). For every point of the pitch it estimates which team would reach the ball first. Then it uses that to judge 16,003 real passes at the moment they are played. No setting of the model is fitted to the passes, so the checks below are real tests.

I wrote the notebook step by step, with an AI assistant (Claude) as a tutor. I can explain every step.

## What I found

**1. Control tells completed passes from lost ones, in every match.**
On 15,991 usable passes, the control of the receiver's spot separates completed from lost passes with an AUC of **0.795**. (AUC: take one completed and one lost pass at random; it is the chance that the completed one has the higher control. 0.5 is a coin toss.) Pass length alone gives 0.623. The AUC is above 0.5 in all 20 matches (lowest 0.69, median 0.79, highest 0.86).

| receiver's spot | passes | completed |
|---|---|---|
| risky (control below 0.6) | 3,914 | 62.7% |
| contested (0.6 to 0.9) | 3,963 | 79.6% |
| safe (0.9 and above) | 8,114 | 96.5% |

![Validation](assets/pitchcontrol_validation.png)

In a fair test, each match is left out in turn and a simple model is learned on the other 19 (on the 15,103 passes that also have SkillCorner's own estimate): pass length 0.635, control 0.804, both together 0.820. **SkillCorner's own pass model is stronger (0.903), and adding control to it changes nothing (0.901).** So this is not a better pass model than theirs. It is a simple one that can be read, drawn and explained.

**2. Passes into more dangerous areas fail more often, even when the receiver looks free.**
I measured how dangerous each area is with a *shot value*: of all possessions that started there, the share that led to a shot (SkillCorner's flag `lead_to_shot`). A pass is *progressive* if it raises the shot value by 0.04 or more (18% of passes).

| control of the receiver's spot | not progressive | progressive |
|---|---|---|
| risky | 70% completed (2,148) | 54% (1,766) |
| contested | 82% (3,136) | 72% (827) |
| safe | 97% (7,800) | 88% (314) |

![Risk and reward](assets/pitchcontrol_risk_reward.png)

This describes what happened. It does not say what a team should play: a team that never takes this risk never creates chances, and the project does not price a lost ball.

**3. The result depends on the model settings.**
The settings are common public values (reaction time 0.7 s, top speed 5 m/s, ball speed 15 m/s, rate of taking control 4.3). Changing one at a time by 30% on 5 matches moves the AUC from 0.802 to between 0.77 and 0.83. Reaction time matters most (0.830 with x0.7, 0.773 with x1.3); the rate of taking control makes no difference. Other values would score better on this data, but picking them from the same passes would be too optimistic, so I kept the public ones.

## The model in short

1. From the tracking (10 frames a second), take each player's position and his speed over 0.2 s.
2. A player first reacts for 0.7 s, still moving as before, and then runs straight to a spot at 5 m/s. That gives his arrival time at every spot.
3. The ball reaches the spot first (15 m/s). From then on, a spot is shared in small time steps (0.05 s, 10 s in total): players who have "got there" take a part of what is still free. The arrival is fuzzy: an S-curve, 0.5 at the arrival time.
4. A team's control of a spot is the sum of what its players took.

| the simple map: the fastest player wins | the soft map: the spot is shared |
|---|---|
| ![simple](assets/simple_control_map.png) | ![soft](assets/soft_control_map.png) |

Four passes, picked by a fixed rule (progressive passes with the highest gain): a risky pass that worked, a safe pass that moved the ball forward, a risky pass that failed, and a pass the model rated safe that failed. The colour of the map is the shirt colour of the team that would reach each area first.

![Four moments](assets/pitchcontrol_moments.png)

## Limits

- **The tracking comes from the broadcast camera.** About 57% of the positions are seen by the camera, and the rest are filled in. Only about 74% of the in-play frames have all 22 players, and the passes in the other frames are skipped (12 of 16,003 passes).
- **A-League, 20 matches.** This is not Serie A. The method runs on any tracking data in this format.
- **Players are points** with the same top speed. The model knows nothing about skill, body orientation or pressure, and it looks at the receiver's spot, not at the passing lane.
- **Control is not a probability.** Below 0.6 it tells little (62% to 70% of passes arrive), so I use three broad groups.
- **The shot value is simple:** the share of possessions that lead to a shot, by area (15 x 8 areas, lightly smoothed).

## What I would do next

Fit the reaction time and the speeds on some matches and test them on the others. Compare with SkillCorner's model pass by pass, to find where the two disagree: those passes are worth watching on video. The same shot value idea could also be built from Wyscout events, to see where Atalanta's dangerous moves start.

## How to run

```
pip install -r requirements.txt
python download_data.py          # about 2 GB, to ../data/skillcorner/
jupyter notebook pitch_analysis.ipynb
```

The tracking files are stored with Git LFS, so a normal `git clone` of SkillCorner's repository only gives small placeholder files. That is why the script downloads them directly. The whole notebook runs in a few minutes once the data is there. The notebook saves three small tables (`all_passes.csv` with the 16,003 passes and their control, `possessions.csv` and `quality.csv`). If they are in the folder, the notebook loads them and skips the slow loop over the 20 matches. The first sections still read one match from `../data/skillcorner/`, so the data is needed to run the notebook from the top.

## Data and credit

[SkillCorner open data](https://github.com/SkillCorner/opendata) (MIT licence). This is a personal project and is not connected to SkillCorner or any club. Please credit SkillCorner if you reuse the pictures.
