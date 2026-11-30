import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from build_web_bundle import build_bundle, render_feed, write_outputs
from query_inventory import hydrate_bundle


def sample():
    return {
        'version': 1,
        'updated_at': '2026-11-24T12:00:00-06:00',
        'horizon_start': '2026-11-24',
        'horizon_end': '2027-06-24',
        'timezone': 'America/Chicago',
        'taxonomy': {'regions': ['Lawrence', 'Topeka & Flint Hills'], 'categories': []},
        'places': [],
        'sources': [{'id': 'arts', 'name': 'Arts', 'region': 'Lawrence', 'url': 'https://example.test/feed', 'events': 1, 'status': 'checked', 'visited_count': 1}],
        'coverage_matrix': {
            'summary_metrics': {'depth_tier_counts': {'active': 1}},
            'category_by_region': [{
                'region': 'Lawrence', 'category': 'music_performance', 'status': 'collecting',
                'depth_tier': 'active', 'distinct_offerings': 1, 'routes': ['arts'],
            }],
        },
        'activities': [{
            'id': 'jazz-1',
            'offering_id': 'jazz',
            'title': 'Winter Jazz Night',
            'venue': 'Hall',
            'city': 'Lawrence',
            'region': 'Lawrence',
            'categories': ['music_performance'],
            'type': 'Music',
            'date': '2026-12-18',
            'end_date': '2026-12-18',
            'start': '2026-12-18T20:00:00-06:00',
            'end': None,
            'all_day': False,
            'status': 'scheduled',
            'stale': False,
            'url': 'https://example.test/jazz',
            'source_id': 'arts',
            'source_name': 'Arts',
            'source_kind': 'organizer',
            'schedule': {'kind': 'one_off', 'start_date': '2026-12-18', 'end_date': '2026-12-18', 'sessions': [{'start': '2026-12-18T20:00:00-06:00', 'end': None}]},
            'ages': {'min': None, 'max': None, 'all_ages': False, 'label': 'Age not specified'},
            'hints': {'audience': ['adults'], 'standout_score': 80, 'is_promo': False},
            'geo_meta': {'drive_band': '30-60m', 'corridor': 'Lawrence', 'amtrak_accessible': False},
            'place_id': None,
            'description': 'A long description ' * 20,
            'evidence': {'url': 'https://example.test/jazz', 'format': 'rss', 'quote': 'not for the bundle'},
            'conflicts': [],
            'checked_at': '2026-11-24T12:00:00-06:00',
            'first_seen': '2026-11-24T12:00:00-06:00',
            'ticket_status': 'unknown',
            'price': None,
            'currency': None,
        }],
    }


class BundleTests(unittest.TestCase):
    def test_v2_bundle_drops_quotes_and_hydrates_cleanly(self):
        bundle = build_bundle(sample())
        self.assertEqual(bundle['version'], 3)
        self.assertNotIn('quote', json.dumps(bundle))
        self.assertNotIn('routes', json.dumps(bundle['coverage_matrix']))
        self.assertNotIn('activities', bundle)
        hydrated = hydrate_bundle(bundle)
        row = hydrated['activities'][0]
        self.assertEqual(row['title'], 'Winter Jazz Night')
        self.assertEqual(row['start'], '2026-12-18T20:00:00-06:00')
        self.assertEqual(row['hints']['standout_score'], 80)

        data_with_stale = sample()
        stale_row = dict(data_with_stale['activities'][0], id='stale-1', title='Stale Item', stale=True)
        data_with_stale['activities'].append(stale_row)
        feed = render_feed('Test', data_with_stale['activities'])
        self.assertIn('https://example.test/jazz', feed)
        self.assertIn('Winter Jazz Night', feed)
        self.assertNotIn('Stale Item', feed)
        self.assertNotIn('not for the bundle', feed)

    def test_write_outputs_cleans_slugs_minifies_and_stays_under_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feeds = root / 'web' / 'feeds'
            feeds.mkdir(parents=True)
            (feeds / 'topeka---flint-hills.xml').write_text('<old/>')
            stats = write_outputs(sample(), root)
            text = (root / 'web' / 'activities.json').read_text()
            self.assertNotIn('\n  "', text)
            self.assertLess(stats['bundle_bytes'], 1_000_000)
            self.assertTrue((feeds / 'lawrence.xml').exists())
            self.assertTrue((feeds / 'topeka-flint-hills.xml').exists())
            self.assertFalse((feeds / 'topeka---flint-hills.xml').exists())
            self.assertTrue((feeds / 'standouts.xml').exists())

    def test_prefix_encoding_preserves_all_urls_dates_and_offering_ids(self):
        data = sample()
        urls = [
            'https://example.test/programs/a/?date=2026-12-18&x=%2F#schedule',
            'https://example.test/programs/b?x=1#tickets',
            'https://other.test/only',
            'https://example.test',
        ]
        data['activities'] = [dict(data['activities'][0], id=f'row-{i}',offering_id=f'offering-{i}',url=url)
                              for i,url in enumerate(urls)]
        bundle = build_bundle(data)
        self.assertIn('https://example.test/programs/',bundle['tables']['url_prefixes'])
        self.assertIsInstance(bundle['offerings'][0][2],list)
        self.assertIsInstance(bundle['offerings'][2][2],str)
        hydrated = hydrate_bundle(bundle)['activities']
        self.assertEqual([r['url'] for r in hydrated],urls)
        self.assertEqual([r['offering_id'] for r in hydrated],[f'offering-{i}' for i in range(4)])
        self.assertTrue(all(r['start']=='2026-12-18T20:00:00-06:00' for r in hydrated))

    def test_prefix_compression_keeps_growing_inventory_under_cap_without_dropping_rows(self):
        data = sample()
        prefix = 'https://events.example.test/department/community-programs/calendar/'
        data['activities'] = [dict(data['activities'][0],id=f'row-{i}',offering_id=f'offering-{i}',
                                  url=f'{prefix}event-{i}?ticket=public') for i in range(5500)]
        bundle = build_bundle(data)
        encoded = json.dumps(bundle,ensure_ascii=False,separators=(',',':'))
        legacy = json.loads(encoded)
        legacy['version'] = 2
        legacy['tables'].pop('url_prefixes')
        for row, original in zip(legacy['offerings'],data['activities']):
            row[2] = original['url']
        legacy_size = len(json.dumps(legacy,ensure_ascii=False,separators=(',',':')).encode())
        self.assertGreater(legacy_size,1_000_000)
        with tempfile.TemporaryDirectory() as tmp:
            stats = write_outputs(data,Path(tmp))
        self.assertLess(stats['bundle_bytes'],1_000_000)
        self.assertEqual(len(hydrate_bundle(bundle)['activities']),5500)

    def test_unknown_url_prefix_fails_instead_of_inventing_a_link(self):
        bundle = build_bundle(sample())
        bundle['offerings'][0][2] = [999,'missing']
        with self.assertRaises(ValueError):
            hydrate_bundle(bundle)


if __name__ == '__main__':
    unittest.main()
