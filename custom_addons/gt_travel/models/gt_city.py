import logging
import time
from datetime import timedelta
import requests
from psycopg2 import IntegrityError
from odoo import api, fields, models

_logger = logging.getLogger(__name__)

WMO_WEATHER = {
    0: 'Clear sky',
    1: 'Mainly clear',
    2: 'Partly cloudy',
    3: 'Overcast',
    45: 'Foggy',
    48: 'Rime fog',
    51: 'Light drizzle',
    53: 'Drizzle',
    55: 'Dense drizzle',
    61: 'Light rain',
    63: 'Rain',
    65: 'Heavy rain',
    71: 'Light snow',
    73: 'Snow',
    75: 'Heavy snow',
    80: 'Rain showers',
    81: 'Heavy showers',
    82: 'Violent showers',
    95: 'Thunderstorm',
    96: 'Storm with hail',
    99: 'Heavy storm',
}


COUNTRY_REGION_MAP = {
    'IN': 'South Asia', 'NP': 'South Asia', 'LK': 'South Asia', 'BT': 'South Asia',
    'JP': 'East Asia', 'KR': 'East Asia', 'CN': 'East Asia', 'TW': 'East Asia',
    'TH': 'Southeast Asia', 'VN': 'Southeast Asia', 'ID': 'Southeast Asia', 'SG': 'Southeast Asia', 'MY': 'Southeast Asia',
    'AE': 'Middle East', 'OM': 'Middle East', 'JO': 'Middle East', 'TR': 'Middle East',
    'FR': 'Europe', 'GB': 'Europe', 'DE': 'Europe', 'IT': 'Europe', 'ES': 'Europe', 'PT': 'Europe', 'CH': 'Europe', 'NO': 'Europe', 'IS': 'Europe', 'GR': 'Europe', 'AT': 'Europe', 'NL': 'Europe',
    'US': 'Americas', 'CA': 'Americas', 'MX': 'Americas', 'BR': 'Americas', 'PE': 'Americas', 'AR': 'Americas',
    'MA': 'Africa', 'EG': 'Africa', 'ZA': 'Africa', 'KE': 'Africa', 'TZ': 'Africa',
    'AU': 'Oceania', 'NZ': 'Oceania',
}


def infer_region(country_code, raw_region=''):
    if raw_region and raw_region.strip():
        return raw_region.strip()
    return COUNTRY_REGION_MAP.get((country_code or '').upper(), '')


