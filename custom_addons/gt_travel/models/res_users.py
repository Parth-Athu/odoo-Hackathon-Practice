from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    preferred_currency_id = fields.Many2one(
        'res.currency',
        string='Preferred Travel Currency',
        ondelete='set null',
    )
    saved_city_ids = fields.Many2many(
        'gt.city',
        'gt_user_saved_city_rel',
        'user_id',
        'city_id',
        string='Saved Cities',
    )