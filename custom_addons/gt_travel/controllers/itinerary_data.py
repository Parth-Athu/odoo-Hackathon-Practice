import datetime
import math

INDIA_PLACES = [
    {
        'slug': 'rajasthan',
        'scope': 'india',
        'title': 'Jaipur & Udaipur',
        'country_label': 'India',
        'country_code': 'IN',
        'region': 'Rajasthan',
        'season': 'winter',
        'continent': 'India',
        'default_days': 6,
        'stops_count': 3,
        'est_budget': 42000,
        'tagline': 'Sandstone forts, heritage havelis & lake palaces',
        'meta': '6 days · 3 sections · Forts, bazaars & Lake Pichola',
        'image': '/gt_travel/static/src/img/india_rajasthan.jpg',
        'sections': [
            {
                'section_title': 'Pink City Arrival & Royal Forts',
                'city': 'Jaipur',
                'summary': 'Arrive via Jaipur rail/airport, check into a restored heritage haveli near Bani Park, explore Amber Fort, Hawa Mahal, and evening Johari Bazaar.',
                'stay_cost': 7500,
                'transport_cost': 3200,
                'meal_budget': 2800,
                'weight': 2,
                'activities': [
                    ('Amber Fort & Sheesh Mahal Tour', 'culture', 3.0, 900, 9.5),
                    ('Hawa Mahal & Old City Spice Walk', 'food', 2.5, 1100, 16.0),
                ],
            },
            {
                'section_title': 'Blue City Stopover & Stepwells',
                'city': 'Jodhpur',
                'summary': 'Scenic road transfer via Ajmer, boutique stay overlooking the old quarter, sunset views from Mehrangarh Fort, and Toorji Ka Jhalra stepwell cafe stop.',
                'stay_cost': 6800,
                'transport_cost': 3800,
                'meal_budget': 2400,
                'weight': 2,
                'activities': [
                    ('Mehrangarh Fort Audio Walk', 'sightseeing', 3.0, 800, 10.0),
                    ('Clock Tower Market & Rooftop Dinner', 'food', 2.5, 1400, 18.5),
                ],
            },
            {
                'section_title': 'Lake Pichola & Mewar Palaces',
                'city': 'Udaipur',
                'summary': 'Drive through Aravalli hills to Udaipur, lakeside boutique hotel check-in, private boat ride on Lake Pichola, City Palace tour, and farewell dinner.',
                'stay_cost': 9200,
                'transport_cost': 3400,
                'meal_budget': 3000,
                'weight': 2,
                'activities': [
                    ('City Palace & Jagdish Temple', 'culture', 3.0, 1000, 10.0),
                    ('Sunset Boat Cruise on Lake Pichola', 'sightseeing', 2.0, 1500, 17.0),
                ],
            },
        ],
    },
    {
        'slug': 'ladakh',
        'scope': 'india',
        'title': 'Leh & Ladakh',
        'country_label': 'India',
        'country_code': 'IN',
        'region': 'Himalayas',
        'season': 'summer',
        'continent': 'India',
        'default_days': 7,
        'stops_count': 3,
        'est_budget': 52000,
        'tagline': 'High mountain passes, monasteries & turquoise lakes',
        'meta': '7 days · 3 sections · Khardung La, Nubra & Pangong',
        'image': '/gt_travel/static/src/img/india_ladakh.jpg',
        'sections': [
            {
                'section_title': 'Leh Acclimatization & Monasteries',
                'city': 'Leh',
                'summary': 'Morning flight into Leh (3,500m), rest and hydrate at a warm ladakhi guesthouse, gentle sunset visit to Shanti Stupa and Leh Palace market.',
                'stay_cost': 8000,
                'transport_cost': 4500,
                'meal_budget': 3000,
                'weight': 2,
                'activities': [
                    ('Shanti Stupa & Leh Palace Sunset', 'sightseeing', 2.5, 400, 16.5),
                    ('Thiksey Monastery Morning Chants', 'culture', 3.0, 800, 8.0),
                ],
            },
            {
                'section_title': 'Khardung La & Nubra Valley Dunes',
                'city': 'Nubra Valley',
                'summary': 'Cross iconic Khardung La pass in a private SUV, stay at a riverside eco-camp in Hunder, visit Diskit Monastery, and watch golden dunes at dusk.',
                'stay_cost': 9500,
                'transport_cost': 6800,
                'meal_budget': 3200,
                'weight': 3,
                'activities': [
                    ('Diskit Gompa & Maitreya Buddha', 'culture', 2.0, 500, 14.0),
                    ('Hunder Sand Dunes Evening Walk', 'adventure', 2.5, 1200, 17.0),
                ],
            },
            {
                'section_title': 'Pangong Tso Alpine Lake Camp',
                'city': 'Pangong',
                'summary': 'Drive via Shyok River route to Pangong Lake, lakefront wooden cottage stay, stargazing under crisp Himalayan skies, and sunrise lakeside walk.',
                'stay_cost': 8500,
                'transport_cost': 5500,
                'meal_budget': 2800,
                'weight': 2,
                'activities': [
                    ('Pangong Shoreline Photo Walk', 'sightseeing', 2.5, 300, 7.0),
                    ('Chang La Pass Return Drive', 'adventure', 4.0, 1000, 11.0),
                ],
            },
        ],
    },
    {
        'slug': 'kerala',
        'scope': 'india',
        'title': 'Munnar & Alleppey',
        'country_label': 'India',
        'country_code': 'IN',
        'region': 'Kerala',
        'season': 'autumn',
        'continent': 'India',
        'default_days': 5,
        'stops_count': 3,
        'est_budget': 34000,
        'tagline': 'Emerald tea gardens, spice hills & backwater houseboats',
        'meta': '5 days · 3 sections · Fort Kochi, Munnar & houseboat',
        'image': '/gt_travel/static/src/img/india_kerala.jpg',
        'sections': [
            {
                'section_title': 'Fort Kochi Heritage & Fishing Nets',
                'city': 'Kochi',
                'summary': 'Arrive in Cochin, stay in a quiet colonial courtyard inn in Fort Kochi, stroll past Chinese fishing nets, spice warehouses, and art cafes.',
                'stay_cost': 5200,
                'transport_cost': 2000,
                'meal_budget': 2200,
                'weight': 1,
                'activities': [
                    ('Fort Kochi & Jew Town Walk', 'culture', 3.0, 700, 10.0),
                    ('Kathakali Evening Performance', 'culture', 2.0, 800, 18.0),
                ],
            },
            {
                'section_title': 'Munnar Tea Estates & Mist Trails',
                'city': 'Munnar',
                'summary': 'Scenic climb through waterfalls into the Western Ghats, hill-view plantation resort, guided tea tasting, and sunrise ridge drive.',
                'stay_cost': 7200,
                'transport_cost': 3400,
                'meal_budget': 2600,
                'weight': 2,
                'activities': [
                    ('Eravikulam National Park Safari', 'adventure', 3.5, 900, 8.5),
                    ('Tea Museum & Estate Tasting', 'food', 2.0, 600, 14.5),
                ],
            },
            {
                'section_title': 'Alleppey Houseboat Backwaters',
                'city': 'Alleppey',
                'summary': 'Board a private wooden kettuvallam houseboat, cruise palm-fringed canals and paddy villages, enjoy freshly cooked Karimeen lunch onboard.',
                'stay_cost': 8800,
                'transport_cost': 2500,
                'meal_budget': 1800,
                'weight': 2,
                'activities': [
                    ('Vembanad Canal Canoe Ride', 'sightseeing', 2.5, 1100, 15.5),
                    ('Marari Beach Quiet Sunset', 'sightseeing', 2.0, 400, 17.5),
                ],
            },
        ],
    },
    {
        'slug': 'goa',
        'scope': 'india',
        'title': 'North & South Goa',
        'country_label': 'India',
        'country_code': 'IN',
        'region': 'Konkan Coast',
        'season': 'winter',
        'continent': 'India',
        'default_days': 5,
        'stops_count': 3,
        'est_budget': 28000,
        'tagline': 'Portuguese lanes, coastal cliffs & golden Arabian sunsets',
        'meta': '5 days · 3 sections · Fontainhas, North forts & Palolem',
        'image': '/gt_travel/static/src/img/india_goa.jpg',
        'sections': [
            {
                'section_title': 'Panjim & Fontainhas Latin Quarter',
                'city': 'Panaji',
                'summary': 'Check into a restored Portuguese townhouse in Fontainhas, walk pastel-tiled lanes, visit Old Goa basilicas, and dine on Goan seafood.',
                'stay_cost': 4800,
                'transport_cost': 1600,
                'meal_budget': 2200,
                'weight': 1,
                'activities': [
                    ('Fontainhas Heritage Photo Walk', 'culture', 2.5, 600, 9.5),
                    ('Old Goa Basilica & Museum', 'culture', 2.0, 400, 14.0),
                ],
            },
            {
                'section_title': 'North Goa Forts & Coastal Cafes',
                'city': 'Assagao',
                'summary': 'Boutique villa stay in leafy Assagao, scooter rental along Vagator cliffs, Chapora Fort viewpoint, and relaxed sunset cafes in Morjim.',
                'stay_cost': 6400,
                'transport_cost': 2100,
                'meal_budget': 2800,
                'weight': 2,
                'activities': [
                    ('Fort Aguada & Chapora Trail', 'sightseeing', 3.0, 500, 10.0),
                    ('Anjuna Flea Market & Sunset Deck', 'shopping', 2.5, 1000, 16.5),
                ],
            },
            {
                'section_title': 'Palolem Bay & Backwater Kayaking',
                'city': 'Palolem',
                'summary': 'Head south to calm crescent beaches, eco-friendly beach cottage stay, sunrise kayaking in Cola lagoon, and cliffside farewell dinner.',
                'stay_cost': 5600,
                'transport_cost': 2200,
                'meal_budget': 2400,
                'weight': 2,
                'activities': [
                    ('Cola Lagoon Morning Kayak', 'adventure', 2.5, 1200, 8.0),
                    ('Butterfly Beach Boat Excursion', 'sightseeing', 2.5, 1100, 15.0),
                ],
            },
        ],
    },
    {
        'slug': 'varanasi',
        'scope': 'india',
        'title': 'Varanasi & Rishikesh',
        'country_label': 'India',
        'country_code': 'IN',
        'region': 'Ganges Valley',
        'season': 'spring',
        'continent': 'India',
        'default_days': 6,
        'stops_count': 3,
        'est_budget': 32000,
        'tagline': 'Sunrise river ghats, sacred evening aarti & Himalayan foothills',
        'meta': '6 days · 3 sections · Kashi ghats, Sarnath & Rishikesh',
        'image': '/gt_travel/static/src/img/india_varanasi.jpg',
        'sections': [
            {
                'section_title': 'Old Kashi Ghats & Ganga Aarti',
                'city': 'Varanasi',
                'summary': 'River-facing heritage stay near Assi Ghat, sunrise rowboat gliding along ancient sandstone steps, narrow temple lanes, and Dashashwamedh evening Aarti.',
                'stay_cost': 6400,
                'transport_cost': 2200,
                'meal_budget': 2400,
                'weight': 2,
                'activities': [
                    ('Sunrise Wooden Boat Ride', 'sightseeing', 2.0, 900, 6.0),
                    ('Dashashwamedh Ganga Aarti', 'culture', 2.0, 500, 18.0),
                ],
            },
            {
                'section_title': 'Sarnath Stupa & Silk Looms',
                'city': 'Sarnath',
                'summary': 'Quiet morning excursion to Buddhist Dhamek Stupa and archaeological museum, afternoon Banarasi handloom weaver studio visit and street chaat tour.',
                'stay_cost': 4600,
                'transport_cost': 1800,
                'meal_budget': 2000,
                'weight': 2,
                'activities': [
                    ('Sarnath Stupa & Museum Walk', 'culture', 2.5, 500, 9.5),
                    ('Banarasi Silk & Street Food Trail', 'food', 3.0, 1100, 15.5),
                ],
            },
            {
                'section_title': 'Rishikesh Foothills & Riverfront',
                'city': 'Rishikesh',
                'summary': 'Overnight train or flight connection to Dehradun, riverside retreat in Tapovan, gentle morning yoga, Laxman Jhula cafes, and Triveni Ghat sunset.',
                'stay_cost': 6800,
                'transport_cost': 4200,
                'meal_budget': 2200,
                'weight': 2,
                'activities': [
                    ('Morning Ganga River Rafting', 'adventure', 3.0, 1400, 9.0),
                    ('Beatles Ashram & Triveni Aarti', 'culture', 2.5, 600, 16.0),
                ],
            },
        ],
    },
]

