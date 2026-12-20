import base64
import re

from odoo import http
from odoo.addons.auth_signup.controllers.main import AuthSignupHome
from odoo.addons.website.controllers.main import Website
from odoo.http import request

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
PHONE_RE = re.compile(r'^[0-9+\-\s()]{6,30}$')
MAX_PHOTO_BYTES = 2 * 1024 * 1024


class GtHomeRedirect(Website):

    @http.route()
    def index(self, **kw):
        if request.env.user and not request.env.user._is_public():
            return request.redirect('/trips/dashboard')
        return request.redirect('/web/login')


class GtAuthController(AuthSignupHome):

    @staticmethod
    def _is_backend_redirect(url):
        if not url:
            return True
        clean = str(url).strip()
        if not clean or clean in ('/', '/my', '/my/home', '/web', '/web/', '/odoo', '/odoo/'):
            return True
        if clean.startswith(('/odoo/', '/odoo?', '/web?', '/web#', '/web/login')):
            return True
        return False

    def _login_redirect(self, uid, redirect=None):
        if self._is_backend_redirect(redirect):
            return '/trips/dashboard'
        return super()._login_redirect(uid, redirect=redirect)

    def _get_quick_users(self):
        ICP = request.env['ir.config_parameter'].sudo()
        enable_demo = str(ICP.get_param('gt_travel.enable_demo_quick_login', 'True')).strip().lower() in ('1', 'true', 'yes', 'on')
        enable_admin = str(ICP.get_param('gt_travel.enable_admin_quick_login', 'False')).strip().lower() in ('1', 'true', 'yes', 'on')

        User = request.env['res.users'].sudo()
        quick = []

        if enable_demo:
            demo_user = User.search(
                [
                    ('active', '=', True),
                    '|',
                    ('login', '=ilike', 'demo%'),
                    ('name', '=ilike', 'demo'),
                ],
                order='id asc',
                limit=1,
            )
            if demo_user:
                quick.append({
                    'key': 'demo',
                    'name': demo_user.name or 'demo',
                    'login': demo_user.login,
                    'initial': (demo_user.name or 'D')[:1].upper(),
                    'bg': '#7C361E',
                    'role_label': 'Demo Traveler',
                })

        if enable_admin:
            admin_user = User.search([('id', '=', 2), ('active', '=', True)], limit=1)
            if not admin_user:
                admin_group = request.env.ref('gt_travel.group_gt_admin', raise_if_not_found=False)
                if admin_group:
                    admin_user = User.search(
                        [('active', '=', True), ('group_ids', 'in', admin_group.ids)],
                        order='id asc',
                        limit=1,
                    )
            if admin_user and admin_user.login not in [q['login'] for q in quick]:
                quick.append({
                    'key': 'admin',
                    'name': admin_user.name or 'Administrator',
                    'login': admin_user.login,
                    'initial': (admin_user.name or 'A')[:1].upper(),
                    'bg': '#3F5B6B',
                    'role_label': 'Admin',
                })

        return quick

    def _validate_photo(self, file_storage):
        if not file_storage or not getattr(file_storage, 'filename', ''):
            return None, None
        raw = file_storage.read(MAX_PHOTO_BYTES + 1)
        if not raw:
            return None, None
        if len(raw) > MAX_PHOTO_BYTES:
            return None, 'Profile photo must be 2 MB or smaller.'
        is_png = raw.startswith(b'\x89PNG\r\n\x1a\n')
        is_jpg = raw.startswith(b'\xff\xd8\xff')
        is_webp = len(raw) >= 12 and raw[:4] == b'RIFF' and raw[8:12] == b'WEBP'
        if not (is_png or is_jpg or is_webp):
            return None, 'Profile photo must be a PNG, JPEG, or WEBP image.'
        return base64.b64encode(raw), None

    def _validate_password(self, password):
        if len(password) < 8:
            return 'Password must be at least 8 characters long.'
        if not re.search(r'[A-Z]', password):
            return 'Password must contain at least one uppercase letter.'
        if not re.search(r'[a-z]', password):
            return 'Password must contain at least one lowercase letter.'
        if not re.search(r'\d', password):
            return 'Password must contain at least one number.'
        return None

    def _signup_countries(self):
        return request.env['res.country'].sudo().search([], order='name')

    @http.route()
    def web_login(self, *args, **kw):
        # Prevent Odoo's default /odoo or /web redirect from hijacking post-login landing
        req_redirect = kw.get('redirect') or request.params.get('redirect') or ''
        if self._is_backend_redirect(req_redirect):
            kw['redirect'] = '/trips/dashboard'
            if hasattr(request, 'params'):
                request.params['redirect'] = '/trips/dashboard'

        response = super().web_login(*args, **kw)

        # Double-guarantee: if login POST redirects to /odoo or /web, send to main Discover page
        if request.httprequest.method == 'POST' and getattr(response, 'status_code', 200) in (301, 302, 303, 307):
            loc = response.headers.get('Location', '')
            path_only = loc.split('?', 1)[0].split('#', 1)[0]
            if loc.startswith(('http://', 'https://')):
                from urllib.parse import urlparse
                path_only = urlparse(loc).path
            if self._is_backend_redirect(path_only):
                response.headers['Location'] = '/trips/dashboard'

        if getattr(response, 'is_qweb', False):
            response.template = 'gt_travel.page_login'
            response.qcontext['quick_users'] = self._get_quick_users()
            response.qcontext['db'] = request.db
            if self._is_backend_redirect(response.qcontext.get('redirect')):
                response.qcontext['redirect'] = '/trips/dashboard'
        return response

    @http.route()
    def web_auth_signup(self, *args, **kw):
        token = (kw.get('token') or request.params.get('token') or '').strip()
        form_data = {}
        photo_b64 = None
        extra_vals = {}
        login = ''

        if request.httprequest.method == 'POST' and not token:
            first_name = (kw.get('first_name') or request.params.get('first_name') or '').strip()[:40]
            last_name = (kw.get('last_name') or request.params.get('last_name') or '').strip()[:40]
            login = (kw.get('login') or request.params.get('login') or '').strip().lower()[:120]
            phone = (kw.get('phone') or request.params.get('phone') or '').strip()[:30]
            city = (kw.get('city') or request.params.get('city') or '').strip()[:80]
            country_raw = (kw.get('country_id') or request.params.get('country_id') or '').strip()
            gt_bio = (kw.get('gt_bio') or request.params.get('gt_bio') or '').strip()[:1000]
            password = kw.get('password') or request.params.get('password') or ''
            confirm = kw.get('confirm_password') or request.params.get('confirm_password') or ''

            form_data = {
                'first_name': first_name,
                'last_name': last_name,
                'login': login,
                'phone': phone,
                'city': city,
                'country_id': country_raw,
                'gt_bio': gt_bio,
            }

            err = None
            country_id = False
            if not first_name:
                err = 'Please enter your first name.'
            elif not last_name:
                err = 'Please enter your last name.'
            elif not EMAIL_RE.match(login):
                err = 'Please enter a valid email address.'
            elif request.env['res.users'].sudo().search_count([('login', '=ilike', login)]):
                err = 'An account with this email already exists. Try signing in instead.'
            elif phone and not PHONE_RE.match(phone):
                err = 'Please enter a valid phone number.'

            if not err and country_raw:
                if country_raw.isdigit():
                    country = request.env['res.country'].sudo().browse(int(country_raw))
                    if country.exists():
                        country_id = country.id
                else:
                    err = 'Please select a valid country.'

            if not err and password != confirm:
                err = 'Passwords do not match.'
            if not err:
                err = self._validate_password(password)
            if not err:
                photo_b64, err = self._validate_photo(request.httprequest.files.get('photo'))

            if err:
                qcontext = self.get_auth_signup_qcontext()
                qcontext.update({
                    'error': err,
                    'form': form_data,
                    'login': login,
                    'countries': self._signup_countries(),
                })
                response = request.render('gt_travel.page_signup', qcontext)
                response.headers['X-Frame-Options'] = 'SAMEORIGIN'
                return response

            full_name = f'{first_name} {last_name}'.strip()
            kw['name'] = full_name
            kw['login'] = login
            request.params['name'] = full_name
            request.params['login'] = login

            extra_vals = {'gt_bio': gt_bio}
            if phone:
                extra_vals['phone'] = phone
            if city:
                extra_vals['city'] = city
            if country_id:
                extra_vals['country_id'] = country_id
            if photo_b64:
                extra_vals['image_1920'] = photo_b64

        response = super().web_auth_signup(*args, **kw)

        if request.httprequest.method == 'POST' and not token and login and extra_vals:
            new_user = request.env['res.users'].sudo().search([('login', '=ilike', login)], limit=1)
            if new_user:
                new_user.sudo().write(extra_vals)

        if getattr(response, 'is_qweb', False):
            response.template = 'gt_travel.page_signup'
            response.qcontext['countries'] = self._signup_countries()
            response.qcontext.setdefault('form', form_data)
        return response

    @http.route()
    def web_auth_reset_password(self, *args, **kw):
        response = super().web_auth_reset_password(*args, **kw)
        if getattr(response, 'is_qweb', False):
            response.template = 'gt_travel.page_reset_password'
        return response