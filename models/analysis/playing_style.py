"""Descriptive, season- and venue-relative scoring profile."""
from dataclasses import dataclass


@dataclass(frozen=True)
class GoalProfile:
    matches: int
    goals: float
    total: float
    over: float
    under: float


def profile(scores):
    scores = list(scores)
    n = len(scores)
    if not n:
        return None
    return GoalProfile(n, sum(a for a, b in scores) / n,
                       sum(a + b for a, b in scores) / n,
                       sum(a + b >= 3 for a, b in scores) / n,
                       sum(a + b <= 1 for a, b in scores) / n)


def style_index(team, league):
    if team is None or league is None or team.matches < 5 or league.matches < 20:
        return None
    # Differences scaled to practical units: one goal or 30 percentage points.
    def bounded(x):
        return max(-1.0, min(1.0, x))
    return 100 * sum(w * bounded(d) for w, d in (
        (.35, team.goals - league.goals),
        (.30, team.total - league.total),
        (.25, (team.over - league.over) / .30),
        (.10, (league.under - team.under) / .30)))


def style_label(index):
    if index is None:
        return '–'
    if index < -60:
        return 'Mycket defensiv'
    if index < -20:
        return 'Defensiv'
    if index <= 20:
        return 'Neutral'
    if index <= 60:
        return 'Offensiv'
    return 'Mycket offensiv'


def compare_profiles(matches, team_id, venue=''):
    """Return team and league profiles on the same playing surface."""
    own, baseline = [], []
    for m in matches:
        if m.home_score is None or m.away_score is None:
            continue
        for side, tid, a, b in (
            ('home', m.home_team.id, m.home_score, m.away_score),
            ('away', m.away_team.id, m.away_score, m.home_score),
        ):
            if venue and venue != side:
                continue
            baseline.append((a, b))
            if tid == team_id:
                own.append((a, b))
    return profile(own), profile(baseline)
