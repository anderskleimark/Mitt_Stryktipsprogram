from mvc import Controller


class CouponAnalysisController(Controller):
    def __init__(self, coupon_model, analysis_model, view):
        super().__init__(view)
        self.coupon_model = coupon_model
        self.analysis_model = analysis_model
        self.add_connections()

    def add_connections(self):
        self.view.year_week_widget.year_week_changed.connect(self.load_coupon)
        self.view.refresh_button.clicked.connect(self.load_coupon)

    def on_show_view(self):
        self.load_coupon()

    def load_coupon(self, *_):
        year = self.view.year_week_widget.get_year()
        week = self.view.year_week_widget.get_week()
        self.view.show_rows([], 'Ingen sparad kupong för vald omgång.')
        coupon = self.coupon_model.get_by_year_week(year, week)
        if coupon is None:
            return
        try:
            rows = self.analysis_model.get_rows(coupon)
        except (ValueError, RuntimeError) as error:
            self.view.show_rows([], 'Statistiken kunde inte hämtas.')
            self.view.show_warning('Kuponganalys', str(error))
            return
        self.view.show_rows(rows, f'{len(rows)} matcher · {sum(bool(r[-1]) for r in rows)} avgjorda')
