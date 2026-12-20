from odoo import Command, api, fields, models, _
from odoo.exceptions import UserError, ValidationError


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
    gt_bio = fields.Text(string='Additional Information')
    gt_trip_ids = fields.One2many('gt.trip', 'owner_id', string='Trips')
    gt_trip_count = fields.Integer(
        string='Trips',
        compute='_compute_gt_trip_count',
        store=True,
    )
    gt_role = fields.Selection(
        [
            ('portal', 'Portal Traveler'),
            ('traveler', 'Internal Traveler'),
            ('admin', 'Administrator'),
            ('internal', 'Other Internal'),
        ],
        string='Globe Trotter Role',
        compute='_compute_gt_role',
        store=True,
    )

    @api.depends('gt_trip_ids')
    def _compute_gt_trip_count(self):
        for user in self:
            user.gt_trip_count = len(user.gt_trip_ids)

    @api.depends('group_ids')
    def _compute_gt_role(self):
        admin_g = self.env.ref('gt_travel.group_gt_admin', raise_if_not_found=False)
        user_g = self.env.ref('gt_travel.group_gt_user', raise_if_not_found=False)
        portal_g = self.env.ref('base.group_portal', raise_if_not_found=False)
        for user in self:
            groups = user.group_ids
            if admin_g and admin_g in groups:
                user.gt_role = 'admin'
            elif user_g and user_g in groups:
                user.gt_role = 'traveler'
            elif portal_g and portal_g in groups:
                user.gt_role = 'portal'
            else:
                user.gt_role = 'internal'

    def _check_gt_admin(self):
        if not self.env.user.has_group('gt_travel.group_gt_admin'):
            raise UserError(_('Only Globe Trotter Administrators can manage users.'))

    def action_gt_set_portal(self):
        self.ensure_one()
        self._check_gt_admin()
        if self.id in (1, 2) or self.id == self.env.user.id:
            raise UserError(_('You cannot change the root or your own account to Portal.'))

        portal_g = self.env.ref('base.group_portal')
        to_remove = []
        for xmlid in (
            'gt_travel.group_gt_admin',
            'gt_travel.group_gt_user',
            'base.group_system',
            'base.group_erp_manager',
            'base.group_user',
        ):
            grp = self.env.ref(xmlid, raise_if_not_found=False)
            if grp:
                to_remove.append(Command.unlink(grp.id))

        self.sudo().write({'group_ids': to_remove + [Command.link(portal_g.id)]})
        return True

    def action_gt_set_traveler(self):
        self.ensure_one()
        self._check_gt_admin()
        if self.id in (1, 2) or self.id == self.env.user.id:
            raise UserError(_('You cannot remove Administrator access from the root or your own account.'))

        internal_g = self.env.ref('base.group_user')
        user_g = self.env.ref('gt_travel.group_gt_user')
        cmds = [Command.link(internal_g.id), Command.link(user_g.id)]
        for xmlid in ('base.group_portal', 'gt_travel.group_gt_admin'):
            grp = self.env.ref(xmlid, raise_if_not_found=False)
            if grp:
                cmds.append(Command.unlink(grp.id))

        self.sudo().write({'group_ids': cmds})
        return True

    def action_gt_set_admin(self):
        self.ensure_one()
        self._check_gt_admin()

        internal_g = self.env.ref('base.group_user')
        user_g = self.env.ref('gt_travel.group_gt_user')
        admin_g = self.env.ref('gt_travel.group_gt_admin')
        cmds = [
            Command.link(internal_g.id),
            Command.link(user_g.id),
            Command.link(admin_g.id),
        ]
        portal_g = self.env.ref('base.group_portal', raise_if_not_found=False)
        if portal_g:
            cmds.append(Command.unlink(portal_g.id))

        self.sudo().write({'group_ids': cmds})
        return True

    def action_gt_toggle_archive(self):
        self.ensure_one()
        self._check_gt_admin()
        if self.active and (self.id in (1, 2) or self.id == self.env.user.id):
            raise UserError(_('You cannot archive the root or your own active account.'))
        self.sudo().write({'active': not self.active})
        return True

    def action_view_gt_trips(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Trips by %s', self.name),
            'res_model': 'gt.trip',
            'view_mode': 'list,form',
            'domain': [('owner_id', '=', self.id)],
            'context': {'default_owner_id': self.id},
        }

    def action_open_gt_password_wizard(self):
        self.ensure_one()
        self._check_gt_admin()
        wizard = self.env['gt.user.password.wizard'].create({'user_id': self.id})
        return {
            'type': 'ir.actions.act_window',
            'name': _('Set Password for %s', self.name),
            'res_model': 'gt.user.password.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }


class GtUserPasswordWizard(models.TransientModel):
    _name = 'gt.user.password.wizard'
    _description = 'Set User Password Wizard'

    user_id = fields.Many2one('res.users', required=True, readonly=True, ondelete='cascade')
    new_password = fields.Char(string='New Password', required=True)
    confirm_password = fields.Char(string='Confirm Password', required=True)

    def action_apply(self):
        self.ensure_one()
        if not self.env.user.has_group('gt_travel.group_gt_admin'):
            raise UserError(_('Only Globe Trotter Administrators can change passwords.'))
        if len(self.new_password or '') < 8:
            raise ValidationError(_('Password must be at least 8 characters long.'))
        if self.new_password != self.confirm_password:
            raise ValidationError(_('Passwords do not match.'))
        self.user_id.sudo().write({'password': self.new_password})
        return {'type': 'ir.actions.act_window_close'}