WORLD_PLACES = [
    {
        'slug': 'kansai',
        'scope': 'world',
        'title': 'Kansai, Japan',
        'country_label': 'Japan',
        'country_code': 'JP',
        'region': 'Kansai',
        'season': 'autumn',
        'continent': 'Asia',
        'default_days': 7,
        'stops_count': 3,
        'est_budget': 145000,
        'tagline': 'Machiya lanes, autumn maple temples & local rail lines',
        'meta': '7 days · 3 sections · Kyoto, Nara & Osaka kitchens',
        'image': '/gt_travel/static/src/img/region_kansai.jpg',
        'sections': [
            {
                'section_title': 'Kyoto Machiya & Eastern Temples',
                'city': 'Kyoto',
                'summary': 'Check into a wooden machiya townhouse near Higashiyama, walk Kiyomizu-dera and Philosopher Path at dawn, evening lantern stroll in Gion.',
                'stay_cost': 42000,
                'transport_cost': 12000,
                'meal_budget': 14000,
                'weight': 3,
                'activities': [
                    ('Higashiyama & Kiyomizu Dawn Walk', 'culture', 3.0, 2200, 7.5),
                    ('Matcha Tea Ceremony in Gion', 'food', 1.5, 4500, 15.0),
                ],
            },
            {
                'section_title': 'Nara Forest Shrines Day Base',
                'city': 'Nara',
                'summary': 'Short JR local rail ride south, stay in quiet Naramachi ryokan, visit Todai-ji bronze Buddha and stroll mossy lantern paths of Kasuga Taisha.',
                'stay_cost': 22000,
                'transport_cost': 6500,
                'meal_budget': 7500,
                'weight': 2,
                'activities': [
                    ('Todai-ji Temple & Nara Park', 'sightseeing', 3.0, 1800, 9.5),
                    ('Kasuga Taisha Lantern Walk', 'culture', 2.0, 1200, 14.5),
                ],
            },
            {
                'section_title': 'Osaka Markets & Neon Evenings',
                'city': 'Osaka',
                'summary': 'Express rail to Namba, modern boutique hotel stay, morning Osaka Castle park jog, Kuromon Market tastings, and Dotonbori canal dinner.',
                'stay_cost': 24000,
                'transport_cost': 6800,
                'meal_budget': 10200,
                'weight': 2,
                'activities': [
                    ('Kuromon Market Tasting Tour', 'food', 2.5, 4200, 11.5),
                    ('Dotonbori Canal Evening Walk', 'nightlife', 2.0, 2000, 19.0),
                ],
            },
        ],
    },
    {
        'slug': 'oaxaca',
        'scope': 'world',
        'title': 'Oaxaca, Mexico',
        'country_label': 'Mexico',
        'country_code': 'MX',
        'region': 'Oaxaca Valley',
        'season': 'spring',
        'continent': 'Americas',
        'default_days': 6,
        'stops_count': 3,
        'est_budget': 92000,
        'tagline': 'Terracotta courtyards, craft markets & cloud forests',
        'meta': '6 days · 3 sections · Centro, Monte Albán & Sierra Norte',
        'image': '/gt_travel/static/src/img/region_oaxaca.jpg',
        'sections': [
            {
                'section_title': 'Centro Histórico & Craft Markets',
                'city': 'Oaxaca',
                'summary': 'Stay in a sunlit terracotta courtyard hotel near Santo Domingo, explore ethnobotanical gardens, Benito Juárez market, and mole tasting dinner.',
                'stay_cost': 22000,
                'transport_cost': 8000,
                'meal_budget': 10000,
                'weight': 2,
                'activities': [
                    ('Santo Domingo & Botanical Garden', 'culture', 2.5, 2500, 9.5),
                    ('Oaxacan Mole & Market Tour', 'food', 3.0, 4800, 14.0),
                ],
            },
            {
                'section_title': 'Monte Albán & Artisan Valleys',
                'city': 'Tlacolula',
                'summary': 'Day circuit to hilltop Zapotec ruins of Monte Albán, family-run pottery workshop in San Bartolo Coyotepec, and small-batch palenque tasting.',
                'stay_cost': 14000,
                'transport_cost': 7200,
                'meal_budget': 6800,
                'weight': 2,
                'activities': [
                    ('Monte Albán Ruins Guided Walk', 'culture', 3.0, 3200, 8.5),
                    ('Artisan Mezcal & Clay Studio', 'food', 2.5, 3800, 15.0),
                ],
            },
            {
                'section_title': 'Sierra Norte Cloud Forest Cabins',
                'city': 'Cuajimoloyas',
                'summary': 'Mountain transfer into Pueblos Mancomunados, cozy wood-stove cabin stay, guided pine forest suspension bridge hike, and trout lunch.',
                'stay_cost': 12000,
                'transport_cost': 6500,
                'meal_budget': 5500,
                'weight': 2,
                'activities': [
                    ('Cloud Forest Ridge Hike', 'adventure', 4.0, 2900, 8.0),
                    ('Village Bakery & Sunset Mirador', 'sightseeing', 2.0, 1500, 16.5),
                ],
            },
        ],
    },
    {
        'slug': 'lisbon',
        'scope': 'world',
        'title': 'Lisbon Coast',
        'country_label': 'Portugal',
        'country_code': 'PT',
        'region': 'Tagus & Atlantic',
        'season': 'summer',
        'continent': 'Europe',
        'default_days': 6,
        'stops_count': 3,
        'est_budget': 118000,
        'tagline': 'Tiled hillside alleys, coastal tramways & golden cliffs',
        'meta': '6 days · 3 sections · Alfama, Sintra palaces & Cascais',
        'image': '/gt_travel/static/src/img/region_lisbon.jpg',
        'sections': [
            {
                'section_title': 'Alfama Tiles & Tagus Miradouros',
                'city': 'Lisbon',
                'summary': 'Boutique apartment overlooking terracotta roofs in Alfama, vintage Tram 28 ride, Belém riverside pastries, and acoustic Fado evening.',
                'stay_cost': 29000,
                'transport_cost': 9000,
                'meal_budget': 12000,
                'weight': 2,
                'activities': [
                    ('Alfama & Miradouro Walk', 'sightseeing', 2.5, 2200, 10.0),
                    ('Evening Fado & Tapas Supper', 'nightlife', 2.5, 5800, 19.5),
                ],
            },
            {
                'section_title': 'Sintra Palaces & Misty Forests',
                'city': 'Sintra',
                'summary': 'Morning commuter train to Sintra hills, historic quinta guesthouse stay, colorful Pena Palace terraces, and Quinta da Regaleira gardens.',
                'stay_cost': 20000,
                'transport_cost': 6500,
                'meal_budget': 8500,
                'weight': 2,
                'activities': [
                    ('Pena Palace & Moorish Walls', 'culture', 3.5, 4200, 9.0),
                    ('Quinta da Regaleira Initiation Well', 'sightseeing', 2.0, 2600, 14.5),
                ],
            },
            {
                'section_title': 'Cascais Cliffs & Atlantic Coast',
                'city': 'Cascais',
                'summary': 'Coastal drive along Cabo da Roca lighthouse, sunny seaside villa check-in, cycling along Boca do Inferno cliffs, and grilled fish dinner.',
                'stay_cost': 21000,
                'transport_cost': 5200,
                'meal_budget': 6800,
                'weight': 2,
                'activities': [
                    ('Guincho Coastal Bike Ride', 'adventure', 3.0, 2800, 10.0),
                    ('Cabo da Roca Sunset Viewpoint', 'sightseeing', 2.0, 1600, 18.0),
                ],
            },
        ],
    },
    {
        'slug': 'lofoten',
        'scope': 'world',
        'title': 'Lofoten, Norway',
        'country_label': 'Norway',
        'country_code': 'NO',
        'region': 'Arctic Archipelago',
        'season': 'summer',
        'continent': 'Europe',
        'default_days': 6,
        'stops_count': 3,
        'est_budget': 168000,
        'tagline': 'Granite fjord peaks, red rorbuer cabins & calm bays',
        'meta': '6 days · 3 sections · Svolvær, Henningsvær & Reine',
        'image': '/gt_travel/static/src/img/region_lofoten.jpg',
        'sections': [
            {
                'section_title': 'Svolvær Arrival & Harbour Cabins',
                'city': 'Svolvær',
                'summary': 'Scenic ferry or flight into Lofoten, pick up coastal rental car, stay at waterfront timber hotel, explore harbor galleries and cod drying racks.',
                'stay_cost': 36000,
                'transport_cost': 16000,
                'meal_budget': 14000,
                'weight': 2,
                'activities': [
                    ('Trollfjord Scenic Rib Boat', 'adventure', 2.5, 9500, 11.0),
                    ('Harbour Fish Soup Dinner', 'food', 1.5, 4200, 18.5),
                ],
            },
            {
                'section_title': 'Henningsvær Island & Ridge Views',
                'city': 'Henningsvær',
                'summary': 'Drive along turquoise bridges to the tiny fishing village of Henningsvær, boutique pier stay, KaviarFactory art stop, and coastal bakery mornings.',
                'stay_cost': 30000,
                'transport_cost': 9500,
                'meal_budget': 12500,
                'weight': 2,
                'activities': [
                    ('Festvågtind Ridge Panorama Hike', 'adventure', 3.5, 1000, 9.5),
                    ('Henningsvær Pier Gallery Walk', 'culture', 2.0, 2400, 15.0),
                ],
            },
            {
                'section_title': 'Reine Fjord & Classic Rorbuer Stay',
                'city': 'Reine',
                'summary': 'Iconic red wooden cabin perched above glassy fjord waters, morning kayaking beneath Olstinden peak, and twilight drive to Å village.',
                'stay_cost': 34000,
                'transport_cost': 7500,
                'meal_budget': 8500,
                'weight': 2,
                'activities': [
                    ('Reinebringen Staircase Ascent', 'adventure', 3.0, 1000, 8.5),
                    ('Calm Fjord Sea Kayak', 'adventure', 2.5, 7200, 14.5),
                ],
            },
        ],
    },
    {
        'slug': 'marrakech',
        'scope': 'world',
        'title': 'Marrakech & Atlas',
        'country_label': 'Morocco',
        'country_code': 'MA',
        'region': 'Atlas Foothills',
        'season': 'autumn',
        'continent': 'Africa',
        'default_days': 6,
        'stops_count': 3,
        'est_budget': 98000,
        'tagline': 'Carved riad courtyards, cedar souks & High Atlas passes',
        'meta': '6 days · 3 sections · Medina riads, gardens & Imlil',
        'image': '/gt_travel/static/src/img/region_marrakech.jpg',
        'sections': [
            {
                'section_title': 'Medina Riad & Lantern Souks',
                'city': 'Marrakech',
                'summary': 'Arrive into a serene courtyard riad with orange blossom fountain, guided walk through Bahia Palace, spice markets, and rooftop tagine dinner.',
                'stay_cost': 24000,
                'transport_cost': 7500,
                'meal_budget': 9500,
                'weight': 2,
                'activities': [
                    ('Bahia Palace & Ben Youssef Madrasa', 'culture', 3.0, 2600, 9.5),
                    ('Spice Market & Souk Artisan Walk', 'shopping', 2.5, 2200, 15.0),
                ],
            },
            {
                'section_title': 'Majorelle Gardens & Hammam Calm',
                'city': 'Gueliz',
                'summary': 'Early entry to cobalt-blue Jardin Majorelle, Berber museum visit, afternoon traditional hammam & mint tea ritual, contemporary gallery walk.',
                'stay_cost': 17000,
                'transport_cost': 5200,
                'meal_budget': 7800,
                'weight': 2,
                'activities': [
                    ('Jardin Majorelle & YSL Museum', 'sightseeing', 2.5, 3400, 8.5),
                    ('Traditional Hammam Spa Session', 'other', 2.0, 4800, 14.5),
                ],
            },
            {
                'section_title': 'Imlil Valley & High Atlas Kasbah',
                'city': 'Imlil',
                'summary': 'Scenic ascent into the High Atlas mountains, terrace kasbah lodge stay, guided walnut-grove hike to Berber villages, and fresh hearth bread.',
                'stay_cost': 15500,
                'transport_cost': 6500,
                'meal_budget': 5000,
                'weight': 2,
                'activities': [
                    ('Atlas Berber Village Hike', 'adventure', 4.0, 3200, 9.0),
                    ('Mountain Mint Tea Sunset Terrace', 'sightseeing', 1.5, 1000, 17.0),
                ],
            },
        ],
    },
]

