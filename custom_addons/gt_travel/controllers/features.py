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

from .itinerary_data import ALL_PLACES, INDIA_PLACES, PLACE_BY_SLUG, WORLD_PLACES, match_place_slug, pick_place_image

COMMUNITY_SEED_POSTS = [
    {
        'author_display': 'Aarav Mehta',
        'destination': 'Jaipur & Udaipur',
        'region_scope': 'india',
        'place_slug': 'rajasthan',
        'post_type': 'route',
        'rating': 5,
        'budget_note': '₹46,500 for 6 days',
        'helpful_count': 24,
        'title': 'Beat the Amber Fort crowd by starting at 7:30 AM',
        'body': 'We followed the 3-section Jaipur–Jodhpur–Udaipur auto-itinerary and loved every stop. Reaching Amber Fort right at opening saved us two hours of heat, and the Lake Pichola sunset boat on day 5 was unforgettable. Keep ₹1,500 aside for rooftop dinners near Lal Ghat.',
    },
    {
        'author_display': 'Meera Nair',
        'destination': 'Munnar & Alleppey',
        'region_scope': 'india',
        'place_slug': 'kerala',
        'post_type': 'trip',
        'rating': 5,
        'budget_note': '₹38,200 for 5 days',
        'helpful_count': 19,
        'title': 'Morning tea estate trails + quiet Alleppey canal canoe',
        'body': 'Fort Kochi art cafes set the pace before climbing to Munnar. Our favorite part was swapping an extra crowded viewpoint for the smaller village canoe ride off Vembanad Lake at dusk. The Karimeen lunch onboard the houseboat alone made the trip.',
    },
    {
        'author_display': 'Rohan Kulkarni',
        'destination': 'Leh & Ladakh',
        'region_scope': 'india',
        'place_slug': 'ladakh',
        'post_type': 'budget',
        'rating': 5,
        'budget_note': '₹54,800 for 7 days',
        'helpful_count': 31,
        'title': 'Do not skip the full acclimatization day in Leh',
        'body': 'Giving Day 1 and Day 2 strictly to rest, hydration, and slow walks around Shanti Stupa kept everyone energized over Khardung La. Shared SUV costs split evenly across our group made Nubra Valley eco-camps very reasonable.',
    },
    {
        'author_display': 'Elena Vance',
        'destination': 'Kansai, Japan',
        'region_scope': 'world',
        'place_slug': 'kansai',
        'post_type': 'activity',
        'rating': 5,
        'budget_note': '₹1,55,000 for 7 days',
        'helpful_count': 42,
        'title': 'Dawn walk through Higashiyama before a Gion tea ritual',
        'body': 'Entering the cobblestone lanes behind Kiyomizu-dera just after sunrise felt completely calm. Local JR trains between Kyoto, Nara, and Osaka are effortless—save your dining budget for Kuromon Market skewers and small neighborhood ramen counters.',
    },
    {
        'author_display': 'Sofia Morales',
        'destination': 'Oaxaca, Mexico',
        'region_scope': 'world',
        'place_slug': 'oaxaca',
        'post_type': 'trip',
        'rating': 5,
        'budget_note': '₹1,08,000 for 6 days',
        'helpful_count': 27,
        'title': 'Sierra Norte cloud forest cabins are worth the detour',
        'body': 'After two vibrant days touring Benito Juárez market and Monte Albán, spending the final leg inside Cuajimoloyas pine forests completely refreshed the trip. Pack a warm layer even in spring—the mountain air cools fast after sunset.',
    },
    {
        'author_display': 'Daniel Lindqvist',
        'destination': 'Lisbon Coast',
        'region_scope': 'world',
        'place_slug': 'lisbon',
        'post_type': 'route',
        'rating': 4,
        'budget_note': '₹1,32,000 for 6 days',
        'helpful_count': 16,
        'title': 'Pair Sintra palaces with the coastal bike loop in Cascais',
        'body': 'Take the earliest commuter train from Rossio to beat tour buses at Pena Palace, then decompress the next day cycling flat coastal paths near Boca do Inferno. Pastel de nata at a quiet neighborhood padaria beats the long queues every time.',
    },
]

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

        my_trips = request.env['gt.trip'].search([('owner_id', '=', request.env.user.id)], order='date_start desc, id desc', limit=20)
        my_stops = request.env['gt.stop'].search([('trip_id', 'in', my_trips.ids)], order='trip_id, sequence')
        my_items = request.env['gt.itinerary.item'].search([('trip_id', 'in', my_trips.ids)])
        user_items_by_activity = {}
        for it in my_items:
            user_items_by_activity.setdefault(it.activity_id.id, []).append(it)
        activity_images = {
            act.id: (act.image_url or pick_place_image('%s %s' % (act.city_id.name or '', act.name or ''), idx))
            for idx, act in enumerate(activities)
        }

        return request.render('gt_travel.page_explore_activities', {
            'nav_active': 'activities',
            'activities': activities,
            'activity_images': activity_images,
            'my_stops': my_stops,
            'user_items_by_activity': user_items_by_activity,
            'is_admin': request.env.user.has_group('gt_travel.group_gt_admin'),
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

    @http.route('/explore/activities/<int:act_id>/add', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def activity_add_to_trip(self, act_id, **post):
        act = request.env['gt.activity'].sudo().browse(act_id)
        if not act.exists():
            return request.not_found()
        try:
            stop_id = int(post.get('stop_id') or 0)
        except ValueError:
            return request.redirect('/explore/activities?err=%s' % quote('Select a valid trip stop.'))
        stop = request.env['gt.stop'].sudo().browse(stop_id)
        if not stop.exists():
            return request.redirect('/explore/activities?err=%s' % quote('Selected stop was not found.'))
        trip = self._get_owned_trip(stop.trip_id.id)
        if not trip:
            return request.redirect('/explore/activities?err=%s' % quote('Access denied to that trip.'))
        try:
            raw_date = (post.get('scheduled_date') or '').strip()
            scheduled_date = self._parse_date(raw_date, 'Date') if raw_date else stop.date_start
            if scheduled_date < stop.date_start or scheduled_date > stop.date_end:
                scheduled_date = stop.date_start
            start_time = self._parse_float(post.get('start_time'), 'Start time', default=9.0, allow_zero=True, max_val=23.99)
            cost = act.base_cost or 0.0
            next_seq = (max(stop.item_ids.mapped('sequence')) + 10) if stop.item_ids else 10
            item = request.env['gt.itinerary.item'].sudo().create({
                'stop_id': stop.id,
                'activity_id': act.id,
                'currency_id': trip.currency_id.id,
                'scheduled_date': scheduled_date,
                'start_time': start_time,
                'duration_hours': act.duration_hours or 2.0,
                'cost': cost,
                'sequence': next_seq,
            })
            if cost > 0:
                request.env['gt.expense'].sudo().create({
                    'trip_id': trip.id,
                    'stop_id': stop.id,
                    'itinerary_item_id': item.id,
                    'category': 'activities',
                    'label': '%s (%s)' % (act.name, stop.city_id.name),
                    'currency_id': trip.currency_id.id,
                    'amount': cost,
                    'expense_date': scheduled_date,
                    'is_estimated': True,
                })
            return request.redirect('/explore/activities?ok=%s' % quote('Added "%s" to %s (%s).' % (act.name, trip.name, stop.city_id.name)))
        except ValidationError as exc:
            return request.redirect('/explore/activities?err=%s' % quote(str(exc)))

    @http.route('/explore/activities/<int:act_id>/remove-from-trip/<int:item_id>', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def activity_remove_from_trip(self, act_id, item_id, **post):
        item = request.env['gt.itinerary.item'].sudo().browse(item_id)
        if not item.exists():
            return request.redirect('/explore/activities?err=%s' % quote('Scheduled activity not found.'))
        trip = self._get_owned_trip(item.trip_id.id)
        if not trip:
            return request.redirect('/explore/activities?err=%s' % quote('Access denied.'))
        act_name = item.activity_id.name
        trip_name = trip.name
        item.unlink()
        return request.redirect('/explore/activities?ok=%s' % quote('Removed "%s" from %s.' % (act_name, trip_name)))

    @http.route('/explore/activities/<int:act_id>/delete', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def activity_delete(self, act_id, **post):
        act = request.env['gt.activity'].sudo().browse(act_id)
        if not act.exists():
            return request.not_found()
        if not act.is_custom and not request.env.user.has_group('gt_travel.group_gt_admin'):
            return request.redirect('/explore/activities?err=%s' % quote('Only custom activities can be deleted by travelers.'))
        linked_other = request.env['gt.itinerary.item'].sudo().search_count([
            ('activity_id', '=', act.id),
            ('trip_id.owner_id', '!=', request.env.user.id),
        ])
        if linked_other:
            return request.redirect('/explore/activities?err=%s' % quote('Cannot delete: this activity is used in another traveler itinerary.'))
        request.env['gt.itinerary.item'].sudo().search([('activity_id', '=', act.id)]).unlink()
        act.unlink()
        return request.redirect('/explore/activities?ok=%s' % quote('Custom activity deleted.'))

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

    # --- Screen 9: Itinerary View with Budget Section & Charts ---
    @http.route(['/trips/<int:trip_id>/budget', '/trips/<int:trip_id>/itinerary'], type='http', auth='user', website=True)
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
        trip_days = max(1, trip.duration_days or 1)
        has_budget = bool(trip.budget_limit and trip.budget_limit > 0)
        if has_budget:
            daily_limit = trip.budget_limit / trip_days
            alert_label = 'Over budget'
            overbudget_days = [
                {'date': d, 'amount': round(a, 2), 'label': 'Over budget'}
                for d, a in sorted_days
                if a > daily_limit
            ]
        else:
            daily_limit = (trip.total_cost / trip_days) if trip.total_cost else 0.0
            alert_label = 'Above daily avg'
            overbudget_days = [
                {'date': d, 'amount': round(a, 2), 'label': 'Above daily avg'}
                for d, a in sorted_days
                if daily_limit and a > daily_limit
            ]
        remaining = (trip.budget_limit - trip.total_cost) if has_budget else 0.0
        symbol = trip.currency_id.symbol or trip.currency_id.name
        view_mode = 'itinerary' if (request.httprequest.path or '').endswith('/itinerary') else 'budget'

        # Build distinct City Section Headers for Screen 6 / Itinerary View
        city_sections = []
        for idx, stop in enumerate(trip.stop_ids):
            stop_items = stop.item_ids.sorted(key=lambda i: (i.scheduled_date or stop.date_start, i.start_time, i.sequence))
            stop_expenses = trip.expense_ids.filtered(lambda e: e.stop_id.id == stop.id)
            city_sections.append({
                'num': idx + 1,
                'stop': stop,
                'city': stop.city_id.name,
                'country': stop.city_id.country_id.name,
                'date_label': '%s – %s' % (
                    stop.date_start.strftime('%b %d') if stop.date_start else '',
                    stop.date_end.strftime('%b %d, %Y') if stop.date_end else '',
                ),
                'items': stop_items,
                'section_total': sum(stop_expenses.mapped('amount_trip_currency')),
            })

        # Build Screen 9 Day-by-Day Physical Activity -> Expense flow
        items_by_date = defaultdict(list)
        item_expense_ids = set()
        for stop in trip.stop_ids:
            for item in stop.item_ids.sorted(key=lambda i: (i.scheduled_date or stop.date_start, i.start_time, i.sequence)):
                d = item.scheduled_date or stop.date_start
                items_by_date[d].append((stop, item))
        for exp in trip.expense_ids:
            if exp.itinerary_item_id:
                item_expense_ids.add(exp.itinerary_item_id.id)

        expenses_by_date = defaultdict(list)
        for exp in trip.expense_ids:
            if exp.itinerary_item_id and exp.itinerary_item_id.id in item_expense_ids:
                continue
            d = exp.expense_date or trip.date_start
            expenses_by_date[d].append(exp)

        all_dates = set(items_by_date.keys()) | set(expenses_by_date.keys())
        if not all_dates and trip.date_start:
            all_dates.add(trip.date_start)

        day_groups = []
        for d in sorted(all_dates):
            day_num = ((d - trip.date_start).days + 1) if trip.date_start else 1
            rows = []
            for stop, item in items_by_date.get(d, []):
                rows.append({
                    'kind': 'activity',
                    'category': item.activity_id.category or 'sightseeing',
                    'category_label': (item.activity_id.category or 'activity').capitalize(),
                    'city': stop.city_id.name,
                    'title': item.activity_id.name,
                    'subtitle': '%s · %.1fh start · %.1fh duration' % (
                        stop.city_id.name,
                        item.start_time or 9.0,
                        item.duration_hours or 2.0,
                    ),
                    'amount': item.cost or 0.0,
                })
            for exp in expenses_by_date.get(d, []):
                city_name = exp.stop_id.city_id.name if exp.stop_id else ''
                rows.append({
                    'kind': exp.category,
                    'category': exp.category,
                    'category_label': cat_labels.get(exp.category, 'Expense'),
                    'city': city_name,
                    'title': exp.label,
                    'subtitle': '%s%s' % (
                        city_name + ' · ' if city_name else '',
                        cat_labels.get(exp.category, 'Expense'),
                    ),
                    'amount': exp.amount_trip_currency or 0.0,
                })
            day_total = sum(r['amount'] for r in rows)
            day_groups.append({
                'day_num': day_num,
                'date': d,
                'date_label': d.strftime('%a, %b %d, %Y'),
                'day_total': day_total,
                'rows': rows,
                'over_limit': bool(daily_limit and day_total > daily_limit),
                'limit_label': alert_label,
            })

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
            'trip_tab': view_mode,
            'view_mode': view_mode,
            'has_budget': has_budget,
            'alert_label': alert_label,
            'trip': trip,
            'symbol': symbol,
            'remaining': remaining,
            'daily_limit': daily_limit,
            'overbudget_days': overbudget_days,
            'day_groups': day_groups,
            'city_sections': city_sections,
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
            'notice': (kwargs.get('ok') or '').strip()[:200],
            'error': (kwargs.get('err') or '').strip()[:200],
        })

    # --- Screen 10: Quick inline update & drag-reorder for activities ---
    @http.route('/trips/<int:trip_id>/items/<int:item_id>/update', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def item_update(self, trip_id, item_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        item = request.env['gt.itinerary.item'].sudo().search([
            ('id', '=', item_id),
            ('trip_id', '=', trip.id),
        ], limit=1)
        if not item:
            return request.not_found()
        try:
            scheduled_date = self._parse_date(post.get('scheduled_date') or str(item.scheduled_date), 'Date')
            if scheduled_date < item.stop_id.date_start or scheduled_date > item.stop_id.date_end:
                raise ValidationError('Date must stay inside %s to %s.' % (item.stop_id.date_start, item.stop_id.date_end))
            start_time = self._parse_float(post.get('start_time'), 'Start time', default=item.start_time or 9.0, allow_zero=True, max_val=23.99)
            duration = self._parse_float(post.get('duration_hours'), 'Duration', default=item.duration_hours or 2.0, allow_zero=False, max_val=24.0)
            cost = self._parse_float(post.get('cost'), 'Cost', default=item.cost or 0.0, allow_zero=True)
            item.write({
                'scheduled_date': scheduled_date,
                'start_time': start_time,
                'duration_hours': duration,
                'cost': cost,
                'notes': (post.get('notes') or '').strip()[:300],
            })
            linked_exp = request.env['gt.expense'].sudo().search([('itinerary_item_id', '=', item.id)], limit=1)
            if linked_exp:
                if cost > 0:
                    linked_exp.write({'amount': cost, 'expense_date': scheduled_date})
                else:
                    linked_exp.unlink()
            elif cost > 0:
                request.env['gt.expense'].sudo().create({
                    'trip_id': trip.id,
                    'stop_id': item.stop_id.id,
                    'itinerary_item_id': item.id,
                    'category': 'activities',
                    'label': '%s (%s)' % (item.activity_id.name, item.stop_id.city_id.name),
                    'currency_id': trip.currency_id.id,
                    'amount': cost,
                    'expense_date': scheduled_date,
                    'is_estimated': True,
                })
            return request.redirect('/trips/%d/calendar?ok=%s' % (trip.id, quote('Activity updated.')))
        except ValidationError as exc:
            return request.redirect('/trips/%d/calendar?err=%s' % (trip.id, quote(str(exc))))

    @http.route('/api/trips/<int:trip_id>/items/reorder', type='jsonrpc', auth='user', methods=['POST'])
    def reorder_items(self, trip_id, item_ids=None, moved_item_id=None, target_date=None, **kwargs):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return {'ok': False, 'error': 'Trip not found or access denied.'}
        if not isinstance(item_ids, list) or not item_ids:
            return {'ok': False, 'error': 'Invalid activity order payload.'}
        try:
            clean_ids = [int(x) for x in item_ids]
        except (TypeError, ValueError):
            return {'ok': False, 'error': 'Activity IDs must be integers.'}

        Item = request.env['gt.itinerary.item'].sudo()
        Expense = request.env['gt.expense'].sudo()

        # Cross-day drag reschedule if target_date is supplied
        if moved_item_id and target_date:
            try:
                m_id = int(moved_item_id)
                t_date = datetime.date.fromisoformat(str(target_date).strip())
            except (TypeError, ValueError):
                return {'ok': False, 'error': 'Invalid reschedule date.'}
            moved = Item.search([('id', '=', m_id), ('trip_id', '=', trip.id)], limit=1)
            if not moved:
                return {'ok': False, 'error': 'Activity not found.'}
            if t_date < trip.date_start or t_date > trip.date_end:
                return {'ok': False, 'error': 'Target date is outside trip dates.'}
            matching_stop = trip.stop_ids.filtered(lambda s: s.date_start <= t_date <= s.date_end)
            new_stop = matching_stop[0] if matching_stop else moved.stop_id
            if not (new_stop.date_start <= t_date <= new_stop.date_end):
                return {'ok': False, 'error': 'No stop covers %s.' % t_date}
            moved.write({'stop_id': new_stop.id, 'scheduled_date': t_date})
            exp = Expense.search([('itinerary_item_id', '=', moved.id)], limit=1)
            if exp:
                exp.write({'stop_id': new_stop.id, 'expense_date': t_date})

        valid_ids = set(Item.search([('trip_id', '=', trip.id), ('id', 'in', clean_ids)]).ids)
        ordered = [iid for iid in clean_ids if iid in valid_ids]
        for idx, iid in enumerate(ordered):
            Item.browse(iid).write({'sequence': (idx + 1) * 10})
        return {'ok': True, 'order': ordered}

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

        share_url = request.httprequest.url
        share_text = 'Check out my %s itinerary on GlobalTrotter (%d days, %d stops)!' % (
            trip.name, trip.duration_days, trip.stop_count
        )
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
            'share_url': share_url,
            'whatsapp_url': 'https://wa.me/?text=%s' % quote(share_text + ' ' + share_url),
            'x_url': 'https://twitter.com/intent/tweet?text=%s&url=%s' % (quote(share_text), quote(share_url)),
            'linkedin_url': 'https://www.linkedin.com/sharing/share-offsite/?url=%s' % quote(share_url),
            'facebook_url': 'https://www.facebook.com/sharer/sharer.php?u=%s' % quote(share_url),
            'mailto_url': 'mailto:?subject=%s&body=%s' % (quote('GlobalTrotter Itinerary: ' + trip.name), quote(share_text + '\n\n' + share_url)),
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

        my_trips = request.env['gt.trip'].search([('owner_id', '=', user.id)], order='date_start desc, id desc')
        preplanned_trips = my_trips.filtered(lambda t: t.state in ('draft', 'upcoming', 'ongoing'))
        previous_trips = my_trips.filtered(lambda t: t.state == 'completed')
        trip_images = {
            trip.id: (
                '/web/image/gt.trip/%d/cover_image' % trip.id
                if trip.cover_image else pick_place_image(trip.name, idx)
            )
            for idx, trip in enumerate(my_trips)
        }
        featured_preplanned = INDIA_PLACES[:3]
        featured_previous = WORLD_PLACES[:3]

        return request.render('gt_travel.page_profile', {
            'nav_active': 'profile',
            'user_rec': user,
            'langs': langs,
            'currencies': currencies,
            'all_cities': all_cities,
            'saved_cities': user.saved_city_ids,
            'preplanned_trips': preplanned_trips,
            'previous_trips': previous_trips,
            'featured_preplanned': featured_preplanned,
            'featured_previous': featured_previous,
            'trip_images': trip_images,
            'total_trips': len(my_trips),
            'total_stops': sum(my_trips.mapped('stop_count')),
            'is_admin': user.has_group('gt_travel.group_gt_admin'),
            'role_label': 'Administrator' if user.has_group('gt_travel.group_gt_admin') else 'Traveler',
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

    # --- Screen 10: Community Tab ---
    def _ensure_community_seed(self):
        Post = request.env['gt.community.post'].sudo()
        if Post.search_count([]) > 0:
            return
        admin = request.env['res.users'].sudo().search([('active', '=', True)], order='id asc', limit=1)
        if not admin:
            return
        for row in COMMUNITY_SEED_POSTS:
            slug = row['place_slug']
            img = PLACE_BY_SLUG[slug]['image'] if slug in PLACE_BY_SLUG else pick_place_image(row['destination'])
            Post.create({
                'author_id': admin.id,
                'author_display': row['author_display'],
                'title': row['title'],
                'body': row['body'],
                'destination': row['destination'],
                'region_scope': row['region_scope'],
                'place_slug': slug,
                'post_type': row['post_type'],
                'rating': row['rating'],
                'budget_note': row['budget_note'],
                'helpful_count': row['helpful_count'],
                'image_path': img,
            })

    @http.route('/community', type='http', auth='user', website=True)
    def community_feed(self, **kwargs):
        self._ensure_community_seed()
        Post = request.env['gt.community.post'].sudo()
        posts = Post.search([], order='create_date desc, id desc', limit=100)
        my_trips = request.env['gt.trip'].search([('owner_id', '=', request.env.user.id)], order='date_start desc', limit=20)
        uid = request.env.user.id

        post_rows = []
        type_labels = {
            'trip': 'Trip Review',
            'activity': 'Activity Tip',
            'budget': 'Budget Note',
            'route': 'Route Guide',
        }
        avatar_colors = ['#7C361E', '#4B6A58', '#3F5B6B', '#B4693C', '#5C4B3B']
        for idx, p in enumerate(posts):
            author_name = p.author_display or p.author_id.name or 'Traveler'
            use_user_img = bool(not p.author_display and p.author_id.image_128)
            post_rows.append({
                'id': p.id,
                'title': p.title,
                'body': p.body,
                'author_name': author_name,
                'author_initial': author_name[:1].upper(),
                'author_color': avatar_colors[idx % len(avatar_colors)],
                'author_img': ('/web/image/res.users/%d/image_128' % p.author_id.id) if use_user_img else '',
                'destination': p.destination,
                'scope': p.region_scope,
                'scope_label': 'India' if p.region_scope == 'india' else 'World',
                'slug': p.place_slug or match_place_slug(p.destination) or '',
                'post_type': p.post_type,
                'type_label': type_labels.get(p.post_type, 'Story'),
                'rating': p.rating or 5,
                'budget_note': p.budget_note or '',
                'image': p.image_path or pick_place_image(p.destination, idx),
                'helpful_count': p.helpful_count or 0,
                'liked': uid in p.liked_user_ids.ids,
                'date_label': p.create_date.strftime('%b %d, %Y') if p.create_date else '',
            })

        return request.render('gt_travel.page_community', {
            'nav_active': 'community',
            'post_rows': post_rows,
            'my_trips': my_trips,
            'all_places': ALL_PLACES,
            'error': (kwargs.get('err') or '').strip()[:200],
            'notice': (kwargs.get('ok') or '').strip()[:200],
        })

    @http.route('/community/new', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def community_post_new(self, **post):
        try:
            title = (post.get('title') or '').strip()[:140]
            body = (post.get('body') or '').strip()[:2000]
            destination = (post.get('destination') or '').strip()[:120]
            if not title or not body or not destination:
                raise ValidationError('Title, destination, and experience story are required.')

            post_type = (post.get('post_type') or 'trip').strip()
            if post_type not in ('trip', 'activity', 'budget', 'route'):
                post_type = 'trip'

            scope = (post.get('region_scope') or 'india').strip()
            if scope not in ('india', 'world'):
                scope = 'india'

            try:
                rating = max(1, min(5, int(post.get('rating') or 5)))
            except ValueError:
                rating = 5

            budget_note = (post.get('budget_note') or '').strip()[:80]
            trip_id = False
            raw_trip = (post.get('trip_id') or '').strip()
            if raw_trip.isdigit():
                trip = self._get_owned_trip(int(raw_trip))
                if trip:
                    trip_id = trip.id

            slug = match_place_slug(destination) or ''
            img = PLACE_BY_SLUG[slug]['image'] if slug in PLACE_BY_SLUG else pick_place_image(destination)

            request.env['gt.community.post'].sudo().create({
                'author_id': request.env.user.id,
                'title': title,
                'body': body,
                'destination': destination,
                'region_scope': scope,
                'place_slug': slug,
                'post_type': post_type,
                'rating': rating,
                'budget_note': budget_note,
                'trip_id': trip_id,
                'image_path': img,
            })
            return request.redirect('/community?ok=%s' % quote('Your experience has been shared with the community.'))
        except ValidationError as exc:
            return request.redirect('/community?err=%s' % quote(str(exc)))

    @http.route('/community/<int:post_id>/like', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def community_post_like(self, post_id, **post):
        rec = request.env['gt.community.post'].sudo().browse(post_id)
        if not rec.exists():
            return request.not_found()
        user = request.env.user
        if user.id in rec.liked_user_ids.ids:
            rec.write({
                'liked_user_ids': [(3, user.id)],
                'helpful_count': max(0, (rec.helpful_count or 0) - 1),
            })
        else:
            rec.write({
                'liked_user_ids': [(4, user.id)],
                'helpful_count': (rec.helpful_count or 0) + 1,
            })
        return request.redirect('/community')