class GtCity(models.Model):
    _name = 'gt.city'
    _description = 'Cached City Catalog'
    _order = 'popularity_score desc, name'

    name = fields.Char(required=True, index=True)
    country_id = fields.Many2one('res.country', required=True, ondelete='restrict')
    currency_id = fields.Many2one('res.currency', ondelete='set null')
    region = fields.Char()
    latitude = fields.Float(digits=(9, 6))
    longitude = fields.Float(digits=(9, 6))
    cost_index = fields.Float(default=0.0)
    popularity_score = fields.Integer(default=0)
    weather_temp_c = fields.Float()
    weather_summary = fields.Char()
    cover_image_url = fields.Char()
    cover_image = fields.Binary(attachment=True)
    external_id = fields.Char(index=True)
    source_api = fields.Char(default='manual')
    last_synced_at = fields.Datetime()

    _uniq_external_source = models.Constraint(
        'UNIQUE(external_id, source_api)',
        'This city is already synced from that API source.',
    )
    _non_neg_cost_index = models.Constraint(
        'CHECK(cost_index >= 0)',
        'Cost index cannot be negative.',
    )

    @api.model
    def _fetch_open_meteo(self, lat, lon):
        try:
            resp = requests.get(
                'https://api.open-meteo.com/v1/forecast',
                params={
                    'latitude': lat,
                    'longitude': lon,
                    'current': 'temperature_2m,weather_code',
                },
                headers={'User-Agent': 'GlobeTrotter-OdooHack/1.0'},
                timeout=5,
            )
            resp.raise_for_status()
            current = resp.json().get('current') or {}
            temp_c = current.get('temperature_2m')
            w_code = current.get('weather_code')
            summary = WMO_WEATHER.get(w_code, 'Weather updated')
            return (float(temp_c) if temp_c is not None else 0.0), summary
        except (requests.RequestException, ValueError, TypeError) as exc:
            _logger.warning('Open-Meteo fetch failed (%s, %s): %s', lat, lon, exc)
            return None, None

    @api.model
    def sync_city_from_query(self, query, limit=3):
        clean_q = (query or '').strip()[:80]
        if not clean_q:
            return self.sudo().search([], limit=20), 'cache'

        existing = self.sudo().search([('name', 'ilike', clean_q)], limit=10)
        cutoff = fields.Datetime.now() - timedelta(hours=3)
        fresh = existing.filtered(lambda c: c.last_synced_at and c.last_synced_at >= cutoff)
        if fresh:
            return existing, 'cache'

        try:
            resp = requests.get(
                'https://nominatim.openstreetmap.org/search',
                params={
                    'q': clean_q,
                    'format': 'jsonv2',
                    'accept-language': 'en',
                    'addressdetails': 1,
                    'limit': limit,
                },
                headers={'User-Agent': 'GlobeTrotter-OdooHack/1.0 (student-hackathon-practice)'},
                timeout=6,
            )
            resp.raise_for_status()
            items = resp.json()
            if not isinstance(items, list):
                return existing, 'offline_fallback'

            Country = self.env['res.country'].sudo()
            synced_ids = []
            now_dt = fields.Datetime.now()

            for item in items:
                addr = item.get('address') or {}
                cc = (addr.get('country_code') or '').upper()
                country = Country.search([('code', '=', cc)], limit=1) if cc else Country.browse()
                if not country and addr.get('country'):
                    country = Country.search([('name', 'ilike', addr.get('country'))], limit=1)
                if not country:
                    continue

                city_name = (
                    addr.get('city')
                    or addr.get('town')
                    or addr.get('village')
                    or addr.get('state_district')
                    or item.get('name')
                    or clean_q
                ).strip()
                region = infer_region(cc, addr.get('state') or addr.get('region') or '')
                lat = float(item.get('lat', 0.0))
                lon = float(item.get('lon', 0.0))
                ext_id = str(item.get('place_id') or '')

                temp_c, w_summary = self._fetch_open_meteo(lat, lon)
                vals = {
                    'name': city_name,
                    'country_id': country.id,
                    'currency_id': country.currency_id.id if country.currency_id else False,
                    'region': region,
                    'latitude': lat,
                    'longitude': lon,
                    'external_id': ext_id,
                    'source_api': 'nominatim+open-meteo',
                    'last_synced_at': now_dt,
                }
                if w_summary:
                    vals['weather_temp_c'] = temp_c
                    vals['weather_summary'] = w_summary

                rec = self.sudo().search([
                    ('external_id', '=', ext_id),
                    ('source_api', '=', 'nominatim+open-meteo'),
                ], limit=1)
                if not rec:
                    rec = self.sudo().search([
                        ('name', '=ilike', city_name),
                        ('country_id', '=', country.id),
                    ], limit=1)

                if rec:
                    rec.write(vals)
                    synced_ids.append(rec.id)
                else:
                    vals['popularity_score'] = 1
                    try:
                        with self.env.cr.savepoint():
                            new_rec = self.sudo().create(vals)
                            synced_ids.append(new_rec.id)
                    except IntegrityError:
                        pass

            if synced_ids:
                return self.sudo().browse(synced_ids), 'live'
            return existing, 'cache' if existing else 'unavailable'
        except (requests.RequestException, ValueError, TypeError) as exc:
            _logger.warning('Nominatim search failed for "%s": %s', clean_q, exc)
            return existing, 'offline_fallback' if existing else 'unavailable'

    @api.model
    def action_sync_starter_cities(self):
        starter = ['Ahmedabad', 'Mumbai', 'Tokyo', 'Kyoto', 'Paris', 'London']
        cutoff = fields.Datetime.now() - timedelta(hours=3)
        statuses = {}
        for idx, name in enumerate(starter):
            already = self.sudo().search([
                ('name', '=ilike', name),
                ('last_synced_at', '>=', cutoff),
            ], limit=1)
            if already:
                statuses[name] = 'cache'
                continue
            if idx > 0:
                time.sleep(1.1)
            _, status = self.sync_city_from_query(name, limit=1)
            statuses[name] = status
        return statuses
