import tempfile, unittest, random
from pathlib import Path
from dataclasses import replace,asdict
import torch
import nexus005r3 as r
import nexus005r2 as r2
from nexus.growth.model import GrowthConfig, GrowthNexus
from nexus.config import digest
from nexus.checkpoint import load
from nexus.learning import setup
from nexus003 import cpu_state

class R3Tests(unittest.TestCase):
    def setUp(self):
        self.d=torch.device('cpu'); setup(42,self.d,2)
        self.c=GrowthConfig(width=32,heads=4,layers=8,context=128,ff_mult=2,rank=8)
        self.m=r.HLR(self.c); self.rows=r.train_rows(42,1,r.banned())
    def test_splits(self):
        for split,rows in [('train',self.rows),('dev',r.assessments(42,'dev',4,r.banned())),('exam',r.assessments(42,'exam',4,r.banned()))]:
            for q in rows:
                self.assertTrue(r2.graph_ok(q.edges,split,r.banned()))
                self.assertEqual(dict(q.edges)[q.query],q.answer)
    def test_no_answer_access_and_gradients(self):
        altered=[replace(q,answer='Z') for q in self.rows]
        for arm in r.ARMS:
            x=r.pack_inputs(self.rows,arm,self.d); y=r.pack_inputs(altered,arm,self.d)
            self.assertTrue(all(torch.equal(a,b) for a,b in zip(x,y)))
            self.m.zero_grad(); v,w=self.m.forward_task(x,arm); self.assertEqual(v.shape,(6,260)); v.square().mean().backward()
            self.assertTrue(all(p.grad is not None and torch.isfinite(p.grad).all() for p in self.m.parameters()))
    def test_raw_parity(self):
        self.m.eval(); old=GrowthNexus(self.c).eval(); old.load_state_dict(self.m.state_dict())
        with torch.no_grad():
            x,i=r.pack_inputs(self.rows,'raw_tagged',self.d)
            a=old(x)[torch.arange(len(x)),i]; b,_=self.m.forward_task((x,i),'raw_tagged')
            torch.testing.assert_close(a,b,rtol=1e-5,atol=1e-6)
    def test_masks_and_uniform(self):
        self.m.eval(); x,mask=r.pack_inputs(self.rows,'hierarchical',self.d)
        with torch.no_grad():
            a,w=self.m.forward_task((x,mask),'hierarchical'); x2=x.clone(); x2[:,:-1][~mask]=17
            b,_=self.m.forward_task((x2,mask),'hierarchical'); torch.testing.assert_close(a,b)
            _,u=self.m.forward_task((x,mask),'hierarchical',uniform=True)
            expected=mask.float()/mask.sum(-1,keepdim=True)
            for w in u: torch.testing.assert_close(w,expected)
            for arm in r.STRUCTURED:
                a,_=self.m.forward_task((x,mask),arm); b,_=self.m.forward_task((x2,mask),arm); torch.testing.assert_close(a,b)
    def test_permutation_and_corruption(self):
        self.m.eval(); x,mask=r.pack_inputs(self.rows,'hierarchical',self.d)
        with torch.no_grad():
            a,_=self.m.forward_task((x,mask),'hierarchical'); perm=torch.arange(mask.shape[1]-1,-1,-1)
            # reverse edges, including padding; HLR has no position across slots
            b,_=self.m.forward_task((torch.cat((x[:,:-1][:,perm],x[:,-1:]),1),mask[:,perm]),'hierarchical'); torch.testing.assert_close(a,b,atol=1e-5,rtol=1e-5)
            c,_=self.m.forward_task((x,mask),'hierarchical',r.corrupt_indices(self.rows,42,1,1.,self.d)); self.assertTrue(torch.isfinite(c).all()); self.assertFalse(torch.equal(a,c))
    def test_resume_and_report_metric(self):
        cfg=dict(seed=42,threads=2,lr=3e-4,run_hash='test',eval_every=1,eval_batch=6)
        dev=r.assessments(42,'dev',2,r.banned()); initial=cpu_state(self.m)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); a=r.phase(p,'a','hierarchical',self.c,self.d,cfg,initial,dev,r.banned(),2,None)
            self.assertIsNone(r.phase(p,'b','hierarchical',self.c,self.d,cfg,initial,dev,r.banned(),2,1))
            b=r.phase(p,'b','hierarchical',self.c,self.d,cfg,initial,dev,r.banned(),2,None)
            self.assertEqual(a['history'],b['history']); self.assertEqual(a['stream_hash'],b['stream_hash'])
            for k,v in load(p/'a'/'selected.pt')['model'].items(): self.assertTrue(torch.equal(v,load(p/'b'/'selected.pt')['model'][k]))
        res=r.assess(self.m,dev,'hierarchical',self.d,6); self.assertEqual(res['total'],12); self.assertEqual(res['paired']['all_six_correct']['total'],2)

if __name__=='__main__': unittest.main()
