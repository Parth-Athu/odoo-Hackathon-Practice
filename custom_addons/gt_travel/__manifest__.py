{
    'name': 'Globe Trotter Travel Planner',
    'version': '19.0.1.0.0',
    'category': 'Website/Website',
    'summary': 'Multi-city travel planning, itineraries, budgets, and sharing',
    'depends': ['base', 'web', 'website', 'portal', 'auth_signup'],
    'data': [
        'security/gt_security.xml',
        'security/ir.model.access.csv',
        'views/backend_views.xml',
    ],
    'application': True,
    'installable': True,
    'license': 'LGPL-3',
}