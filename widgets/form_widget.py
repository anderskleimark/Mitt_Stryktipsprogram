from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLabel, QTableWidgetItem, QWidget

from misc.base_table_widget import BaseTableWidget
from widgets.base_widget import BaseWidget


class FormWidget(BaseWidget):
    """Visar senaste matcher ur respektive lags perspektiv."""

    def __init__(self):
        super().__init__()
        layout = self.create_vertical_layout(parent=self)
        layout.addWidget(QLabel('Form – senaste färdigspelade matcher i vald säsong'))
        panels = QWidget()
        panel_layout = self.create_horizontal_layout(parent=panels)
        self.panels = []
        for name in ('Hemmalag', 'Bortalag'):
            panel = QWidget()
            column = self.create_vertical_layout(parent=panel)
            title = QLabel(name)
            title.setTextFormat(Qt.TextFormat.PlainText)
            title.setWordWrap(True)
            summary = QLabel('Ingen analys')
            summary.setWordWrap(True)
            table = BaseTableWidget(headers=('Datum', 'Motståndare', 'Plan', 'Mål', 'V/O/F'),
                                    readonly=True, selection=False)
            table.verticalHeader().hide()
            table.set_wide_column(1)
            table.set_narrow_columns((0, 2, 3, 4))
            for widget in (title, summary, table):
                column.addWidget(widget)
            panel_layout.addWidget(panel, 1)
            self.panels.append((title, summary, table))
        layout.addWidget(panels)
        layout.addSpacing(24)

    def show_analysis(self, analysis):
        for panel, stats, matches in zip(
            self.panels, (analysis.home_statistics, analysis.away_statistics),
            (analysis.home_form_matches, analysis.away_form_matches)
        ):
            title, summary, table = panel
            title.setText(stats.team.display_name)
            table.setRowCount(len(matches))
            counts = dict.fromkeys(('V', 'O', 'F'), 0)
            for row, match in enumerate(matches):
                home = match.home_team.id == stats.team.id
                opponent = match.away_team if home else match.home_team
                gf, ga = ((match.home_score, match.away_score) if home
                          else (match.away_score, match.home_score))
                result = 'V' if gf > ga else 'O' if gf == ga else 'F'
                counts[result] += 1
                values = (match.match_date.strftime('%d/%m/%y'), opponent.display_name,
                          'H' if home else 'B', f'{gf} – {ga}', result)
                for col, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    if col != 1:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    if col == 4:
                        item.setForeground(QColor({'V': '#86d9a1', 'O': '#e4cf8a',
                                                  'F': '#f2a0a0'}[result]))
                    table.setItem(row, col, item)
            points = 3 * counts['V'] + counts['O']
            summary.setText(f"{len(matches)} matcher · {counts['V']} V / {counts['O']} O / "
                            f"{counts['F']} F · {points} poäng" if matches else 'Inga formmatcher')
            table.setFixedHeight(table.horizontalHeader().height() +
                                 max(1, len(matches)) * table.verticalHeader().defaultSectionSize()
                                 + 2 * table.frameWidth() + 4)

    def clear_analysis(self):
        for (title, summary, table), name in zip(self.panels, ('Hemmalag', 'Bortalag')):
            title.setText(name)
            summary.setText('Ingen analys')
            table.setRowCount(0)
            table.setFixedHeight(table.horizontalHeader().height() + 8)
