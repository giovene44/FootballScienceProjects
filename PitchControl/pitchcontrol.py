"""Pitch control from SkillCorner broadcast tracking data.

A physics-based model in the style of Spearman (2018): for every point of the
pitch, each player gets a probability of reaching it in time, and those
probabilities are turned into the chance that each team controls the point.

The model parameters are the values commonly used in public implementations of
that paper. They are not fitted to this data.
"""
from dataclasses import dataclass
import json

import numpy as np
import pandas as pd
from scipy.signal import savgol_filter

FPS = 10  # SkillCorner tracking frames per second


@dataclass
class Params:
    """Settings of the pitch control model."""
    reaction_time: float = 0.7      # seconds before a player reacts
    max_speed: float = 5.0          # metres per second a player can run
    sigma: float = 0.45             # spread of the time a player needs (seconds)
    attack_rate: float = 4.3        # how fast the team with the ball takes control
    defence_ratio: float = 1.0      # defence rate as a multiple of attack_rate
    ball_speed: float = 15.0        # average speed of a pass (metres per second)
    time_step: float = 0.05         # integration step (seconds)
    max_time: float = 10.0          # integration length after the ball arrives (seconds)


@dataclass
class Match:
    """One match: smoothed player positions and velocities, frame by frame."""
    match_id: int
    meta: dict
    home_id: int
    away_id: int
    period: np.ndarray          # (frames,) 1 or 2, NaN when the ball is out of play
    ball: np.ndarray            # (frames, 3) x, y, z
    player_ids: np.ndarray      # (players,)
    player_team: np.ndarray     # (players,) team id
    x: np.ndarray               # (frames, players), smoothed
    y: np.ndarray
    vx: np.ndarray              # metres per second
    vy: np.ndarray
    detected: np.ndarray        # (frames, players) True when the camera saw the player
    pitch_length: float
    pitch_width: float


def _runs(valid):
    """Start and end index of each run of True values."""
    edges = np.flatnonzero(np.diff(np.r_[0, valid.astype(np.int8), 0]))
    return zip(edges[::2], edges[1::2])


def _smooth(series, window=7, order=2, max_gap=5):
    """Fill short gaps, then smooth a coordinate and differentiate it."""
    filled = pd.Series(series).interpolate(limit=max_gap, limit_area="inside").to_numpy()
    pos = np.full(len(filled), np.nan)
    vel = np.full(len(filled), np.nan)
    for start, end in _runs(~np.isnan(filled)):
        part = filled[start:end]
        if len(part) >= window:
            pos[start:end] = savgol_filter(part, window, order)
            vel[start:end] = savgol_filter(part, window, order, deriv=1, delta=1 / FPS)
        else:                                   # too short to smooth: keep as is, no speed
            pos[start:end] = part
            vel[start:end] = 0.0
    return pos, vel


def load_match(folder, match_id, speed_cap=12.0):
    """Read one SkillCorner match folder into a Match."""
    prefix = f"{folder}/{match_id}"
    meta = json.load(open(f"{prefix}_match.json"))
    team_of = {p["id"]: p["team_id"] for p in meta["players"]}

    rows = []
    with open(f"{prefix}_tracking_extrapolated.jsonl") as handle:
        for line in handle:
            rows.append(json.loads(line))
    n = len(rows)
    assert all(r["frame"] == i for i, r in enumerate(rows)), "frames are not 0..n-1"

    ids = sorted({p["player_id"] for r in rows for p in r["player_data"]})
    col = {pid: i for i, pid in enumerate(ids)}
    x = np.full((n, len(ids)), np.nan)
    y = np.full((n, len(ids)), np.nan)
    seen = np.zeros((n, len(ids)), dtype=bool)
    period = np.full(n, np.nan)
    ball = np.full((n, 3), np.nan)
    for i, r in enumerate(rows):
        if r["period"] is not None:
            period[i] = r["period"]
        b = r["ball_data"]
        if b["x"] is not None:
            ball[i] = (b["x"], b["y"], b["z"] if b["z"] is not None else 0.0)
        for p in r["player_data"]:
            j = col[p["player_id"]]
            x[i, j], y[i, j] = p["x"], p["y"]
            seen[i, j] = bool(p["is_detected"])

    vx = np.full_like(x, np.nan)
    vy = np.full_like(y, np.nan)
    for j in range(len(ids)):
        x[:, j], vx[:, j] = _smooth(x[:, j])
        y[:, j], vy[:, j] = _smooth(y[:, j])
    speed = np.hypot(vx, vy)                    # tracking errors can give impossible speeds
    scale = np.where(speed > speed_cap, speed_cap / np.maximum(speed, 1e-9), 1.0)
    vx, vy = vx * scale, vy * scale

    return Match(
        match_id=match_id, meta=meta,
        home_id=meta["home_team"]["id"], away_id=meta["away_team"]["id"],
        period=period, ball=ball,
        player_ids=np.array(ids), player_team=np.array([team_of.get(p, -1) for p in ids]),
        x=x, y=y, vx=vx, vy=vy, detected=seen,
        pitch_length=float(meta["pitch_length"]), pitch_width=float(meta["pitch_width"]),
    )


