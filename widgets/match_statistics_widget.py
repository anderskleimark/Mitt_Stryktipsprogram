from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLabel, QTableWidgetItem

from misc.base_table_widget import BaseTableWidget
from models.analysis.playing_style import style_index, style_label
from widgets.base_widget import BaseWidget


class MatchStatisticsWidget(BaseWidget):
    """Jämför lagens historiska statistik i samma tabell."""

    SECTION_SPACING = 24

    METRICS = (
        'Spelade matcher', 'Vinster', 'Oavgjorda', 'Förluster',
        'Poäng per match', 'Gjorda mål per match', 'Insläppta mål per match',
        'Målskillnad', 'Vinstandel (%)',
        'Totalt mål/match', 'Över 2,5 mål (%)', 'Under 1,5 mål (%)', 'Spelstil (målprofil)',
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = self.create_vertical_layout(parent=self)
        self.heading = QLabel('Välj två lag och klicka på Analysera.')
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        self.heading.setWordWrap(True)
        self.heading.setStyleSheet('font-weight: bold;')
        layout.addWidget(self.heading)
        layout.addWidget(QLabel('Säsongsstatistik – totalt och relevant spelplats'))
        self.comparison_table = self.create_table(
            ('Statistik', 'Hemma: totalt', 'Hemma: hemma',
             'Borta: totalt', 'Borta: borta'), len(self.METRICS))
        layout.addWidget(self.comparison_table)
        layout.addSpacing(self.SECTION_SPACING)
        layout.addWidget(QLabel('Inbördes möten – tillgänglig historik, båda spelplatserna'))
        self.h2h_table = self.create_table(('Lag', 'Sp', 'V', 'O', 'F', 'Mål'), 2)
        layout.addWidget(self.h2h_table)
        layout.addSpacing(self.SECTION_SPACING)
        self.clear_analysis()

    @staticmethod
    def create_table(headers, count):
        table = BaseTableWidget(readonly=True, selection=False,
                                row_count=count, headers=headers)
        table.verticalHeader().hide()
        table.set_wide_columns('all')
        table.setFixedHeight(table.horizontalHeader().height()
                             + count * table.verticalHeader().defaultSectionSize()
                             + 2 * table.frameWidth() + 4)
        return table

    @staticmethod
    def _values(stats, prefix=''):
        played = getattr(stats, prefix + 'matches_played')
        wins = getattr(stats, prefix + 'wins')
        draws = getattr(stats, prefix + 'draws')
        losses = getattr(stats, prefix + 'losses')
        gf = getattr(stats, prefix + 'goals_for')
        ga = getattr(stats, prefix + 'goals_against')

        def rate(value):
            return f'{value / played:.2f}' if played else '–'

        return (played, wins, draws, losses, rate(3 * wins + draws),
                rate(gf), rate(ga), gf - ga, rate(100 * wins))

    @staticmethod
    def _fill(table, rows):
        table.clearContents()
        for row, values in enumerate(rows):
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                table.setItem(row, col, item)

    def show_analysis(self, analysis):
        home, away = analysis.home_statistics, analysis.away_statistics
        self.heading.setText(f'{home.team.display_name} – {away.team.display_name}')
        self._fill(self.comparison_table, zip(
            self.METRICS, self._values(home), self._values(home, 'home_'),
            self._values(away), self._values(away, 'away_')))
        for col, (own, league) in enumerate(analysis.goal_profiles, 1):
            index = style_index(own, league)
            values = (f'{own.total:.2f}', f'{100 * own.over:.0f}',
                      f'{100 * own.under:.0f}') if own else ('–',) * 3
            for row, value in enumerate((*values, style_label(index)), 9):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if row == 12:
                    colors = {'Mycket offensiv': '#58c77b', 'Offensiv': '#86b969',
                              'Defensiv': '#e6a23c', 'Mycket defensiv': '#ed7777'}
                    if value in colors:
                        item.setForeground(QColor(colors[value]))
                    item.setToolTip('Målbaserad profil, inte taktisk analys. ' +
                                    (f'Index: {index:+.1f}' if index is not None else
                                     'Otillräckligt matchunderlag'))
                self.comparison_table.setItem(row, col, item)
        for row in range(9, len(self.METRICS)):
            self.comparison_table.setItem(row, 0, QTableWidgetItem(self.METRICS[row]))
            for col in range(1, 5):
                if self.comparison_table.item(row, col) is None:
                    self.comparison_table.setItem(row, col, QTableWidgetItem('–'))
        for row, color in ((1, '#86d9a1'), (2, '#e4cf8a'), (3, '#f2a0a0')):
            for col in range(1, 5):
                self.comparison_table.item(row, col).setForeground(QColor(color))
        h = analysis.h2h_statistics
        self._fill(self.h2h_table, (
            (home.team.display_name, h.matches, h.home_wins, h.home_draws,
             h.home_losses, h.home_score),
            (away.team.display_name, h.matches, h.away_wins, h.away_draws,
             h.away_losses, h.away_score)))

    def clear_analysis(self):
        self.heading.setText('Välj två lag och klicka på Analysera.')
        self._fill(self.comparison_table, ((metric, '–', '–', '–', '–')
                                          for metric in self.METRICS))
        self.h2h_table.clearContents()
