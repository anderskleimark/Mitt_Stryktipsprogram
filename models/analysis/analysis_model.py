from datetime import date

from dateutil.relativedelta import relativedelta

from models.analysis.analysis_engine import AnalysisEngine
from models.domains import (AnalysisData, FormExpectation,
                            HeadToHeadExpectation, HeadToHeadStatistics,
                            TeamStatistics)
from models.setting_model import SettingModel
from mvc import Model


class AnalysisModel(Model):
    """
        Modell som hämtar och förbereder data för matchanalys.
    """

    # --------------------------------------------------
    # Produktionsparametrar
    # --------------------------------------------------

    MODEL_HISTORY_YEARS = 3
    TIME_DECAY = 0.0027

    FORM_MATCH_COUNT = 7
    FORM_WEIGHT = 0.06

    H2H_MATCH_COUNT = 5
    H2H_WEIGHT = 0.0

    CALIBRATION_YEARS = 3
    MIN_CALIBRATION_MATCHES = 3000

    TRAINING_SCOPE_COUNTRY = "country"
    TRAINING_SCOPE_COMPETITION = "competition"
    DEFAULT_TRAINING_SCOPE = TRAINING_SCOPE_COUNTRY

    RHO_MODE_FIXED = "fixed"
    RHO_MODE_ESTIMATED = "estimated"
    DEFAULT_RHO_MODE = RHO_MODE_FIXED

    HOME_ADVANTAGE_MODE_ESTIMATED = "estimated"
    HOME_ADVANTAGE_MODE_FIXED = "fixed"
    DEFAULT_HOME_ADVANTAGE_MODE = HOME_ADVANTAGE_MODE_ESTIMATED

    def __init__(self, database, soccer_model, setting_model=None):
        super().__init__()

        self.database = database
        self.soccer_model = soccer_model
        self.setting_model = setting_model or SettingModel(database)
        self.engine = AnalysisEngine()

        self._form_expectation_cache = {}
        self._h2h_expectation_cache = {}
        self._model_parameters_cache = {}
        self._calibration_beta_cache = {}
        self._calibration_prediction_cache = {}
        self._rho_diagnostics = []

    # --------------------------------------------------
    # Produktionsinställningar
    # --------------------------------------------------

    def get_history_years(self):
        """Returnerar låst historiklängd för produktionsmodellen."""
        return self.MODEL_HISTORY_YEARS

    def get_time_decay(self):
        """Returnerar låst time decay för produktionsmodellen."""
        return self.TIME_DECAY

    def get_training_scope(self):
        """Returnerar låst träningsomfattning för produktionsmodellen."""
        return self.DEFAULT_TRAINING_SCOPE

    def get_calibration_years(self):
        """Returnerar låst historiklängd för kalibrering."""
        return self.CALIBRATION_YEARS

    def get_form_match_count(self):
        """Returnerar låst antal formmatcher för produktionsmodellen."""
        return self.FORM_MATCH_COUNT

    def get_form_weight(self):
        """Returnerar låst formvikt för produktionsmodellen."""
        return self.FORM_WEIGHT

    def get_h2h_match_count(self):
        """Returnerar tekniskt H2H-matchantal."""
        return self.H2H_MATCH_COUNT

    def get_h2h_weight(self):
        """Returnerar låst H2H-vikt för produktionsmodellen."""
        return self.H2H_WEIGHT

    def get_rho_mode(self):
        """Returnerar låst rho-modell för produktionsmodellen."""
        return self.DEFAULT_RHO_MODE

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

    def analyze_match(
        self,
        season,
        home_team,
        away_team,
        reference_date=None,
        time_decay=None,
        history_years=None,
        training_scope=None,
        form_match_count=None,
        form_weight=None,
        calculate_form=True,
        h2h_match_count=None,
        h2h_weight=None,
        calculate_h2h=True,
        rho_mode=None,
        home_advantage_mode=None,
        calibrate_probabilities=True,
        calibration_years=None,
        min_calibration_matches=None
    ):
        """
            Analyserar en match utifrån historiska matcher
            före angivet referensdatum.
        """
        if reference_date is None:
            reference_date = date.today()

        if time_decay is None:
            time_decay = self.get_time_decay()

        if history_years is None:
            history_years = self.get_history_years()

        if training_scope is None:
            training_scope = self.get_training_scope()

        if form_match_count is None:
            form_match_count = self.get_form_match_count()

        if form_weight is None:
            form_weight = self.get_form_weight()

        if h2h_match_count is None:
            h2h_match_count = self.get_h2h_match_count()

        if h2h_weight is None:
            h2h_weight = self.get_h2h_weight()

        if rho_mode is None:
            rho_mode = self.get_rho_mode()

        if home_advantage_mode is None:
            home_advantage_mode = self.DEFAULT_HOME_ADVANTAGE_MODE

        if calibration_years is None:
            calibration_years = self.get_calibration_years()
        
        if min_calibration_matches is None:
            min_calibration_matches = self.MIN_CALIBRATION_MATCHES

        start_date = reference_date - relativedelta(years=history_years)

        season_matches = self.soccer_model.get_matches(
            season_id=season.id,
            reference_date=reference_date
        )

        self._validate_matches_before_reference(
            season_matches,
            reference_date,
            "säsongsmatcher"
        )

        home_matches = self._get_team_matches_from_model_matches(
            season_matches,
            home_team.id
        )

        away_matches = self._get_team_matches_from_model_matches(
            season_matches,
            away_team.id
        )

        model_matches = self._get_model_matches(
            season=season,
            start_date=start_date,
            reference_date=reference_date,
            training_scope=training_scope
        )

        home_model_matches = self._get_team_matches_from_model_matches(
            model_matches,
            home_team.id
        )

        away_model_matches = self._get_team_matches_from_model_matches(
            model_matches,
            away_team.id
        )

        team_model_matches = {
            home_team.id: home_model_matches,
            away_team.id: away_model_matches
        }

        home_form_matches = []
        away_form_matches = []
        form_expectations = {}

        if calculate_form:
            home_form_matches = self._get_recent_form_matches(
                home_model_matches,
                form_match_count
            )

            away_form_matches = self._get_recent_form_matches(
                away_model_matches,
                form_match_count
            )

            form_matches = {
                match.id: match
                for match in home_form_matches + away_form_matches
            }

            form_expectations = self._get_form_expectations(
                form_matches.values(),
                time_decay=time_decay,
                history_years=history_years,
                training_scope=training_scope,
                rho_mode=rho_mode,
                home_advantage_mode=home_advantage_mode
            )

        season_statistics = self.get_season_statistics(
            season_id=season.id,
            reference_date=reference_date
        )

        season_team_statistics = self.create_season_team_statistics(
            season=season,
            reference_date=reference_date,
            matches=season_matches
        )

        home_statistics = season_team_statistics[home_team.id]
        away_statistics = season_team_statistics[away_team.id]

        h2h_statistics = self.get_head_to_head_statistics(
            team_id=home_team.id,
            opponent_id=away_team.id,
            reference_date=reference_date
        )

        h2h_matches = []
        h2h_expectations = {}

        if calculate_h2h:
            h2h_matches = self._get_recent_h2h_matches(
                home_team.id,
                away_team.id,
                reference_date,
                h2h_match_count
            )

            h2h_expectations = self._get_h2h_expectations(
                h2h_matches,
                time_decay=time_decay,
                history_years=history_years,
                training_scope=training_scope,
                rho_mode=rho_mode,
                home_advantage_mode=home_advantage_mode
            )

        parameters = self._get_model_parameters(
            season=season,
            model_matches=model_matches,
            reference_date=reference_date,
            time_decay=time_decay,
            history_years=history_years,
            training_scope=training_scope,
            rho_mode=rho_mode,
            home_advantage_mode=home_advantage_mode
        )

        data = AnalysisData(
            season=season,
            home_team=home_team,
            away_team=away_team,
            reference_date=reference_date,
            home_matches=home_matches,
            away_matches=away_matches,
            season_matches=season_matches,
            model_matches=model_matches,
            team_model_matches=team_model_matches,
            season_statistics=season_statistics,
            season_team_statistics=season_team_statistics,
            home_statistics=home_statistics,
            away_statistics=away_statistics,
            h2h_statistics=h2h_statistics
        )

        calibration_beta = None

        if calibrate_probabilities:
            calibration_beta = self._get_calibration_beta(
                season=season,
                reference_date=reference_date,
                calibration_years=calibration_years,
                min_calibration_matches=min_calibration_matches,
                time_decay=time_decay,
                history_years=history_years,
                training_scope=training_scope,
                form_match_count=form_match_count,
                form_weight=form_weight,
                h2h_match_count=h2h_match_count,
                h2h_weight=h2h_weight,
                rho_mode=rho_mode,
                home_advantage_mode=home_advantage_mode
                
            )

        return self.engine.analyze_match(
            data,
            time_decay=time_decay,
            form_weight=form_weight,
            calculate_form=calculate_form,
            home_form_matches=home_form_matches,
            away_form_matches=away_form_matches,
            form_expectations=form_expectations,
            h2h_weight=h2h_weight,
            calculate_h2h=calculate_h2h,
            h2h_matches=h2h_matches,
            h2h_expectations=h2h_expectations,
            parameters=parameters,
            calibration_beta=calibration_beta
        )

    def _get_calibration_beta(
        self,
        *,
        season,
        reference_date,
        calibration_years,
        min_calibration_matches,
        time_decay,
        history_years,
        training_scope,
        form_match_count,
        form_weight,
        h2h_match_count,
        h2h_weight,
        rho_mode,
        home_advantage_mode
    ):
        """
            Skattar global beta från de senaste historiska
            säsongsåren i samma land. Resultatet cachas.

            Historiska prognoser skapas alltid okalibrerade,
            vilket förhindrar rekursiv/dubbel kalibrering.
        """
        from models.analysis.probability_calibration_model import (
            ProbabilityCalibrationModel
        )
        cache_key = (
            season.competition.country.id,
            season.start_year,
            calibration_years,
            min_calibration_matches,
            time_decay,
            history_years,
            training_scope,
            form_match_count,
            form_weight,
            h2h_match_count,
            h2h_weight,
            rho_mode,
            home_advantage_mode
        )

        if cache_key in self._calibration_beta_cache:
            return self._calibration_beta_cache[cache_key]

        seasons = [
            candidate
            for candidate in self.soccer_model.get_all_seasons()
            if (
                candidate.id != season.id
                and candidate.end_year <= season.start_year
                and candidate.competition.country.id
                == season.competition.country.id
            )
        ]

        start_years = sorted(
            {candidate.start_year for candidate in seasons},
            reverse=True
        )[:calibration_years]
        start_years = set(start_years)

        seasons = sorted(
            (candidate for candidate in seasons if candidate.start_year in start_years),
            key=lambda candidate: (
                candidate.start_year,
                candidate.end_year,
                candidate.competition.id
            )
        )

        predictions = []

        for calibration_season in seasons:
            matches = self.soccer_model.get_matches(
                season_id=calibration_season.id
            )

            for match in matches:
                if (
                    match.match_date is None
                    or match.home_score is None
                    or match.away_score is None
                ):
                    continue

                prediction = self._get_calibration_prediction(
                    match=match,
                    time_decay=time_decay,
                    history_years=history_years,
                    training_scope=training_scope,
                    form_match_count=form_match_count,
                    form_weight=form_weight,
                    h2h_match_count=h2h_match_count,
                    h2h_weight=h2h_weight,
                    rho_mode=rho_mode,
                    home_advantage_mode=home_advantage_mode
                )

                if prediction is not None:
                    predictions.append(prediction)

        if (
            not predictions
            or len(predictions) < min_calibration_matches
        ):
            beta = 1.0
        else:
            beta = ProbabilityCalibrationModel().fit(predictions)

        self._calibration_beta_cache[cache_key] = beta
        return beta


    def _get_calibration_prediction(
        self,
        *,
        match,
        time_decay,
        history_years,
        training_scope,
        form_match_count,
        form_weight,
        h2h_match_count,
        h2h_weight,
        rho_mode,
        home_advantage_mode
    ):
        """
            Skapar en okalibrerad historisk prognos för kalibrering.

            Samma match och samma modellinställningar ger alltid samma
            prognos. Prognosen cachas därför och kan återanvändas när
            kalibreringsfönster för olika säsonger överlappar.
        """
        from models.domains import BacktestPrediction

        cache_key = (
            match.id,
            time_decay,
            history_years,
            training_scope,
            form_match_count,
            form_weight,
            h2h_match_count,
            h2h_weight,
            rho_mode,
            home_advantage_mode
        )

        if cache_key in self._calibration_prediction_cache:
            return self._calibration_prediction_cache[cache_key]

        try:
            analysis = self.analyze_match(
                season=match.season,
                home_team=match.home_team,
                away_team=match.away_team,
                reference_date=match.match_date,
                time_decay=time_decay,
                history_years=history_years,
                training_scope=training_scope,
                form_match_count=form_match_count,
                form_weight=form_weight,
                calculate_form=form_weight != 0.0,
                h2h_match_count=h2h_match_count,
                h2h_weight=h2h_weight,
                calculate_h2h=h2h_weight != 0.0,
                rho_mode=rho_mode,
                home_advantage_mode=home_advantage_mode,
                calibrate_probabilities=False
            )
        except ValueError:
            prediction = None
        else:
            result = analysis.odds_analysis.match_result
            prediction = BacktestPrediction(
                match_date=match.match_date,
                home_team=match.home_team,
                away_team=match.away_team,
                probability_1=result["1"].probability,
                probability_x=result["X"].probability,
                probability_2=result["2"].probability,
                actual_result=match.result_1x2,
                home_advantage=analysis.home_advantage
            )

        self._calibration_prediction_cache[cache_key] = prediction
        return prediction

    def _get_model_matches(
        self,
        *,
        season,
        start_date,
        reference_date,
        training_scope
    ):
        """
            Hämtar Dixon-Coles-modellens matcher
            för vald omfattning av träningsdata.
        """
        if training_scope == self.TRAINING_SCOPE_COUNTRY:
            matches = self.soccer_model.get_country_matches_between_dates(
                season.competition.country,
                start_date,
                reference_date
            )

        elif training_scope == self.TRAINING_SCOPE_COMPETITION:
            matches = self.soccer_model.get_competition_matches_between_dates(
                season.competition.id,
                start_date,
                reference_date
            )

        else:
            raise ValueError(
                f"Okänd omfattning för träningsdata: {training_scope}")

        self._validate_matches_before_reference(
            matches,
            reference_date,
            "Dixon-Coles träningsdata"
        )

        return matches

    def _get_model_parameters(
        self,
        *,
        season,
        model_matches,
        reference_date,
        time_decay,
        history_years,
        training_scope,
        rho_mode=None,
        home_advantage_mode=None
    ):
        """
            Hämtar eller skattar Dixon-Coles-parametrar.

            Parametrarna återanvänds när samma modell,
            referensdatum och hyperparametrar används igen.
        """
        cache_key = (
            season.competition.id,
            reference_date,
            time_decay,
            history_years,
            training_scope,
            rho_mode,
            home_advantage_mode
        )

        if cache_key not in self._model_parameters_cache:

            parameters = self.engine.fit_model(
                model_matches,
                reference_date,
                season.competition.id,
                time_decay=time_decay,
                history_years=history_years,
                training_scope=training_scope,
                rho_mode=rho_mode,
                home_advantage_mode=home_advantage_mode
            )

            self._model_parameters_cache[cache_key] = parameters

            self._rho_diagnostics.append(
                {
                    "reference_date": reference_date,
                    "rho": parameters.rho,
                    "rho_mode": rho_mode,
                    "home_advantage": parameters.home_advantage,
                    "home_advantage_mode": home_advantage_mode,
                    "matches_used": parameters.matches_used
                }
            )

        return self._model_parameters_cache[cache_key]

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

    @staticmethod
    def _get_team_matches_from_model_matches(model_matches, team_id):
        """
            Filtrerar fram ett lags matcher från
            Dixon-Coles-modellens träningsdata.
        """
        return [
            match
            for match in model_matches
            if (
                match.home_team.id == team_id
                or match.away_team.id == team_id
            )
        ]

    def clear_rho_diagnostics(self):
        """
            Rensar insamlade rho-värden.
        """
        self._rho_diagnostics.clear()

    def get_rho_diagnostics(self):
        """
            Returnerar insamlade rho-värden.
        """
        return list(self._rho_diagnostics)

    def clear_analysis_caches(self):
        """
            Tömmer analysens cache.

            Används om underliggande matchdata ändras
            medan samma AnalysisModel-instans lever vidare.
        """
        self._form_expectation_cache.clear()
        self._h2h_expectation_cache.clear()
        self._model_parameters_cache.clear()
        self._calibration_beta_cache.clear()
        self._calibration_prediction_cache.clear()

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

    def _get_recent_h2h_matches(
        self,
        home_team_id,
        away_team_id,
        reference_date,
        h2h_match_count
    ):
        """
            Hämtar de senaste färdigspelade
            inbördes mötena före referensdatumet.
        """
        matches = self.soccer_model.get_head_to_head_matches(
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            reference_date=reference_date
        )

        self._validate_matches_before_reference(
            matches,
            reference_date,
            "H2H-matcher"
        )

        completed_matches = [
            match
            for match in matches
            if (
                match.home_score is not None
                and match.away_score is not None
                and match.match_date is not None
                and match.match_date < reference_date
            )
        ]

        completed_matches.sort(
            key=lambda match: match.match_date,
            reverse=True
        )

        return completed_matches[:h2h_match_count]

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
            )
        ]

        completed_matches.sort(
            key=lambda match: match.match_date,
            reverse=True
        )

        return completed_matches[:form_match_count]

    def _get_form_expectations(
        self,
        matches,
        *,
        time_decay,
        history_years,
        training_scope,
        rho_mode,
        home_advantage_mode
    ):
        """
            Beräknar förväntade resultat inför
            de historiska formmatcherna.
        """
        expectations = {}

        for match in matches:
            expectations[match.id] = self._calculate_form_expectation(
                match,
                time_decay=time_decay,
                history_years=history_years,
                training_scope=training_scope,
                rho_mode=rho_mode,
                home_advantage_mode=home_advantage_mode
            )

        return expectations

    def _get_h2h_expectations(
        self,
        matches,
        *,
        time_decay,
        history_years,
        training_scope,
        rho_mode,
        home_advantage_mode
    ):
        """
            Beräknar förväntade mål inför
            de historiska H2H-matcherna.
        """
        expectations = {}

        for match in matches:
            expectations[match.id] = self._calculate_h2h_expectation(
                match,
                time_decay=time_decay,
                history_years=history_years,
                training_scope=training_scope,
                rho_mode=rho_mode,
                home_advantage_mode=home_advantage_mode
            )

        return expectations

    def _calculate_form_expectation(
        self,
        match,
        *,
        time_decay,
        history_years,
        training_scope,
        rho_mode,
        home_advantage_mode
    ):
        """
            Beräknar förväntade mål inför en
            historisk formmatch utan formjustering.
        """
        cache_key = (
            match.id,
            time_decay,
            history_years,
            training_scope,
            rho_mode,
            home_advantage_mode
        )

        if cache_key in self._form_expectation_cache:
            return self._form_expectation_cache[cache_key]

        history_start_date = match.match_date - \
            relativedelta(years=history_years)

        model_matches = self._get_model_matches(
            season=match.season,
            start_date=history_start_date,
            reference_date=match.match_date,
            training_scope=training_scope
        )

        parameters = self._get_model_parameters(
            season=match.season,
            model_matches=model_matches,
            reference_date=match.match_date,
            time_decay=time_decay,
            history_years=history_years,
            training_scope=training_scope,
            rho_mode=rho_mode,
            home_advantage_mode=home_advantage_mode
        )

        lambda_home, lambda_away = self.engine.dixon_coles_model.calculate_expected_goals(
            parameters,
            match.home_team.id,
            match.away_team.id,
            match.season.competition.id
        )

        expectation = FormExpectation(
            home_expected_goals=lambda_home,
            away_expected_goals=lambda_away
        )

        self._form_expectation_cache[cache_key] = expectation

        return expectation

    def _calculate_h2h_expectation(
        self,
        match,
        *,
        time_decay,
        history_years,
        training_scope,
        rho_mode,
        home_advantage_mode
    ):
        """
            Beräknar förväntade mål inför en
            historisk H2H-match utan H2H-justering.
        """
        cache_key = (
            match.id,
            time_decay,
            history_years,
            training_scope,
            rho_mode,
            home_advantage_mode
        )

        if cache_key in self._h2h_expectation_cache:
            return self._h2h_expectation_cache[cache_key]

        history_start_date = match.match_date - \
            relativedelta(years=history_years)

        model_matches = self._get_model_matches(
            season=match.season,
            start_date=history_start_date,
            reference_date=match.match_date,
            training_scope=training_scope
        )

        parameters = self._get_model_parameters(
            season=match.season,
            model_matches=model_matches,
            reference_date=match.match_date,
            time_decay=time_decay,
            history_years=history_years,
            training_scope=training_scope,
            rho_mode=rho_mode,
            home_advantage_mode=home_advantage_mode
        )

        lambda_home, lambda_away = self.engine.dixon_coles_model.calculate_expected_goals(
            parameters,
            match.home_team.id,
            match.away_team.id,
            match.season.competition.id
        )

        expectation = HeadToHeadExpectation(
            home_expected_goals=lambda_home,
            away_expected_goals=lambda_away
        )

        self._h2h_expectation_cache[cache_key] = expectation

        return expectation
