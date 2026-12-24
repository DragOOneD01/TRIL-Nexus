import random,tempfile,unittest
from pathlib import Path
import torch
from nexus.factorized.model import FactorLinear,FactorNexus,arm_config,pack,unpack,packed_state,restore_packed,hard_sign
from nexus.factorized.geometry import rotation_probe
from nexus.config import TrainConfig
from nexus.curriculum import build
from nexus.learning import setup,make_optimizer,update,sample_rows
from nexus.checkpoint import save,load,capture_rng,restore_rng
from nexus.backbone import Nexus

class FactorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): setup(42,torch.device('cpu'),2)
    def test_linear_equivalence(self):
        for binary in (False,True):
            m=FactorLinear(17,21,5,binary); x=torch.randn(2,3,17)
            torch.testing.assert_close(m(x),torch.nn.functional.linear(x,m.effective_weight(),m.bias),atol=1e-6,rtol=1e-5)
            m(x).square().mean().backward()
            for k,p in m.named_parameters(): self.assertTrue(torch.isfinite(p.grad).all() and p.grad.abs().sum()>0,k)
            if binary: self.assertTrue(torch.equal(m.factors()[0],hard_sign(m.left)))
    def test_pack(self):
        for n in (1,7,8,9,129):
            x=torch.randn(n); x[0]=0; torch.testing.assert_close(unpack(pack(x),x.shape),hard_sign(x),rtol=0,atol=0)
        m=FactorNexus(arm_config('binary',True)).eval(); x=torch.randint(0,256,(2,20))
        restored=restore_packed(packed_state(m))
        with torch.no_grad(): torch.testing.assert_close(m(x),restored(x),rtol=0,atol=0)
        payload=packed_state(m); size=sum(t.numel()*t.element_size() for group in ('float','packed') for t in payload[group].values())
        self.assertEqual(size,m.storage()['packed_payload_bytes'])
    def test_causality(self):
        for arm in ('factorized','binary','expanded_binary'):
            m=FactorNexus(arm_config(arm,True)).eval(); x=torch.randint(0,256,(2,20)); y=x.clone(); y[:,10:]=torch.randint(0,256,(2,10))
            with torch.no_grad(): torch.testing.assert_close(m(x)[:,:10],m(y)[:,:10],rtol=0,atol=0)
    def test_dense_parity(self):
        c=arm_config('control',True); torch.manual_seed(42); m=Nexus(c); torch.manual_seed(42); n=FactorNexus(c)
        for k,v in m.state_dict().items(): self.assertTrue(torch.equal(v,n.state_dict()[k]),k)
    def test_rotation(self):
        p=rotation_probe(torch.randn(32,48),8)
        self.assertLess(p['rotation_product_relative_error'],1e-5)
        self.assertTrue(all(b<=a+1e-6 for a,b in zip(p['alignment_loss'],p['alignment_loss'][1:])))
    def test_binary_resume(self):
        dev=torch.device('cpu'); cfg=TrainConfig(steps=4,batch=4); setup(42,dev,2)
        c=arm_config('binary',True); m=FactorNexus(c); o=make_optimizer(m,cfg); rng=random.Random(44); rs=build()['train']; groups=([r for r in rs if r.family=='copy'],[r for r in rs if r.family=='position'])
        def step(m,o,rng): return update(m,o,sample_rows(groups,rng,cfg.batch),cfg,dev)
        step(m,o,rng)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.pt'; save(p,{'model':m.state_dict(),'optimizer':o.state_dict(),'rng':capture_rng(rng,dev)}); want=step(m,o,rng)
            n=FactorNexus(c); no=make_optimizer(n,cfg); nr=random.Random(); cp=load(p); n.load_state_dict(cp['model']); no.load_state_dict(cp['optimizer']); restore_rng(cp['rng'],nr,dev)
            self.assertEqual(want,step(n,no,nr))
            for k,v in m.state_dict().items(): self.assertTrue(torch.equal(v,n.state_dict()[k]),k)

if __name__=='__main__': unittest.main()
