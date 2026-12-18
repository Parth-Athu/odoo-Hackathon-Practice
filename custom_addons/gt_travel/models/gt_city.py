from odoo import fields, models


class GtCity(models.Model):
    _name = 'gt.city'
    _description = 'Cached City Catalog'
    _order = 'popularity_score desc, name'

    name = fields.Char(required=True, index=True)
    country_id = fields.Many2one('res.country', required=True, ondelete='restrict')
    currency_id = fields.Many2one('res.currency', ondelete='set null')
    region = fields.Char()
    latitude = fields.Float(digits=(9, 6))
    longitude = fields.Float(digits=(9, 6))
    cost_index = fields.Float(default=0.0)
    popularity_score = fields.Integer(default=0)
    weather_temp_c = fields.Float()
    weather_summary = fields.Char()
    cover_image_url = fields.Char()
    cover_image = fields.Binary(attachment=True)
    external_id = fields.Char(index=True)
    source_api = fields.Char(default='manual')
    last_synced_at = fields.Datetime()

    _uniq_external_source = models.Constraint(
        'UNIQUE(external_id, source_api)',
        'This city is already synced from that API source.',
    )
    _non_neg_cost_index = models.Constraint(
        'CHECK(cost_index >= 0)',
        'Cost index cannot be negative.',
    )