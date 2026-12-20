import datetime
import math

EVENT_TYPES = [
    'Snow Treks',
    'Road Trips',
    'Events with No Trekking',
    'Adventure Camps',
    'Family Special',
    'Weekend Treks',
]

EVENT_REGIONS = [
    'Uttarakhand',
    'Himachal Pradesh',
    'Rajasthan',
    'Sikkim',
    'Gujarat',
    'Keralam',
]

EVENT_DIFFICULTIES = [
    'Easy',
    'Easy to Moderate',
    'Moderate',
    'Moderate+',
    'Challenging',
]

DIFFICULTY_LEVELS = {
    'Easy': 1,
    'Easy to Moderate': 2,
    'Moderate': 3,
    'Moderate+': 4,
    'Challenging': 5,
}

EVENTS_CATALOG = [
    {
        'slug': 'kedarkantha-snow-trek',
        'title': 'Kedarkantha Snow Trek',
        'days': 5,
        'region': 'Uttarakhand',
        'tagline': 'The most popular Winter Trek of India',
        'price': 7999,
        'difficulty': 'Moderate',
        'event_type': 'Snow Treks',
        'popularity': 100,
        'months': ['Dec', 'Jan 2027', 'Feb 2027', 'Mar 2027'],
        'dates': ['25', '26', '27', '28', '29', '30'],
        'image': '/gt_travel/static/src/img/event_snow_trek.jpg',
        'city': 'Sankri',
    },
    {
        'slug': 'spiti-valley-road-trip',
        'title': 'Spiti Valley Road Trip',
        'days': 10,
        'region': 'Himachal Pradesh',
        'tagline': 'An Odyssey to the Middle Land!',
        'price': 16499,
        'difficulty': 'Moderate+',
        'event_type': 'Road Trips',
        'popularity': 96,
        'months': ['Dec', 'Jan 2027', 'Feb 2027', 'Apr 2027', 'May 2027'],
        'dates': ['26', '29'],
        'image': '/gt_travel/static/src/img/india_ladakh.jpg',
        'city': 'Kaza',
    },
    {
        'slug': 'snow-trekking-dalhousie',
        'title': 'Snow Trekking in Dalhousie',
        'days': 4,
        'region': 'Himachal Pradesh',
        'tagline': 'Inviting you to play in the lap of Mother Nature!',
        'price': 7500,
        'difficulty': 'Easy to Moderate',
        'event_type': 'Snow Treks',
        'popularity': 92,
        'months': ['Dec', 'Jan 2027', 'Feb 2027'],
        'dates': ['22', '23', '24', '25', '26', '27'],
        'image': '/gt_travel/static/src/img/event_snow_trek.jpg',
        'city': 'Dalhousie',
    },
    {
        'slug': 'jaisalmer-desert-camping',
        'title': 'Jaisalmer Desert Camping',
        'days': 3,
        'region': 'Rajasthan',
        'tagline': 'Experience the Desert Camping in Jaisalmer!',
        'price': 4499,
        'difficulty': 'Easy',
        'event_type': 'Weekend Treks',
        'popularity': 94,
        'months': ['Dec', 'Jan 2027', 'Feb 2027'],
        'dates': ['25', '29', '31'],
        'image': '/gt_travel/static/src/img/event_desert_camp.jpg',
        'city': 'Jaisalmer',
    },
    {
        'slug': 'brahmatal-trek',
        'title': 'Brahmatal Trek',
        'days': 5,
        'region': 'Uttarakhand',
        'tagline': 'Enjoy the Best Views of Mt Trishul and Mt Nanda Ghunti',
        'price': 8499,
        'difficulty': 'Moderate',
        'event_type': 'Snow Treks',
        'popularity': 90,
        'months': ['Dec', 'Jan 2027', 'Feb 2027', 'Mar 2027'],
        'dates': ['24', '25', '26', '28', '29', '30'],
        'image': '/gt_travel/static/src/img/hero_dolomites.jpg',
        'city': 'Lohajung',
    },
    {
        'slug': 'soulful-sikkim-darjeeling',
        'title': 'Soulful Sikkim with Darjeeling',
        'days': 10,
        'region': 'Sikkim',
        'tagline': 'Monasteries, Mountains & Meadows',
        'price': 14099,
        'difficulty': 'Moderate',
        'event_type': 'Road Trips',
        'popularity': 88,
        'months': ['Jan', 'Feb', 'Mar', 'Apr', 'May'],
        'dates': ['02', '10', '16', '24', '30'],
        'image': '/gt_travel/static/src/img/india_ladakh.jpg',
        'city': 'Gangtok',
    },
    {
        'slug': 'kuari-pass-trek',
        'title': 'Kuari Pass Trek',
        'days': 5,
        'region': 'Uttarakhand',
        'tagline': 'The Most Scenic Winter Trek of India',
        'price': 8999,
        'difficulty': 'Moderate',
        'event_type': 'Snow Treks',
        'popularity': 86,
        'months': ['Dec', 'Jan 2027', 'Feb 2027', 'Mar 2027'],
        'dates': ['25', '26', '27', '28', '29', '30'],
        'image': '/gt_travel/static/src/img/event_snow_trek.jpg',
        'city': 'Joshimath',
    },
    {
        'slug': 'chopta-chandrashila-trek',
        'title': 'Chopta Chandrashila Trek with Tungnath',
        'days': 4,
        'region': 'Uttarakhand',
        'tagline': 'A Mountain Day, A Lifetime Memory',
        'price': 7199,
        'difficulty': 'Easy to Moderate',
        'event_type': 'Snow Treks',
        'popularity': 84,
        'months': ['Dec', 'Jan 2027', 'Feb 2027', 'Mar 2027'],
        'dates': ['27', '29', '30', '31'],
        'image': '/gt_travel/static/src/img/india_varanasi.jpg',
        'city': 'Chopta',
    },
    {
        'slug': 'kasol-manali-adventure-camp',
        'title': 'Kasol Manali Adventure Camp',
        'days': 9,
        'region': 'Himachal Pradesh',
        'tagline': "Lost Yourself in the God's Own Valley",
        'price': 11999,
        'difficulty': 'Easy to Moderate',
        'event_type': 'Adventure Camps',
        'popularity': 93,
        'months': ['Dec', 'Jan 2027', 'Feb 2027', 'Mar 2027'],
        'dates': ['26', '27', '28', '29', '30', '31'],
        'image': '/gt_travel/static/src/img/region_lofoten.jpg',
        'city': 'Manali',
    },
    {
        'slug': 'starparty',
        'title': 'Starparty',
        'days': 2,
        'region': 'Gujarat',
        'tagline': 'Astronomy for Everyone!',
        'price': 2000,
        'difficulty': 'Easy',
        'event_type': 'Events with No Trekking',
        'popularity': 79,
        'months': ['Apr'],
        'dates': ['24'],
        'image': '/gt_travel/static/src/img/hero_dolomites.jpg',
        'city': 'Kutch',
    },
    {
        'slug': 'beyt-dwarka-beach-camping',
        'title': 'Beyt Dwarka Beach Camping',
        'days': 2,
        'region': 'Gujarat',
        'tagline': 'Your Next Adventure Begins by the Sea!',
        'price': 3599,
        'difficulty': 'Easy',
        'event_type': 'Weekend Treks',
        'popularity': 81,
        'months': ['Dec'],
        'dates': ['31'],
        'image': '/gt_travel/static/src/img/india_goa.jpg',
        'city': 'Dwarka',
    },
    {
        'slug': 'kerala-calling-varkala',
        'title': 'Kerala Calling with Varkala',
        'days': 8,
        'region': 'Keralam',
        'tagline': "God's Own Country!",
        'price': 14999,
        'difficulty': 'Easy',
        'event_type': 'Family Special',
        'popularity': 89,
        'months': ['Dec', 'Jan 2027'],
        'dates': ['26'],
        'image': '/gt_travel/static/src/img/india_kerala.jpg',
        'city': 'Varkala',
    },
    {
        'slug': 'gujarat-coastal-cycling',
        'title': 'Gujarat Coastal Cycling Expedition',
        'days': 15,
        'region': 'Gujarat',
        'tagline': '1400 km Cycling Expedition',
        'price': 4500,
        'difficulty': 'Challenging',
        'event_type': 'Adventure Camps',
        'popularity': 74,
        'months': ['Jan'],
        'dates': ['12'],
        'image': '/gt_travel/static/src/img/region_lisbon.jpg',
        'city': 'Bhavnagar',
    },
    {
        'slug': 'explore-himalayas-amritsar',
        'title': 'Explore Himalayas & Visit Amritsar',
        'days': 12,
        'region': 'Himachal Pradesh',
        'tagline': 'Exploring The Untouched Beauty Of Himalayas',
        'price': 15999,
        'difficulty': 'Easy to Moderate',
        'event_type': 'Family Special',
        'popularity': 82,
        'months': ['Mar', 'Apr', 'May', 'Jun', 'Jul'],
        'dates': ['16', '19', '23', '30'],
        'image': '/gt_travel/static/src/img/india_rajasthan.jpg',
        'city': 'Amritsar',
    },
    {
        'slug': 'manali-trekking-camp',
        'title': 'Manali Trekking Camp',
        'days': 9,
        'region': 'Himachal Pradesh',
        'tagline': 'Bhrigu Lake Trek',
        'price': 11999,
        'difficulty': 'Moderate',
        'event_type': 'Adventure Camps',
        'popularity': 85,
        'months': ['Mar', 'Apr', 'May', 'Jun'],
        'dates': ['18', '21', '25'],
        'image': '/gt_travel/static/src/img/hero_dolomites.jpg',
        'city': 'Manali',
    },
    {
        'slug': 'milky-way-odyssey',
        'title': 'Milky Way Odyssey',
        'days': 2,
        'region': 'Gujarat',
        'tagline': 'A journey into the heart of the galaxy.',
        'price': 3999,
        'difficulty': 'Easy',
        'event_type': 'Events with No Trekking',
        'popularity': 77,
        'months': ['Mar', 'Apr', 'May', 'Jun'],
        'dates': ['06'],
        'image': '/gt_travel/static/src/img/hero_dolomites.jpg',
        'city': 'Dholavira',
    },
    {
        'slug': 'orion-astro-camp',
        'title': 'Orion Astro Camp',
        'days': 2,
        'region': 'Gujarat',
        'tagline': 'Experience the adventure of a lifetime.',
        'price': 100,
        'difficulty': 'Easy',
        'event_type': 'Events with No Trekking',
        'popularity': 73,
        'months': ['Jan'],
        'dates': ['09'],
        'image': '/gt_travel/static/src/img/hero_dolomites.jpg',
        'city': 'Ahmedabad',
    },
    {
        'slug': 'dalhousie-dharamshala-camp',
        'title': 'Dalhousie & Dharamshala Adventure Camp',
        'days': 8,
        'region': 'Himachal Pradesh',
        'tagline': 'Treat Your Senses To An Ethereal Natural Escape',
        'price': 10899,
        'difficulty': 'Easy to Moderate',
        'event_type': 'Adventure Camps',
        'popularity': 80,
        'months': ['Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov'],
        'dates': ['14', '28'],
        'image': '/gt_travel/static/src/img/region_kansai.jpg',
        'city': 'Dharamshala',
    },
    {
        'slug': 'yulla-kanda-temple-trek',
        'title': 'Yulla Kanda Temple Trek',
        'days': 9,
        'region': 'Himachal Pradesh',
        'tagline': "World's Highest Krishna Temple",
        'price': 13999,
        'difficulty': 'Moderate+',
        'event_type': 'Snow Treks',
        'popularity': 76,
        'months': ['Apr', 'May', 'Jun'],
        'dates': ['17', '24'],
        'image': '/gt_travel/static/src/img/india_ladakh.jpg',
        'city': 'Kinnaur',
    },
]

