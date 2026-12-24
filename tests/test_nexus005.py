import ast, collections, json, random, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import torch
import nexus005 as n
from nexus.growth.model import GrowthConfig
from nexus.checkpoint import load

class PyramidTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.c=GrowthConfig(width=64,heads=4,layers=8,context=128,ff_mult=2,rank=8)
        cls.sets=n.school(42)
    def test_equal_params_and_block_calls(self):
        a=n.make_model('sequential',self.c); b=n.make_model('pyramid',self.c); b.load_state_dict(a.state_dict())
        self.assertEqual(a.storage(),b.storage()); self.assertEqual(list(a.state_dict()),list(b.state_dict()))
        x=torch.randint(0,260,(2,11)); calls=[]
        hooks=[block.register_forward_hook(lambda m,i,o,k=k:calls.append(k)) for k,block in enumerate(b.blocks)]
        self.assertFalse(torch.equal(a(x),b(x))); self.assertEqual(calls,list(range(8)))
        for h in hooks: h.remove()
    def test_causal_and_gradients(self):
        b=n.PyramidNexus(self.c); x=torch.randint(0,260,(2,12)); y=x.clone(); y[:,7:]=(y[:,7:]+1)%260
        b.eval(); torch.testing.assert_close(b(x)[:,:7],b(y)[:,:7],atol=1e-5,rtol=1e-5)
        b.train(); b(x).square().mean().backward()
        for p in b.parameters(): self.assertTrue(p.grad is not None and torch.isfinite(p.grad).all())
        for block in b.blocks: self.assertTrue(any(torch.count_nonzero(p.grad)>0 for p in block.parameters()))
    def test_school(self):
        graphs={k:{r.fact for r in v if r.family.startswith('hop_')} for k,v in self.sets.items()}
        self.assertEqual([len(graphs[k]) for k in ('train','dev','exam')],[1200,48,128])
        self.assertFalse(graphs['train']&graphs['dev'] or graphs['train']&graphs['exam'] or graphs['dev']&graphs['exam'])
        for rows in self.sets.values():
            for r in rows:
                if not r.family.startswith('hop_'): continue
                if r.family.endswith('_canonical'): _,start,hops=r.prompt[:-1].split(' | ')
                else: _,start,_,hops=r.prompt.split(':')[0].split()
                self.assertEqual(n.follow(ast.literal_eval(r.fact),start,int(hops)),r.answer)
                self.assertLessEqual(len(n.TOK.prompt(r.prompt))+4,self.c.context)
    def test_curriculum(self):
        g={k:[r for r in self.sets['train'] if r.family==k] for k in ('copy','position',*(f'hop_{h}_canonical' for h in n.HOPS))}
        for stage,h in enumerate(n.HOPS):
            rows=n.draw(g,random.Random(42),stage,8); families=collections.Counter(r.family for r in rows)
            self.assertEqual(families[f'hop_{h}_canonical'],4 if stage else 6)
            self.assertEqual(families['copy']+families['position'],2)
            self.assertTrue(all(not r.family.startswith('hop_') or int(r.family.split('_')[1])<=h for r in rows))
    def test_diagnostics(self):
        rows=self.sets['dev'][:3]+[r for r in self.sets['dev'] if r.family=='hop_1_canonical'][:2]
        m=n.PyramidNexus(self.c); result=n.diagnostics(m,rows,torch.device('cpu'),2)
        self.assertEqual(result['total'],5); self.assertTrue(m.training)
        for key in ('teacher_first_correct','teacher_eos_correct','greedy_first_correct','eos'):
            self.assertEqual(result[key],sum(p[key] for p in result['predictions']))
    def test_resume_and_report(self):
        original=self.sets; reduced=dict(original)
        for split in ('dev','exam'):
            groups={r.family for r in original[split]}
            reduced[split]=[next(r for r in original[split] if r.family==k) for k in sorted(groups)]
        with tempfile.TemporaryDirectory() as tmp, patch.object(n,'school',return_value=reduced):
            root=Path(tmp)/'paused'; ref=Path(tmp)/'continuous'
            args=['--device','cpu','--small','--stage-steps','1','--eval-every','1','--threads','2']
            n.main(args+['--run',str(root),'--stop-after','2']); self.assertTrue((root/'sequential/resume.pt').exists())
            n.main(['--run',str(root),'--resume']); n.main(args+['--run',str(ref)])
            for arm in n.ARMS:
                a=load(root/arm/'selected.pt')['model']; b=load(ref/arm/'selected.pt')['model']
                self.assertTrue(all(torch.equal(a[k],b[k]) for k in a))
            summary=json.loads((root/'summary.json').read_text()); self.assertTrue(summary['matched_training_stream']); self.assertEqual(len(summary['exams']),2); self.assertEqual(summary['errors'],{})
            self.assertTrue(list(Path(tmp).glob('paused_report_*.zip')))

if __name__=='__main__': unittest.main()
