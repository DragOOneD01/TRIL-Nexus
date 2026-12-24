import tempfile,unittest,random
from pathlib import Path
from unittest.mock import patch
import torch
from nexus.growth.model import GrowthConfig,GrowthNexus,Plastic,Consolidated,FrozenProduct,hard_sign
from nexus.growth.school import lessons,sample
from nexus.learning import setup,update
from nexus.config import TrainConfig
from nexus.checkpoint import load
import nexus003 as runner

class GrowthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): setup(42,torch.device('cpu'),2)
    def config(self): return GrowthConfig(width=64,heads=4,layers=2,context=128,ff_mult=2,rank=8)
    def test_packed_forward_backward(self):
        p=Plastic(17,21,5,1); p.eval(); p.requires_grad_(False)
        with torch.no_grad(): p.row.uniform_(.5,1.5); p.col.uniform_(.5,1.5); p.latent.uniform_(-2,2); p.gate.fill_(.7)
        frozen=Consolidated.from_plastic(p); x=torch.randn(2,3,17,requires_grad=True); y=x.detach().clone().requires_grad_()
        a=p(x); b=frozen(y); torch.testing.assert_close(a,b,rtol=0,atol=0)
        g=torch.randn_like(a); a.backward(g); b.backward(g); torch.testing.assert_close(x.grad,y.grad,rtol=1e-5,atol=1e-6)
        self.assertEqual(len(list(frozen.parameters())),0); self.assertEqual(frozen.left.dtype,torch.uint8)
    def test_saved_tensors_are_packed(self):
        f=Consolidated.from_plastic(Plastic(17,21,5,1)); x=torch.randn(2,3,17,requires_grad=True); saved=[]
        def hook(t): saved.append((t.dtype,tuple(t.shape))); return t
        with torch.autograd.graph.saved_tensors_hooks(hook,lambda x:x): f(x).sum().backward()
        self.assertNotIn((torch.float32,(21,5)),saved); self.assertNotIn((torch.float32,(5,17)),saved)
        self.assertTrue(any(dtype==torch.uint8 for dtype,_ in saved))
    def test_four_cycles_and_immutable_core(self):
        m=GrowthNexus(self.config()); x=torch.randint(0,256,(2,20)); before_count=None
        for i in range(4):
            m.eval(); before=m(x).detach(); m.consolidate(); torch.testing.assert_close(before,m(x),rtol=0,atol=0)
            frozen={k:v.clone() for k,v in m.state_dict().items()}; self.assertEqual(m.storage()['trainable_parameters'],0)
            self.assertEqual(m.storage()['rank_total_per_matrix'],8*(i+1))
            restored=runner.restore(runner.snapshot(m),torch.device('cpu')); torch.testing.assert_close(m(x),restored(x),rtol=0,atol=0)
            if i==3: break
            m.grow(); torch.testing.assert_close(before,m(x),rtol=0,atol=0)
            count=m.storage()['trainable_parameters']; self.assertEqual(count,before_count or count); before_count=count
            opt=torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=.01)
            m.train()
            for _ in range(2): opt.zero_grad(); m(x).square().mean().backward(); opt.step()
            self.assertTrue(any(p.grad is not None and p.grad.abs().sum()>0 for n,p in m.named_parameters() if 'plastic.left' in n))
            for k,v in frozen.items(): self.assertTrue(torch.equal(m.state_dict()[k],v),k)
    def test_causality(self):
        m=GrowthNexus(self.config()); m.consolidate(); m.grow(); m.eval(); x=torch.randint(0,256,(2,20)); y=x.clone(); y[:,10:]=torch.randint(0,256,(2,10))
        with torch.no_grad(): torch.testing.assert_close(m(x)[:,:10],m(y)[:,:10],rtol=0,atol=0)
    def test_curriculum_and_schedule(self):
        s=lessons(42); self.assertEqual([len(x['train']) for x in s],[1200]*4)
        for i in range(4):
            rows=sample(s,i,random.Random(42),8); self.assertEqual(len(rows),8)
            if i: self.assertEqual(sum(r in s[i]['train'] for r in rows),4)
            for stage in s:
                self.assertFalse(any(r in stage[k] for r in rows for k in stage if k!='train'))
    def test_retention_rejects_lost_prompt_even_with_net_gain(self):
        def res(correct): return {'correct':sum(correct),'total':len(correct),'by_family':{},'predictions':[{'prompt':str(i),'correct':v} for i,v in enumerate(correct)]}
        baseline={'G0_dev_pairs':res([True,False,False]),'G1_dev_pairs':res([False]),'G1_dev_form':res([False])}
        candidate={'G0_dev_pairs':res([False,True,True]),'G1_dev_pairs':res([True]),'G1_dev_form':res([True])}
        self.assertFalse(runner.gate_metrics(candidate,baseline,1,.5,0)['eligible'])
    def test_resume_exact_and_multistage_pipeline(self):
        # Override acceptance ONLY for this mechanical integration test, not the actual experiment.
        original=runner.gate_metrics
        def forced(*a,**kw): return {**original(*a,**kw),'eligible':True}
        with tempfile.TemporaryDirectory() as d,patch.object(runner,'gate_metrics',forced):
            a=Path(d)/'full'; b=Path(d)/'resumed'; args=['--small','--device','cpu','--threads','2','--steps','2','--eval-every','1','--generations','2']
            runner.main(args+['--run',str(a)]); runner.main(args+['--run',str(b),'--stop-after','1']); runner.main(['--run',str(b),'--resume'])
            for arm in ('growth','control'):
                for i in range(2):
                    p=a/arm/f'G{i}'/'resume.pt'; q=b/arm/f'G{i}'/'resume.pt'; x,y=load(p),load(q)
                    self.assertEqual(x['counters'],y['counters']); self.assertEqual(x['rng']['sampler'],y['rng']['sampler']); self.assertTrue(torch.equal(x['rng']['torch'],y['rng']['torch']))
                    for k,v in x['current']['model'].items(): self.assertTrue(torch.equal(v,y['current']['model'][k]),k)
                    for k,v in x['optimizer']['state'].items():
                        for n,t in v.items(): self.assertTrue(torch.equal(t,y['optimizer']['state'][k][n]),n)
            self.assertTrue((b/'growth/G1/selected.pt').exists()); self.assertTrue(list(Path(d).glob('resumed_report_*.zip')))
    def test_rejection_rollback(self):
        # Real short training run with an intentionally impossible mastery requirement.
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'reject'; runner.main(['--small','--device','cpu','--threads','2','--steps','1','--eval-every','1','--generations','2','--min-dev','1','--run',str(root)])
            s=runner.read(root/'summary.json'); self.assertEqual(s['growth_stop'],'rejected'); self.assertIsNone(s['last_accepted_generation']); self.assertFalse((root/'growth/G0/selected.pt').exists()); self.assertFalse((root/'growth/G1').exists())

if __name__=='__main__': unittest.main()
