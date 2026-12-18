from odoo import fields, models


class GtFxRate(models.Model):
    _name = 'gt.fx.rate'
    _description = 'Cached Exchange Rate'
    _order = 'rate_date desc, id desc'

    base_currency_id = fields.Many2one('res.currency', required=True, ondelete='restrict')
    quote_currency_id = fields.Many2one('res.currency', required=True, ondelete='restrict')
    rate = fields.Float(digits=(12, 6), required=True)
    rate_date = fields.Date(required=True, default=fields.Date.context_today)
    provider = fields.Char(default='frankfurter')
    fetched_at = fields.Datetime(default=fields.Datetime.now)

    _uniq_pair_date = models.Constraint(
        'UNIQUE(base_currency_id, quote_currency_id, rate_date)',
        'Exchange rate for this currency pair and date already exists.',
    )
    _pos_rate = models.Constraint(
        'CHECK(rate > 0)',
        'Exchange rate must be positive.',
    )
    