from models.analysis.playing_style import profile, style_index, style_label, compare_profiles
from types import SimpleNamespace as NS


def test_profiles_and_index():
    league = profile([(1, 1)] * 20)
    assert style_index(league, league) == 0
    assert style_label(style_index(profile([(4, 0)] * 5), league)) == 'Mycket offensiv'
    assert style_label(style_index(profile([(0, 0)] * 5), league)) == 'Mycket defensiv'
    assert style_index(profile([(1, 1)] * 4), league) is None
    assert profile([]) is None


def test_venue_and_unplayed_matches():
    matches = [NS(home_team=NS(id=1), away_team=NS(id=2), home_score=3, away_score=0),
               NS(home_team=NS(id=2), away_team=NS(id=1), home_score=2, away_score=1),
               NS(home_team=NS(id=1), away_team=NS(id=2), home_score=None, away_score=None)]
    own, league = compare_profiles(matches, 1, 'away')
    assert own.matches == 1 and own.goals == 1 and league.matches == 2
    assert league.goals == .5
