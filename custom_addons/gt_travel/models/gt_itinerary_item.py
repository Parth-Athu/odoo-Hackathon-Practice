from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class GtItineraryItem(models.Model):
    _name = 'gt.itinerary.item'
    _description = 'Scheduled Itinerary Activity'
    _order = 'scheduled_date, start_time, sequence, id'

    stop_id = fields.Many2one('gt.stop', required=True, ondelete='cascade', index=True)
    trip_id = fields.Many2one(
        'gt.trip',
        related='stop_id.trip_id',
        store=True,
        readonly=True,
        index=True,
    )
    activity_id = fields.Many2one('gt.activity', required=True, ondelete='restrict')
    currency_id = fields.Many2one(
        'res.currency',
        required=True,
        default=lambda self: self.env.company.currency_id,
        ondelete='restrict',
    )
    scheduled_date = fields.Date(required=True)
    start_time = fields.Float(default=9.0, help='24-hour clock value, e.g. 14.5 = 2:30 PM')
    duration_hours = fields.Float(required=True, default=2.0)
    cost = fields.Monetary(currency_field='currency_id', default=0.0)
    sequence = fields.Integer(default=10)
    notes = fields.Text()

    _valid_time_and_cost = models.Constraint(
        'CHECK(start_time >= 0 AND start_time < 24 AND duration_hours > 0 AND duration_hours <= 24 AND cost >= 0)',
        'Start time must be 0-23.99, duration 0-24 hours, and cost non-negative.',
    )

    @api.constrains('scheduled_date', 'stop_id')
    def _check_within_stop(self):
        for item in self:
            stop = item.stop_id
            if not stop or not item.scheduled_date:
                continue
            if item.scheduled_date < stop.date_start or item.scheduled_date > stop.date_end:
                raise ValidationError(
                    _(
                        'Activity "%(act)s" must be scheduled within "%(city)s" stop dates.',
                        act=item.activity_id.name,
                        city=stop.city_id.name,
                    )
                )