ALL_PLACES = INDIA_PLACES + WORLD_PLACES
PLACE_BY_SLUG = {p['slug']: p for p in ALL_PLACES}

SUGGESTIONS_DATA = [
    {
        'slug': 'rajasthan',
        'scope': 'india',
        'title': 'Amber Fort & Lake Pichola Cruise',
        'place': 'Jaipur & Udaipur',
        'category': 'India · Heritage',
        'desc': 'Three-section royal circuit across Jaipur, Jodhpur stepwells, and sunset boats in Udaipur.',
        'image': '/gt_travel/static/src/img/india_rajasthan.jpg',
    },
    {
        'slug': 'ladakh',
        'scope': 'india',
        'title': 'Khardung La & Pangong Lake Camp',
        'place': 'Leh & Ladakh',
        'category': 'India · Himalayas',
        'desc': 'Acclimatized mountain drive covering Leh monasteries, Nubra dunes, and alpine Pangong Tso.',
        'image': '/gt_travel/static/src/img/india_ladakh.jpg',
    },
    {
        'slug': 'kerala',
        'scope': 'india',
        'title': 'Munnar Tea Hills & Houseboat',
        'place': 'Munnar & Alleppey',
        'category': 'India · Backwaters',
        'desc': 'Fort Kochi art walk, misty Western Ghat tea estates, and private Alleppey houseboat night.',
        'image': '/gt_travel/static/src/img/india_kerala.jpg',
    },
    {
        'slug': 'goa',
        'scope': 'india',
        'title': 'Fontainhas Lanes & Cola Lagoon Kayak',
        'place': 'North & South Goa',
        'category': 'India · Coast',
        'desc': 'Pastel Portuguese quarters, cliffside forts, and serene southern bay kayaking.',
        'image': '/gt_travel/static/src/img/india_goa.jpg',
    },
    {
        'slug': 'varanasi',
        'scope': 'india',
        'title': 'Sunrise Ghats & Rishikesh Riverfront',
        'place': 'Varanasi & Rishikesh',
        'category': 'India · Spiritual',
        'desc': 'Morning Ganga boat ride, evening aarti, Sarnath stupa, and Himalayan foothill retreat.',
        'image': '/gt_travel/static/src/img/india_varanasi.jpg',
    },
    {
        'slug': 'kansai',
        'scope': 'world',
        'title': 'Higashiyama Machiya & Rail Loop',
        'place': 'Kansai, Japan',
        'category': 'World · Culture',
        'desc': 'Autumn maple alleys in Kyoto, deer shrines in Nara, and night kitchens in Osaka.',
        'image': '/gt_travel/static/src/img/region_kansai.jpg',
    },
    {
        'slug': 'oaxaca',
        'scope': 'world',
        'title': 'Oaxacan Courtyards & Sierra Norte',
        'place': 'Oaxaca, Mexico',
        'category': 'World · Craft',
        'desc': 'Artisan markets, Monte Albán hilltop ruins, and misty cloud-forest cabins.',
        'image': '/gt_travel/static/src/img/region_oaxaca.jpg',
    },
    {
        'slug': 'lisbon',
        'scope': 'world',
        'title': 'Alfama Tram, Sintra & Cascais',
        'place': 'Lisbon Coast',
        'category': 'World · Coastal',
        'desc': 'Tiled stairways, hilltop Pena Palace, and Atlantic cliff cycling routes.',
        'image': '/gt_travel/static/src/img/region_lisbon.jpg',
    },
    {
        'slug': 'lofoten',
        'scope': 'world',
        'title': 'Reine Fjord Kayak & Rorbuer Stay',
        'place': 'Lofoten, Norway',
        'category': 'World · Adventure',
        'desc': 'Granite ridge hikes, quiet turquoise bays, and wooden waterfront fishing cabins.',
        'image': '/gt_travel/static/src/img/region_lofoten.jpg',
    },
    {
        'slug': 'marrakech',
        'scope': 'world',
        'title': 'Medina Riad & High Atlas Pass',
        'place': 'Marrakech & Atlas',
        'category': 'World · Heritage',
        'desc': 'Carved plaster arches, spice souks, hammam ritual, and Berber village trails.',
        'image': '/gt_travel/static/src/img/region_marrakech.jpg',
    },
]


