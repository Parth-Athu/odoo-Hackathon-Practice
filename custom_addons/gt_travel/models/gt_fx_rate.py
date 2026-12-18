import logging
from datetime import timedelta
import requests
from psycopg2 import IntegrityError
from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class GtFxRate(models.Model):
    _name = 'gt.fx.rate'
    _description = 'Cached Exchange Rate'
    _order = 'rate_date desc, id desc'

    base_currency_id = fields.Many2one('res.currency', required=True, ondelete='restrict')
    quote_currency_id = fields.Many2one('res.currency', required=True, ondelete='restrict')
    rate = fields.Float(digits=(12, 6), required=True)
    rate_date = fields.Date(required=True, default=fields.Date.context_today)
    provider = fields.Char(default='frankfurter')
    fetched_at = fields.Datetime(default=fields.Datetime.now)

    _uniq_pair_date = models.Constraint(
        'UNIQUE(base_currency_id, quote_currency_id, rate_date)',
        'Exchange rate for this currency pair and date already exists.',
    )
    _pos_rate = models.Constraint(
        'CHECK(rate > 0)',
        'Exchange rate must be positive.',
    )

    @api.model
    def get_rate(self, base_code, quote_code):
        if not base_code or not quote_code:
            return None, None, 'unknown_currency'
        base_code = base_code.upper().strip()
        quote_code = quote_code.upper().strip()
        if base_code == quote_code:
            return 1.0, fields.Date.context_today(self), 'identity'

        Currency = self.env['res.currency'].sudo().with_context(active_test=False)
        base_c = Currency.search([('name', '=', base_code)], limit=1)
        quote_c = Currency.search([('name', '=', quote_code)], limit=1)
        if not base_c or not quote_c:
            return None, None, 'unknown_currency'

        cutoff = fields.Datetime.now() - timedelta(hours=24)
        cached = self.sudo().search([
            ('base_currency_id', '=', base_c.id),
            ('quote_currency_id', '=', quote_c.id),
            ('fetched_at', '>=', cutoff),
        ], order='fetched_at desc, rate_date desc', limit=1)
        if cached:
            return cached.rate, cached.rate_date, 'cache_today'

        try:
            resp = requests.get(
                'https://api.frankfurter.dev/v1/latest',
                params={'base': base_code, 'symbols': quote_code},
                headers={'User-Agent': 'GlobeTrotter-OdooHack/1.0'},
                timeout=6,
            )
            resp.raise_for_status()
            payload = resp.json()
            rate = float(payload['rates'][quote_code])
            r_date = payload.get('date') or str(fields.Date.context_today(self))
            now_dt = fields.Datetime.now()
            try:
                with self.env.cr.savepoint():
                    self.sudo().create({
                        'base_currency_id': base_c.id,
                        'quote_currency_id': quote_c.id,
                        'rate': rate,
                        'rate_date': r_date,
                        'provider': 'frankfurter_live',
                        'fetched_at': now_dt,
                    })
            except IntegrityError:
                existing = self.sudo().search([
                    ('base_currency_id', '=', base_c.id),
                    ('quote_currency_id', '=', quote_c.id),
                    ('rate_date', '=', r_date),
                ], limit=1)
                if existing:
                    existing.write({'rate': rate, 'fetched_at': now_dt, 'provider': 'frankfurter_live'})
            return rate, r_date, 'live'
        except (requests.RequestException, KeyError, ValueError, TypeError) as exc:
            _logger.warning('Frankfurter fetch failed (%s -> %s): %s', base_code, quote_code, exc)
            last_good = self.sudo().search([
                ('base_currency_id', '=', base_c.id),
                ('quote_currency_id', '=', quote_c.id),
            ], order='rate_date desc, id desc', limit=1)
            if last_good:
                return last_good.rate, last_good.rate_date, 'offline_fallback'
            return None, None, 'unavailable'

    @api.model
    def _cron_sync_fx_rates(self):
        pairs = [
            ('USD', 'INR'),
            ('EUR', 'INR'),
            ('GBP', 'INR'),
            ('JPY', 'INR'),
            ('INR', 'USD'),
            ('USD', 'EUR'),
        ]
        results = {}
        for base_code, quote_code in pairs:
            rate, r_date, status = self.get_rate(base_code, quote_code)
            results['%s_%s' % (base_code, quote_code)] = {'rate': rate, 'date': str(r_date), 'status': status}
        return results
