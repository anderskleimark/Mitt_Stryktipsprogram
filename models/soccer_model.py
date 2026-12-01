from models.domains import SoccerMatch, Standing, Team
from models.base_model import Model


class SoccerModel(Model):
    """
        Modell som hanterar fotbollsrelaterad data.

        Klassen fungerar som ett mellanlager mellan controllers
        och repositories. Den ansvarar för att hämta, skapa,
        uppdatera och ta bort data om lag, matcher, säsonger
        och serietabeller.
    """

    def __init__(self, database):
        super().__init__()
        self.database = database

    def get_teams_in_season(self, season_id):
        """
            Hämtar alla lag som tillhör en viss säsong.
        """
        return self.database.team_repository.get_teams_in_season(season_id)

    def get_matches(self, season_id, reference_date=None, team_id=None, venue="all"):
        """
            Hämtar matcher för ett lag i en viss säsong.
            Parametern venue kan användas för att begränsa
            resultatet till hemma-, borta- eller alla matcher.
            Samma sak gäller parametern reference_date. Om denna sätts, 
            så tas bara matcher före detta datum med.
        """
        return self.database.soccer_match_repository.get_matches(
            season_id=season_id,
            team_id=team_id,
            venue=venue,
            reference_date=reference_date,
        )

    def get_competition_matches_between_dates(
        self,
        competition_id,
        start_date,
        end_date
    ):
        return (
            self.database.soccer_match_repository
            .get_competition_matches_between_dates(
                competition_id,
                start_date,
                end_date
            )
        )

    def get_team_matches_between_dates(
        self,
        team_id,
        start_date,
        end_date
    ):
        return (
            self.database.soccer_match_repository
            .get_team_matches_between_dates(
                team_id,
                start_date,
                end_date
            )
        )

    def get_country_matches_between_dates(
        self,
        country,
        start_date,
        end_date
    ):
        """
            Hämtar matcher från ett land
            inom angivet datumintervall.
        """
        return (
            self.database
            .soccer_match_repository
            .get_country_matches_between_dates(
                country.id,
                start_date,
                end_date
            )
        )

    def get_all_seasons(self):
        """
            Hämtar alla säsonger.
        """
        return self.database.season_repository.get_all_seasons()

    def get_seasons(self, competition_id):
        """
            Hämtar alla säsonger för en viss tävling.
        """
        return self.database.season_repository.get_seasons(competition_id)

    def get_standings(self, *, teams, matches, venue="all", last_n=None):
        """Beräkna tabellen för vald spelplats och antal matcher per lag."""
        if venue not in ("all", "home", "away"):
            raise ValueError("Ogiltig spelplats")
        if last_n is not None and last_n <= 0:
            raise ValueError("Antalet matcher måste vara positivt")

        standings = {team.id: Standing(team, 0, 0, 0, 0, 0, 0, 0)
                     for team in teams}
        completed = [match for match in matches
                     if match.home_score is not None and match.away_score is not None
                     and match.home_team.id in standings and match.away_team.id in standings]
        if last_n is not None:
            # Odaterade matcher kan inte ingå i en kronologisk formtabell.
            completed = sorted((m for m in completed if m.match_date is not None),
                               key=lambda m: (m.match_date, m.id), reverse=True)

        def add_result(standing, goals_for, goals_against):
            if last_n is not None and standing.played >= last_n:
                return
            standing.played += 1
            standing.goals_for += goals_for
            standing.goals_against += goals_against
            if goals_for > goals_against:
                standing.wins += 1
                standing.points += 3
            elif goals_for == goals_against:
                standing.draws += 1
                standing.points += 1
            else:
                standing.losses += 1

        for match in completed:
            if venue in ("all", "home"):
                add_result(standings[match.home_team.id], match.home_score, match.away_score)
            if venue in ("all", "away"):
                add_result(standings[match.away_team.id], match.away_score, match.home_score)

        return sorted(standings.values(), key=lambda s: (
            s.points, s.goals_for - s.goals_against, s.goals_for
        ), reverse=True)

    def add_match(
        self,
        *,
        season_id,
        home_team_id,
        away_team_id,
        match_date,
        home_score,
        away_score
    ):
        """
            Lägger till en ny match.
        """
        self.database.soccer_match_repository.add_match(
            season_id=season_id,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            match_date=match_date,
            home_score=home_score,
            away_score=away_score
        )

    def update_match(
        self,
        *,
        match_id,
        home_team_id,
        away_team_id,
        match_date,
        home_score,
        away_score
    ):
        """
            Uppdaterar en befintlig match.
        """
        self.database.soccer_match_repository.update_match(
            match_id=match_id,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            match_date=match_date,
            home_score=home_score,
            away_score=away_score
        )

    def match_exists(self, season_id, home_team_id, away_team_id, exclude_match_id=None):
        """
            Kontrollerar om en match redan finns registrerad.

            exclude_match_id används vid redigering av en match
            för att ignorera den aktuella matchen.
        """
        return self.database.soccer_match_repository.match_exists(
            season_id=season_id,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            exclude_match_id=exclude_match_id
        )

    def add_team_to_season(self, season_id, team_id):
        """
            Kopplar ett lag till en säsong.
        """
        self.database.team_repository.add_team_to_season(season_id, team_id)

    def remove_team_from_season(self, season_id, team_id):
        """
            Tar bort kopplingen mellan ett lag och en säsong.
        """
        self.database.team_repository.remove_team_from_season(
            season_id, team_id)

    def get_available_teams(
        self,
        season_id,
        country_id
    ):
        """
            Hämtar alla lag som kan läggas till i säsongen.
        """
        return self.database.team_repository.get_available_teams(
            season_id,
            country_id
        )

    def get_head_to_head_matches(
            self,
            *,
            home_team_id,
            away_team_id,
            reference_date,

    ):
        """
            Hämtar alla tidigare matcher mellan två lag.
            Om reference_date används, så hämtar den bara matcher före det datumet.
        """
        return self.database.soccer_match_repository.get_head_to_head_matches(
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            reference_date=reference_date
        )

    def get_season_by_id(self, season_id):
        """
            Hämtar en säsong via id.
        """
        return self.database.season_repository.get(season_id)
