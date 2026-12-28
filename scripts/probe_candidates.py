"""Temporary read-only probe. Prints what each source returns; writes no project data."""
import json
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from dateutil.relativedelta import relativedelta

from collect_activities import ROOT, TZ, collect_source

now = datetime.now(TZ); start = now.date(); until = start + relativedelta(months=7)
registry = {s['id']: s for s in json.loads((ROOT / 'data/collection-sources.json').read_text())['sources']}


def candidate(id, fmt, url, city='Kansas City'):
    return {'id': id, 'name': id, 'region': 'Kansas City metro', 'city': city, 'kind': 'official-calendar', 'format': fmt,
            'url': url, 'pattern': '/event/', 'max_details': 0, 'categories': ['community_social'], 'activity_kinds': ['one_off']}


sources = [registry['kc-library'], registry['jocolibrary']]
for name, base, page in (('martin-city', 'https://martincitytelegraph.com', '/calendar/?ical=1'),
                         ('kc-parent', 'https://kcparent.com', '/events/?ical=1'),
                         ('community-voice', 'https://www.communityvoiceks.com', '/communityevents/?ical=1')):
    sources += [candidate(name + '-api', 'tribe', base + '/wp-json/tribe/events/v1/events'), candidate(name + '-ics', 'ics', base + page)]


def probe(source):
    with tempfile.TemporaryDirectory() as tmp:
        rows, health = collect_source(source, start, until, now.isoformat(), Path(tmp))
    dates = sorted(r['date'] for r in rows if r['date'])
    out = {k: health[k] for k in ('id', 'status', 'events', 'requests', 'errors', 'truncated')}
    out.update(first=dates[:1], last=dates[-1:], next_21_days=sum(d <= (start + relativedelta(days=21)).isoformat() for d in dates),
               distinct=len({r['offering_id'] for r in rows}), timed=sum(not r['all_day'] for r in rows),
               cities=dict(Counter(r['city'] for r in rows).most_common(12)))
    sample = [[r['start'], r['title'][:70], r['venue'][:40], r['city'], r['url'][:110]] for r in sorted(rows, key=lambda r: r['start'] or '9')[:12]]
    return out, sample


with ThreadPoolExecutor(5) as pool:
    for out, sample in pool.map(probe, sources):
        print('PROBE', json.dumps(out, ensure_ascii=False))
        for row in sample: print('   ', json.dumps(row, ensure_ascii=False))
        # Annotations stay readable through the checks API.
        body = json.dumps(out, ensure_ascii=False) + ' SAMPLE ' + json.dumps(sample, ensure_ascii=False)
        print('::notice title=' + out['id'] + '::' + body.replace('%', '%25').replace('\n', ' ')[:3900])
