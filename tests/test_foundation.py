import random, tempfile, unittest
from pathlib import Path
import torch
from nexus.backbone import Nexus
from nexus.config import profile,TrainConfig
from nexus.curriculum import build,fingerprint
from nexus.data import batch,TOK
from nexus.learning import setup,make_optimizer,sample_rows,update
from nexus.inference import generate,evaluate
from nexus.checkpoint import save,load,capture_rng,restore_rng

class FoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): setup(42,torch.device('cpu'),2)
    def test_utf8(self):
        for s in ('Știință, țară', '日本語', '🙂', '\x00', ''): self.assertEqual(TOK.decode(TOK.encode(s)),s)
        self.assertEqual(len(set(range(256))|{TOK.PAD,TOK.BOS,TOK.EOS,TOK.SEP}),260)
    def test_dataset_splits(self):
        sets=build(); self.assertEqual(fingerprint(sets),fingerprint(build()))
        self.assertEqual(len(sets['train']),1200)
        allp=[r.prompt for rs in sets.values() for r in rs]; self.assertEqual(len(allp),len(set(allp)))
        def facts(k): return {''.join(sorted(r.fact[:2])) for r in sets[k] if r.family=='position'}
        self.assertFalse(facts('train')&facts('dev_pairs')); self.assertFalse(facts('train')&facts('exam_pairs')); self.assertFalse(facts('dev_pairs')&facts('exam_pairs'))
        for rs in sets.values():
            for r in rs:
                if r.family=='position': self.assertEqual(r.answer,r.fact[0 if r.fact.endswith('first') else 1])
    def test_answer_only(self):
        rows=build()['train'][:2]; x,y=batch(rows,128,'cpu')
        for r,ys in zip(rows,y): self.assertEqual(ys[ys!=-100].tolist(),[*TOK.encode(r.answer),TOK.EOS])
    def test_causality(self):
        model=Nexus(profile('smoke')).eval(); x=torch.randint(0,256,(2,20)); z=x.clone(); z[:,10:]=torch.randint(0,256,(2,10))
        with torch.no_grad(): torch.testing.assert_close(model(x)[:,:10],model(z)[:,:10],rtol=0,atol=0)
    def test_padding_invariance(self):
        model=Nexus(profile('smoke')).eval(); x=torch.randint(0,256,(1,12)); z=torch.cat([x,torch.full((1,10),TOK.PAD)],dim=1)
        with torch.no_grad(): torch.testing.assert_close(model(x),model(z)[:,:12],rtol=1e-5,atol=1e-6)
        self.assertEqual(generate(model,['X'],'cpu')[0],generate(model,['X','A longer prompt'],'cpu')[0])
    def test_tied_weights(self):
        model=Nexus(profile('smoke')); self.assertEqual(model.parameter_count(),91904)
        self.assertNotIn('lm_head.weight',model.state_dict()); x=torch.tensor([[1,2,3]])
        torch.testing.assert_close(model(x),model.hidden(x)@model.token.weight.T)
    def test_resume_exact(self):
        dev=torch.device('cpu'); cfg=TrainConfig(steps=4,batch=4); setup(42,dev,2)
        model=Nexus(profile('smoke')); opt=make_optimizer(model,cfg); sampler=random.Random(44); rs=build()['train']; groups=([r for r in rs if r.family=='copy'],[r for r in rs if r.family=='position'])
        def step(m,o,s): return update(m,o,sample_rows(groups,s,cfg.batch),cfg,dev)
        step(model,opt,sampler)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.pt'; save(path,{'model':model.state_dict(),'optimizer':opt.state_dict(),'rng':capture_rng(sampler,dev)})
            expected=step(model,opt,sampler)
            restored=Nexus(profile('smoke')); op2=make_optimizer(restored,cfg); s2=random.Random(); cp=load(path)
            restored.load_state_dict(cp['model']); op2.load_state_dict(cp['optimizer']); restore_rng(cp['rng'],s2,dev)
            self.assertEqual(expected,step(restored,op2,s2))
            for k,v in model.state_dict().items(): self.assertTrue(torch.equal(v,restored.state_dict()[k]),k)
    def test_generation_contract(self):
        class Fake(torch.nn.Module):
            config=profile('smoke')
            def forward(self,x):
                out=torch.zeros((*x.shape,260)); out[:,:,ord('A')]=1; out[:,:,TOK.PAD]=100
                out[:,:,TOK.EOS]=torch.where(x==ord('A'),torch.tensor(2.),torch.tensor(0.)); return out
        from nexus.curriculum import Example
        r=evaluate(Fake(),[Example('X','A','copy','A'),Example('X','B','copy','B')],'cpu')
        self.assertEqual(r['correct'],1); self.assertTrue(all(p['eos'] for p in r['predictions']))

if __name__=='__main__': unittest.main()
