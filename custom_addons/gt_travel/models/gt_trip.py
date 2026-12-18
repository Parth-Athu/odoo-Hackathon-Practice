import uuid
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class GtTrip(models.Model):
    _name = 'gt.trip'
    _description = 'Travel Itinerary'
    _order = 'date_start desc, id desc'

    name = fields.Char(required=True, index=True)
    owner_id = fields.Many2one(
        'res.users',
        required=True,
        default=lambda self: self.env.user,
        ondelete='cascade',
        index=True,
    )
    currency_id = fields.Many2one(
        'res.currency',
        required=True,
        default=lambda self: self.env.company.currency_id,
        ondelete='restrict',
    )
    date_start = fields.Date(required=True)
    date_end = fields.Date(required=True)
    description = fields.Text()
    cover_image = fields.Binary(attachment=True)
    budget_limit = fields.Monetary(currency_field='currency_id', default=0.0)
    planning_style = fields.Selection(
        [
            ('relaxed', 'Relaxed'),
            ('balanced', 'Balanced'),
            ('packed', 'Action-Packed'),
        ],
        default='balanced',
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('upcoming', 'Upcoming'),
            ('ongoing', 'Ongoing'),
            ('completed', 'Completed'),
        ],
        default='draft',
        required=True,
    )
    is_public = fields.Boolean(default=False)
    share_token = fields.Char(
        default=lambda self: uuid.uuid4().hex,
        copy=False,
        readonly=True,
        index=True,
    )
    cloned_from_id = fields.Many2one('gt.trip', ondelete='set null', copy=False)
    stop_ids = fields.One2many('gt.stop', 'trip_id', string='Stops')
    expense_ids = fields.One2many('gt.expense', 'trip_id', string='Expenses')

    duration_days = fields.Integer(compute='_compute_totals', store=True)
    stop_count = fields.Integer(compute='_compute_totals', store=True)
    total_cost = fields.Monetary(
        compute='_compute_totals',
        currency_field='currency_id',
        store=True,
    )
    cost_per_day = fields.Monetary(
        compute='_compute_totals',
        currency_field='currency_id',
        store=True,
    )
    is_overbudget = fields.Boolean(compute='_compute_totals', store=True)

    _unique_share_token = models.Constraint(
        'UNIQUE(share_token)',
        'Share token must be unique.',
    )
    _valid_date_range = models.Constraint(
        'CHECK(date_end >= date_start)',
        'Trip end date must be on or after the start date.',
    )
    _non_negative_budget = models.Constraint(
        'CHECK(budget_limit >= 0)',
        'Budget limit cannot be negative.',
    )

    @api.depends(
        'date_start',
        'date_end',
        'budget_limit',
        'stop_ids',
        'expense_ids.amount_trip_currency',
    )
    def _compute_totals(self):
        for trip in self:
            if trip.date_start and trip.date_end:
                trip.duration_days = (trip.date_end - trip.date_start).days + 1
            else:
                trip.duration_days = 0
            trip.stop_count = len(trip.stop_ids)
            total = sum(trip.expense_ids.mapped('amount_trip_currency'))
            trip.total_cost = total
            trip.cost_per_day = total / trip.duration_days if trip.duration_days else 0.0
            trip.is_overbudget = bool(trip.budget_limit and total > trip.budget_limit)

    @api.constrains('date_start', 'date_end')
    def _check_dates_and_stops(self):
        for trip in self:
            if trip.date_start and trip.date_end and trip.date_end < trip.date_start:
                raise ValidationError(_('End date cannot precede start date.'))
            for stop in trip.stop_ids:
                if (
                    trip.date_start
                    and trip.date_end
                    and stop.date_start
                    and stop.date_end
                    and (stop.date_start < trip.date_start or stop.date_end > trip.date_end)
                ):
                    raise ValidationError(
                        _('Stop "%(city)s" falls outside the trip dates.', city=stop.city_id.name)
                    )