import tempfile, unittest
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus005r4 as r
import nexus005r3 as r3
from nexus.growth.model import GrowthConfig
from nexus.config import digest
from nexus.checkpoint import load
from nexus003 import cpu_state

class TestInhibition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=torch.device('cpu'); r.setup(42,cls.d,2)
        cls.c=GrowthConfig(width=32,heads=4,layers=8,context=128,ff_mult=2,rank=4)
        cls.initial=cpu_state(r3.HLR(cls.c)); cls.cfg=dict(seed=42,fraction=.02,threads=2,steps=2,eval_every=1,eval_batch=16,mask_lr=.005,lr=.0003,run_hash='test',base_sha256='test')
        cls.dev=r.dataset(5,'dev',1,[2],frozenset())
    def test_mask_cardinality_gradient_restore(self):
        m,b=r.create(self.c,self.initial,'delete',self.cfg,self.d); rows=r.training_rows(42,1,frozenset(),True)
        for k,s in b.scores.items():
            keep=b.keep(k); self.assertEqual(int((keep==0).sum()),b.counts[k]); self.assertTrue(((keep==0)|(keep==1)).all())
        l=r.logits(m,rows,self.d); F.cross_entropy(l,torch.tensor([ord(q.answer) for q in rows])).backward()
        self.assertTrue(all(p.grad is None for p in m.parameters())); self.assertTrue(all(p.grad is not None and torch.isfinite(p.grad).all() for p in b.parameters()))
        torch.optim.AdamW(b.parameters(),lr=.005).step(); self.assertTrue(r.same_base(m,self.initial)); self.assertEqual(r.parity(m,b,self.initial,rows,self.d),0)
        m.eval(); a=r.logits(m,rows,self.d); b.set_sparse(b.sparse()); self.assertTrue(torch.equal(a,r.logits(m,rows,self.d)))
    def test_role_marker_and_no_answer(self):
        rows=r.tasks((('A','B'),('C','D')),'g'); x,_=r.pack(rows,self.d)
        for i,q in enumerate(rows):
            self.assertEqual(int(x[i,-1,1]),ord('Q' if q.direction=='forward' else 'I')); self.assertEqual(int(x[i,-1,3]),ord(q.query))
            pairs=dict(q.edges) if q.direction=='forward' else {b:a for a,b in q.edges}; self.assertEqual(pairs[q.query],q.answer)
    def test_disjoint_graphs_and_matched_stream(self):
        a=r.dataset(7,'dev',3,[2,3],frozenset()); b=r.dataset(7,'exam',3,[2,3],frozenset()); key=lambda q:r.r2.graph_key(q.edges)
        self.assertFalse(set(map(key,a)) & set(map(key,b)))
        for i in range(1,10):
            x=r.training_rows(42,i,frozenset(),False); y=r.training_rows(42,i,frozenset(),True)
            self.assertEqual(x[:6],y[:6]); self.assertTrue(all(q.direction=='inverse' for q in x)); self.assertTrue(all(q.direction=='forward' for q in y[6:]))
            self.assertFalse(set(map(key,x)) & set(map(key,a+b)))
    def test_resume_exact(self):
        m,_=r.create(self.c,self.initial,'base',self.cfg,self.d); dev=r.assess(m,self.dev,self.d,16)['metrics']; del m
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a'; b=Path(tmp)/'b'; a.mkdir(); b.mkdir()
            x=r.phase(a,'delete',self.c,self.initial,self.cfg,self.d,self.dev,frozenset(),dev,None)
            self.assertIsNone(r.phase(b,'delete',self.c,self.initial,self.cfg,self.d,self.dev,frozenset(),dev,1))
            y=r.phase(b,'delete',self.c,self.initial,self.cfg,self.d,self.dev,frozenset(),dev,None)
            for k in ('selected_key','stream_hash','shared_hash','selected_step'): self.assertEqual(x[k],y[k])
            ca=load(a/'delete'/'resume.pt'); cb=load(b/'delete'/'resume.pt')
            for k in ca['active']: self.assertTrue(torch.equal(ca['active'][k],cb['active'][k]))
            for k in ca['optimizer']['state']:
                for field in ca['optimizer']['state'][k]: self.assertTrue(torch.equal(ca['optimizer']['state'][k][field],cb['optimizer']['state'][k][field]))
    def test_transition_counts_and_reject_bad_mask(self):
        m,b=r.create(self.c,self.initial,'delete',self.cfg,self.d); state=b.sparse(); k=next(iter(state)); state[k]=state[k].float()
        with self.assertRaises(ValueError): b.set_sparse(state)
        a=r.assess(m,self.dev,self.d,16); t=r.transitions(a,a)
        for k in t: self.assertEqual(t[k]['right_to_wrong']+t[k]['wrong_to_right'],0)

if __name__=='__main__': unittest.main()
