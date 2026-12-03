from datetime import date

from models.domains import HeadToHeadStatistics, MatchAnalysis, TeamStatistics
from models.base_model import Model
from models.analysis.playing_style import compare_profiles


class AnalysisModel(Model):
    """Hämtar och sammanställer historisk matchstatistik."""

    FORM_MATCH_COUNT = 7

    def __init__(self, database, soccer_model, setting_model=None):
        super().__init__()
        self.database = database
        self.soccer_model = soccer_model

    def create_team_statistics(self, team, season, matches):
        """
            Skapar statistik för ett lag utifrån angivna matcher.
        """
        statistics = TeamStatistics(team=team, season=season)
        statistics.matches_played = 0

        for match in matches:
            if match.home_score is None or match.away_score is None:
                continue

            statistics.matches_played += 1
            home_score = match.home_score
            away_score = match.away_score

            if match.home_team.id == team.id:
                goals_for = home_score
                goals_against = away_score
                statistics.home_matches_played += 1
                statistics.home_goals_for += goals_for
                statistics.home_goals_against += goals_against

                if goals_for > goals_against:
                    statistics.home_wins += 1
                elif goals_for == goals_against:
                    statistics.home_draws += 1
                else:
                    statistics.home_losses += 1

            elif match.away_team.id == team.id:
                goals_for = away_score
                goals_against = home_score
                statistics.away_matches_played += 1
                statistics.away_goals_for += goals_for
                statistics.away_goals_against += goals_against

                if goals_for > goals_against:
                    statistics.away_wins += 1
                elif goals_for == goals_against:
                    statistics.away_draws += 1
                else:
                    statistics.away_losses += 1
            else:
                statistics.matches_played -= 1
                continue

            statistics.goals_for += goals_for
            statistics.goals_against += goals_against

            if goals_for > goals_against:
                statistics.wins += 1
            elif goals_for == goals_against:
                statistics.draws += 1
            else:
                statistics.losses += 1

        return statistics

    def create_season_team_statistics(
        self,
        season,
        *,
        reference_date,
        matches=None
    ):
        """
            Skapar statistik för samtliga lag i den valda säsongen.

            Om matcher anges återanvänds dessa i stället
            för att hämta matcherna på nytt för varje lag.
        """
        teams = self.soccer_model.get_teams_in_season(season.id)

        if matches is None:
            matches = self.soccer_model.get_matches(
                season_id=season.id,
                reference_date=reference_date
            )

        team_matches = {
            team.id: []
            for team in teams
        }

        for match in matches:
            if match.home_team.id in team_matches:
                team_matches[match.home_team.id].append(match)

            if match.away_team.id in team_matches:
                team_matches[match.away_team.id].append(match)

        return {
            team.id: self.create_team_statistics(
                team,
                season,
                team_matches[team.id]
            )
            for team in teams
        }

    def analyze_match(self, season, home_team, away_team, reference_date=None):
        """Sammanställer statistik för vald säsong före referensdatumet."""
        reference_date = reference_date or date.today()
        matches = self.soccer_model.get_matches(
            season_id=season.id, reference_date=reference_date
        )
        self._validate_matches_before_reference(matches, reference_date, "säsongsmatcher")

        def team_matches(team):
            return [
                match for match in matches
                if team.id in (match.home_team.id, match.away_team.id)
            ]

        home_matches = team_matches(home_team)
        away_matches = team_matches(away_team)
        return MatchAnalysis(
            goal_profiles=tuple(compare_profiles(matches, team.id, venue)
                                for team, venue in ((home_team, ""), (home_team, "home"),
                                                    (away_team, ""), (away_team, "away"))),
            home_statistics=self.create_team_statistics(home_team, season, home_matches),
            away_statistics=self.create_team_statistics(away_team, season, away_matches),
            h2h_statistics=self.get_head_to_head_statistics(
                home_team.id, away_team.id, reference_date=reference_date
            ),
            home_form_matches=self._get_recent_form_matches(home_matches, self.FORM_MATCH_COUNT),
            away_form_matches=self._get_recent_form_matches(away_matches, self.FORM_MATCH_COUNT),
        )

    @staticmethod
    def _validate_matches_before_reference(
        matches,
        reference_date,
        source
    ):
        """
            Säkerställer att inga matcher från referensdatumet
            eller framtiden används i en historisk analys.
        """
        invalid_matches = [
            match
            for match in matches
            if (
                match.match_date is not None
                and match.match_date >= reference_date
            )
        ]

        if not invalid_matches:
            return

        first_match = min(
            invalid_matches,
            key=lambda match: match.match_date
        )

        raise ValueError(
            "Framtidsläcka upptäckt i "
            f"{source}: match {first_match.id} har datum "
            f"{first_match.match_date}, men referensdatum är "
            f"{reference_date}."
        )

    def get_season_statistics(self, season_id, reference_date=None):
        """
            Hämtar statistik för en säsong.
            Om reference_date används, så hämtas bara
            statistik före det datumet.
        """
        return self.database.season_repository.get_season_statistics(
            season_id=season_id,
            reference_date=reference_date
        )

    def get_head_to_head_statistics(
        self,
        team_id,
        opponent_id,
        *,
        reference_date=None
    ):
        """
            Beräknar statistik för inbördes möten.
        """
        matches = self.soccer_model.get_head_to_head_matches(
            home_team_id=team_id,
            away_team_id=opponent_id,
            reference_date=reference_date
        )

        if reference_date is not None:
            self._validate_matches_before_reference(
                matches,
                reference_date,
                "H2H-statistik"
            )

        home_wins = 0
        home_draws = 0
        home_losses = 0
        home_goals = 0
        opponent_goals = 0
        played_matches = 0

        for match in matches:
            if match.home_score is None or match.away_score is None:
                continue

            played_matches += 1

            if match.home_team.id == team_id:
                team_goals = match.home_score
                opponent_match_goals = match.away_score
            elif match.away_team.id == team_id:
                team_goals = match.away_score
                opponent_match_goals = match.home_score
            else:
                continue

            home_goals += team_goals
            opponent_goals += opponent_match_goals

            if team_goals > opponent_match_goals:
                home_wins += 1
            elif team_goals == opponent_match_goals:
                home_draws += 1
            else:
                home_losses += 1

        return HeadToHeadStatistics(
            matches=played_matches,
            home_wins=home_wins,
            home_draws=home_draws,
            home_losses=home_losses,
            home_score=f"{home_goals} – {opponent_goals}",
            away_wins=home_losses,
            away_draws=home_draws,
            away_losses=home_wins,
            away_score=f"{opponent_goals} – {home_goals}"
        )

    @staticmethod
    def _get_recent_form_matches(matches, form_match_count):
        """
            Hämtar de senaste färdigspelade
            matcherna som används för form.
        """
        completed_matches = [
            match
            for match in matches
            if (
                match.home_score is not None
                and match.away_score is not None
                and match.match_date is not None
            )
        ]

        completed_matches.sort(
            key=lambda match: match.match_date,
            reverse=True
        )

        return completed_matches[:form_match_count]
