import tempfile,unittest
from pathlib import Path
import torch
import nexus010 as n

class MemoryTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(2)
        self.rows,_=n.r9.mixed_dataset(123,1,set())
        self.j,self.deleted,self.unknown=n.build(77,self.rows,32)
    def test_journal_versions_and_restore(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'journal.jsonl';self.j.save(p);j=n.Journal.restore(p)
            self.assertEqual(self.j.records,j.records);self.assertEqual(len(j.active()),32)
            self.assertEqual(sum(r.revision==2 for r in j.active()),2)
            self.assertFalse(any(r.deleted for r in j.active()))
            with self.assertRaises(ValueError):j.append(j.records[0])
    def test_exact_lookup_current_only(self):
        idx=n.Index(self.j.active())
        for q in self.rows:
            r=self.j.latest[q.group];self.assertEqual(idx.exact_get(r.key),r)
        for k in self.deleted+self.unknown:self.assertIsNone(idx.exact_get(k))
    def test_noisy_and_partial(self):
        idx=n.Index(self.j.active());r=self.j.latest[self.rows[0].group]
        for condition,(nobs,flips) in n.CONDITIONS.items():
            x=n.cue(r.key,condition,12);self.assertEqual(sum(v!=0 for v in x),nobs);self.assertEqual(sum(v==-w for v,w in zip(x,r.key)),flips)
            a=idx.rank([x])[0];self.assertEqual(a,idx.rank([x])[0]);self.assertEqual(idx.records[a[0]],r)
    def test_hybrid_complete_key_authoritative(self):
        idx=n.Index(self.j.active())
        for k in self.deleted+self.unknown:
            self.assertIsNone(idx.hybrid(k,(0,1.,1.),(0.,0.)))
        r=self.j.active()[0];self.assertEqual(idx.hybrid(r.key,(1,1.,1.),(0.,0.)),r)
    def test_tie_abstain(self):
        idx=n.Index(self.j.active());r=self.j.active()[0];self.assertIsNone(idx.choose(r.key,(0,1.,0.),(0.,0.)))
    def test_payload_no_labels_and_order(self):
        for q in self.rows:
            pub=n.public_from(q,self.j.latest[q.group]);self.assertEqual(pub,n.r9.public(q));self.assertFalse(hasattr(pub,'expected_trace'));self.assertFalse(hasattr(pub,'distance'))
    def test_calibration_and_accounting(self):
        j,req=n.dev_rows(888,32);idx=n.Index(j.active());th,stats=n.calibrate(idx,req,idx.rank([x['cue'] for x in req]));s,detail=n.eval_index(idx,req,th)
        self.assertEqual(len(detail),4*len(req));self.assertTrue(all(v['wrong_accept']==0 for k,v in s['metrics'].items() if k.startswith('calibrated/')))
        for x in s['metrics'].values():self.assertEqual(x['total'],x['correct']+x['wrong_accept']+x['abstained'])
    def test_wrong_payload_not_silently_substituted(self):
        q=self.rows[0];r=next(x for x in self.j.active() if x.id!=q.group);pub=n.public_from(q,r);self.assertEqual(pub.typed,r.typed);self.assertNotEqual(pub.typed,q.typed)

if __name__=='__main__':unittest.main()
