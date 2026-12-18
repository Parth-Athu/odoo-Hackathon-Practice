from odoo import api, fields, models


class GtExpense(models.Model):
    _name = 'gt.expense'
    _description = 'Trip Expense Ledger Line'
    _order = 'expense_date desc, id desc'

    trip_id = fields.Many2one('gt.trip', required=True, ondelete='cascade', index=True)
    stop_id = fields.Many2one('gt.stop', ondelete='set null')
    itinerary_item_id = fields.Many2one('gt.itinerary.item', ondelete='cascade')
    category = fields.Selection(
        [
            ('transport', 'Transport'),
            ('stay', 'Stay'),
            ('activities', 'Activities'),
            ('meals', 'Meals'),
            ('other', 'Other'),
        ],
        required=True,
        default='other',
    )
    label = fields.Char(required=True)
    currency_id = fields.Many2one(
        'res.currency',
        required=True,
        default=lambda self: self.env.company.currency_id,
        ondelete='restrict',
    )
    trip_currency_id = fields.Many2one(
        'res.currency',
        related='trip_id.currency_id',
        store=True,
        readonly=True,
    )
    amount = fields.Monetary(currency_field='currency_id', default=0.0)
    amount_trip_currency = fields.Monetary(
        currency_field='trip_currency_id',
        compute='_compute_amount_trip_currency',
        store=True,
    )
    expense_date = fields.Date(default=fields.Date.context_today)
    is_estimated = fields.Boolean(default=True)

    _non_negative_amount = models.Constraint(
        'CHECK(amount >= 0)',
        'Expense amount cannot be negative.',
    )

    @api.depends('amount', 'currency_id', 'trip_currency_id', 'expense_date')
    def _compute_amount_trip_currency(self):
        FxRate = self.env['gt.fx.rate']
        for rec in self:
            if not rec.amount or not rec.currency_id or not rec.trip_currency_id:
                rec.amount_trip_currency = 0.0
                continue
            if rec.currency_id == rec.trip_currency_id:
                rec.amount_trip_currency = rec.amount
                continue
            domain = [
                ('base_currency_id', '=', rec.currency_id.id),
                ('quote_currency_id', '=', rec.trip_currency_id.id),
            ]
            if rec.expense_date:
                domain.append(('rate_date', '<=', rec.expense_date))
            fx = FxRate.search(domain, order='rate_date desc', limit=1)
            if not fx:
                fx = FxRate.search([
                    ('base_currency_id', '=', rec.currency_id.id),
                    ('quote_currency_id', '=', rec.trip_currency_id.id),
                ], order='rate_date desc', limit=1)
            rec.amount_trip_currency = rec.amount * (fx.rate if fx else 1.0)