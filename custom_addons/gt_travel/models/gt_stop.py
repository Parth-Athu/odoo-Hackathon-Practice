from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class GtStop(models.Model):
    _name = 'gt.stop'
    _description = 'Trip City Stop'
    _order = 'sequence, date_start, id'

    trip_id = fields.Many2one('gt.trip', required=True, ondelete='cascade', index=True)
    city_id = fields.Many2one('gt.city', required=True, ondelete='restrict')
    currency_id = fields.Many2one(
        'res.currency',
        related='trip_id.currency_id',
        store=True,
        readonly=True,
    )
    sequence = fields.Integer(default=10)
    date_start = fields.Date(required=True)
    date_end = fields.Date(required=True)
    stay_cost = fields.Monetary(currency_field='currency_id', default=0.0)
    transport_cost = fields.Monetary(currency_field='currency_id', default=0.0)
    meal_budget = fields.Monetary(currency_field='currency_id', default=0.0)
    notes = fields.Text()
    item_ids = fields.One2many('gt.itinerary.item', 'stop_id', string='Activities')

    _valid_stop_dates = models.Constraint(
        'CHECK(date_end >= date_start)',
        'Stop end date must be on or after the start date.',
    )
    _non_negative_stop_costs = models.Constraint(
        'CHECK(stay_cost >= 0 AND transport_cost >= 0 AND meal_budget >= 0)',
        'Stop costs cannot be negative.',
    )

    @api.constrains('date_start', 'date_end', 'trip_id')
    def _check_within_trip(self):
        for stop in self:
            trip = stop.trip_id
            if not trip or not stop.date_start or not stop.date_end:
                continue
            if stop.date_start < trip.date_start or stop.date_end > trip.date_end:
                raise ValidationError(
                    _('Stop "%(city)s" must fall within the trip date range.', city=stop.city_id.name)
                )
            for item in stop.item_ids:
                if item.scheduled_date and (
                    item.scheduled_date < stop.date_start or item.scheduled_date > stop.date_end
                ):
                    raise ValidationError(
                        _('Activity "%(act)s" falls outside the stop dates.', act=item.activity_id.name)
                    )