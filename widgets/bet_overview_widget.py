from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QComboBox, QLabel, QTableWidgetItem

from misc.base_table_widget import BaseTableWidget
from widgets.base_widget import BaseWidget


class BetOverviewWidget(BaseWidget):
    """Historik med filter och sammanställning av registrerade resultat."""

    bet_selection_changed = Signal()
    TABLE_HEADERS = ("Omgång", "System", "Datum", "Rätt", "Insats*",
                     "Vinst", "Netto*")

    def __init__(self):
        super().__init__()
        self.bets = []
        self.visible_rows = []
        layout = self.create_vertical_layout(parent=self)
        filters = self.create_horizontal_layout()
        self.year_filter = QComboBox()
        self.type_filter = QComboBox()
        self.type_filter.addItems(["Alla", "M", "R", "U"])
        filters.addWidget(QLabel("År:"))
        filters.addWidget(self.year_filter)
        filters.addWidget(QLabel("Systemtyp:"))
        filters.addWidget(self.type_filter)
        filters.addStretch()
        layout.addLayout(filters)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.table = BaseTableWidget(readonly=True, headers=self.TABLE_HEADERS)
        self.table.verticalHeader().hide()
        self.table.set_wide_columns()
        layout.addWidget(self.table, 1)
        note = QLabel("* Beräknad insats: systemets radantal × matematiska "
                      "garderingar, 1 kr/rad. Ekonomisk sammanställning "
                      "omfattar endast vad med registrerat antal rätt och vinst.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.table.itemSelectionChanged.connect(self.bet_selection_changed.emit)
        self.year_filter.currentTextChanged.connect(self._render)
        self.type_filter.currentTextChanged.connect(self._render)

    @staticmethod
    def _money(value):
        return "–" if value is None else f"{value:,} kr".replace(",", " ")

    def update_widget(self, bets):
        self.bets = list(bets)
        year = self.year_filter.currentText()
        self.year_filter.blockSignals(True)
        self.year_filter.clear()
        self.year_filter.addItems(["Alla"] + sorted(
            {str(b.coupon.coupon_year) for b in self.bets}, reverse=True))
        index = self.year_filter.findText(year)
        self.year_filter.setCurrentIndex(max(0, index))
        self.year_filter.blockSignals(False)
        self._render()

    def _render(self, *_):
        year = self.year_filter.currentText()
        kind = self.type_filter.currentText()
        self.visible_rows = [i for i, b in enumerate(self.bets)
                             if (year == "Alla" or str(b.coupon.coupon_year) == year)
                             and (kind == "Alla" or b.system.system_type == kind)]
        self.table.blockSignals(True)
        try:
            self.table.clear_current_selection()
            self.table.clearContents()
            self.table.setRowCount(len(self.visible_rows))
            settled = []
            for row, index in enumerate(self.visible_rows):
                b = self.bets[index]
                complete = b.correct_count is not None and b.prize is not None
                net = b.prize - b.total_cost if complete and b.total_cost is not None else None
                if net is not None:
                    settled.append(b)
                values = (f"{b.coupon.coupon_year} v.{b.coupon.coupon_week:02}",
                          b.system.display_name, b.bet_date,
                          "–" if b.correct_count is None else b.correct_count,
                          self._money(b.total_cost), self._money(b.prize), self._money(net))
                for col, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    if col >= 3:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    if col == 6 and net:
                        item.setForeground(QColor("#86d9a1" if net > 0 else "#f2a0a0"))
                    self.table.setItem(row, col, item)
        finally:
            self.table.blockSignals(False)
        cost = sum(b.total_cost for b in settled)
        prize = sum(b.prize for b in settled)
        average = sum(b.correct_count for b in settled) / len(settled) if settled else None
        rate = f"{100 * prize / cost:.1f} %" if cost else "–"
        mean = f"{average:.2f}" if average is not None else "–"
        self.summary.setText(
            f"Vad: {len(self.visible_rows)}  |  Med komplett resultat: {len(settled)}  |  "
            f"Snitt rätt: {mean}  |  Insats*: {self._money(cost)}  |  "
            f"Vinst: {self._money(prize)}  |  Netto*: {self._money(prize - cost)}  |  "
            f"Återbetalning*: {rate}")
        self.bet_selection_changed.emit()

    def update_bet_result_row(self, row, correct_count, prize):
        # Controller uses the original index, not the filtered table index.
        self.bets[row].correct_count = correct_count
        self.bets[row].prize = prize
        # Detail view may still be open: preserve its active bet and selection.
        if row in self.visible_rows:
            display_row = self.visible_rows.index(row)
            self.table.item(display_row, 3).setText(str(correct_count))
            self.table.item(display_row, 5).setText(self._money(prize))

    def get_selected_row(self):
        row = self.table.get_selected_row()
        return self.visible_rows[row] if 0 <= row < len(self.visible_rows) else -1

    def get_active_selection_table(self):
        return self.table