EVENT_BY_SLUG = {e['slug']: e for e in EVENTS_CATALOG}

for _ev in EVENTS_CATALOG:
    _ev['diff_level'] = DIFFICULTY_LEVELS.get(_ev['difficulty'], 3)


def get_event_detail(slug):
    ev = EVENT_BY_SLUG.get(slug)
    if not ev:
        return None

    gallery = [ev['image']]
    for fallback in (
        '/gt_travel/static/src/img/event_snow_trek.jpg',
        '/gt_travel/static/src/img/event_desert_camp.jpg',
        '/gt_travel/static/src/img/hero_dolomites.jpg',
        '/gt_travel/static/src/img/india_ladakh.jpg',
        '/gt_travel/static/src/img/india_rajasthan.jpg',
    ):
        if fallback not in gallery:
            gallery.append(fallback)
    gallery = gallery[:5]

    hubs = [
        {'city': 'Ahmedabad', 'days_label': '%d Days' % ev['days'], 'price': ev['price'], 'mode': '3AC Train / Bus'},
        {'city': 'Mumbai', 'days_label': '%d Days' % (ev['days'] + 1), 'price': int(ev['price'] * 1.12), 'mode': 'Express Rail'},
        {'city': 'Delhi', 'days_label': '%d Days' % ev['days'], 'price': int(ev['price'] * 0.96), 'mode': 'Direct Volvo / Base'},
        {'city': 'Base Camp', 'days_label': '%d Days' % ev['days'], 'price': int(ev['price'] * 0.8), 'mode': 'Join at %s' % ev['city']},
    ]

    today = datetime.date.today()
    months = []
    for m_off in range(4):
        first = (today.replace(day=1) + datetime.timedelta(days=32 * m_off)).replace(day=1)
        dates = []
        for dv in (6, 13, 20, 27):
            try:
                dt = first.replace(day=dv)
            except ValueError:
                continue
            if dt >= today:
                dates.append({'day': dt.strftime('%d'), 'iso': dt.isoformat(), 'label': dt.strftime('%a, %d %b %Y')})
        if dates:
            months.append({'label': first.strftime('%B %Y'), 'key': first.strftime('%Y-%m'), 'dates': dates})

    day_cards = []
    for d in range(1, ev['days'] + 1):
        if d == 1:
            t, s = 'Departure & Assembly for %s' % ev['title'], 'Meet fellow explorers, complete gear briefing, and begin the scenic transfer toward %s (%s).' % (ev['city'], ev['region'])
        elif d == ev['days']:
            t, s = 'Return Journey & Journey Concludes', 'Morning reflections, group farewell breakfast, and comfortable return transfer with lifelong memories.'
        elif d == max(2, ev['days'] // 2 + 1):
            t, s = 'Signature Summit / Core Experience Day', 'Early sunrise push to the highlight of %s with guided pacing, photography stops, and celebratory evening campfire.' % ev['title']
        else:
            t, s = 'Explore %s Trail & Camp Life' % ev['city'], 'Unhurried guided exploration around %s, nourishing local meals, acclimatization walks, and stargazing at camp.' % ev['region']
        day_cards.append({
            'day_num': d,
            'city': ev['city'],
            'title': t,
            'summary': s,
            'activity_name': ev['title'] if d == max(2, ev['days'] // 2 + 1) else '%s Day %d Route' % (ev['city'], d),
            'duration': '4.0 hrs' if d == max(2, ev['days'] // 2 + 1) else '3.0 hrs',
            'image': gallery[(d - 1) % len(gallery)],
            'budget_hint': max(50, int(ev['price'] / max(1, ev['days']))),
            'highlights': ['Guided briefing', 'Regional meals', 'Scenic camp/stay'],
        })

    similar = [e for e in EVENTS_CATALOG if e['slug'] != slug and (e['region'] == ev['region'] or e['event_type'] == ev['event_type'])][:4]
    if len(similar) < 4:
        similar += [e for e in EVENTS_CATALOG if e['slug'] != slug and e not in similar][:4 - len(similar)]

    return {
        'place': {
            'slug': ev['slug'],
            'scope': 'india',
            'title': ev['title'],
            'country_label': 'India',
            'region': ev['region'],
            'default_days': ev['days'],
            'est_budget': ev['price'],
            'tagline': ev['tagline'],
            'season': ev['months'][0] if ev['months'] else 'Winter',
        },
        'event': ev,
        'gallery': gallery,
        'hubs': hubs,
        'months': months,
        'day_cards': day_cards,
        'attractions': [
            {'title': '%s Base Camp' % ev['city'], 'city': ev['city'], 'category': ev['event_type'], 'duration': 'Half day', 'image': gallery[0]},
            {'title': '%s Scenic Ridge' % ev['region'], 'city': ev['region'], 'category': 'Viewpoint', 'duration': '3.0 hrs', 'image': gallery[1]},
            {'title': 'Evening Campfire & Stories', 'city': ev['city'], 'category': 'Community', 'duration': '2.0 hrs', 'image': gallery[2]},
        ],
        'stays': [
            {'city': ev['city'], 'type': 'Tented Camp / Dorm / Boutique Stay', 'nights': max(1, ev['days'] - 1), 'image': gallery[0]},
        ],
        'similar': [
            {'slug': s['slug'], 'title': s['title'], 'default_days': s['days'], 'country_label': s['region'], 'est_budget': s['price'], 'image': s['image'], 'is_event': True}
            for s in similar
        ],
        'inclusions': [
            'Travel & transfers as per selected departure hub',
            'Clean stays in camps, tents, or dorms',
            'Nutritious regional meals during camp days',
            'Certified trek/event leaders & support volunteers',
            'Forest entry permits & basic first-aid kit',
            'Full editable GlobalTrotter itinerary & expense ledger',
        ],
        'exclusions': [
            'Food during transit / sightseeing beyond camp plan',
            'Personal gear rentals & camera/optional fees',
            'Personal shopping, tips, or insurance',
            'Anything not explicitly listed in Inclusions',
        ],
        'policies': [
            ev['event_type'],
            'Difficulty: %s' % ev['difficulty'],
            'Things to Carry',
            'Cancellation Policy',
            'Safety First-Aid Support',
        ],
        'difficulty': ev['difficulty'],
        'age_group': '15 – 45 years',
        'about_long': (
            '%s is a %d-day %s expedition across %s, India. %s '
            'Click Plan & Auto-Build Itinerary on the right to generate every day section, budget row, '
            'and activity schedule inside your personal GlobalTrotter planner.'
        ) % (ev['title'], ev['days'], ev['event_type'].lower(), ev['region'], ev['tagline']),
    }


def build_event_trip(env, trip, slug):
    """Auto-generate a 3-section trip itinerary for any of the 19 adventure events."""
    ev = EVENT_BY_SLUG.get(slug)
    if not ev:
        return 0

    Country = env['res.country'].sudo()
    City = env['gt.city'].sudo()
    Stop = env['gt.stop'].sudo()
    Activity = env['gt.activity'].sudo()
    Item = env['gt.itinerary.item'].sudo()
    Expense = env['gt.expense'].sudo()

    country = Country.search([('code', '=', 'IN')], limit=1) or Country.search([('name', 'ilike', 'India')], limit=1)
    if not country:
        return 0

    city = City.search([('name', '=ilike', ev['city']), ('country_id', '=', country.id)], limit=1)
    if not city:
        city = City.create({
            'name': ev['city'],
            'country_id': country.id,
            'currency_id': trip.currency_id.id,
            'region': ev['region'],
            'source_api': 'curated_event',
            'popularity_score': max(5, ev['popularity'] // 10),
        })

    total_days = max(1, (trip.date_end - trip.date_start).days + 1)
    n_sec = min(3, total_days)
    sec_defs = [
        ('Arrival & Base Camp Briefing', 0.35, 0.25, 0.15, 'Arrival in %s (%s), camp check-in, acclimatization & gear orientation.' % (ev['city'], ev['region'])),
        ('%s — Core Expedition' % ev['title'], 0.45, 0.15, 0.20, ev['tagline']),
        ('Wrap-Up & Return Transfer', 0.20, 0.60, 0.15, 'Morning sunrise view, farewell breakfast & return journey from %s.' % ev['city']),
    ][:n_sec]

    base_price = float(ev['price'])
    cursor = trip.date_start
    created = 0
    for idx, (s_title, stay_f, tr_f, meal_f, summary) in enumerate(sec_defs):
        if idx == n_sec - 1:
            s_end = trip.date_end
        else:
            span = max(1, total_days // n_sec)
            s_end = min(trip.date_end, cursor + datetime.timedelta(days=span - 1))
        if cursor > trip.date_end:
            cursor = trip.date_end
        stay_c = round(base_price * 0.45 * stay_f, 0)
        tr_c = round(base_price * 0.30 * tr_f, 0)
        meal_c = round(base_price * 0.25 * meal_f, 0)
        stop = Stop.create({
            'trip_id': trip.id,
            'city_id': city.id,
            'sequence': (idx + 1) * 10,
            'date_start': cursor,
            'date_end': s_end,
            'stay_cost': stay_c,
            'transport_cost': tr_c,
            'meal_budget': meal_c,
            'notes': '%s\n%s' % (s_title, summary),
        })
        created += 1
        for cat, lbl, amt in (
            ('stay', '%s Stay' % ev['city'], stay_c),
            ('transport', 'Transfer (%s)' % ev['title'], tr_c),
            ('meals', 'Camp Meals (%s)' % ev['city'], meal_c),
        ):
            if amt > 0:
                Expense.create({
                    'trip_id': trip.id,
                    'stop_id': stop.id,
                    'category': cat,
                    'label': lbl,
                    'currency_id': trip.currency_id.id,
                    'amount': amt,
                    'expense_date': cursor,
                    'is_estimated': True,
                })
        act_name = '%s — %s' % (ev['title'], s_title)
        act_cost = round(base_price * 0.08, 0)
        activity = Activity.search([('name', '=ilike', act_name), ('city_id', '=', city.id)], limit=1)
        if not activity:
            activity = Activity.create({
                'name': act_name[:120],
                'city_id': city.id,
                'category': 'adventure',
                'duration_hours': 3.5,
                'currency_id': trip.currency_id.id,
                'base_cost': act_cost,
                'description': summary,
                'is_custom': False,
            })
        item = Item.create({
            'stop_id': stop.id,
            'activity_id': activity.id,
            'currency_id': trip.currency_id.id,
            'scheduled_date': cursor,
            'start_time': 8.0 if idx == 1 else 10.0,
            'duration_hours': 3.5,
            'cost': act_cost,
            'sequence': 10,
        })
        if act_cost > 0:
            Expense.create({
                'trip_id': trip.id,
                'stop_id': stop.id,
                'itinerary_item_id': item.id,
                'category': 'activities',
                'label': act_name[:120],
                'currency_id': trip.currency_id.id,
                'amount': act_cost,
                'expense_date': cursor,
                'is_estimated': True,
            })
        cursor = min(trip.date_end, s_end + datetime.timedelta(days=1))

    if not trip.budget_limit or trip.budget_limit <= 0:
        est = sum(trip.sudo().expense_ids.mapped('amount_trip_currency'))
        trip.sudo().write({'budget_limit': math.ceil((max(est, base_price) * 1.1) / 500.0) * 500.0})
    return created
