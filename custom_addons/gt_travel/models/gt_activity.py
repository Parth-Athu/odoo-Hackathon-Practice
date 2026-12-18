from odoo import fields, models


class GtActivity(models.Model):
    _name = 'gt.activity'
    _description = 'City Activity'
    _order = 'name'

    name = fields.Char(required=True, index=True)
    city_id = fields.Many2one('gt.city', required=True, ondelete='cascade', index=True)
    category = fields.Selection(
        [
            ('sightseeing', 'Sightseeing'),
            ('food', 'Food & Dining'),
            ('adventure', 'Adventure'),
            ('culture', 'Culture & Museums'),
            ('shopping', 'Shopping'),
            ('nightlife', 'Nightlife'),
            ('other', 'Other'),
        ],
        required=True,
        default='sightseeing',
    )
    duration_hours = fields.Float(required=True, default=2.0)
    currency_id = fields.Many2one(
        'res.currency',
        required=True,
        default=lambda self: self.env.company.currency_id,
        ondelete='restrict',
    )
    base_cost = fields.Monetary(currency_field='currency_id', default=0.0)
    description = fields.Text()
    image_url = fields.Char()
    external_id = fields.Char(index=True)
    is_custom = fields.Boolean(default=True)

    _valid_duration_cost = models.Constraint(
        'CHECK(duration_hours > 0 AND base_cost >= 0)',
        'Duration must be positive and base cost cannot be negative.',
    )