{
    'name': 'Globe Trotter Travel Planner',
    'version': '19.0.1.0.0',
    'category': 'Website/Website',
    'summary': 'Multi-city travel planning, itineraries, budgets, and sharing',
    'depends': ['base', 'web', 'website', 'portal', 'auth_signup'],
    'data': [
        'security/gt_security.xml',
        'security/ir.model.access.csv',
        'data/gt_data.xml',
        'views/backend_views.xml',
        'views/website_templates.xml',
        'views/feature_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'gt_travel/static/src/scss/gt_style.scss',
            'gt_travel/static/src/js/gt_features.js',
        ],
    },
    'application': True,
    'installable': True,
    'license': 'LGPL-3',
}
