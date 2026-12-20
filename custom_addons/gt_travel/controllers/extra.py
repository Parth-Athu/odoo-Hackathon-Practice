import calendar
import datetime
import json
from collections import Counter, defaultdict
from urllib.parse import quote

from odoo import http
from odoo.http import request

from .itinerary_data import (
    ALL_PLACES,
    PLACE_BY_SLUG,
    build_trip_itinerary,
    get_destination_detail,
)
from .events_data import (
    EVENT_BY_SLUG,
    EVENT_DIFFICULTIES,
    EVENT_REGIONS,
    EVENT_TYPES,
    EVENTS_CATALOG,
    build_event_trip,
    get_event_detail,
)


class GtExtraScreensController(http.Controller):

    # ------------------------------------------------------------------
    # Invincible-style Destination Itinerary Showcase & 1-Click Auto-Plan
    # ------------------------------------------------------------------
    @http.route('/destinations/<string:slug>', type='http', auth='user', website=True)
    def destination_detail(self, slug, **kwargs):
        detail = get_destination_detail((slug or '').strip().lower())
        if not detail:
            return request.not_found()

        currency = request.env.company.currency_id
        symbol = currency.symbol or currency.name or '₹'
        default_date = ''
        if detail['months'] and detail['months'][0]['dates']:
            default_date = detail['months'][0]['dates'][0]['iso']

        return request.render('gt_travel.page_destination_detail', {
            'nav_active': 'dashboard',
            'detail': detail,
            'place': detail['place'],
            'symbol': symbol,
            'default_date': default_date,
            'default_hub': detail['hubs'][0] if detail['hubs'] else None,
            'notice': (kwargs.get('ok') or '').strip()[:200],
            'error': (kwargs.get('err') or '').strip()[:200],
        })

    @http.route('/destinations/<string:slug>/book', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def destination_book(self, slug, **post):
        clean_slug = (slug or '').strip().lower()
        place = PLACE_BY_SLUG.get(clean_slug)
        if not place:
            return request.not_found()

        raw_date = (post.get('date_start') or '').strip()
        try:
            date_start = datetime.date.fromisoformat(raw_date) if raw_date else (datetime.date.today() + datetime.timedelta(days=14))
        except ValueError:
            date_start = datetime.date.today() + datetime.timedelta(days=14)
        date_end = date_start + datetime.timedelta(days=max(0, place['default_days'] - 1))

        hub_city = (post.get('departure_hub') or '').strip()[:60]
        raw_budget = (post.get('budget_limit') or '').strip()
        try:
            budget_limit = float(raw_budget) if raw_budget else float(place['est_budget'])
        except ValueError:
            budget_limit = float(place['est_budget'])

        currency = request.env.company.currency_id
        desc = 'Destination: %s (%s)\n%s' % (place['title'], place['country_label'], place['tagline'])
        if hub_city:
            desc += '\nJoining from: %s' % hub_city

        trip = request.env['gt.trip'].create({
            'name': '%s Itinerary' % place['title'],
            'owner_id': request.env.user.id,
            'currency_id': currency.id,
            'date_start': date_start,
            'date_end': date_end,
            'budget_limit': max(0.0, budget_limit),
            'planning_style': 'balanced',
            'description': desc,
            'state': 'upcoming' if date_start >= datetime.date.today() else 'draft',
        })
        created = build_trip_itinerary(request.env, trip, clean_slug)
        return request.redirect('/trips/%d?ok=%s' % (
            trip.id,
            quote('Itinerary ready! Auto-generated %d sections & activities for %s.' % (created, place['title'])),
        ))

    # ------------------------------------------------------------------
    # Screen 11: Global Calendar View (All User Trips)
    # ------------------------------------------------------------------
    @http.route('/calendar', type='http', auth='user', website=True)
    def global_calendar(self, month=None, status='all', **kwargs):
        Trip = request.env['gt.trip']
        all_trips = Trip.search([('owner_id', '=', request.env.user.id)], order='date_start asc, id asc')

        today = datetime.date.today()
        if month and len(month) == 7 and month[4] == '-':
            try:
                y, m = int(month[:4]), int(month[5:7])
                if 1 <= m <= 12 and 2000 <= y <= 2100:
                    target_year, target_month = y, m
                else:
                    target_year, target_month = today.year, today.month
            except ValueError:
                target_year, target_month = today.year, today.month
        elif all_trips and all_trips[0].date_start:
            # Show the month of the nearest upcoming/existing trip if user has trips
            upcoming = all_trips.filtered(lambda t: t.date_start >= today)
            anchor = upcoming[0].date_start if upcoming else all_trips[-1].date_start
            target_year, target_month = anchor.year, anchor.month
        else:
            target_year, target_month = today.year, today.month

        cal = calendar.Calendar(firstweekday=6)
        month_weeks = cal.monthdatescalendar(target_year, target_month)
        month_label = datetime.date(target_year, target_month, 1).strftime('%B %Y')
        prev_y, prev_m = (target_year - 1, 12) if target_month == 1 else (target_year, target_month - 1)
        next_y, next_m = (target_year + 1, 1) if target_month == 12 else (target_year, target_month + 1)

        tone_classes = ['gt-cal-tone-1', 'gt-cal-tone-2', 'gt-cal-tone-3', 'gt-cal-tone-4', 'gt-cal-tone-5']
        trip_color = {t.id: tone_classes[idx % len(tone_classes)] for idx, t in enumerate(all_trips)}

        weeks_data = []
        for week in month_weeks:
            row = []
            for d in week:
                day_trips = []
                for t in all_trips:
                    if t.date_start and t.date_end and t.date_start <= d <= t.date_end:
                        day_trips.append({
                            'id': t.id,
                            'name': t.name,
                            'state': t.state,
                            'stops': t.stop_count,
                            'days': t.duration_days,
                            'is_start': d == t.date_start,
                            'is_end': d == t.date_end,
                            'tone': trip_color.get(t.id, 'gt-cal-tone-1'),
                        })
                row.append({
                    'date': d,
                    'day': d.day,
                    'in_month': d.month == target_month,
                    'is_today': d == today,
                    'trips': day_trips,
                    'has_trip': bool(day_trips),
                })
            weeks_data.append(row)

        return request.render('gt_travel.page_global_calendar', {
            'nav_active': 'calendar',
            'month_label': month_label,
            'prev_month': '%04d-%02d' % (prev_y, prev_m),
            'next_month': '%04d-%02d' % (next_y, next_m),
            'weeks_data': weeks_data,
            'all_trips': all_trips,
            'active_status': status,
            'featured_places': ALL_PLACES[:4],
        })

    # ------------------------------------------------------------------
    # Screen 12: Administrator Panel (Restricted to gt_travel.group_gt_admin)
    # ------------------------------------------------------------------
    @http.route('/admin', type='http', auth='user', website=True)
    def admin_panel(self, tab='analytics', **kwargs):
        user = request.env.user
        if not user.has_group('gt_travel.group_gt_admin'):
            return request.redirect('/trips/dashboard?sync_msg=%s' % quote('Administrator access required for /admin.'))

        active_tab = tab if tab in ('users', 'cities', 'activities', 'analytics') else 'analytics'

        Users = request.env['res.users'].sudo().with_context(active_test=False)
        Trips = request.env['gt.trip'].sudo()
        Stops = request.env['gt.stop'].sudo()
        Cities = request.env['gt.city'].sudo()
        Activities = request.env['gt.activity'].sudo()
        Items = request.env['gt.itinerary.item'].sudo()
        Posts = request.env['gt.community.post'].sudo()

        all_users = Users.search([('share', '=', False)], order='id asc') | Users.search([('gt_trip_ids', '!=', False)])
        all_users = Users.search([], order='active desc, id asc', limit=100)
        all_trips = Trips.search([], order='date_start desc, id desc')
        all_stops = Stops.search([])
        all_items = Items.search([])
        all_posts = Posts.search([])

        # User management table rows
        trips_by_user = Counter(all_trips.mapped('owner_id').ids)
        # Count properly per trip owner
        owner_counts = Counter(t.owner_id.id for t in all_trips)
        owner_budget = defaultdict(float)
        for t in all_trips:
            owner_budget[t.owner_id.id] += t.total_cost

        user_rows = []
        for u in all_users:
            if u.id == 1:
                continue
            is_adm = u.has_group('gt_travel.group_gt_admin')
            user_rows.append({
                'id': u.id,
                'name': u.name,
                'login': u.login,
                'email': u.email or u.login,
                'active': u.active,
                'role': 'Admin' if is_adm else ('Portal' if u.share else 'Traveler'),
                'trip_count': owner_counts.get(u.id, 0),
                'total_spend': owner_budget.get(u.id, 0.0),
                'is_self': u.id == user.id,
                'is_protected': u.id in (1, 2) or u.id == user.id,
            })

        # Popular Cities ranking
        stop_city_counts = Counter(s.city_id.id for s in all_stops)
        city_rows = []
        for c in Cities.search([], order='popularity_score desc, name', limit=50):
            city_rows.append({
                'id': c.id,
                'name': c.name,
                'country': c.country_id.name or '',
                'region': c.region or '',
                'stops_used': stop_city_counts.get(c.id, 0),
                'popularity': c.popularity_score or 0,
                'weather': ('%.1f°C · %s' % (c.weather_temp_c, c.weather_summary)) if c.weather_summary else '—',
                'source': c.source_api or 'manual',
            })
        city_rows.sort(key=lambda r: (r['stops_used'], r['popularity']), reverse=True)

        # Popular Activities ranking
        item_act_counts = Counter(it.activity_id.id for it in all_items)
        act_rows = []
        for a in Activities.search([], order='name', limit=80):
            act_rows.append({
                'id': a.id,
                'name': a.name,
                'city': a.city_id.name or '',
                'category': (a.category or 'other').capitalize(),
                'duration': a.duration_hours or 0.0,
                'cost': a.base_cost or 0.0,
                'used_count': item_act_counts.get(a.id, 0),
            })
        act_rows.sort(key=lambda r: (r['used_count'], r['name']), reverse=True)

        # Analytics charts (Pie: Trip States, Line: Trips by Month, Bar: Top Cities)
        state_counts = Counter(t.state for t in all_trips)
        month_counts = Counter()
        for t in all_trips:
            key = t.date_start.strftime('%b %Y') if t.date_start else 'Undated'
            month_counts[key] += 1
        top_cities = city_rows[:6]
        cat_counts = Counter((a.category or 'other').capitalize() for a in Activities.search([]))

        analytics_payload = {
            'pie': {
                'labels': ['Draft', 'Upcoming', 'Ongoing', 'Completed'],
                'values': [
                    state_counts.get('draft', 0),
                    state_counts.get('upcoming', 0),
                    state_counts.get('ongoing', 0),
                    state_counts.get('completed', 0),
                ],
            },
            'line': {
                'labels': list(month_counts.keys())[-6:] or ['No Data'],
                'values': list(month_counts.values())[-6:] or [0],
            },
            'bar': {
                'labels': [r['name'] for r in top_cities] or ['No Cities'],
                'values': [max(r['stops_used'], r['popularity']) for r in top_cities] or [0],
            },
            'categories': {
                'labels': list(cat_counts.keys()) or ['Sightseeing'],
                'values': list(cat_counts.values()) or [0],
            },
        }

        currency = request.env.company.currency_id
        symbol = currency.symbol or currency.name or '₹'
        active_users_cnt = sum(1 for u in user_rows if u['active'])
        avg_trips_per_user = round(len(all_trips) / active_users_cnt, 2) if active_users_cnt else 0.0
        shared_trips_count = len(all_trips.filtered(lambda t: t.is_public))
        cloned_trips_count = len(all_trips.filtered(lambda t: bool(t.cloned_from_id)))
        total_helpful_votes = sum(p.helpful_count or 0 for p in all_posts)

        all_trip_rows = [
            {
                'id': t.id,
                'name': t.name,
                'owner': t.owner_id.name or '',
                'dates': '%s – %s' % (t.date_start, t.date_end),
                'stops': t.stop_count,
                'total_cost': t.total_cost,
                'currency': t.currency_id.symbol or t.currency_id.name or symbol,
                'state': t.state,
                'is_public': t.is_public,
                'cloned_from': t.cloned_from_id.name if t.cloned_from_id else '',
            }
            for t in all_trips
        ]

        return request.render('gt_travel.page_admin_panel', {
            'nav_active': 'admin',
            'active_tab': active_tab,
            'symbol': symbol,
            'user_rows': user_rows,
            'city_rows': city_rows,
            'act_rows': act_rows,
            'all_trip_rows': all_trip_rows,
            'total_users': len(user_rows),
            'active_users': active_users_cnt,
            'total_trips': len(all_trips),
            'avg_trips_per_user': avg_trips_per_user,
            'shared_trips_count': shared_trips_count,
            'cloned_trips_count': cloned_trips_count,
            'total_helpful_votes': total_helpful_votes,
            'total_cities': len(city_rows),
            'total_activities': len(act_rows),
            'total_posts': len(all_posts),
            'total_planned_budget': sum(t.budget_limit for t in all_trips),
            'recent_trips': all_trips[:8],
            'analytics_json': json.dumps(analytics_payload),
            'notice': (kwargs.get('ok') or '').strip()[:200],
            'error': (kwargs.get('err') or '').strip()[:200],
        })

    @http.route('/admin/users/<int:user_id>/toggle', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_toggle_user(self, user_id, **post):
        me = request.env.user
        if not me.has_group('gt_travel.group_gt_admin'):
            return request.redirect('/trips/dashboard')
        if user_id in (1, 2, me.id):
            return request.redirect('/admin?tab=users&err=%s' % quote('Cannot archive system or current admin user.'))
        target = request.env['res.users'].sudo().with_context(active_test=False).browse(user_id)
        if not target.exists():
            return request.not_found()
        target.write({'active': not target.active})
        state_lbl = 'activated' if target.active else 'archived'
        return request.redirect('/admin?tab=users&ok=%s' % quote('%s has been %s.' % (target.name, state_lbl)))

    # ------------------------------------------------------------------
    # Website Analytics Dashboard (/analytics — works for Admin & Users!)
    # ------------------------------------------------------------------
    @http.route('/analytics', type='http', auth='user', website=True)
    def website_analytics(self, **kwargs):
        user = request.env.user
        is_admin = user.has_group('gt_travel.group_gt_admin')

        Trips = request.env['gt.trip'].sudo()
        Stops = request.env['gt.stop'].sudo()
        Cities = request.env['gt.city'].sudo()
        Activities = request.env['gt.activity'].sudo()
        Items = request.env['gt.itinerary.item'].sudo()
        Posts = request.env['gt.community.post'].sudo()
        Visitors = request.env['website.visitor'].sudo() if 'website.visitor' in request.env else None

        if is_admin:
            trips = Trips.search([], order='date_start desc, id desc')
            stops = Stops.search([])
            items = Items.search([])
            scope_title = 'Platform & Website Analytics'
            scope_sub = 'Live overview across all travelers, trips, destinations, budgets, and community stories.'
        else:
            trips = Trips.search([('owner_id', '=', user.id)], order='date_start desc, id desc')
            stops = Stops.search([('trip_id', 'in', trips.ids)])
            items = Items.search([('trip_id', 'in', trips.ids)])
            scope_title = 'Your Travel & Trip Analytics'
            scope_sub = 'Personal insights across your planned journeys, sections, budgets, and favorite destinations.'

        all_posts = Posts.search([])
        visitor_count = Visitors.search_count([]) if Visitors is not None else 0

        state_counts = Counter(t.state for t in trips)
        month_counts = Counter()
        for t in sorted(trips, key=lambda r: r.date_start or datetime.date.today()):
            key = t.date_start.strftime('%b %Y') if t.date_start else 'Undated'
            month_counts[key] += 1

        city_counter = Counter(s.city_id.name for s in stops if s.city_id)
        if not city_counter:
            for c in Cities.search([], order='popularity_score desc, name', limit=6):
                city_counter[c.name] = max(1, c.popularity_score or 1)
        top_cities = city_counter.most_common(6)

        act_cat_counts = Counter((it.activity_id.category or 'other').capitalize() for it in items if it.activity_id)
        if not act_cat_counts:
            for a in Activities.search([], limit=50):
                act_cat_counts[(a.category or 'other').capitalize()] += 1

        currency = request.env.company.currency_id
        symbol = currency.symbol or currency.name or '₹'

        total_budget = sum(t.budget_limit for t in trips)
        total_spend = sum(t.total_cost for t in trips)
        total_days = sum(t.duration_days for t in trips)
        avg_spend = (total_spend / len(trips)) if trips else 0.0

        analytics_payload = {
            'pie': {
                'labels': ['Draft', 'Upcoming', 'Ongoing', 'Completed'],
                'values': [
                    state_counts.get('draft', 0),
                    state_counts.get('upcoming', 0),
                    state_counts.get('ongoing', 0),
                    state_counts.get('completed', 0),
                ],
            },
            'line': {
                'labels': list(month_counts.keys())[-6:] or ['This Month'],
                'values': list(month_counts.values())[-6:] or [0],
            },
            'bar': {
                'labels': [name for name, _ in top_cities] or ['No Cities'],
                'values': [cnt for _, cnt in top_cities] or [0],
            },
        }

        return request.render('gt_travel.page_website_analytics', {
            'nav_active': 'analytics',
            'is_admin': is_admin,
            'scope_title': scope_title,
            'scope_sub': scope_sub,
            'symbol': symbol,
            'trip_count': len(trips),
            'stop_count': len(stops),
            'activity_count': len(items),
            'post_count': len(all_posts),
            'visitor_count': visitor_count,
            'total_budget': total_budget,
            'total_spend': total_spend,
            'total_days': total_days,
            'avg_spend': avg_spend,
            'top_cities': [{'name': n, 'count': c} for n, c in top_cities],
            'top_categories': [{'name': k, 'count': v} for k, v in act_cat_counts.most_common(6)],
            'recent_trips': trips[:6],
            'analytics_json': json.dumps(analytics_payload),
        })

    # ------------------------------------------------------------------
    # Events / Adventures Catalog (All 19 Curated Events)
    # ------------------------------------------------------------------
    @http.route('/adventures', type='http', auth='user', website=True)
    def adventures_catalog(self, **kwargs):
        currency = request.env.company.currency_id
        symbol = currency.symbol or currency.name or '₹'
        return request.render('gt_travel.page_adventures', {
            'nav_active': 'events',
            'events': EVENTS_CATALOG,
            'event_types': EVENT_TYPES,
            'event_regions': EVENT_REGIONS,
            'event_difficulties': EVENT_DIFFICULTIES,
            'symbol': symbol,
        })

    @http.route('/adventures/<string:slug>', type='http', auth='user', website=True)
    def adventure_detail(self, slug, **kwargs):
        detail = get_event_detail((slug or '').strip().lower())
        if not detail:
            return request.not_found()
        currency = request.env.company.currency_id
        symbol = currency.symbol or currency.name or '₹'
        default_date = ''
        if detail['months'] and detail['months'][0]['dates']:
            default_date = detail['months'][0]['dates'][0]['iso']
        return request.render('gt_travel.page_destination_detail', {
            'nav_active': 'events',
            'detail': detail,
            'place': detail['place'],
            'symbol': symbol,
            'default_date': default_date,
            'default_hub': detail['hubs'][0] if detail['hubs'] else None,
            'book_url': '/adventures/%s/book' % detail['place']['slug'],
            'similar_prefix': '/adventures/',
            'back_label': 'Events',
            'back_url': '/adventures',
            'notice': (kwargs.get('ok') or '').strip()[:200],
            'error': (kwargs.get('err') or '').strip()[:200],
        })

    @http.route('/adventures/<string:slug>/book', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def adventure_book(self, slug, **post):
        clean_slug = (slug or '').strip().lower()
        ev = EVENT_BY_SLUG.get(clean_slug)
        if not ev:
            return request.not_found()

        raw_date = (post.get('date_start') or '').strip()
        try:
            date_start = datetime.date.fromisoformat(raw_date) if raw_date else (datetime.date.today() + datetime.timedelta(days=14))
        except ValueError:
            date_start = datetime.date.today() + datetime.timedelta(days=14)
        date_end = date_start + datetime.timedelta(days=max(0, ev['days'] - 1))

        hub_city = (post.get('departure_hub') or '').strip()[:60]
        raw_budget = (post.get('budget_limit') or '').strip()
        try:
            budget_limit = float(raw_budget) if raw_budget else float(ev['price'])
        except ValueError:
            budget_limit = float(ev['price'])

        currency = request.env.company.currency_id
        desc = 'Event: %s (%s · %s)\n%s' % (ev['title'], ev['region'], ev['event_type'], ev['tagline'])
        if hub_city:
            desc += '\nJoining from: %s' % hub_city

        trip = request.env['gt.trip'].create({
            'name': ev['title'],
            'owner_id': request.env.user.id,
            'currency_id': currency.id,
            'date_start': date_start,
            'date_end': date_end,
            'budget_limit': max(0.0, budget_limit),
            'planning_style': 'packed' if ev['diff_level'] >= 4 else 'balanced',
            'description': desc,
            'state': 'upcoming' if date_start >= datetime.date.today() else 'draft',
        })
        created = build_event_trip(request.env, trip, clean_slug)
        return request.redirect('/trips/%d?ok=%s' % (
            trip.id,
            quote('Auto-built %d itinerary sections for %s.' % (created, ev['title'])),
        ))
