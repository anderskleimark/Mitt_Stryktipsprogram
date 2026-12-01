from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFormLayout, QGroupBox, QLabel, QSizePolicy, QWidget

from misc.combo_boxes.base_combo_box import BaseComboBox
from mvc import View


class SettingView(View):
    """Vy för programmets utseendeinställningar."""

    font_changed = Signal(str)
    VIEW_TITLE = "Inställningar"

    def __init__(self):
        super().__init__()
        self.layout = self.create_main_layout()
        self.create_header(self.VIEW_TITLE)
        self.layout.addWidget(self.header)

        ingress = QLabel("Ändringar sparas automatiskt.")
        ingress.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        ingress.setWordWrap(True)
        self.layout.addWidget(ingress)

        appearance = QGroupBox("Utseende")
        appearance.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        form = QFormLayout(appearance)
        margins = form.contentsMargins()
        form.setContentsMargins(
            margins.left(), margins.top(), margins.right(), margins.bottom() + 20
        )
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.font_combo_box = BaseComboBox()
        form.addRow("Typsnitt", self.font_combo_box)
        self.layout.addWidget(appearance)
        self.setLayout(self.layout)
        self.font_combo_box.currentTextChanged.connect(self.font_changed.emit)

    def update_font_combo_box(self, fonts=None):
        """
            Uppdaterar listan med tillgängliga typsnitt.
        """
        if fonts is None:
            fonts = []

        self.font_combo_box.blockSignals(True)

        self.font_combo_box.clear()
        self.font_combo_box.addItems(fonts)

        self.font_combo_box.blockSignals(False)

    def set_selected_font(self, font):
        """
            Väljer angivet typsnitt i comboboxen.
        """
        self.font_combo_box.blockSignals(True)

        index = self.font_combo_box.findText(font)

        if index >= 0:
            self.font_combo_box.setCurrentIndex(index)

        self.font_combo_box.blockSignals(False)

    def apply_font(
        self,
        font
    ):
        """
            Applicerar typsnittet på inställningsvyn.
        """
        self.setFont(font)

        for widget in self.findChildren(QWidget):
            widget.setFont(font)

        self.update()
