from odoo import fields, models


class GtCommunityPost(models.Model):
    _name = 'gt.community.post'
    _description = 'Community Travel Experience'
    _order = 'create_date desc, id desc'

    title = fields.Char(required=True, index=True)
    body = fields.Text(required=True)
    author_id = fields.Many2one(
        'res.users',
        required=True,
        default=lambda self: self.env.user,
        ondelete='cascade',
        index=True,
    )
    author_display = fields.Char(help='Optional display name for seeded stories')
    destination = fields.Char(required=True, index=True)
    region_scope = fields.Selection(
        [
            ('india', 'India'),
            ('world', 'World'),
        ],
        required=True,
        default='india',
        index=True,
    )
    place_slug = fields.Char(help='Matches curated auto-itinerary template slug')
    post_type = fields.Selection(
        [
            ('trip', 'Trip Review'),
            ('activity', 'Activity Tip'),
            ('budget', 'Budget Note'),
            ('route', 'Route Guide'),
        ],
        required=True,
        default='trip',
    )
    rating = fields.Integer(default=5)
    budget_note = fields.Char()
    image_path = fields.Char()
    helpful_count = fields.Integer(default=0)
    trip_id = fields.Many2one('gt.trip', ondelete='set null')
    liked_user_ids = fields.Many2many(
        'res.users',
        'gt_community_post_like_rel',
        'post_id',
        'user_id',
        string='Helpful Votes',
    )

    _valid_rating = models.Constraint(
        'CHECK(rating >= 1 AND rating <= 5)',
        'Rating must be between 1 and 5.',
    )
