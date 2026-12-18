import base64
import calendar
import datetime
import json
import math
import uuid
from collections import defaultdict
from urllib.parse import quote

from odoo import http
from odoo.exceptions import ValidationError
from odoo.http import request

MAX_IMAGE_BYTES = 2 * 1024 * 1024
ACTIVITY_CATEGORIES = [
    ('sightseeing', 'Sightseeing'),
    ('food', 'Food & Dining'),
    ('adventure', 'Adventure'),
    ('culture', 'Culture & Museums'),
    ('shopping', 'Shopping'),
    ('nightlife', 'Nightlife'),
    ('other', 'Other'),
]
EXPENSE_CATEGORIES = [
    ('transport', 'Transport'),
    ('stay', 'Stay'),
    ('activities', 'Activities'),
    ('meals', 'Meals'),
    ('other', 'Other'),
]


class GtFeaturesController(http.Controller):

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

    def _parse_float(self, value, label, default=0.0, allow_zero=True, max_val=None):
        raw = (value or '').strip()
        if not raw:
            return default
        try:
            num = float(raw)
        except ValueError as exc:
            raise ValidationError('%s must be a valid number.' % label) from exc
        if not math.isfinite(num):
            raise ValidationError('%s must be a finite number.' % label)
        if allow_zero and num < 0:
            raise ValidationError('%s cannot be negative.' % label)
        if not allow_zero and num <= 0:
            raise ValidationError('%s must be greater than zero.' % label)
        if max_val is not None and num > max_val:
            raise ValidationError('%s must be at most %s.' % (label, max_val))
        return num

    def _validate_image(self, file_storage):
        if not file_storage or not getattr(file_storage, 'filename', ''):
            return None, None
        raw = file_storage.read(MAX_IMAGE_BYTES + 1)
        if not raw:
            return None, None
        if len(raw) > MAX_IMAGE_BYTES:
            return None, 'Image must be 2 MB or smaller.'
        is_png = raw.startswith(b'\x89PNG\r\n\x1a\n')
        is_jpg = raw.startswith(b'\xff\xd8\xff')
        is_webp = len(raw) >= 12 and raw[:4] == b'RIFF' and raw[8:12] == b'WEBP'
        if not (is_png or is_jpg or is_webp):
            return None, 'Image must be a valid PNG, JPEG, or WEBP file.'
        return base64.b64encode(raw), None

    # --- Screen 5: Drag-and-drop stop reorder (Odoo 19 type='jsonrpc') ---
    @http.route('/api/trips/<int:trip_id>/stops/reorder', type='jsonrpc', auth='user', methods=['POST'])
    def reorder_stops(self, trip_id, stop_ids=None, **kwargs):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return {'ok': False, 'error': 'Trip not found or access denied.'}
        if not isinstance(stop_ids, list) or not stop_ids:
            return {'ok': False, 'error': 'Invalid stop order payload.'}
        try:
            clean_ids = [int(x) for x in stop_ids]
        except (TypeError, ValueError):
            return {'ok': False, 'error': 'Stop IDs must be integers.'}

        Stop = request.env['gt.stop'].sudo()
        trip_stops = Stop.search([('trip_id', '=', trip.id)])
        valid_ids = set(trip_stops.ids)
        ordered = [sid for sid in clean_ids if sid in valid_ids]
        if len(ordered) != len(valid_ids):
            return {'ok': False, 'error': 'Stop list mismatch.'}

        for idx, sid in enumerate(ordered):
            Stop.browse(sid).write({'sequence': (idx + 1) * 10})
        return {'ok': True, 'order': ordered}

    # --- Screen 5: Add / remove scheduled activities inside a stop ---
    @http.route('/trips/<int:trip_id>/items/add', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def item_add(self, trip_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        try:
            try:
                stop_id = int(post.get('stop_id') or 0)
                activity_id = int(post.get('activity_id') or 0)
            except ValueError as exc:
                raise ValidationError('Invalid stop or activity selection.') from exc

            stop = request.env['gt.stop'].sudo().search([
                ('id', '=', stop_id),
                ('trip_id', '=', trip.id),
            ], limit=1)
            if not stop:
                raise ValidationError('Selected stop was not found in this trip.')
            activity = request.env['gt.activity'].sudo().browse(activity_id)
            if not activity.exists():
                raise ValidationError('Selected activity was not found.')

            scheduled_date = self._parse_date(post.get('scheduled_date'), 'Activity date')
            if scheduled_date < stop.date_start or scheduled_date > stop.date_end:
                raise ValidationError(
                    'Activity date must stay within %s to %s.' % (stop.date_start, stop.date_end)
                )
            start_time = self._parse_float(post.get('start_time'), 'Start time', default=9.0, allow_zero=True, max_val=23.99)
            duration = self._parse_float(post.get('duration_hours'), 'Duration', default=activity.duration_hours or 2.0, allow_zero=False, max_val=24.0)
            cost = self._parse_float(post.get('cost'), 'Cost', default=activity.base_cost or 0.0, allow_zero=True)
            notes = (post.get('notes') or '').strip()[:300]

            next_seq = (max(stop.item_ids.mapped('sequence')) + 10) if stop.item_ids else 10
            item = request.env['gt.itinerary.item'].sudo().create({
                'stop_id': stop.id,
                'activity_id': activity.id,
                'currency_id': trip.currency_id.id,
                'scheduled_date': scheduled_date,
                'start_time': start_time,
                'duration_hours': duration,
                'cost': cost,
                'sequence': next_seq,
                'notes': notes,
            })
            if cost > 0:
                request.env['gt.expense'].sudo().create({
                    'trip_id': trip.id,
                    'stop_id': stop.id,
                    'itinerary_item_id': item.id,
                    'category': 'activities',
                    'label': '%s (%s)' % (activity.name, stop.city_id.name),
                    'currency_id': trip.currency_id.id,
                    'amount': cost,
                    'expense_date': scheduled_date,
                    'is_estimated': True,
                })
            return request.redirect('/trips/%d?ok=%s' % (trip.id, quote('Activity scheduled.')))
        except ValidationError as exc:
            return request.redirect('/trips/%d?err=%s' % (trip.id, quote(str(exc))))

    @http.route('/trips/<int:trip_id>/items/<int:item_id>/delete', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def item_delete(self, trip_id, item_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        item = request.env['gt.itinerary.item'].sudo().search([
            ('id', '=', item_id),
            ('trip_id', '=', trip.id),
        ], limit=1)
        if item:
            item.unlink()
        return request.redirect('/trips/%d?ok=%s' % (trip.id, quote('Activity removed.')))

    # --- Screen 8: Activity Search & Custom Creation ---
    @http.route('/explore/activities', type='http', auth='user', website=True)
    def explore_activities(self, **kwargs):
        q = (kwargs.get('q') or '').strip()[:80]
        category = (kwargs.get('category') or '').strip()
        allowed_cats = {k for k, _ in ACTIVITY_CATEGORIES}
        if category not in allowed_cats:
            category = ''

        def _opt_int(val):
            try:
                return int(val) if val else 0
            except ValueError:
                return 0

        city_id = _opt_int(kwargs.get('city_id'))
        max_cost_raw = (kwargs.get('max_cost') or '').strip()
        max_dur_raw = (kwargs.get('max_duration') or '').strip()

        domain = []
        if q:
            domain.append(('name', 'ilike', q))
        if category:
            domain.append(('category', '=', category))
        if city_id:
            domain.append(('city_id', '=', city_id))
        if max_cost_raw:
            try:
                mc = float(max_cost_raw)
                if math.isfinite(mc) and mc >= 0:
                    domain.append(('base_cost', '<=', mc))
            except ValueError:
                pass
        if max_dur_raw:
            try:
                md = float(max_dur_raw)
                if math.isfinite(md) and md > 0:
                    domain.append(('duration_hours', '<=', md))
            except ValueError:
                pass

        activities = request.env['gt.activity'].sudo().search(domain, order='city_id, name', limit=60)
        cities = request.env['gt.city'].sudo().search([], order='popularity_score desc, name', limit=100)
        currencies = request.env['res.currency'].sudo().with_context(active_test=False).search([('name', 'in', ['INR', 'USD', 'EUR', 'GBP', 'JPY'])], order='name')
        if not currencies:
            currencies = request.env.company.currency_id

        return request.render('gt_travel.page_explore_activities', {
            'nav_active': 'activities',
            'activities': activities,
            'cities': cities,
            'currencies': currencies,
            'categories': ACTIVITY_CATEGORIES,
            'query': q,
            'active_category': category,
            'city_id': city_id,
            'max_cost': max_cost_raw,
            'max_duration': max_dur_raw,
            'default_currency_id': request.env.company.currency_id.id,
            'error': (kwargs.get('err') or '').strip()[:200],
            'notice': (kwargs.get('ok') or '').strip()[:200],
        })

    @http.route('/explore/activities/new', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def activity_create(self, **post):
        try:
            name = (post.get('name') or '').strip()[:120]
            if not name:
                raise ValidationError('Activity name is required.')
            try:
                city_id = int(post.get('city_id') or 0)
            except ValueError as exc:
                raise ValidationError('Please select a valid city.') from exc
            city = request.env['gt.city'].sudo().browse(city_id)
            if not city.exists():
                raise ValidationError('Selected city was not found.')

            category = (post.get('category') or 'sightseeing').strip()
            if category not in {k for k, _ in ACTIVITY_CATEGORIES}:
                category = 'other'
            duration = self._parse_float(post.get('duration_hours'), 'Duration', default=2.0, allow_zero=False, max_val=24.0)
            base_cost = self._parse_float(post.get('base_cost'), 'Base cost', default=0.0, allow_zero=True)
            desc = (post.get('description') or '').strip()[:500]
            cur_id = int(post.get('currency_id') or request.env.company.currency_id.id) if (post.get('currency_id') or '').isdigit() else request.env.company.currency_id.id
            cur = request.env['res.currency'].sudo().with_context(active_test=False).browse(cur_id)
            if not cur.exists():
                cur = request.env.company.currency_id

            request.env['gt.activity'].sudo().create({
                'name': name,
                'city_id': city.id,
                'category': category,
                'duration_hours': duration,
                'currency_id': cur.id,
                'base_cost': base_cost,
                'description': desc,
                'is_custom': True,
            })
            return request.redirect('/explore/activities?city_id=%d&ok=%s' % (city.id, quote('Activity added.')))
        except ValidationError as exc:
            return request.redirect('/explore/activities?err=%s' % quote(str(exc)))

    # --- Screen 9: Budget & Cost Breakdown (Chart.js offline bundle) ---
    @http.route('/trips/<int:trip_id>/budget', type='http', auth='user', website=True)
    def trip_budget(self, trip_id, **kwargs):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()

        cat_labels = dict(EXPENSE_CATEGORIES)
        cat_totals = {k: 0.0 for k, _ in EXPENSE_CATEGORIES}
        daily_totals = defaultdict(float)

        for exp in trip.expense_ids:
            cat_totals[exp.category] = cat_totals.get(exp.category, 0.0) + exp.amount_trip_currency
            day_key = str(exp.expense_date or trip.date_start)
            daily_totals[day_key] += exp.amount_trip_currency

        sorted_days = sorted(daily_totals.items())
        daily_limit = (trip.budget_limit / trip.duration_days) if (trip.budget_limit and trip.duration_days) else 0.0
        overbudget_days = [
            {'date': d, 'amount': round(a, 2)}
            for d, a in sorted_days
            if daily_limit and a > daily_limit
        ]
        remaining = (trip.budget_limit - trip.total_cost) if trip.budget_limit else 0.0
        symbol = trip.currency_id.symbol or trip.currency_id.name

        chart_payload = {
            'currency': symbol,
            'categories': {
                'labels': [cat_labels[k] for k, _ in EXPENSE_CATEGORIES],
                'values': [round(cat_totals[k], 2) for k, _ in EXPENSE_CATEGORIES],
            },
            'daily': {
                'labels': [d for d, _ in sorted_days],
                'values': [round(a, 2) for _, a in sorted_days],
                'limit': round(daily_limit, 2) if daily_limit else 0,
            },
        }

        return request.render('gt_travel.page_trip_budget', {
            'nav_active': 'trips',
            'trip_tab': 'budget',
            'trip': trip,
            'symbol': symbol,
            'remaining': remaining,
            'daily_limit': daily_limit,
            'overbudget_days': overbudget_days,
            'cat_rows': [
                {'key': k, 'label': cat_labels[k], 'amount': cat_totals[k]}
                for k, _ in EXPENSE_CATEGORIES
            ],
            'expense_categories': EXPENSE_CATEGORIES,
            'chart_payload_json': json.dumps(chart_payload),
            'error': (kwargs.get('err') or '').strip()[:200],
            'notice': (kwargs.get('ok') or '').strip()[:200],
        })

    @http.route('/trips/<int:trip_id>/expenses/add', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def expense_add(self, trip_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        try:
            label = (post.get('label') or '').strip()[:120]
            if not label:
                raise ValidationError('Expense label is required.')
            cat = (post.get('category') or 'other').strip()
            if cat not in {k for k, _ in EXPENSE_CATEGORIES}:
                cat = 'other'
            amount = self._parse_float(post.get('amount'), 'Amount', allow_zero=False)
            exp_date = self._parse_date(post.get('expense_date') or str(trip.date_start), 'Expense date')
            request.env['gt.expense'].sudo().create({
                'trip_id': trip.id,
                'category': cat,
                'label': label,
                'currency_id': trip.currency_id.id,
                'amount': amount,
                'expense_date': exp_date,
                'is_estimated': False,
            })
            return request.redirect('/trips/%d/budget?ok=%s' % (trip.id, quote('Expense logged.')))
        except ValidationError as exc:
            return request.redirect('/trips/%d/budget?err=%s' % (trip.id, quote(str(exc))))

    # --- Screen 10: Calendar & Day-Wise Timeline ---
    @http.route('/trips/<int:trip_id>/calendar', type='http', auth='user', website=True)
    def trip_calendar(self, trip_id, month=None, **kwargs):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()

        target_year, target_month = trip.date_start.year, trip.date_start.month
        if month and len(month) == 7 and month[4] == '-':
            try:
                y, m = int(month[:4]), int(month[5:7])
                if 1 <= m <= 12 and 2000 <= y <= 2100:
                    target_year, target_month = y, m
            except ValueError:
                pass

        cal = calendar.Calendar(firstweekday=6)
        month_weeks = cal.monthdatescalendar(target_year, target_month)
        month_label = datetime.date(target_year, target_month, 1).strftime('%B %Y')

        prev_y, prev_m = (target_year - 1, 12) if target_month == 1 else (target_year, target_month - 1)
        next_y, next_m = (target_year + 1, 1) if target_month == 12 else (target_year, target_month + 1)

        items_by_date = defaultdict(list)
        for stop in trip.stop_ids:
            for item in stop.item_ids:
                items_by_date[item.scheduled_date].append(item)

        weeks_data = []
        for week in month_weeks:
            cells = []
            for d in week:
                day_stops = [s for s in trip.stop_ids if s.date_start <= d <= s.date_end]
                day_items = sorted(items_by_date.get(d, []), key=lambda x: (x.start_time, x.sequence))
                cells.append({
                    'date': d,
                    'day': d.day,
                    'in_month': d.month == target_month,
                    'in_trip': trip.date_start <= d <= trip.date_end,
                    'stops': day_stops,
                    'items': day_items,
                })
            weeks_data.append(cells)

        timeline_days = []
        cur = trip.date_start
        max_days = min(trip.duration_days, 60)
        for _ in range(max_days):
            day_stops = [s for s in trip.stop_ids if s.date_start <= cur <= s.date_end]
            day_items = sorted(items_by_date.get(cur, []), key=lambda x: (x.start_time, x.sequence))
            timeline_days.append({
                'date': cur,
                'weekday': cur.strftime('%a'),
                'stops': day_stops,
                'items': day_items,
            })
            cur += datetime.timedelta(days=1)

        return request.render('gt_travel.page_trip_calendar', {
            'nav_active': 'trips',
            'trip_tab': 'calendar',
            'trip': trip,
            'month_label': month_label,
            'prev_month': '%04d-%02d' % (prev_y, prev_m),
            'next_month': '%04d-%02d' % (next_y, next_m),
            'weeks_data': weeks_data,
            'timeline_days': timeline_days,
        })

    # --- Screen 11: Public Sharing & Deep-Copy Cloning ---
    @http.route('/trips/<int:trip_id>/share/toggle', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def share_toggle(self, trip_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        new_state = not trip.is_public
        trip.write({'is_public': new_state})
        msg = 'Public sharing enabled.' if new_state else 'Public sharing disabled.'
        return request.redirect('/trips/%d?ok=%s' % (trip.id, quote(msg)))

    @http.route('/trips/shared/<string:token>', type='http', auth='public', methods=['GET'], website=True)
    def shared_trip_view(self, token, **kwargs):
        trip = request.env['gt.trip'].sudo().search([
            ('share_token', '=', token),
            ('is_public', '=', True),
        ], limit=1)
        if not trip:
            return request.not_found()

        # Pass only sanitized public fields (no owner email, login, or private notes)
        stops_safe = []
        for s in trip.stop_ids:
            stops_safe.append({
                'city': s.city_id.name,
                'country': s.city_id.country_id.name,
                'date_start': s.date_start,
                'date_end': s.date_end,
                'items': [
                    {
                        'name': it.activity_id.name,
                        'category': it.activity_id.category,
                        'date': it.scheduled_date,
                        'duration_hours': it.duration_hours,
                    }
                    for it in s.item_ids
                ],
            })

        return request.render('gt_travel.page_trip_shared', {
            'trip_name': trip.name,
            'date_start': trip.date_start,
            'date_end': trip.date_end,
            'duration_days': trip.duration_days,
            'stop_count': trip.stop_count,
            'planning_style': trip.planning_style,
            'description': trip.description,
            'total_cost': trip.total_cost,
            'symbol': trip.currency_id.symbol or trip.currency_id.name,
            'token': token,
            'stops_safe': stops_safe,
            'is_logged_in': not request.env.user._is_public(),
            'share_url': request.httprequest.url,
        })

    @http.route('/trips/shared/<string:token>/copy', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def shared_trip_copy(self, token, **post):
        src = request.env['gt.trip'].sudo().search([
            ('share_token', '=', token),
            ('is_public', '=', True),
        ], limit=1)
        if not src:
            return request.not_found()

        new_trip = request.env['gt.trip'].sudo().create({
            'name': '%s (Copy)' % src.name[:110],
            'owner_id': request.env.user.id,
            'currency_id': src.currency_id.id,
            'date_start': src.date_start,
            'date_end': src.date_end,
            'description': src.description,
            'budget_limit': src.budget_limit,
            'planning_style': src.planning_style,
            'state': 'draft',
            'is_public': False,
            'share_token': uuid.uuid4().hex,
            'cloned_from_id': src.id,
        })

        stop_map = {}
        item_map = {}
        for stop in src.stop_ids:
            new_stop = request.env['gt.stop'].sudo().create({
                'trip_id': new_trip.id,
                'city_id': stop.city_id.id,
                'sequence': stop.sequence,
                'date_start': stop.date_start,
                'date_end': stop.date_end,
                'stay_cost': stop.stay_cost,
                'transport_cost': stop.transport_cost,
                'meal_budget': stop.meal_budget,
            })
            stop_map[stop.id] = new_stop.id
            for item in stop.item_ids:
                new_item = request.env['gt.itinerary.item'].sudo().create({
                    'stop_id': new_stop.id,
                    'activity_id': item.activity_id.id,
                    'currency_id': item.currency_id.id,
                    'scheduled_date': item.scheduled_date,
                    'start_time': item.start_time,
                    'duration_hours': item.duration_hours,
                    'cost': item.cost,
                    'sequence': item.sequence,
                })
                item_map[item.id] = new_item.id

        for exp in src.expense_ids:
            request.env['gt.expense'].sudo().create({
                'trip_id': new_trip.id,
                'stop_id': stop_map.get(exp.stop_id.id) if exp.stop_id else False,
                'itinerary_item_id': item_map.get(exp.itinerary_item_id.id) if exp.itinerary_item_id else False,
                'category': exp.category,
                'label': exp.label,
                'currency_id': exp.currency_id.id,
                'amount': exp.amount,
                'expense_date': exp.expense_date,
                'is_estimated': exp.is_estimated,
            })

        return request.redirect('/trips/%d?ok=%s' % (new_trip.id, quote('Trip copied to your account.')))

    # --- Screen 12: User Profile & Saved Cities ---
    @http.route('/my/profile', type='http', auth='user', methods=['GET', 'POST'], website=True, csrf=True)
    def my_profile(self, **post):
        user = request.env.user
        langs = request.env['res.lang'].sudo().search([('active', '=', True)], order='name')
        currencies = request.env['res.currency'].sudo().with_context(active_test=False).search(
            [('name', 'in', ['INR', 'USD', 'EUR', 'GBP', 'JPY'])], order='name'
        )
        all_cities = request.env['gt.city'].sudo().search([], order='popularity_score desc, name', limit=100)
        error = ''
        notice = (post.get('ok') or '').strip()[:150]

        if request.httprequest.method == 'POST':
            try:
                name = (post.get('name') or '').strip()[:80]
                email = (post.get('email') or '').strip()[:120]
                if not name:
                    raise ValidationError('Name cannot be empty.')
                if not email or '@' not in email:
                    raise ValidationError('Please enter a valid email address.')

                dup = request.env['res.users'].sudo().search([
                    ('email', '=', email),
                    ('id', '!=', user.id),
                ], limit=1)
                if dup:
                    raise ValidationError('That email address is already used by another account.')

                vals = {'name': name, 'email': email}
                lang_code = (post.get('lang') or '').strip()
                if lang_code and request.env['res.lang'].sudo().search([('code', '=', lang_code), ('active', '=', True)], limit=1):
                    vals['lang'] = lang_code

                cur_raw = (post.get('preferred_currency_id') or '').strip()
                if cur_raw.isdigit():
                    cur = request.env['res.currency'].sudo().with_context(active_test=False).browse(int(cur_raw))
                    if cur.exists():
                        vals['preferred_currency_id'] = cur.id

                avatar_b64, img_err = self._validate_image(request.httprequest.files.get('avatar'))
                if img_err:
                    raise ValidationError(img_err)
                if avatar_b64:
                    vals['image_1920'] = avatar_b64

                user.sudo().write(vals)
                notice = 'Profile updated.'
            except ValidationError as exc:
                error = str(exc)

        return request.render('gt_travel.page_profile', {
            'nav_active': 'profile',
            'user_rec': user,
            'langs': langs,
            'currencies': currencies,
            'all_cities': all_cities,
            'saved_cities': user.saved_city_ids,
            'is_admin': user.has_group('gt_travel.group_gt_admin'),
            'error': error,
            'notice': notice,
        })

    @http.route('/cities/<int:city_id>/save', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def toggle_save_city(self, city_id, **post):
        city = request.env['gt.city'].sudo().browse(city_id)
        if not city.exists():
            return request.not_found()
        user = request.env.user.sudo()
        if city.id in user.saved_city_ids.ids:
            user.write({'saved_city_ids': [(3, city.id)]})
            msg = '%s removed from saved cities.' % city.name
        else:
            user.write({'saved_city_ids': [(4, city.id)]})
            msg = '%s saved to your profile.' % city.name
        back = '/explore/cities' if post.get('next') == 'cities' else '/my/profile'
        return request.redirect('%s?ok=%s' % (back, quote(msg)))

    @http.route('/my/profile/deactivate', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def deactivate_account(self, **post):
        user = request.env.user
        if user.id in (1, 2) or user.has_group('gt_travel.group_gt_admin'):
            return request.redirect('/my/profile?ok=%s' % quote('Admin account cannot be deactivated here.'))
        if (post.get('confirm_text') or '').strip() != 'DEACTIVATE':
            return request.redirect('/my/profile?ok=%s' % quote('Type DEACTIVATE exactly to confirm.'))
        user.sudo().write({'active': False})
        request.session.logout(keep_db=True)
        return request.redirect('/web/login')