def attacks_positive_x(match, team_id, period):
    """True if the team attacks towards +x in this period (home_team_side lists the home team)."""
    home_goes_right = match.meta["home_team_side"][int(period) - 1] == "left_to_right"
    return home_goes_right if team_id == match.home_id else not home_goes_right


def make_grid(pitch_length=105.0, pitch_width=68.0, step=2.0):
    """Centres of square cells covering the pitch. Returns (cell centres, nx, ny)."""
    xs = np.arange(-pitch_length / 2 + step / 2, pitch_length / 2, step)
    ys = np.arange(-pitch_width / 2 + step / 2, pitch_width / 2, step)
    gx, gy = np.meshgrid(xs, ys)               # shape (ny, nx)
    return np.column_stack([gx.ravel(), gy.ravel()]), len(xs), len(ys)


def control_surface(att_pos, att_vel, def_pos, def_vel, ball_pos, grid, params=Params()):
    """Probability that each team controls each grid cell.

    Positions and velocities are (players, 2) arrays in one shared pitch frame.
    Returns (attack control, defence control, uncontrolled rest), each of length len(grid).
    """
    p = params

    def reach_time(pos, vel):
        # where the player will be after reacting, then straight running at top speed
        future = pos + vel * p.reaction_time
        distance = np.linalg.norm(grid[None, :, :] - future[:, None, :], axis=2)
        return p.reaction_time + distance / p.max_speed

    t_att = reach_time(att_pos, att_vel)
    t_def = reach_time(def_pos, def_vel)
    t_ball = np.linalg.norm(grid - ball_pos[None, :], axis=1) / p.ball_speed

    slope = np.pi / (np.sqrt(3.0) * p.sigma)
    rate_att = p.attack_rate
    rate_def = p.attack_rate * p.defence_ratio

    ctrl_att = np.zeros_like(t_att)
    ctrl_def = np.zeros_like(t_def)
    steps = int(round(p.max_time / p.time_step))
    for k in range(steps):
        t = t_ball + k * p.time_step                                 # time since the pass
        free = np.clip(1.0 - ctrl_att.sum(axis=0) - ctrl_def.sum(axis=0), 0.0, 1.0)
        # rate at which each player takes control of what is still free
        rate_a = rate_att / (1.0 + np.exp(-slope * (t[None, :] - t_att)))
        rate_d = rate_def / (1.0 + np.exp(-slope * (t[None, :] - t_def)))
        total_rate = rate_a.sum(axis=0) + rate_d.sum(axis=0)
        # the exact solution over one step, so the shares can never add up to more than 1
        taken = np.where(total_rate > 1e-12,
                         (1.0 - np.exp(-total_rate * p.time_step)) / np.maximum(total_rate, 1e-12),
                         0.0) * free
        ctrl_att += rate_a * taken
        ctrl_def += rate_d * taken
    a, d = ctrl_att.sum(axis=0), ctrl_def.sum(axis=0)
    return a, d, 1.0 - a - d


