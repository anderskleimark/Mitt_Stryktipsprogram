from PySide6.QtCore import Signal

from misc.buttons import FormButton, StatisticButton
from widgets.base_widget import BaseWidget


class AnalysisNavigationWidget(BaseWidget):
    """
        Widget för navigering mellan analysvyerna.
    """

    statistics_clicked = Signal()
    form_clicked = Signal()

    def __init__(self, parent=None):
        """
            Initierar widgeten.
        """
        super().__init__(parent)

        self.statistics_button = StatisticButton()
        self.form_button = FormButton()

        self._create_layout()
        self._setup_signals()

    def _create_layout(self):
        """
            Skapar widgetens layout.
        """
        layout = self.create_horizontal_layout(parent=self)

        layout.addWidget(self.statistics_button)
        layout.addWidget(self.form_button)

    def _setup_signals(self):
        """
            Kopplar navigeringsknapparna till widgetens egna signaler.
        """
        self.statistics_button.clicked.connect(self.statistics_clicked.emit)
        self.form_button.clicked.connect(self.form_clicked.emit)

    def set_enabled(
        self,
        status
    ):
        """
            Aktiverar eller inaktiverar
            samtliga navigeringsknappar.
        """
        self.statistics_button.setEnabled(status)
        self.form_button.setEnabled(status)
