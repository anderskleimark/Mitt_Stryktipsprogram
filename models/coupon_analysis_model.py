from datetime import date
from math import isfinite

from models.base_model import Model


class CouponAnalysisModel(Model):
    """Sammanställer beskrivande statistik, utan prognosmodell."""

    def __init__(self, coupon_model, soccer_model, analysis_model):
        self.coupon_model = coupon_model
        self.soccer_model = soccer_model
        self.analysis_model = analysis_model

    @staticmethod
    def form(matches, team_id):
        results = []
        for match in matches[:5]:
            home = match.home_team.id == team_id
            result = match.result_1x2
            results.append('O' if result == 'X' else
                           'V' if result == ('1' if home else '2') else 'F')
        return ' '.join(results)

    @staticmethod
    def points_per_match(wins, draws, played):
        return (3 * wins + draws) / played if played else None

    @staticmethod
    def market_odds(odds):
        if odds is None:
            return (None, None, None)
        values = tuple(getattr(odds, 'average_' + side) for side in ('home', 'draw', 'away'))
        return tuple(v if v is not None and isfinite(v) and v > 1 else None for v in values)

    def get_rows(self, coupon):
        rows = []
        standings = {}
        for entry in sorted(coupon.soccer_matches, key=lambda e: e.match_number):
            match = entry.soccer_match
            cutoff = min(date.today(), match.match_date or date.fromisocalendar(
                coupon.coupon_year, coupon.coupon_week, 6))
            key = (match.season.id, cutoff)
            if key not in standings:
                teams = self.soccer_model.get_teams_in_season(match.season.id)
                matches = self.soccer_model.get_matches(match.season.id, reference_date=cutoff)
                table = self.soccer_model.get_standings(teams=teams, matches=matches)
                standings[key] = {s.team.id: i for i, s in enumerate(table, 1) if s.played}
            analysis = self.analysis_model.analyze_match(
                match.season, match.home_team, match.away_team, reference_date=cutoff)
            h, a = analysis.home_statistics, analysis.away_statistics
            odds = self.coupon_model.database.match_odds_repository.get_by_match_id(match.id)
            rows.append((entry.match_number, match.season.competition.competition_name,
                         match.home_team.display_name or match.home_team.team_name,
                         match.away_team.display_name or match.away_team.team_name,
                         standings[key].get(match.home_team.id), standings[key].get(match.away_team.id),
                         self.form(analysis.home_form_matches, match.home_team.id),
                         self.form(analysis.away_form_matches, match.away_team.id),
                         self.points_per_match(h.home_wins, h.home_draws, h.home_matches_played),
                         self.points_per_match(a.away_wins, a.away_draws, a.away_matches_played),
                         *self.market_odds(odds), match.result_1x2))
        return rows
