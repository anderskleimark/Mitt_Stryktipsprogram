from datetime import date
from types import SimpleNamespace

from models.soccer_model import SoccerModel


def test_standings_ignore_unplayed_and_respect_venue_and_form():
    a, b = SimpleNamespace(id=1), SimpleNamespace(id=2)
    def match(i, home, away, hs, aws):
        return SimpleNamespace(id=i, home_team=home, away_team=away,
                               home_score=hs, away_score=aws,
                               match_date=date(2026, 1, i))
    matches = [match(1, a, b, 2, 0), match(2, b, a, 1, 1),
               match(3, a, b, None, None)]
    model = SoccerModel(None)
    total = model.get_standings(teams=[a, b], matches=matches)
    assert [(s.team.id, s.played, s.points) for s in total] == [(1, 2, 4), (2, 2, 1)]
    home = model.get_standings(teams=[a, b], matches=matches, venue='home')
    assert [(s.team.id, s.points) for s in home] == [(1, 3), (2, 1)]
    form = model.get_standings(teams=[a, b], matches=matches, last_n=1)
    assert all(s.played == 1 and s.points == 1 for s in form)
