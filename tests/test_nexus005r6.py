import unittest, random
import torch
import nexus005r6 as r
import nexus005r4 as r4
from nexus.learning import setup
from nexus.config import digest

class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=torch.device('cpu'); setup(42,cls.d,2); cls.m=r.r3.HLR(r.config(True)); cls.rows=r.dataset(17,'dev',2,set())
    def test_graph_trace(self):
        for q in r.dataset(101,'exam',3,set()):
            lookup=dict(q.edges if q.direction=='forward' else [(b,a) for a,b in q.edges]); node=q.query
            self.assertEqual(len(q.trace),q.hops)
            for x in q.trace:
                node=lookup[node]; self.assertEqual(node,x)
            self.assertEqual(len(q.edges),int(q.group.split('_')[2]))
    def test_splits(self):
        rows=[r.dataset(25,s,3,set(),s=='train') for s in ('train','dev','exam')]; sets=[{r.r5.gh(q.edges) for q in a} for a in rows]
        self.assertFalse(sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2])
        self.assertEqual(len(rows[0]),36); self.assertEqual(len(rows[2]),144)
    def test_one_hop_parity(self):
        self.m.eval(); rows=list(map(r.public,self.rows[:4]))
        with torch.no_grad():
            baseline=r4.logits(self.m,rows,self.d)
            for arm in r.ARMS:
                out,_=r.rollout(self.m,rows,self.d,arm)
                torch.testing.assert_close(out,baseline,atol=2e-5,rtol=2e-5)
    def test_label_exclusion(self):
        with self.assertRaises(TypeError): r.rollout(self.m,self.rows[:2],self.d,'soft_deep')
    def test_soft_gradient(self):
        self.m.train(); rows=[q for q in self.rows if q.hops==3][:2]; self.m.zero_grad(); f,s=r.rollout(self.m,list(map(r.public,rows)),self.d,'soft_final'); loss=r.loss_for(f,s,rows,self.d,'soft_final'); loss.backward(); self.assertTrue(torch.isfinite(loss)); self.assertIsNotNone(self.m.token.weight.grad)
    def test_mixed_depth(self):
        self.m.eval(); rows=[next(q for q in self.rows if q.hops==n) for n in (1,2,3)]; pub=list(map(r.public,rows))
        with torch.no_grad():
            final,stack=r.rollout(self.m,pub,self.d,'soft_deep'); torch.testing.assert_close(final,stack[torch.arange(3),torch.arange(3)])
            for i,q in enumerate(pub):
                f,_=r.rollout(self.m,[q],self.d,'soft_deep'); torch.testing.assert_close(final[i],f[0],atol=2e-4,rtol=2e-4)
    def test_seeded_stress(self):
        self.m.eval(); rows=list(map(r.public,self.rows[-4:]))
        with torch.no_grad():
            a,_=r.rollout(self.m,rows,self.d,'soft_corrupt',seed=9,prob=1.); b,_=r.rollout(self.m,rows,self.d,'soft_corrupt',seed=9,prob=1.); self.assertTrue(torch.equal(a,b))
    def test_shared_stream(self):
        a=r.sample(self.rows,42,1,6); b=r.sample(self.rows,42,1,6); self.assertEqual(a,b); self.assertEqual(sum(q.hops==1 for q in a),1)

if __name__=='__main__': unittest.main()
