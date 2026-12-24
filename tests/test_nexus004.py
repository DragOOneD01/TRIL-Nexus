import unittest, random, re
import torch
from nexus004 import RecurrentNexus, GrowthConfig, school, compare, DEPTHS, sample_rows
from nexus.growth.model import GrowthNexus
from nexus.data import batch

class TestRecurrent(unittest.TestCase):
    @classmethod
    def setUpClass(cls): torch.set_num_threads(2)
    def setUp(self):
        torch.manual_seed(42)
        self.c=GrowthConfig(width=64,heads=4,layers=2,context=128,ff_mult=2,rank=8)
        self.m=RecurrentNexus(self.c)
        self.x=torch.randint(0,260,(2,14))
    def test_base_exact(self):
        base=GrowthNexus(self.c); base.load_state_dict(self.m.state_dict()); base.eval(); self.m.eval()
        with torch.no_grad(): self.assertTrue(torch.equal(base(self.x),self.m(self.x,1)))
    def test_reset_exact_and_state_changes(self):
        self.m.eval()
        with torch.no_grad():
            a=self.m(self.x,1); self.assertTrue(torch.equal(a,self.m(self.x,8,True))); self.assertFalse(torch.equal(a,self.m(self.x,8)))
    def test_causality(self):
        x=self.x.clone(); x[:,7:]=(x[:,7:]+1)%260
        self.m.eval()
        with torch.no_grad():
            for k in DEPTHS: torch.testing.assert_close(self.m(self.x,k)[:,:7],self.m(x,k)[:,:7])
    def test_checkpoint_gradient(self):
        def grads(ck):
            self.m.zero_grad(set_to_none=True); self.m.train(); result=list(self.m.passes(self.x,8,activation_checkpoint=ck)); loss=sum(y.square().mean() for _,y in result); loss.backward(); return [p.grad.clone() for p in self.m.parameters()]
        a,b=grads(False),grads(True)
        for x,y in zip(a,b):
            self.assertTrue(torch.isfinite(y).all()); torch.testing.assert_close(x,y)
    def test_parameter_identity(self):
        before=[(id(p),p.numel()) for p in self.m.parameters()]; list(self.m.passes(self.x,8)); self.assertEqual(before,[(id(p),p.numel()) for p in self.m.parameters()])
    def test_school(self):
        sets=school(42); self.assertEqual(sets,school(42)); signatures={k:{r.fact for r in v if r.family.startswith('chain')} for k,v in sets.items()}
        self.assertFalse(signatures['train']&signatures['dev'] or signatures['train']&signatures['exam'] or signatures['dev']&signatures['exam'])
        for split,rows in sets.items():
            for r in rows:
                if not r.family.startswith('chain'): continue
                edges=dict(re.findall(r'([A-P])>([A-P])',r.prompt)); start=re.search(r'(?:Start |From |from |Starting at )([A-P])',r.prompt).group(1)
                for _ in range(int(r.family.split('_')[1])): start=edges[start]
                self.assertEqual(start,r.answer)
        x,y=batch(sample_rows(sets,random.Random(1),8),self.c.context,'cpu'); self.assertEqual(int((y!=-100).sum()),16)
    def test_paired(self):
        a={'predictions':[{'prompt':str(i),'family':'f','correct':v} for i,v in enumerate([False,True,True,False])]}; b={'predictions':[{'prompt':str(i),'family':'f','correct':v} for i,v in enumerate([True,False,True,False])]}; r=compare(a,b)['all']; self.assertEqual([r[k] for k in ('wrong_to_right','right_to_wrong','both_right','both_wrong')],[1,1,1,1])

if __name__=='__main__': unittest.main()