def match_place_slug(text):
    low = (text or '').strip().lower()
    if not low:
        return None
    if low in PLACE_BY_SLUG:
        return low
    keyword_map = [
        ('rajasthan', ('jaipur', 'udaipur', 'jodhpur', 'rajasthan')),
        ('ladakh', ('ladakh', 'leh', 'pangong', 'nubra')),
        ('kerala', ('kerala', 'munnar', 'alleppey', 'kochi', 'alappuzha')),
        ('goa', ('goa', 'panaji', 'palolem', 'assagao')),
        ('varanasi', ('varanasi', 'rishikesh', 'kashi', 'sarnath')),
        ('kansai', ('kansai', 'kyoto', 'osaka', 'nara', 'japan')),
        ('oaxaca', ('oaxaca', 'sierra norte', 'mexico', 'monte')),
        ('lisbon', ('lisbon', 'sintra', 'cascais', 'portugal', 'alfama')),
        ('lofoten', ('lofoten', 'norway', 'reine', 'svolv')),
        ('marrakech', ('marrakech', 'morocco', 'atlas', 'imlil')),
    ]
    for slug, words in keyword_map:
        if any(w in low for w in words):
            return slug
    return None


def pick_place_image(text, idx=0):
    slug = match_place_slug(text)
    if slug:
        return PLACE_BY_SLUG[slug]['image']
    low = (text or '').lower()
    if any(k in low for k in ('dolomites', 'italy', 'alps', 'mountain')):
        return '/gt_travel/static/src/img/hero_dolomites.jpg'
    pool = [p['image'] for p in ALL_PLACES]
    return pool[idx % len(pool)]


