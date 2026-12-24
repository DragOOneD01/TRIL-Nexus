import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import nexus013a as n

class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.known={s:n.with_index(n.parse(s,n.fixture_source(s)[0],True)) for s in n.CATALOG}
    def test_only_two_catalog_sources(self):
        self.assertEqual(len(n.CATALOG),2)
        with tempfile.TemporaryDirectory() as p:
            with self.assertRaises(ValueError):n.Store(Path(p),'fixture').acquire('https://localhost','invalid')
    def test_json_duplicate_keys(self):
        with self.assertRaises(ValueError):n.parse('countries',b'[{"cca2":"AT","cca2":"DE"}]',True)
    def test_csv_schema_rejected(self):
        with self.assertRaises(ValueError):n.parse('geoborders',b'a,b\nAT,DE\n',True)
    def test_incomplete_live_rejected(self):
        with self.assertRaises(ValueError):n.parse('countries',n.fixture_source('countries')[0],False)
    def test_missing_not_negative(self):
        p=self.known['countries'];p['covered'].remove('AT')
        self.assertIsNone(n.claim(p,'AT','DE'))
    def test_asymmetric_not_negative(self):
        p=self.known['countries'];p['_edges'].add(('AT','DE'));p['_edges'].discard(('DE','AT'))
        self.assertIsNone(n.claim(p,'AT','DE'))
    def test_two_sources_needed(self):
        ledger=n.reconcile(('AT','DE'),{'countries':self.known['countries']})
        self.assertEqual(ledger[0]['state'],'unknown')
    def test_conflict_retains_both_worlds(self):
        p=n.perturb(self.known,'flip');l=n.reconcile(('AT','DE'),p)
        self.assertTrue(l[0]['conflict']);self.assertEqual(l[0]['state'],'unknown')
        self.assertEqual(n.bounds(l,{'AT':'A','DE':'B'}),((),(('A','B'),('B','A'))))
    def test_unknown_does_not_change_conclusion(self):
        self.assertEqual(n.answer_bounds(3,3),3);self.assertEqual(n.answer_bounds(3,1),n.ABSTAIN)
        self.assertEqual(n.answer_bounds(n.ABSTAIN,n.ABSTAIN),n.ABSTAIN)
    def test_bounded_acquisition(self):
        with tempfile.TemporaryDirectory() as p:
            s=n.Store(Path(p),'fixture');s.ensure(n.SCOPES['central_europe'],1);s.ensure(n.SCOPES['mixed'],1)
            self.assertEqual(len(s.events),1);self.assertTrue(all(x['state']=='unknown' for x in n.reconcile(n.SCOPES['mixed'],s.data)))
            s.ensure(n.SCOPES['mixed'],2);self.assertEqual(len(s.events),2)
            self.assertTrue(all(x['state']!='unknown' for x in n.reconcile(n.SCOPES['mixed'],s.data)))
    def test_live_failure_no_fallback(self):
        with tempfile.TemporaryDirectory() as p,patch.object(n,'fetch',side_effect=OSError('offline')):
            s=n.Store(Path(p),'live');s.ensure(n.SCOPES['mixed'],2)
            self.assertEqual(len(s.events),2);self.assertEqual(s.data,{})
    def test_replay_integrity(self):
        with tempfile.TemporaryDirectory() as p,tempfile.TemporaryDirectory() as q:
            s=n.Store(Path(p),'fixture');s.acquire('countries','test');(Path(p)/'countries.snapshot').write_bytes(b'tampered')
            t=n.Store(Path(q),'replay',Path(p));t.acquire('countries','test');self.assertEqual(t.data,{})
            self.assertIn('provenance mismatch',t.events[0]['error'])
    def test_no_evidence_abstains_without_solver(self):
        with patch.object(n,'solve',return_value=[]) as solver:
            rows=n.run_queries(None,{},None,4)
            self.assertTrue(all(x['prediction']==n.ABSTAIN for x in rows));self.assertEqual(solver.call_args.args[1],[])
    def test_question_only_requested_pair(self):
        rows=n.run_queries(None,self.known,None,4,True,question=['central_europe','RO','AT'])
        self.assertEqual(len(rows),1);self.assertEqual((rows[0]['start'],rows[0]['goal']),('RO','AT'));self.assertNotEqual(rows[0]['prediction'],n.ABSTAIN)
    def test_missing_source_preserves_unknown(self):
        rows=n.reconcile(('AT','DE'),{'geoborders':self.known['geoborders']})
        self.assertEqual(rows[0]['state'],'unknown')
    def test_reference_scope(self):
        ref=json.loads((n.ROOT/'nexus013a_reference.json').read_text())['directed_edges']
        for k,edges in ref.items():
            es=set(map(tuple,edges));self.assertTrue(all(a in n.SCOPES[k] and b in n.SCOPES[k] and a!=b and (b,a) in es for a,b in es))

if __name__=='__main__':unittest.main()