def frame_control(match, frame, att_team, grid, params=Params(), ball_pos=None):
    """Pitch control at one frame, drawn from the point of view of `att_team`.

    The pitch is turned so that `att_team` always attacks towards +x.
    Returns (attack control, defence control, rest, flip), flip is -1 if the pitch was turned.
    """
    period = match.period[frame]
    flip = 1.0 if attacks_positive_x(match, att_team, period) else -1.0
    here = ~np.isnan(match.x[frame]) & ~np.isnan(match.vx[frame])
    mine = here & (match.player_team == att_team)
    other = here & (match.player_team != att_team) & (match.player_team >= 0)

    def get(mask):
        pos = np.column_stack([match.x[frame, mask], match.y[frame, mask]]) * flip
        vel = np.column_stack([match.vx[frame, mask], match.vy[frame, mask]]) * flip
        return pos, vel

    att_pos, att_vel = get(mine)
    def_pos, def_vel = get(other)
    if ball_pos is None:
        ball_pos = match.ball[frame, :2] * flip
    a, d, rest = control_surface(att_pos, att_vel, def_pos, def_vel, np.asarray(ball_pos), grid, params)
    return a, d, rest, flip


# ---------------------------------------------------------------------------
# Passes
# ---------------------------------------------------------------------------

def read_possessions(folder, match_id):
    """Player possessions of one match (event coordinates are always 'team attacks towards +x')."""
    events = pd.read_csv(f"{folder}/{match_id}_dynamic_events.csv", low_memory=False)
    poss = events[events.event_type == "player_possession"].copy()
    poss["match_id"] = match_id
    return poss


def shot_value_grid(possessions, pitch_length=105.0, pitch_width=68.0, nx=15, ny=8, smooth=1.0):
    """Share of possessions that begin in each area and end in a shot by the same team.

    Returns (values (ny, nx), x edges, y edges). Values are lightly smoothed so that
    areas with few possessions are not noisy.
    """
    from scipy.ndimage import gaussian_filter
    x_edges = np.linspace(-pitch_length / 2, pitch_length / 2, nx + 1)
    y_edges = np.linspace(-pitch_width / 2, pitch_width / 2, ny + 1)
    shot = possessions["lead_to_shot"].astype(float)
    ok = possessions["x_start"].notna() & possessions["y_start"].notna() & shot.notna()
    count, _, _ = np.histogram2d(possessions.loc[ok, "y_start"], possessions.loc[ok, "x_start"],
                                 bins=[y_edges, x_edges])
    hits, _, _ = np.histogram2d(possessions.loc[ok, "y_start"], possessions.loc[ok, "x_start"],
                                bins=[y_edges, x_edges], weights=shot[ok])
    value = gaussian_filter(hits, smooth, mode="nearest") / np.maximum(gaussian_filter(count, smooth, mode="nearest"), 1e-9)
    return value, x_edges, y_edges


def shot_value(grid_values, x_edges, y_edges, x, y):
    """Look up the shot value of points (x, y) in the attack-towards-+x frame."""
    ix = np.clip(np.searchsorted(x_edges, x, side="right") - 1, 0, grid_values.shape[1] - 1)
    iy = np.clip(np.searchsorted(y_edges, y, side="right") - 1, 0, grid_values.shape[0] - 1)
    return grid_values[iy, ix]


def usable_frame(match, frame):
    """True when the ball is in play, all 22 players have a position and the ball is known."""
    if frame < 0 or frame >= len(match.period) or np.isnan(match.period[frame]):
        return False
    here = ~np.isnan(match.x[frame]) & ~np.isnan(match.vx[frame])
    return bool((here & (match.player_team == match.home_id)).sum() >= 11
                and (here & (match.player_team == match.away_id)).sum() >= 11)


def pass_table(match, possessions, params=Params()):
    """Pitch control at the receiver's position, at the moment each pass is played."""
    passes = possessions[(possessions.end_type == "pass") & possessions.pass_outcome.isin(["successful", "unsuccessful"])]
    rows = []
    for _, r in passes.iterrows():
        frame = int(r.frame_end)
        if not usable_frame(match, frame):
            continue
        # where the intended receiver stood when the pass was played (known for every pass)
        tx, ty = r.player_targeted_x_pass, r.player_targeted_y_pass
        if np.isnan(tx) or np.isnan(ty) or np.isnan(r.x_end) or np.isnan(r.y_end):
            continue
        point = np.array([[tx, ty]])
        here = ~np.isnan(match.x[frame]) & ~np.isnan(match.vx[frame])
        flip = 1.0 if attacks_positive_x(match, int(r.team_id), match.period[frame]) else -1.0
        mine = here & (match.player_team == int(r.team_id))
        other = here & (match.player_team != int(r.team_id)) & (match.player_team >= 0)

        def get(mask):
            return (np.column_stack([match.x[frame, mask], match.y[frame, mask]]) * flip,
                    np.column_stack([match.vx[frame, mask], match.vy[frame, mask]]) * flip)

        (ap, av), (dp, dv) = get(mine), get(other)
        ball = np.array([r.x_end, r.y_end])
        a, d, rest = control_surface(ap, av, dp, dv, ball, point, params)
        rows.append(dict(
            match_id=match.match_id, event_id=r.event_id, team_id=int(r.team_id), period=int(r.period),
            frame=frame, minute=r.minute_start, passer=r.player_name, receiver=r.player_targeted_name,
            x0=r.x_end, y0=r.y_end, x1=tx, y1=ty, length=r.pass_distance,
            control=float(a[0]), success=int(r.pass_outcome == "successful"),
        ))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Arc, Circle, Rectangle  # noqa: E402

