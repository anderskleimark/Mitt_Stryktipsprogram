from models.base_model import Model


class SettingModel(Model):
    """
        Modell som används för att hämta och spara
        programmets inställningar.
    """

    FONT_FAMILY = "font_family"

    def __init__(self, database):
        super().__init__()
        self.database = database

    def get_setting(self, key, default=None):
        """
            Hämtar en inställning.

            Om inställningen saknas returneras default.
        """
        value = self.database.setting_repository.get_setting(key)

        if value is None:
            return default

        return value

    def set_setting(self, key, value):
        """
            Sparar eller uppdaterar en inställning.
        """
        self.database.setting_repository.set_setting(key, value)