def _allocate_date_ranges(start_date, end_date, sections):
    total_days = max(1, (end_date - start_date).days + 1)
    n = len(sections)
    if total_days == 1:
        return [(start_date, start_date) for _ in range(n)]
    if total_days < n:
        ranges = []
        for idx in range(n):
            d = start_date + datetime.timedelta(days=min(idx, total_days - 1))
            ranges.append((d, d))
        return ranges

    total_weight = sum(s.get('weight', 1) for s in sections)
    allocs = [max(1, int(round((s.get('weight', 1) / total_weight) * total_days))) for s in sections]
    # Balance rounding drift
    while sum(allocs) > total_days:
        max_idx = max(range(n), key=lambda i: allocs[i])
        if allocs[max_idx] > 1:
            allocs[max_idx] -= 1
        else:
            break
    while sum(allocs) < total_days:
        min_idx = min(range(n), key=lambda i: allocs[i])
        allocs[min_idx] += 1

    ranges = []
    cursor = start_date
    for span in allocs:
        s_end = cursor + datetime.timedelta(days=span - 1)
        if s_end > end_date:
            s_end = end_date
        ranges.append((cursor, s_end))
        cursor = min(end_date, s_end + datetime.timedelta(days=1))
    return ranges


def build_trip_itinerary(env, trip, slug):
    """Auto-generate curated gt.city, gt.stop, gt.activity, gt.itinerary.item, and gt.expense rows."""
    place = PLACE_BY_SLUG.get(slug)
    if not place:
        return 0

    Country = env['res.country'].sudo()
    City = env['gt.city'].sudo()
    Stop = env['gt.stop'].sudo()
    Activity = env['gt.activity'].sudo()
    Item = env['gt.itinerary.item'].sudo()
    Expense = env['gt.expense'].sudo()

    country = Country.search([('code', '=', place['country_code'])], limit=1)
    if not country:
        country = Country.search([('name', 'ilike', place['country_label'])], limit=1)
    if not country:
        return 0

    # If user picked a non-INR currency for an INR-priced template, convert gently via fx rate
    scale = 1.0
    inr = env['res.currency'].sudo().with_context(active_test=False).search([('name', '=', 'INR')], limit=1)
    if inr and trip.currency_id.id != inr.id:
        rate, _, _ = env['gt.fx.rate'].sudo().get_rate('INR', trip.currency_id.name)
        if rate and rate > 0:
            scale = rate

    def _money(val):
        return round(float(val) * scale, 0)

    ranges = _allocate_date_ranges(trip.date_start, trip.date_end, place['sections'])
    seq_base = (max(trip.stop_ids.mapped('sequence')) + 10) if trip.stop_ids else 10
    total_created = 0

    for idx, sec in enumerate(place['sections']):
        city = City.search([
            ('name', '=ilike', sec['city']),
            ('country_id', '=', country.id),
        ], limit=1)
        if not city:
            city = City.create({
                'name': sec['city'],
                'country_id': country.id,
                'currency_id': trip.currency_id.id,
                'region': place['region'],
                'source_api': 'curated',
                'popularity_score': 5,
            })

        s_start, s_end = ranges[idx]
        stay_cost = _money(sec['stay_cost'])
        transport_cost = _money(sec['transport_cost'])
        meal_budget = _money(sec['meal_budget'])
        notes = '%s\n%s' % (sec['section_title'], sec['summary'])

        stop = Stop.create({
            'trip_id': trip.id,
            'city_id': city.id,
            'sequence': seq_base + (idx * 10),
            'date_start': s_start,
            'date_end': s_end,
            'stay_cost': stay_cost,
            'transport_cost': transport_cost,
            'meal_budget': meal_budget,
            'notes': notes,
        })
        total_created += 1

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
                    'expense_date': s_start,
                    'is_estimated': True,
                })

        for a_idx, (act_name, act_cat, dur_hrs, base_cost, start_hr) in enumerate(sec.get('activities', [])):
            act_cost = _money(base_cost)
            activity = Activity.search([
                ('name', '=ilike', act_name),
                ('city_id', '=', city.id),
            ], limit=1)
            if not activity:
                activity = Activity.create({
                    'name': act_name,
                    'city_id': city.id,
                    'category': act_cat,
                    'duration_hours': dur_hrs,
                    'currency_id': trip.currency_id.id,
                    'base_cost': act_cost,
                    'description': sec['summary'],
                    'is_custom': False,
                })
            act_date = min(s_end, s_start + datetime.timedelta(days=a_idx))
            item = Item.create({
                'stop_id': stop.id,
                'activity_id': activity.id,
                'currency_id': trip.currency_id.id,
                'scheduled_date': act_date,
                'start_time': start_hr,
                'duration_hours': dur_hrs,
                'cost': act_cost,
                'sequence': (a_idx + 1) * 10,
            })
            if act_cost > 0:
                Expense.create({
                    'trip_id': trip.id,
                    'stop_id': stop.id,
                    'itinerary_item_id': item.id,
                    'category': 'activities',
                    'label': act_name,
                    'currency_id': trip.currency_id.id,
                    'amount': act_cost,
                    'expense_date': act_date,
                    'is_estimated': True,
                })

    if not trip.budget_limit or trip.budget_limit <= 0:
        total_est = sum(trip.sudo().expense_ids.mapped('amount_trip_currency'))
        if total_est > 0:
            rounded = math.ceil((total_est * 1.1) / 500.0) * 500.0
            trip.sudo().write({'budget_limit': rounded})

    return total_created


