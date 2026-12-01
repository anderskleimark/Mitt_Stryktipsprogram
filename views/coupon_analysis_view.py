from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTableWidgetItem

from misc.base_table_widget import BaseTableWidget
from mvc import View
from widgets.year_week_widget import YearWeekWidget


class CouponAnalysisView(View):
    HEADERS = ('Nr', 'Liga', 'Hemmalag', 'Bortalag', 'Pos H', 'Pos B',
               'Form H', 'Form B', 'P/M H', 'P/M B', 'Odds 1', 'Odds X', 'Odds 2', 'Utfall')

    def __init__(self):
        super().__init__()
        self.layout = self.create_main_layout()
        self.create_header('Kupongöversikt')
        self.layout.addWidget(self.header)
        controls = QHBoxLayout()
        self.year_week_widget = YearWeekWidget()
        controls.addWidget(self.year_week_widget, 1)
        self.refresh_button = QPushButton('Uppdatera')
        controls.addWidget(self.refresh_button)
        self.layout.addLayout(controls)
        self.summary = QLabel()
        self.layout.addWidget(self.summary)
        self.table = BaseTableWidget(readonly=True, selection='row', headers=self.HEADERS)
        self.table.verticalHeader().hide()
        self.table.set_narrow_columns([0, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
        self.table.set_wide_columns([1, 2, 3])
        self.layout.addWidget(self.table, 1)
        note = QLabel('Pos: tabellplacering. Form: senaste fem, nyast först (V/O/F). '
                      'P/M: poäng per hemmamatch respektive bortamatch. '
                      'Odds: sparade marknadssnitt, inte liveodds. — = saknas. '
                      'Statistik före kupongens matchdatum, senast före idag.')
        note.setWordWrap(True)
        self.layout.addWidget(note)
        self.setLayout(self.layout)

    def show_rows(self, rows, summary):
        self.summary.setText(summary)
        self.table.setRowCount(0)
        self.table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for col, value in enumerate(values):
                if value is None or value == '':
                    text = '—'
                elif isinstance(value, float):
                    text = f'{value:.2f}'.replace('.', ',')
                else:
                    text = str(value)
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                if col not in (1, 2, 3):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, col, item)
