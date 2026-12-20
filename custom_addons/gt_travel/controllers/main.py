import base64
import datetime
import json
import logging
import math
from urllib.parse import quote
from odoo import http, fields
from odoo.exceptions import ValidationError
from odoo.http import request

from .itinerary_data import (
    ALL_PLACES,
    INDIA_PLACES,
    PLACE_BY_SLUG,
    SUGGESTIONS_DATA,
    WORLD_PLACES,
    build_trip_itinerary,
    match_place_slug,
    pick_place_image,
)

_logger = logging.getLogger(__name__)
MAX_IMAGE_BYTES = 2 * 1024 * 1024

FEATURED_TRIPS = [
    {
        'title': 'Oaxaca & Sierra Norte',
        'slug': 'oaxaca',
        'place': 'Oaxaca, Mexico',
        'date_range': 'MAY 04 – MAY 15, 2026',
        'meta': '6 days · 3 sections · Craft markets & cloud forests',
        'stops': 3,
        'season': 'spring',
        'continent': 'Americas',
        'image': '/gt_travel/static/src/img/region_oaxaca.jpg',
    },
    {
        'title': 'Jaipur & Udaipur Royal Loop',
        'slug': 'rajasthan',
        'place': 'Jaipur & Udaipur',
        'date_range': 'NOV 08 – NOV 14, 2025',
        'meta': '6 days · 3 sections · Forts, stepwells & Lake Pichola',
        'stops': 3,
        'season': 'winter',
        'continent': 'India',
        'image': '/gt_travel/static/src/img/india_rajasthan.jpg',
    },
    {
        'title': 'Lisbon & Atlantic Coast',
        'slug': 'lisbon',
        'place': 'Lisbon Coast',
        'date_range': 'JUN 14 – JUN 20, 2025',
        'meta': '6 days · 3 sections · Coastal tramways & cliffs',
        'stops': 3,
        'season': 'summer',
        'continent': 'Europe',
        'image': '/gt_travel/static/src/img/region_lisbon.jpg',
    },
]


