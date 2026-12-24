import csv, io, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import nexus014br1 as m

class CurriculumAcquisitionTests(unittest.TestCase):
    def test_all_catalog_schemas(self):
        for source in m.CATALOG:
            with self.subTest(source=source):
                rows,dup=m.parse(source,m.fixture_data(source),True)
                self.assertEqual(len(rows),1);self.assertEqual(dup,0);self.assertEqual(rows[0]['source'],source)
    def test_malformed_schema_and_incomplete(self):
        for data in (b'<html>error</html>',b'word,level\ncat,A1\n',b'\xff',b'\x00'):
            with self.assertRaises((ValueError,UnicodeError)):m.parse('cue_vocabulary',data,True)
        with self.assertRaises(ValueError):m.parse('cue_vocabulary',m.fixture_data('cue_vocabulary'))
    def test_duplicate_rows_and_bad_row(self):
        b=m.fixture_data('cue_vocabulary');header,row=b.splitlines();rows,d=m.parse('cue_vocabulary',b+row+b'\n',True)
        self.assertEqual((len(rows),d),(1,1))
        with self.assertRaises(ValueError):m.parse('cue_vocabulary',b+b'a,b,c\n',True)
    def test_cefr_levels(self):
        self.assertEqual(m.level_of('A1.3'),'A1');self.assertEqual(m.level_of('B2.2*'),'UNASSIGNED');self.assertEqual(m.level_of(''),'UNASSIGNED');self.assertEqual(m.level_of('A1-A2'),'UNASSIGNED')
    def test_cache_integrity_and_offline(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);run=p/'run';run.mkdir();lib=m.Library(p/'cache',run,fixture=True)
            self.assertTrue(lib.acquire('cue_vocabulary','fixture'))
            cached=m.Library(p/'cache',run,offline=True,fixture=True,fetcher=lambda _:self.fail('network used'))
            self.assertTrue(cached.acquire('cue_vocabulary','offline'));self.assertEqual(cached.records,lib.records)
            h=cached.prov['cue_vocabulary']['sha256'];(p/'cache'/(h+'.csv')).write_bytes(b'tampered')
            bad=m.Library(p/'cache',run,offline=True,fixture=True);self.assertFalse(bad.acquire('cue_vocabulary','tamper'));self.assertIn('hash mismatch',bad.events[0]['error']);self.assertFalse(bad.records)
    def test_no_synthetic_cache_as_real(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);run=p/'run';run.mkdir();m.Library(p/'cache',run,fixture=True).acquire('cue_vocabulary','fixture');lib=m.Library(p/'cache',run,offline=True)
            self.assertFalse(lib.acquire('cue_vocabulary','must not trust fixture'))
    def test_failed_fetch_not_promoted(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);run=p/'run';run.mkdir();lib=m.Library(p/'cache',run,fetcher=lambda s:(b'<html>blocked</html>',{}))
            self.assertFalse(lib.acquire('cue_vocabulary','bad source'));self.assertFalse((p/'cache'/'cue_vocabulary.json').exists())
    def test_unknown_level_and_prerequisite(self):
        records={s:m.parse(s,m.fixture_data(s),True)[0] for s in m.CATALOG};q=m.programme(records,'A1')
        self.assertFalse(q['mastery_inferred']);self.assertFalse(q['exam_created']);self.assertTrue(q['teaching_pool_only']);self.assertTrue(q['unlisted_token_counts']);self.assertEqual(q['lexicon'][0]['mastery'],'unassessed');self.assertTrue(all(not r['mastery_verified'] for r in q['dependency_audit']))
        self.assertIn('walk', [r['word'] for r in q['lexicon']]);self.assertGreater(q['listed_tokens_at_target'],1)
    def test_preserve_conflicting_levels(self):
        records={s:m.parse(s,m.fixture_data(s),True)[0] for s in ('cefr_vocabulary','cue_vocabulary')};records['cue_vocabulary'][0]['level']='B1';q=m.programme(records,'A1');self.assertEqual(q['level_conflicts'][0]['levels'],['A1','B1']);self.assertEqual(len(q['lexicon'][0]['sources']),2)
    def test_url_allowlist(self):
        with self.assertRaises(KeyError):m.fetch('unknown')
        self.assertEqual(m.CATALOG['cefr_vocabulary']['url'].split('/')[2],m.acquisition.HOST)
    def test_connection_guard(self):
        c=m.EnglishCueHTTPS('englishcue.app',443,timeout=1)
        with patch.object(m.socket,'getaddrinfo',return_value=[(2,1,6,'',('127.0.0.1',443))]):
            with self.assertRaisesRegex(ValueError,'nonpublic'):c.connect()
    def test_http_success_and_rejections(self):
        from unittest.mock import MagicMock
        data=m.fixture_data('cue_vocabulary')
        def connection(status,ct,body,encoding='identity',length=None):
            c=MagicMock();r=MagicMock();c.getresponse.return_value.__enter__.return_value=r;r.status=status
            h={'Content-Type':ct,'Content-Encoding':encoding,'Content-Length':str(len(body) if length is None else length)}
            r.getheader.side_effect=lambda k,default=None:h.get(k,default);r.read1.side_effect=[body,b''];return c
        c=connection(200,'text/csv; charset=utf-8',data)
        with patch.object(m,'EnglishCueHTTPS',return_value=c):
            b,meta=m.fetch('cue_vocabulary');self.assertEqual(b,data);self.assertEqual(meta['content_type'],'text/csv');self.assertEqual(c.request.call_args.args[:2],('GET','/datasets/english-vocabulary-by-topic.csv'));c.close.assert_called_once()
        for c in (connection(302,'text/csv',data),connection(200,'text/html',data),connection(200,'text/csv',data,'gzip'),connection(200,'text/csv',data,length=m.LIMIT+1),connection(200,'text/csv',data,length=len(data)+1)):
            with patch.object(m,'EnglishCueHTTPS',return_value=c):
                with self.assertRaises(ValueError):m.fetch('cue_vocabulary')
                c.close.assert_called_once()
    def test_live_transport_reuse(self):
        from unittest.mock import MagicMock
        data=m.fixture_data('cefr_vocabulary');c=MagicMock();r=c.getresponse.return_value.__enter__.return_value;r.status=200
        r.getheader.side_effect=lambda k,default=None:{'Content-Type':'text/plain','Content-Length':str(len(data))}.get(k,default);r.read1.side_effect=[data,b'']
        with patch.object(m.acquisition,'PublicHTTPS',return_value=c) as connect:
            b,_=m.fetch('cefr_vocabulary');self.assertEqual(b,data);self.assertEqual(connect.call_args.args[:2],('raw.githubusercontent.com',443))
    def test_failed_refresh_keeps_valid_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);run=p/'run';run.mkdir();lib=m.Library(p/'cache',run,fixture=True);lib.acquire('cue_vocabulary','fixture');before=(p/'cache'/'cue_vocabulary.json').read_bytes()
            with patch.object(m,'fixture_data',return_value=b'<html>error</html>'):
                self.assertFalse(m.Library(p/'cache',run,refresh=True,fixture=True).acquire('cue_vocabulary','refresh'))
            self.assertEqual(before,(p/'cache'/'cue_vocabulary.json').read_bytes())

if __name__=='__main__':unittest.main()
