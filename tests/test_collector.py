import json
import sys
import tempfile
import unittest
import unittest.mock
from datetime import datetime, timedelta
from email.message import Message
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from calendar_adapters import infer_metro_city, visitkc_events
from collect_activities import (TZ, Fetcher, age_rules, jsonld_events, normalize, reconcile,
                                structured_events, run, safe_url, columbia_event, explicit_age_guidance)
from validate_public_data import validate_public

SOURCE = {'id':'test','name':'Test','region':'Lawrence','city':'Lawrence','kind':'organizer','format':'jsonld','url':'https://example.test/events/'}
NOW = datetime(2026,11,7,10,tzinfo=TZ)


class CollectorTests(unittest.TestCase):
    def row(self):
        return normalize({'name':'Real &amp; Clear','startDate':'2026-11-08T13:00:00-06:00','url':'https://example.test/event/one'}, SOURCE,NOW.isoformat(),'https://example.test/event/one')

    def test_unknown_ages_never_inferred(self):
        self.assertEqual(age_rules('Family fun')['min'],None)
        self.assertTrue(age_rules('All ages')['all_ages'])
        self.assertEqual(age_rules('21+')['min'],21)
        self.assertEqual(age_rules('3–7')['max'],7)

    def test_explicit_audience_text_only(self):
        self.assertEqual(explicit_age_guidance('Workshop','For ages 6 to 12.')['min'],6)
        self.assertEqual(explicit_age_guidance('Concert 21+','')['min'],21)
        self.assertTrue(explicit_age_guidance('Art','Open to all ages')['all_ages'])
        self.assertIsNone(explicit_age_guidance('Exhibition','Artists of all ages contribute')['min'])
        self.assertIsNone(explicit_age_guidance('Exhibition','Featuring 20+ local artists')['min'])
        self.assertIsNone(explicit_age_guidance('Holiday visit','Children ages 3 to 9 pay $5. Adults pay $10.')['min'])

    def test_jsonld_graph_and_multiline_strings(self):
        body='<script type="application/ld+json">{"@graph":[{"@type":"MusicEvent","name":"Live\nMusic","startDate":"2026-11-08"}]}</script>'
        self.assertEqual(len(jsonld_events(body)),1)

    def test_date_only_preserves_all_day(self):
        row=normalize({'name':'Open studio','startDate':'2026-11-08'},SOURCE,NOW.isoformat(),'https://example.test/event')
        self.assertTrue(row['all_day']);self.assertEqual(row['ages']['min'],None)

    def test_bad_end_is_quarantined(self):
        with self.assertRaises(ValueError):normalize({'name':'Bad','startDate':'2026-11-08','endDate':'2026-11-07'},SOURCE,NOW.isoformat(),'https://example.test/event')

    def test_missing_events_stale_not_deleted(self):
        row=self.row();result=reconcile([row],[],[],NOW)
        self.assertTrue(result[0]['stale']);self.assertTrue(result[0]['disappeared']);self.assertEqual(result[0]['checked_at'],row['checked_at'])

    def test_expired_events_removed(self):
        row=self.row();row['schedule'].update(start_date='2026-11-01',end_date='2026-11-01')
        row.update(start='2026-11-01T13:00:00-06:00',date='2026-11-01',end_date='2026-11-01')
        self.assertEqual(reconcile([row],[],[],NOW),[])

    def test_cancelation_survives(self):
        row=self.row();fresh=dict(row,status='canceled');result=reconcile([row],[fresh],[],NOW)
        self.assertEqual(result[0]['status'],'canceled')

    def test_cancelled_title_overrides_schema_default(self):
        row=normalize({'name':'CANCELLED | Concert','startDate':'2026-11-08','eventStatus':'EventScheduled'},SOURCE,NOW.isoformat(),'https://example.test/event')
        self.assertEqual(row['status'],'canceled')

    def test_no_year_is_not_assigned_to_today(self):
        self.assertEqual(columbia_event('<h1>A party</h1><div class="event_date">November 7</div>','https://example.test'),[])

    def test_nextjs_data_decoded_without_eval(self):
        obj={'type':'special_event','uid':'walk','data':{'title':[{'text':'Penguin walk'}],'activity_time':[{'start_time':'2026-11-08T17:00:00+0000'}]}}
        payload='1:'+json.dumps(obj)
        body='<script>self.__next_f.push('+json.dumps([1,payload])+')</script>'
        rows=structured_events(body,dict(SOURCE,id='kc-zoo'))
        self.assertEqual(rows[0]['name'],'Penguin walk')
        row=normalize(rows[0],dict(SOURCE,id='kc-zoo'),NOW.isoformat(),'https://example.test/zoo')
        self.assertEqual(row['start'],'2026-11-08T11:00:00-06:00')

    def test_kczoo_bad_end_time_is_dropped_not_fatal(self):
        obj={'type':'special_event','uid':'walk2','data':{'title':[{'text':'Zoo Walk'}],'activity_time':[{'start_time':'2026-11-08T17:00:00+0000','end_time':'2026-11-08T16:00:00+0000'}]}}
        body='<script>self.__next_f.push('+json.dumps([1,'1:'+json.dumps(obj)])+')</script>'
        rows=structured_events(body,dict(SOURCE,id='kc-zoo'))
        self.assertEqual(len(rows),1)
        self.assertIsNone(rows[0]['endDate'])

    def test_disappeared_ttl_evicts_expired_ghosts(self):
        row=self.row()
        row['start']='2026-12-01T13:00:00-06:00';row['date']='2026-12-01';row['end_date']='2026-12-01'
        row['schedule'].update(start_date='2026-12-01',end_date='2026-12-01')
        row['disappeared']=True;row['stale']=True;row['disappeared_at']=(NOW-timedelta(days=15)).isoformat()
        self.assertEqual(reconcile([row],[],[],NOW),[])
        row['disappeared_at']=(NOW-timedelta(days=5)).isoformat()
        self.assertEqual(len(reconcile([row],[],[],NOW)),1)

    def test_yield_drop_circuit_breaker_flags_degraded(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);reg=r/'sources.json';out=r/'activities.json'
            reg.write_text(json.dumps({'sources':[SOURCE]}))
            out.write_text(json.dumps({'activities':[],'sources':[{'id':'test','events':100,'status':'checked'}]}))
            health={'id':'test','name':'Test','url':SOURCE['url'],'region':'Lawrence','status':'checked','format':'jsonld','events':10,'visited_count':5,'errors':[]}
            with patch('collect_activities.collect_source',return_value=([],health)):
                res=run(reg,out,r/'cache',NOW)
            self.assertEqual(res['sources'][0]['status'],'degraded')
            self.assertEqual(res['sources'][0]['yield_drop'],{'previous':100,'current':10})

    def test_visitkc_suburban_city_inference(self):
        self.assertEqual(infer_metro_city('Nerman Museum of Contemporary Art'),'Overland Park')
        self.assertEqual(infer_metro_city('Iron Horse Bar & Grill - Leawood'),'Leawood')
        self.assertEqual(infer_metro_city('City of Lenexa, Kansas'),'Lenexa')
        self.assertEqual(infer_metro_city('Generic Downtown Venue'),'Kansas City')
        html='<h2>Saturday, November 7, 2026</h2><div class="js-post type-event"><h3 class="entry-title"><a href="https://example.test/e">Exhibit</a></h3><p class="card-text">Nerman Museum of Contemporary Art</p></div>'
        ev=visitkc_events(html,'https://www.visitkc.com/events/')[0]
        self.assertEqual(ev['location']['address']['addressLocality'],'Overland Park')

    def test_cross_scheme_links_rejected(self):
        self.assertIsNone(safe_url('javascript:alert(1)'));self.assertIsNone(safe_url('https://user:pass@example.test'))

    def test_failed_run_preserves_previous_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);registry=r/'sources.json';out=r/'activities.json';registry.write_text(json.dumps({'sources':[SOURCE]}));out.write_text('{"activities":[]}')
            with patch('collect_activities.collect_source',return_value=([],{'visited_count':0,'events':0,'id':'test','status':'failed'})):
                with self.assertRaises(RuntimeError):run(registry,out,r/'cache',NOW)
            self.assertEqual(out.read_text(),'{"activities":[]}')

    def test_fetcher_handles_same_host_308_and_blocks_cross_host_308(self):
        import urllib.error
        from email.message import Message
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import threading
        from collect_activities import Fetcher

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/robots.txt':
                    self.send_response(404); self.end_headers(); return
                if self.path == '/events/':
                    self.send_response(308); self.send_header('Location', '/events'); self.end_headers(); return
                if self.path == '/events':
                    self.send_response(200); self.send_header('Content-Type', 'text/html'); self.end_headers()
                    self.wfile.write(b'<html>ok-308</html>'); return
                if self.path == '/cross':
                    self.send_response(308); self.send_header('Location', 'https://other.example.test/events'); self.end_headers(); return
            def log_message(self, *args): pass

        srv = HTTPServer(('127.0.0.1', 0), Handler)
        t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f = Fetcher(Path(tmp))
                body = f.fetch(f'http://127.0.0.1:{srv.server_port}/events/')
                self.assertEqual(body, '<html>ok-308</html>')
                fake_resp = unittest.mock.MagicMock()
                fake_resp.url = 'https://other.example.test/events'
                fake_resp.headers = Message()
                fake_resp.__enter__.return_value = fake_resp
                with patch('collect_activities.OPENER.open', return_value=fake_resp):
                    with self.assertRaises(ValueError):
                        f.fetch(f'http://127.0.0.1:{srv.server_port}/cross', robots=False)
        finally:
            srv.shutdown(); srv.server_close()

    def _redirect(self, final_url, robots_body='User-agent: *\nDisallow:'):
        """Serve one page whose response came from final_url, plus robots.txt everywhere."""
        def open_(request, timeout=None):
            resp = unittest.mock.MagicMock(); resp.__enter__.return_value = resp; resp.headers = Message()
            url = request.full_url
            is_robots = url.endswith('/robots.txt')
            resp.url = url if is_robots else final_url
            resp.read.return_value = (robots_body if is_robots and '//www.' in url else 'User-agent: *\nDisallow:' if is_robots else '<p>calendar</p>').encode()
            return resp
        return patch('collect_activities.OPENER.open', side_effect=open_)

    def test_www_twin_redirect_is_followed_but_its_robots_rules_apply(self):
        with tempfile.TemporaryDirectory() as tmp, self._redirect('https://www.library.example.test/calendar'):
            self.assertEqual(Fetcher(Path(tmp)).fetch('https://library.example.test/calendar'), '<p>calendar</p>')
        with tempfile.TemporaryDirectory() as tmp, self._redirect('https://www.library.example.test/calendar', 'User-agent: *\nDisallow: /calendar'):
            with self.assertRaisesRegex(ValueError, 'robots.txt disallows'):
                Fetcher(Path(tmp)).fetch('https://library.example.test/calendar')

    def test_other_host_redirect_is_refused_and_named(self):
        for host in ('events.library.example.test', 'www.notlibrary.example.test'):
            with tempfile.TemporaryDirectory() as tmp, self._redirect(f'https://{host}/calendar'):
                with self.assertRaisesRegex(ValueError, 'registry review: ' + host.replace('.', r'\.')):
                    Fetcher(Path(tmp)).fetch('https://library.example.test/calendar')

    def test_copied_listing_loses_editor_prefix_and_merges(self):
        src = {'id': 'visitkc', 'name': 'Area', 'region': 'Kansas City metro', 'city': 'Kansas City', 'kind': 'official-calendar', 'format': 'visitkc', 'url': 'https://example.test'}
        rows = [normalize({'name': name, 'startDate': '2026-12-30', 'url': 'https://example.test/' + str(i), 'location': {'name': 'North Italia'}}, src, NOW.isoformat(), src['url'])
                for i, name in enumerate(('Bar North Pole', 'Copy of Bar North Pole'))]
        self.assertEqual([r['title'] for r in rows], ['Bar North Pole'] * 2)
        self.assertEqual(len(reconcile([], rows, [], NOW)), 1)

    def test_public_dataset(self):
        if (ROOT/'web/activities.json').exists():validate_public(json.loads((ROOT/'web/activities.json').read_text()))


if __name__=='__main__':unittest.main()