BLUE, ORANGE = "#2370cd", "#d9772b"
INK, MUTED, GREY = "#191919", "#666666", "#c9c9c9"
CONTROL_CMAP = LinearSegmentedColormap.from_list("control", [ORANGE, "#f2f2f2", BLUE])


def draw_pitch(ax, length=105.0, width=68.0, color=INK, lw=0.8):
    """Draw pitch lines, centre of the pitch at (0, 0)."""
    hl, hw = length / 2, width / 2
    ax.add_patch(Rectangle((-hl, -hw), length, width, fill=False, ec=color, lw=lw, zorder=3))
    ax.plot([0, 0], [-hw, hw], color=color, lw=lw, zorder=3)
    ax.add_patch(Circle((0, 0), 9.15, fill=False, ec=color, lw=lw, zorder=3))
    for sign in (-1, 1):
        ax.add_patch(Rectangle((sign * hl - (16.5 if sign > 0 else 0), -20.16), 16.5, 40.32,
                               fill=False, ec=color, lw=lw, zorder=3))
        ax.add_patch(Rectangle((sign * hl - (5.5 if sign > 0 else 0), -9.16), 5.5, 18.32,
                               fill=False, ec=color, lw=lw, zorder=3))
        ax.add_patch(Rectangle((sign * hl - (0 if sign > 0 else 2.4), -3.66), 2.4, 7.32,
                               fill=False, ec=color, lw=lw, zorder=3))
    ax.set_xlim(-hl - 3, hl + 3)
    ax.set_ylim(-hw - 3, hw + 3)
    ax.set_aspect("equal")
    ax.axis("off")


def plot_moment(ax, match, row, grid, nx, ny, params=Params(), title=None):
    """Draw pitch control at the moment of one pass (row of pass_table).

    The pitch is turned so the passing team attacks to the right. Blue is where the
    passing team is likely to get the ball first, orange where the other team is.
    Filled dots are players the camera saw, hollow dots are positions filled in.
    """
    frame, team = int(row.frame), int(row.team_id)
    a, d, rest, flip = frame_control(match, frame, team, grid, params, ball_pos=(row.x0, row.y0))
    surface = (a - d).reshape(ny, nx)
    ax.imshow(surface, origin="lower", extent=[-match.pitch_length / 2, match.pitch_length / 2,
                                               -match.pitch_width / 2, match.pitch_width / 2],
              cmap=CONTROL_CMAP, vmin=-1, vmax=1, alpha=0.85, zorder=1, interpolation="bilinear")
    draw_pitch(ax, match.pitch_length, match.pitch_width)
    here = ~np.isnan(match.x[frame])
    for j in np.flatnonzero(here):
        mine = match.player_team[j] == team
        px, py = match.x[frame, j] * flip, match.y[frame, j] * flip
        seen = bool(match.detected[frame, j])
        ax.scatter(px, py, s=46, zorder=5, lw=1.2, ec=BLUE if mine else ORANGE,
                   fc=(BLUE if mine else ORANGE) if seen else "white")
    ax.annotate("", xy=(row.x1, row.y1), xytext=(row.x0, row.y0), zorder=6,
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6, shrinkA=3, shrinkB=3))
    ax.scatter([row.x0], [row.y0], s=22, color=INK, zorder=7)
    if title:
        ax.set_title(title, loc="left", fontsize=10, color=INK)
