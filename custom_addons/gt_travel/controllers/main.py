import base64
import datetime
import logging
import math
from urllib.parse import quote
from odoo import http, fields
from odoo.exceptions import ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)
MAX_IMAGE_BYTES = 2 * 1024 * 1024


class GtTravelController(http.Controller):

    def _get_owned_trip(self, trip_id):
        trip = request.env['gt.trip'].sudo().browse(trip_id)
        if not trip.exists():
            return None
        user = request.env.user
        if trip.owner_id.id != user.id and not user.has_group('gt_travel.group_gt_admin'):
            return None
        return trip

    def _parse_date(self, value, label):
        raw = (value or '').strip()
        if not raw:
            raise ValidationError('%s is required.' % label)
        try:
            return datetime.date.fromisoformat(raw)
        except ValueError as exc:
            raise ValidationError('%s must be a valid YYYY-MM-DD date.' % label) from exc

    def _parse_amount(self, value, label, default=0.0):
        raw = (value or '').strip()
        if not raw:
            return default
        try:
            num = float(raw)
        except ValueError as exc:
            raise ValidationError('%s must be a valid number.' % label) from exc
        if not math.isfinite(num) or num < 0:
            raise ValidationError('%s cannot be negative or invalid.' % label)
        return num

    def _validate_cover_image(self, file_storage):
        if not file_storage or not getattr(file_storage, 'filename', ''):
            return None, None
        raw = file_storage.read(MAX_IMAGE_BYTES + 1)
        if not raw:
            return None, None
        if len(raw) > MAX_IMAGE_BYTES:
            return None, 'Cover image must be 2 MB or smaller.'
        is_png = raw.startswith(b'\x89PNG\r\n\x1a\n')
        is_jpg = raw.startswith(b'\xff\xd8\xff')
        is_webp = len(raw) >= 12 and raw[:4] == b'RIFF' and raw[8:12] == b'WEBP'
        if not (is_png or is_jpg or is_webp):
            return None, 'Cover image must be a valid PNG, JPEG, or WEBP file.'
        return base64.b64encode(raw), None

    def _get_currencies(self):
        Currency = request.env['res.currency'].sudo().with_context(active_test=False)
        preferred = Currency.search([('name', 'in', ['INR', 'USD', 'EUR', 'GBP', 'JPY'])])
        active = Currency.search([('active', '=', True)])
        return (preferred | active).sorted(key=lambda c: c.name)

    @http.route('/trips/dashboard', type='http', auth='user', website=True)
    def dashboard(self, **kwargs):
        Trip = request.env['gt.trip']
        City = request.env['gt.city'].sudo()
        FxRate = request.env['gt.fx.rate']

        trips = Trip.search([('owner_id', '=', request.env.user.id)], order='date_start desc, id desc')
        upcoming_count = len(trips.filtered(lambda t: t.state in ('draft', 'upcoming')))
        total_budget = sum(trips.mapped('budget_limit'))
        cities = City.search([], order='popularity_score desc, name', limit=6)

        company_cur = request.env.company.currency_id.name or 'INR'
        fx_base = 'USD' if company_cur != 'USD' else 'EUR'
        fx_quote = company_cur if company_cur != 'USD' else 'INR'
        fx_rate, fx_date, fx_status = FxRate.get_rate(fx_base, fx_quote)

        return request.render('gt_travel.page_dashboard', {
            'nav_active': 'dashboard',
            'user_name': request.env.user.name,
            'trip_count': len(trips),
            'upcoming_count': upcoming_count,
            'total_budget': total_budget,
            'company_currency': request.env.company.currency_id,
            'recent_trips': trips[:4],
            'cities': cities,
            'fx_base': fx_base,
            'fx_quote': fx_quote,
            'fx_rate': fx_rate,
            'fx_date': fx_date,
            'fx_status': fx_status,
            'sync_msg': (kwargs.get('sync_msg') or '').strip()[:120],
        })

    @http.route('/trips', type='http', auth='user', website=True)
    def trip_list(self, status='all', **kwargs):
        domain = [('owner_id', '=', request.env.user.id)]
        allowed = ('draft', 'upcoming', 'ongoing', 'completed')
        active_status = status if status in allowed else 'all'
        if active_status != 'all':
            domain.append(('state', '=', active_status))
        trips = request.env['gt.trip'].search(domain, order='date_start desc, id desc')
        return request.render('gt_travel.page_trip_list', {
            'nav_active': 'trips',
            'trips': trips,
            'active_status': active_status,
        })

    @http.route('/trips/new', type='http', auth='user', methods=['GET', 'POST'], website=True, csrf=True)
    def trip_new(self, **post):
        currencies = self._get_currencies()
        values = {
            'nav_active': 'new',
            'currencies': currencies,
            'error': '',
            'form': post,
            'default_currency_id': request.env.company.currency_id.id,
        }
        if request.httprequest.method == 'GET':
            return request.render('gt_travel.page_trip_new', values)

        try:
            name = (post.get('name') or '').strip()[:120]
            if not name:
                raise ValidationError('Trip name is required.')
            date_start = self._parse_date(post.get('date_start'), 'Start date')
            date_end = self._parse_date(post.get('date_end'), 'End date')
            if date_end < date_start:
                raise ValidationError('End date must be on or after the start date.')
            budget_limit = self._parse_amount(post.get('budget_limit'), 'Budget limit', default=0.0)
            style = post.get('planning_style') or 'balanced'
            if style not in ('relaxed', 'balanced', 'packed'):
                style = 'balanced'
            description = (post.get('description') or '').strip()[:2000]

            try:
                currency_id = int(post.get('currency_id') or request.env.company.currency_id.id)
            except ValueError as exc:
                raise ValidationError('Invalid currency selected.') from exc
            currency = request.env['res.currency'].sudo().with_context(active_test=False).browse(currency_id)
            if not currency.exists():
                raise ValidationError('Selected currency was not found.')

            cover_file = request.httprequest.files.get('cover_image')
            cover_b64, img_err = self._validate_cover_image(cover_file)
            if img_err:
                raise ValidationError(img_err)

            create_vals = {
                'name': name,
                'owner_id': request.env.user.id,
                'currency_id': currency.id,
                'date_start': date_start,
                'date_end': date_end,
                'budget_limit': budget_limit,
                'planning_style': style,
                'description': description,
                'state': 'upcoming' if date_start >= datetime.date.today() else 'draft',
            }
            if cover_b64:
                create_vals['cover_image'] = cover_b64

            trip = request.env['gt.trip'].create(create_vals)
            return request.redirect('/trips/%d' % trip.id)
        except ValidationError as exc:
            values['error'] = str(exc)
            return request.render('gt_travel.page_trip_new', values)

    @http.route('/trips/<int:trip_id>', type='http', auth='user', website=True)
    def trip_detail(self, trip_id, **kwargs):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        cities = request.env['gt.city'].sudo().search([], order='popularity_score desc, name', limit=100)
        preselect_city = 0
        try:
            preselect_city = int(kwargs.get('add_city') or 0)
        except ValueError:
            preselect_city = 0
        budget_pct = 0
        if trip.budget_limit and trip.budget_limit > 0:
            budget_pct = min(100, int((trip.total_cost * 100.0) / trip.budget_limit))
        return request.render('gt_travel.page_trip_detail', {
            'nav_active': 'trips',
            'trip': trip,
            'cities': cities,
            'preselect_city': preselect_city,
            'budget_pct': budget_pct,
            'error': (kwargs.get('err') or '').strip()[:200],
            'notice': (kwargs.get('ok') or '').strip()[:200],
        })

    @http.route('/trips/<int:trip_id>/delete', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def trip_delete(self, trip_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        trip.unlink()
        return request.redirect('/trips')

    @http.route('/trips/<int:trip_id>/stops/add', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def stop_add(self, trip_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        try:
            try:
                city_id = int(post.get('city_id') or 0)
            except ValueError as exc:
                raise ValidationError('Please select a valid city.') from exc
            city = request.env['gt.city'].sudo().browse(city_id)
            if not city.exists():
                raise ValidationError('Selected city was not found.')
            date_start = self._parse_date(post.get('date_start'), 'Stop start date')
            date_end = self._parse_date(post.get('date_end'), 'Stop end date')
            if date_end < date_start:
                raise ValidationError('Stop end date must be on or after start date.')
            if date_start < trip.date_start or date_end > trip.date_end:
                raise ValidationError(
                    'Stop dates must stay inside %s to %s.' % (trip.date_start, trip.date_end)
                )
            stay_cost = self._parse_amount(post.get('stay_cost'), 'Stay cost', default=0.0)
            transport_cost = self._parse_amount(post.get('transport_cost'), 'Transport cost', default=0.0)
            meal_budget = self._parse_amount(post.get('meal_budget'), 'Meal budget', default=0.0)
            notes = (post.get('notes') or '').strip()[:500]

            next_seq = (max(trip.stop_ids.mapped('sequence')) + 10) if trip.stop_ids else 10
            stop = request.env['gt.stop'].create({
                'trip_id': trip.id,
                'city_id': city.id,
                'sequence': next_seq,
                'date_start': date_start,
                'date_end': date_end,
                'stay_cost': stay_cost,
                'transport_cost': transport_cost,
                'meal_budget': meal_budget,
                'notes': notes,
            })

            Expense = request.env['gt.expense']
            for cat, label_prefix, amt in (
                ('stay', 'Stay in %s' % city.name, stay_cost),
                ('transport', 'Transport to %s' % city.name, transport_cost),
                ('meals', 'Meals in %s' % city.name, meal_budget),
            ):
                if amt > 0:
                    Expense.create({
                        'trip_id': trip.id,
                        'stop_id': stop.id,
                        'category': cat,
                        'label': label_prefix,
                        'currency_id': trip.currency_id.id,
                        'amount': amt,
                        'expense_date': date_start,
                        'is_estimated': True,
                    })

            city.sudo().write({'popularity_score': city.popularity_score + 1})
            return request.redirect('/trips/%d?ok=%s' % (trip.id, quote('Stop added.')))
        except ValidationError as exc:
            return request.redirect('/trips/%d?err=%s' % (trip.id, quote(str(exc))))

    @http.route('/trips/<int:trip_id>/stops/<int:stop_id>/delete', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def stop_delete(self, trip_id, stop_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        stop = request.env['gt.stop'].search([('id', '=', stop_id), ('trip_id', '=', trip.id)], limit=1)
        if stop:
            request.env['gt.expense'].search([('stop_id', '=', stop.id)]).unlink()
            stop.unlink()
        return request.redirect('/trips/%d?ok=%s' % (trip.id, quote('Stop removed.')))

    @http.route('/explore/cities', type='http', auth='user', website=True)
    def explore_cities(self, **kwargs):
        q = (kwargs.get('q') or '').strip()[:80]
        raw_country = (kwargs.get('country_id') or '').strip()
        country_id = 0
        try:
            country_id = int(raw_country) if raw_country else 0
        except ValueError:
            country_id = 0

        City = request.env['gt.city'].sudo()
        if q:
            cities, sync_status = City.sync_city_from_query(q, limit=4)
            if country_id:
                cities = cities.filtered(lambda c: c.country_id.id == country_id)
        else:
            domain = [('country_id', '=', country_id)] if country_id else []
            cities = City.search(domain, order='popularity_score desc, name', limit=30)
            sync_status = 'cache' if cities else 'empty'

        countries = request.env['res.country'].sudo().search([], order='name')
        my_trips = request.env['gt.trip'].search([('owner_id', '=', request.env.user.id)], order='date_start desc', limit=10)
        return request.render('gt_travel.page_explore_cities', {
            'nav_active': 'cities',
            'cities': cities,
            'countries': countries,
            'my_trips': my_trips,
            'query': q,
            'country_id': country_id,
            'sync_status': sync_status,
            'sync_msg': (kwargs.get('sync_msg') or '').strip()[:120],
        })

    @http.route('/explore/cities/sync', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def sync_starter(self, **post):
        city_res = request.env['gt.city'].sudo().action_sync_starter_cities()
        fx_res = request.env['gt.fx.rate'].sudo()._cron_sync_fx_rates()
        live_cities = sum(1 for v in city_res.values() if v == 'live')
        live_fx = sum(1 for v in fx_res.values() if v.get('status') in ('live', 'cache_today'))
        msg = 'Sync complete: %d cities refreshed live, %d FX pairs ready.' % (live_cities, live_fx)
        back = '/explore/cities' if post.get('next') == 'cities' else '/trips/dashboard'
        return request.redirect('%s?sync_msg=%s' % (back, quote(msg)))
