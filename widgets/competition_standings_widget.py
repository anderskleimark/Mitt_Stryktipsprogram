from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QComboBox, QLabel, QTableWidgetItem, QWidget

from misc.base_table_widget import BaseTableWidget
from misc.buttons import AddButton, DeleteButton, EditButton
from widgets.base_widget import BaseWidget


class NumericItem(QTableWidgetItem):
    def __init__(self, value, text=None):
        super().__init__(str(value) if text is None else text)
        self.sort_value = value

    def __lt__(self, other):
        if isinstance(other, NumericItem):
            return self.sort_value < other.sort_value
        return super().__lt__(other)


class CompetitionStandingWidget(BaseWidget):

    # --------------------------------------------------
    # Signaler
    # --------------------------------------------------

    selected_team_changed = Signal()
    selected_match_changed = Signal()
    standings_mode_changed = Signal()

    # --------------------------------------------------
    # Kolumner - serietabell
    # --------------------------------------------------

    STANDING_TEAM_COLUMN = 1

    # --------------------------------------------------
    # Kolumner - matcher
    # --------------------------------------------------

    MATCH_DATE_COLUMN = 0
    MATCH_HOME_COLUMN = 1
    MATCH_AWAY_COLUMN = 2
    MATCH_RESULT_COLUMN = 3

    # --------------------------------------------------
    # Tabellrubriker
    # --------------------------------------------------

    STANDING_HEADERS = ["#", "Lag", "Sp", "V", "O", "F", "GM", "IM", "MS", "P", "P/M"]

    MATCH_HEADERS = [
        "Datum",
        "Hemmalag",
        "Bortalag",
        "Resultat"
    ]

    # --------------------------------------------------
    # Etiketter
    # --------------------------------------------------

    LABEL_STANDINGS = "Serietabell"
    LABEL_STATISTICS = "Statistik"
    LABEL_MATCHES = "Matcher"

    LABEL_PLAYED = "Matcher:"
    LABEL_GOALS = "Mål:"
    LABEL_GOAL_DIFFERENCE = "Målskillnad:"
    LABEL_POINTS = "Poäng:"

    # --------------------------------------------------
    # Paneler
    # --------------------------------------------------

    LEFT_PANEL_STRETCH_FACTOR = 3
    RIGHT_PANEL_STRETCH_FACTOR = 2

    def __init__(self):
        """
            Initierar widgeten och skapar
            dess innehåll och signalanslutningar.
        """
        super().__init__()

        # Objekt
        self.standings_table = None
        self.team_info_label = None
        self.selected_team_id = None
        self.played_label = None
        self.goals_label = None
        self.goal_difference_label = None
        self.points_label = None
        self.team_matches_table = None

        self.matches_controlpanel_widget = QWidget()

        self.add_match_button = AddButton()
        self.edit_match_button = EditButton()
        self.delete_match_button = DeleteButton()

        self._build_widget()
        self._setup_signals()

    def _build_widget(self):
        """
            Skapar sidan med serietabell,
            lagstatistik och matcher.

            Vänster sida visar serietabellen.
            Höger sida visar information om valt lag,
            statistik, lagets matcher och matchkontroller.
        """

        main_layout = self.create_horizontal_layout(spacing=18)

        # --------------------------------------------------
        # Paneler
        # --------------------------------------------------

        left_widget = self.create_left_panel()
        right_widget = self.create_right_panel()

        # --------------------------------------------------
        # Tillägg till huvudlayouten
        # --------------------------------------------------
        main_layout.addWidget(
            left_widget,
            stretch=self.LEFT_PANEL_STRETCH_FACTOR
        )

        main_layout.addWidget(
            right_widget,
            stretch=self.RIGHT_PANEL_STRETCH_FACTOR
        )

        self.setLayout(main_layout)

    # --------------------------------------------------
    # Vänster panel
    # --------------------------------------------------

    def create_left_panel(self):
        """
            Här skapas och returneras widgeten, 
            som används för vänster panel.
        """
        widget = QWidget()

        layout = self.create_vertical_layout(parent=widget)

        layout.addWidget(QLabel(self.LABEL_STANDINGS))
        self.standings_mode = QComboBox()
        for label, mode in [("Totalt", "all"), ("Hemma", "home"),
                            ("Borta", "away"), ("Form – 5 matcher", "form5"),
                            ("Form – 10 matcher", "form10")]:
            self.standings_mode.addItem(label, mode)
        self.standings_mode.setToolTip("Form avser senaste daterade färdigspelade matcher per lag i säsongen.")
        layout.addWidget(self.standings_mode)

        self.standings_table = BaseTableWidget(
            readonly=True,
            headers=self.STANDING_HEADERS
        )

        self.standings_table.set_wide_column(self.STANDING_TEAM_COLUMN)
        self.standings_table.set_narrow_columns([0, *range(2, 11)])
        for col, label in enumerate(["Placering", "Lag", "Spelade matcher", "Vinster", "Oavgjorda", "Förluster", "Gjorda mål", "Insläppta mål", "Målskillnad", "Poäng", "Poäng per match"]):
            self.standings_table.horizontalHeaderItem(col).setToolTip(label)
        self.standings_table.verticalHeader().hide()
        self.standings_table.setSortingEnabled(True)
        self.standings_table.sortItems(0, Qt.SortOrder.AscendingOrder)

        layout.addWidget(
            self.standings_table,
            stretch=1
        )
        return widget

    # --------------------------------------------------
    # Höger panel
    # --------------------------------------------------

    def create_right_panel(self):
        """
            Här skapas och returneras widgeten, 
            som används för höger panel.
        """
        widget = QWidget()
        layout = self.create_vertical_layout(parent=widget)

        self.team_info_label = QLabel()

        layout.addWidget(self.team_info_label)
        statistics_label = QLabel(self.LABEL_STATISTICS)

        statistics_label.setStyleSheet("font-weight: bold;")

        layout.addWidget(statistics_label)

        stats_widget = QWidget()

        stats_layout = self.create_grid_layout(parent=stats_widget)

        stats_layout.addWidget(
            QLabel(self.LABEL_PLAYED),
            0,
            0
        )

        self.played_label = QLabel("-")

        stats_layout.addWidget(
            self.played_label,
            0,
            1
        )

        stats_layout.addWidget(
            QLabel(self.LABEL_GOALS),
            1,
            0
        )

        self.goals_label = QLabel("-")

        stats_layout.addWidget(
            self.goals_label,
            1,
            1
        )

        stats_layout.addWidget(
            QLabel(self.LABEL_GOAL_DIFFERENCE),
            2,
            0
        )

        self.goal_difference_label = QLabel("-")

        stats_layout.addWidget(
            self.goal_difference_label,
            2,
            1
        )

        stats_layout.addWidget(
            QLabel(self.LABEL_POINTS),
            3,
            0
        )

        self.points_label = QLabel("-")

        stats_layout.addWidget(
            self.points_label,
            3,
            1
        )

        layout.addWidget(stats_widget)
        layout.addSpacing(10)

        matches_label = QLabel(self.LABEL_MATCHES)
        matches_label.setStyleSheet("font-weight: bold;")

        layout.addWidget(matches_label)

        self.team_matches_table = BaseTableWidget(
            readonly=True,
            headers=self.MATCH_HEADERS
        )

        self.team_matches_table.set_narrow_columns(
            [
                self.MATCH_DATE_COLUMN,
                self.MATCH_RESULT_COLUMN
            ]
        )

        self.team_matches_table.set_wide_columns(
            [
                self.MATCH_HOME_COLUMN,
                self.MATCH_AWAY_COLUMN
            ]
        )

        layout.addWidget(
            self.team_matches_table,
            stretch=1
        )

        self.create_matches_controlpanel_widget()

        layout.addWidget(self.matches_controlpanel_widget)
        return widget

    def _setup_signals(self):
        """
            Vidarebefordrar ändringar av markering
            i serietabellen och matchtabellen.
        """
        self.standings_mode.currentIndexChanged.connect(
            lambda _: self.standings_mode_changed.emit())
        self.standings_table.itemSelectionChanged.connect(
            self.selected_team_changed.emit)

        self.team_matches_table.itemSelectionChanged.connect(
            self.selected_match_changed.emit
        )

    # --------------------------------------------------
    # Matchkontroller
    # --------------------------------------------------

    def create_matches_controlpanel_widget(self):
        """
            Skapar kontrollpanelen för att lägga till,
            redigera och ta bort matcher.
        """
        layout = self.create_horizontal_layout()

        layout.addWidget(self.add_match_button)
        layout.addWidget(self.edit_match_button)
        layout.addWidget(self.delete_match_button)

        layout.addStretch()
        self.matches_controlpanel_widget.setLayout(layout)

    def update_standings_table(
        self,
        standings
    ):
        """
            Uppdaterar serietabellen med
            aktuell lagstatistik.
        """
        table = self.standings_table
        header = table.horizontalHeader()
        column, order = header.sortIndicatorSection(), header.sortIndicatorOrder()
        table.blockSignals(True)
        try:
            table.setSortingEnabled(False)
            table.clearContents()
            table.setRowCount(len(standings))
            for row, standing in enumerate(standings):
                ppm = standing.points / standing.played if standing.played else -1
                team = QTableWidgetItem(standing.team.display_name)
                team.setData(Qt.ItemDataRole.UserRole, row)
                team.setToolTip(standing.team.display_name)
                items = [NumericItem(row + 1), team, NumericItem(standing.played),
                         NumericItem(standing.wins), NumericItem(standing.draws),
                         NumericItem(standing.losses), NumericItem(standing.goals_for),
                         NumericItem(standing.goals_against),
                         NumericItem(standing.goals_for - standing.goals_against),
                         NumericItem(standing.points),
                         NumericItem(ppm, f"{ppm:.2f}".replace(".", ",") if ppm >= 0 else "–")]
                for col, item in enumerate(items):
                    if col != self.STANDING_TEAM_COLUMN:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    table.setItem(row, col, item)
                for col, color in [(3, "#86d9a1"), (4, "#e4cf8a"), (5, "#f2a0a0")]:
                    items[col].setForeground(QColor(color))
            table.setSortingEnabled(True)
            table.sortItems(column if column >= 0 else 0, order)
            table.clearSelection()
        finally:
            table.blockSignals(False)

    def update_team_statistics(
        self,
        standing
    ):
        """
            Uppdaterar statistikfältet för
            det valda laget.
        """
        self.team_info_label.setText(standing.team.display_name)
        self.selected_team_id = standing.team.id
        self.played_label.setText(str(standing.played))

        self.goals_label.setText(
            f"{standing.goals_for} – {standing.goals_against}")

        goal_difference = standing.goals_for - standing.goals_against

        self.goal_difference_label.setText(f"{goal_difference:+d}")
        self.points_label.setText(str(standing.points))

    def update_team_matches(
        self,
        matches
    ):
        """
            Uppdaterar matchtabellen med matcher för valt lag.
        """
        self.team_matches_table.blockSignals(True)
        self.team_matches_table.clearContents()

        self.team_matches_table.setRowCount(len(matches))

        for row, match in enumerate(
            matches
        ):
            self.team_matches_table.setItem(
                row,
                self.MATCH_DATE_COLUMN,
                QTableWidgetItem(str(match.match_date))
            )

            self.team_matches_table.setItem(
                row,
                self.MATCH_HOME_COLUMN,
                QTableWidgetItem(match.home_team.display_name)
            )

            self.team_matches_table.setItem(
                row,
                self.MATCH_AWAY_COLUMN,
                QTableWidgetItem(match.away_team.display_name)
            )

            result = ""

            if match.home_score is not None and match.away_score is not None:
                result = f"{match.home_score} – {match.away_score}"

            item = QTableWidgetItem(result)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if result and self.selected_team_id in (match.home_team.id, match.away_team.id):
                diff = match.home_score - match.away_score
                if match.away_team.id == self.selected_team_id:
                    diff = -diff
                item.setForeground(QColor("#86d9a1" if diff > 0 else "#f2a0a0" if diff < 0 else "#e4cf8a"))
                item.setToolTip("Vinst" if diff > 0 else "Förlust" if diff < 0 else "Oavgjort")
            self.team_matches_table.setItem(row, self.MATCH_RESULT_COLUMN, item)

        self.team_matches_table.set_narrow_columns(
            [
                self.MATCH_DATE_COLUMN,
                self.MATCH_RESULT_COLUMN
            ]
        )

        self.team_matches_table.set_wide_columns(
            [
                self.MATCH_HOME_COLUMN,
                self.MATCH_AWAY_COLUMN
            ]
        )
        self.team_matches_table.blockSignals(False)

    def set_add_match_button_status(
        self,
        status
    ):
        """
            Aktiverar eller inaktiverar knappen
            för att lägga till en match.
        """
        self.add_match_button.setEnabled(status)

    def set_edit_match_button_status(
        self,
        status
    ):
        """
            Aktiverar eller inaktiverar knappen
            för att redigera en match.
        """
        self.edit_match_button.setEnabled(status)

    def set_delete_match_button_status(
        self,
        status
    ):
        """
            Aktiverar eller inaktiverar knappen
            för att ta bort en match.
        """
        self.delete_match_button.setEnabled(status)

    def get_selected_team_row(self):
        """
            Returnerar vald rad i
            serietabellen.
        """
        row = self.standings_table.get_selected_row()
        item = self.standings_table.item(row, self.STANDING_TEAM_COLUMN) if row >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else -1

    def get_selected_match_row(self):
        """
            Returnerar vald rad i
            matchtabellen.
        """
        return self.team_matches_table.get_selected_row()

    def select_team_row(
        self,
        row
    ):
        """
            Markerar angiven rad
            i serietabellen.
        """
        for visual_row in range(self.standings_table.rowCount()):
            item = self.standings_table.item(visual_row, self.STANDING_TEAM_COLUMN)
            if item is not None and item.data(Qt.ItemDataRole.UserRole) == row:
                self.standings_table.selectRow(visual_row)
                break

    def clear_selection(self):
        """
            Rensar markeringarna i serietabellen
            och matchtabellen.
        """
        self.standings_table.clear_current_selection()
        self.team_matches_table.clear_current_selection()

    def clear_team_information(self):
        """
            Rensar informationen och matchlistan
            för det valda laget.
        """
        self.selected_team_id = None
        self.team_info_label.setText("Laginformation")

        self.played_label.setText("-")
        self.goals_label.setText("-")
        self.goal_difference_label.setText("-")
        self.points_label.setText("-")

        self.team_matches_table.blockSignals(True)

        self.team_matches_table.clear_current_selection()
        self.team_matches_table.clearContents()
        self.team_matches_table.setRowCount(0)

        self.team_matches_table.blockSignals(False)

    def get_active_selection_table(self):
        """
            Returnerar den aktiva tabellen i serietabellsvyn.
        """
        if self.standings_table.selectedItems():
            return self.standings_table

        if self.team_matches_table.selectedItems():
            return self.team_matches_table

        return None

    def is_standings_table(
        self,
        table
    ):
        """
            Returnerar True om angiven tabell är serietabellen.
        """
        return table is self.standings_table