def _pick_trip_image(trip_name, idx=0):
    return pick_place_image(trip_name, idx)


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

        today = datetime.date.today()
        trips = Trip.search([('owner_id', '=', request.env.user.id)], order='date_start desc, id desc')
        upcoming_trips = trips.filtered(
            lambda t: t.state in ('upcoming', 'ongoing', 'draft') and (not t.date_end or t.date_end >= today)
        ).sorted(key=lambda t: t.date_start or today)
        previous_trips = trips.filtered(lambda t: t.id not in upcoming_trips.ids)
        upcoming_count = len(upcoming_trips)
        total_budget = sum(trips.mapped('budget_limit'))
        cities = City.search([], order='popularity_score desc, name', limit=6)

        company_cur = request.env.company.currency_id.name or 'INR'
        fx_base = 'USD' if company_cur != 'USD' else 'EUR'
        fx_quote = company_cur if company_cur != 'USD' else 'INR'
        fx_rate, fx_date, fx_status = FxRate.get_rate(fx_base, fx_quote)

        def _make_trip_card(trip, idx):
            date_label = ''
            if trip.date_start and trip.date_end:
                date_label = '%s – %s' % (
                    trip.date_start.strftime('%b %d').upper(),
                    trip.date_end.strftime('%b %d, %Y').upper(),
                )
            month = trip.date_start.month if trip.date_start else 1
            season = 'spring' if month in (3, 4, 5) else ('summer' if month in (6, 7, 8) else ('autumn' if month in (9, 10, 11) else 'winter'))
            return {
                'id': trip.id,
                'name': trip.name,
                'date_range': date_label,
                'meta': '%d days · %d stops · %s %.0f' % (
                    trip.duration_days,
                    trip.stop_count,
                    trip.currency_id.symbol or trip.currency_id.name,
                    trip.total_cost,
                ),
                'stops': trip.stop_count,
                'season': season,
                'image': '/web/image/gt.trip/%d/cover_image' % trip.id if trip.cover_image else _pick_trip_image(trip.name, idx),
                'href': '/trips/%d' % trip.id,
                'state': trip.state,
            }

        upcoming_cards = [_make_trip_card(t, idx) for idx, t in enumerate(upcoming_trips[:6])]
        trip_cards = [_make_trip_card(t, idx) for idx, t in enumerate((previous_trips or trips)[:6])]

        return request.render('gt_travel.page_dashboard', {
            'nav_active': 'dashboard',
            'user_name': request.env.user.name,
            'trip_count': len(trips),
            'upcoming_count': upcoming_count,
            'total_budget': total_budget,
            'company_currency': request.env.company.currency_id,
            'recent_trips': trips[:3],
            'upcoming_cards': upcoming_cards,
            'trip_cards': trip_cards,
            'featured_trips': FEATURED_TRIPS,
            'india_places': INDIA_PLACES,
            'world_places': WORLD_PLACES,
            'curated_regions': ALL_PLACES,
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
        trip_images = {
            trip.id: (
                '/web/image/gt.trip/%d/cover_image' % trip.id
                if trip.cover_image else _pick_trip_image(trip.name, idx)
            )
            for idx, trip in enumerate(trips)
        }
        ongoing_trips = trips.filtered(lambda t: t.state == 'ongoing')
        upcoming_trips = trips.filtered(lambda t: t.state in ('upcoming', 'draft'))
        completed_trips = trips.filtered(lambda t: t.state == 'completed')
        return request.render('gt_travel.page_trip_list', {
            'nav_active': 'trips',
            'trips': trips,
            'ongoing_trips': ongoing_trips,
            'upcoming_trips': upcoming_trips,
            'completed_trips': completed_trips,
            'trip_images': trip_images,
            'active_status': active_status,
        })

    @http.route('/trips/new', type='http', auth='user', methods=['GET', 'POST'], website=True, csrf=True)
    def trip_new(self, **post):
        currencies = self._get_currencies()
        raw_slug = (post.get('slug') or post.get('template_slug') or '').strip().lower()
        prefill_place = (post.get('place') or '').strip()[:120]
        if raw_slug in PLACE_BY_SLUG and not prefill_place:
            prefill_place = PLACE_BY_SLUG[raw_slug]['title']
        matched_slug = raw_slug if raw_slug in PLACE_BY_SLUG else (match_place_slug(prefill_place) or '')

        form_data = dict(post)
        if request.httprequest.method == 'GET':
            today = datetime.date.today()
            default_start = today + datetime.timedelta(days=14)
            default_days = PLACE_BY_SLUG[matched_slug]['default_days'] if matched_slug in PLACE_BY_SLUG else 6
            form_data.setdefault('date_start', default_start.isoformat())
            form_data.setdefault('date_end', (default_start + datetime.timedelta(days=default_days - 1)).isoformat())
            if matched_slug in PLACE_BY_SLUG:
                p = PLACE_BY_SLUG[matched_slug]
                form_data.setdefault('place', p['title'])
                form_data.setdefault('name', '%s Itinerary' % p['title'])
                form_data.setdefault('budget_limit', str(p['est_budget']))
            elif prefill_place:
                form_data.setdefault('place', prefill_place)
                form_data.setdefault('name', '%s Journey' % prefill_place)

        templates_payload = {
            p['slug']: {
                'slug': p['slug'],
                'scope': p['scope'],
                'title': p['title'],
                'country': p['country_label'],
                'default_days': p['default_days'],
                'est_budget': p['est_budget'],
                'tagline': p['tagline'],
                'image': p['image'],
                'sections': [
                    {
                        'num': idx + 1,
                        'title': s['section_title'],
                        'city': s['city'],
                        'summary': s['summary'],
                        'budget': s['stay_cost'] + s['transport_cost'] + s['meal_budget'] + sum(a[3] for a in s['activities']),
                        'activities': [a[0] for a in s['activities']],
                    }
                    for idx, s in enumerate(p['sections'])
                ],
            }
            for p in ALL_PLACES
        }

        values = {
            'nav_active': 'new',
            'currencies': currencies,
            'india_places': INDIA_PLACES,
            'world_places': WORLD_PLACES,
            'curated_regions': ALL_PLACES,
            'suggestions': SUGGESTIONS_DATA,
            'selected_slug': matched_slug,
            'place_templates_json': json.dumps(templates_payload),
            'error': '',
            'form': form_data,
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
            place = (post.get('place') or '').strip()[:120]
            selected_suggestions = (post.get('selected_suggestions') or '').strip()[:600]
            raw_desc = (post.get('description') or '').strip()[:1800]
            desc_parts = []
            if place and place.lower() not in raw_desc.lower():
                desc_parts.append('Destination: %s' % place)
            if raw_desc:
                desc_parts.append(raw_desc)
            if selected_suggestions and selected_suggestions not in raw_desc:
                desc_parts.append('Selected ideas: %s' % selected_suggestions)
            description = '\n'.join(desc_parts)[:2000]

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

            auto_flag = (post.get('auto_itinerary') or '1') != '0'
            slug_to_build = (post.get('template_slug') or '').strip().lower()
            if slug_to_build not in PLACE_BY_SLUG:
                slug_to_build = match_place_slug(place) or match_place_slug(name)
            if auto_flag and slug_to_build in PLACE_BY_SLUG:
                created_stops = build_trip_itinerary(request.env, trip, slug_to_build)
                if created_stops:
                    return request.redirect('/trips/%d?ok=%s' % (
                        trip.id,
                        quote('Auto-generated %d itinerary sections for %s.' % (created_stops, PLACE_BY_SLUG[slug_to_build]['title'])),
                    ))
            return request.redirect('/trips/%d' % trip.id)
        except ValidationError as exc:
            values['error'] = str(exc)
            return request.render('gt_travel.page_trip_new', values)

    @http.route('/trips/<int:trip_id>', type='http', auth='user', website=True)
    def trip_detail(self, trip_id, **kwargs):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        cities = request.env['gt.city'].sudo().search([], order='popularity_score desc, name', limit=200)
        preselect_city = 0
        try:
            preselect_city = int(kwargs.get('add_city') or 0)
        except ValueError:
            preselect_city = 0
        budget_pct = 0
        if trip.budget_limit and trip.budget_limit > 0:
            budget_pct = min(100, int((trip.total_cost * 100.0) / trip.budget_limit))

        section_rows = []
        for idx, stop in enumerate(trip.stop_ids):
            raw_notes = (stop.notes or '').strip()
            lines = [ln.strip() for ln in raw_notes.splitlines() if ln.strip()]
            if len(lines) >= 2:
                sec_title, sec_body = lines[0], ' '.join(lines[1:])
            elif len(lines) == 1:
                sec_title, sec_body = lines[0], ''
            else:
                sec_title = 'Stay & explore %s' % stop.city_id.name
                sec_body = 'Travel, hotel stay, meals, and scheduled activities for %s.' % stop.city_id.name
            act_cost = sum(stop.item_ids.mapped('cost'))
            sec_budget = (stop.stay_cost or 0.0) + (stop.transport_cost or 0.0) + (stop.meal_budget or 0.0) + act_cost
            section_rows.append({
                'stop': stop,
                'num': idx + 1,
                'title': sec_title,
                'body': sec_body,
                'date_label': '%s to %s' % (
                    stop.date_start.strftime('%b %d') if stop.date_start else '',
                    stop.date_end.strftime('%b %d, %Y') if stop.date_end else '',
                ),
                'activity_cost': act_cost,
                'section_budget': sec_budget,
            })

        return request.render('gt_travel.page_trip_detail', {
            'nav_active': 'trips',
            'trip': trip,
            'section_rows': section_rows,
            'cities': cities,
            'india_places': INDIA_PLACES,
            'world_places': WORLD_PLACES,
            'trip_cover': (
                '/web/image/gt.trip/%d/cover_image' % trip.id
                if trip.cover_image else _pick_trip_image(trip.name, trip.id)
            ),
            'preselect_city': preselect_city,
            'budget_pct': budget_pct,
            'error': (kwargs.get('err') or '').strip()[:200],
            'notice': (kwargs.get('ok') or '').strip()[:200],
        })

    @http.route('/trips/<int:trip_id>/autofill', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def trip_autofill(self, trip_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        slug = (post.get('slug') or '').strip().lower()
        if slug not in PLACE_BY_SLUG:
            return request.redirect('/trips/%d?err=%s' % (trip.id, quote('Select a valid India or World itinerary.')))
        created = build_trip_itinerary(request.env, trip, slug)
        return request.redirect('/trips/%d?ok=%s' % (
            trip.id,
            quote('Added %d itinerary sections for %s.' % (created, PLACE_BY_SLUG[slug]['title'])),
        ))

    @http.route('/trips/<int:trip_id>/delete', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def trip_delete(self, trip_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        trip.unlink()
        return request.redirect('/trips')

    @http.route('/trips/<int:trip_id>/edit', type='http', auth='user', methods=['GET', 'POST'], website=True, csrf=True)
    def trip_edit(self, trip_id, **post):
        trip = self._get_owned_trip(trip_id)
        if not trip:
            return request.not_found()
        currencies = self._get_currencies()
        values = {
            'nav_active': 'trips',
            'trip': trip,
            'currencies': currencies,
            'states': [
                ('draft', 'Draft'),
                ('upcoming', 'Upcoming'),
                ('ongoing', 'Ongoing'),
                ('completed', 'Completed'),
            ],
            'error': '',
            'form': post or {
                'name': trip.name,
                'date_start': str(trip.date_start),
                'date_end': str(trip.date_end),
                'budget_limit': str(trip.budget_limit or 0),
                'currency_id': str(trip.currency_id.id),
                'planning_style': trip.planning_style or 'balanced',
                'state': trip.state,
                'description': trip.description or '',
            },
        }
        if request.httprequest.method == 'GET':
            return request.render('gt_travel.page_trip_edit', values)

        try:
            name = (post.get('name') or '').strip()[:120]
            if not name:
                raise ValidationError('Trip name is required.')
            date_start = self._parse_date(post.get('date_start'), 'Start date')
            date_end = self._parse_date(post.get('date_end'), 'End date')
            if date_end < date_start:
                raise ValidationError('End date must be on or after start date.')
            out_of_range = trip.stop_ids.filtered(
                lambda s: (s.date_start and s.date_start < date_start) or (s.date_end and s.date_end > date_end)
            )
            if out_of_range:
                names = ', '.join('%s (%s to %s)' % (s.city_id.name, s.date_start, s.date_end) for s in out_of_range[:3])
                raise ValidationError(
                    'Cannot shrink trip dates because existing stops fall outside %s to %s: %s. '
                    'Adjust or remove those stops on the Itinerary Builder first.'
                    % (date_start, date_end, names)
                )
            budget_limit = self._parse_amount(post.get('budget_limit'), 'Budget limit', default=0.0)
            style = post.get('planning_style') or 'balanced'
            if style not in ('relaxed', 'balanced', 'packed'):
                style = 'balanced'
            state = post.get('state') or trip.state
            if state not in ('draft', 'upcoming', 'ongoing', 'completed'):
                state = trip.state
            description = (post.get('description') or '').strip()[:2000]

            try:
                currency_id = int(post.get('currency_id') or trip.currency_id.id)
            except ValueError as exc:
                raise ValidationError('Invalid currency selected.') from exc
            currency = request.env['res.currency'].sudo().with_context(active_test=False).browse(currency_id)
            if not currency.exists():
                raise ValidationError('Selected currency was not found.')

            update_vals = {
                'name': name,
                'date_start': date_start,
                'date_end': date_end,
                'budget_limit': budget_limit,
                'currency_id': currency.id,
                'planning_style': style,
                'state': state,
                'description': description,
            }
            cover_b64, img_err = self._validate_cover_image(request.httprequest.files.get('cover_image'))
            if img_err:
                raise ValidationError(img_err)
            if cover_b64:
                update_vals['cover_image'] = cover_b64

            trip.sudo().write(update_vals)
            return request.redirect('/trips/%d?ok=%s' % (trip.id, quote('Trip details updated.')))
        except ValidationError as exc:
            values['error'] = str(exc)
            return request.render('gt_travel.page_trip_edit', values)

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
        region_filter = (kwargs.get('region') or '').strip()[:80]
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
            if region_filter:
                rf = region_filter.lower()
                cities = cities.filtered(lambda c: rf in (c.region or '').lower())
        else:
            domain = []
            if country_id:
                domain.append(('country_id', '=', country_id))
            if region_filter:
                domain.append(('region', 'ilike', region_filter))
            cities = City.search(domain, order='popularity_score desc, name', limit=40)
            sync_status = 'cache' if cities else 'empty'

        countries = request.env['res.country'].sudo().search([], order='name')
        all_regions = sorted({(r or '').strip() for r in City.search([]).mapped('region') if (r or '').strip()})
        my_trips = request.env['gt.trip'].search([('owner_id', '=', request.env.user.id)], order='date_start desc', limit=10)
        city_images = {
            city.id: _pick_trip_image('%s %s' % (city.name, city.country_id.name or ''), idx)
            for idx, city in enumerate(cities)
        }
        return request.render('gt_travel.page_explore_cities', {
            'nav_active': 'cities',
            'cities': cities,
            'city_images': city_images,
            'curated_regions': ALL_PLACES,
            'regions': all_regions,
            'region_filter': region_filter,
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
