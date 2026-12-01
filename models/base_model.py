import locale


class Model:
    """
        Basklass för modeller.
        Innehåller gemensamma hjälpfunktioner för modeller.
    """

    @staticmethod
    def sort_by_keys(items, *attributes, reverse=False):
        """
            Sorterar objekt efter angivna attribut.
            Den kan sortera efter flera attribut i prioriteringsordning.
        """
        items.sort(
            key=lambda item: tuple(
                locale.strxfrm(str(getattr(item, attr)))
                for attr in attributes
            ),
            reverse=reverse
        )

        return items