def get_destination_detail(slug):
    """Build complete Invincible-style destination detail payload for any curated India/World slug."""
    place = PLACE_BY_SLUG.get(slug)
    if not place:
        return None

    is_india = place['scope'] == 'india'
    base_price = place['est_budget']
    gallery_pool = [place['image']]
    for other in (INDIA_PLACES if is_india else WORLD_PLACES):
        if other['image'] not in gallery_pool:
            gallery_pool.append(other['image'])
    for other in ALL_PLACES:
        if other['image'] not in gallery_pool:
            gallery_pool.append(other['image'])
    gallery = gallery_pool[:5]

    if is_india:
        hubs = [
            {'city': 'Ahmedabad', 'days_label': '%d Days' % place['default_days'], 'price': int(base_price * 0.88), 'mode': '3AC Train / Flight'},
            {'city': 'Mumbai', 'days_label': '%d Days' % (place['default_days'] + 1), 'price': int(base_price * 0.94), 'mode': 'Express Rail / Flight'},
            {'city': 'Delhi', 'days_label': '%d Days' % place['default_days'], 'price': int(base_price * 0.85), 'mode': 'Direct Transfer'},
            {'city': 'Bengaluru', 'days_label': '%d Days' % (place['default_days'] + 1), 'price': int(base_price * 1.05), 'mode': 'Flight + SUV'},
            {'city': 'Local Join', 'days_label': '%d Days' % place['default_days'], 'price': int(base_price * 0.72), 'mode': 'Join at First City'},
        ]
    else:
        hubs = [
            {'city': 'Delhi', 'days_label': '%d Days' % place['default_days'], 'price': int(base_price * 1.0), 'mode': 'Intl Flight + Rail'},
            {'city': 'Mumbai', 'days_label': '%d Days' % place['default_days'], 'price': int(base_price * 0.98), 'mode': 'Intl Flight + Transfer'},
            {'city': 'Bengaluru', 'days_label': '%d Days' % place['default_days'], 'price': int(base_price * 1.04), 'mode': 'Intl Flight + Transfer'},
            {'city': 'Local Join', 'days_label': '%d Days' % place['default_days'], 'price': int(base_price * 0.76), 'mode': 'Join at First City'},
        ]

    today = datetime.date.today()
    months = []
    for m_off in range(4):
        first = (today.replace(day=1) + datetime.timedelta(days=32 * m_off)).replace(day=1)
        dates = []
        for d_val in (6, 13, 20, 27):
            try:
                dt = first.replace(day=d_val)
            except ValueError:
                continue
            if dt >= today:
                dates.append({'day': dt.strftime('%d'), 'iso': dt.isoformat(), 'label': dt.strftime('%a, %d %b %Y')})
        if dates:
            months.append({'label': first.strftime('%B %Y'), 'key': first.strftime('%Y-%m'), 'dates': dates})

    # Expand the 3 curated sections into a rich day-by-day timeline
    day_cards = []
    day_num = 1
    for s_idx, sec in enumerate(place['sections']):
        sec_img = gallery[(s_idx) % len(gallery)]
        weight = max(1, sec.get('weight', 2))
        acts = sec.get('activities', [])
        for w in range(weight):
            act = acts[w % len(acts)] if acts else None
            if w == 0:
                title = '%s — %s' % (sec['city'], sec['section_title'])
                short_desc = sec['summary']
            else:
                title = '%s — %s' % (sec['city'], act[0] if act else 'Local Exploration')
                short_desc = 'Explore %s with guided time for %s, local dining, and unhurried photography around %s.' % (
                    sec['city'],
                    act[0] if act else 'neighborhood walks',
                    place['region'],
                )
            day_cards.append({
                'day_num': day_num,
                'city': sec['city'],
                'title': title,
                'summary': short_desc,
                'activity_name': act[0] if act else 'Guided Local Walk',
                'duration': '%.1f hrs' % (act[2] if act else 2.5),
                'image': sec_img if w == 0 else gallery[(s_idx + w + 1) % len(gallery)],
                'budget_hint': int((sec['stay_cost'] + sec['meal_budget']) / weight) + (act[3] if act else 0),
                'highlights': [a[0] for a in acts],
            })
            day_num += 1

    attractions = []
    for s_idx, sec in enumerate(place['sections']):
        for act in sec.get('activities', []):
            attractions.append({
                'title': act[0],
                'city': sec['city'],
                'category': act[1].capitalize(),
                'duration': '%.1f hrs' % act[2],
                'image': gallery[(len(attractions)) % len(gallery)],
            })

    stays = [
        {
            'city': sec['city'],
            'type': 'Heritage Stay / Boutique Camp' if is_india else 'Boutique Inn / Local Lodge',
            'nights': sec.get('weight', 2),
            'image': gallery[idx % len(gallery)],
        }
        for idx, sec in enumerate(place['sections'])
    ]

    similar = [p for p in ALL_PLACES if p['slug'] != slug and p['scope'] == place['scope']][:4]

    return {
        'place': place,
        'gallery': gallery,
        'hubs': hubs,
        'months': months,
        'day_cards': day_cards,
        'attractions': attractions[:6],
        'stays': stays,
        'similar': similar,
        'inclusions': [
            'Curated boutique stays & camps across all 3 sections',
            'Inter-city transfers & local transport support',
            'Daily breakfast & regional welcome meal guide',
            'Pre-scheduled activities & sightseeing plan',
            'Live weather sync & FX budget tracking',
            'First-aid & local route assistance notes',
            'Editable Odoo itinerary with shareable link',
        ],
        'exclusions': [
            'International or personal flight tickets unless selected',
            'Personal shopping, tips, and laundry',
            'Travel insurance & visa processing fees',
            'Optional extra adventure add-ons outside the schedule',
            'Anything not explicitly listed under Inclusions',
        ],
        'policies': [
            'Best Season: %s' % place['season'].capitalize(),
            'Flexible Date Allocation',
            'Things to Carry Checklist',
            'Zero-Fee Rescheduling',
            'Offline PostgreSQL Backup',
        ],
        'difficulty': 'Moderate' if slug in ('ladakh', 'lofoten') else 'Easy – Balanced',
        'age_group': '15 – 55 years',
        'about_long': (
            '%s spans %d curated days across %s (%s). Designed as a calm, multi-stop field itinerary, '
            'it balances iconic landmarks, local dining, comfortable stays, and realistic section budgets. '
            'Click Plan & Auto-Build Itinerary on the right to generate every stop, scheduled activity, '
            'and expense row directly inside your personal GlobalTrotter planner.'
        ) % (place['title'], place['default_days'], place['region'], place['country_label']),
    }
