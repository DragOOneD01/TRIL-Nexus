import ast, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import torch
import nexus005r as n
from nexus.growth.model import GrowthConfig
from nexus.checkpoint import load

class MasteryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.c=GrowthConfig(width=64,heads=4,layers=8,context=128,ff_mult=2,rank=8)
    def test_equal_models(self):
        a,b,p=[n.make_model(k,self.c) for k in n.ARMS]
        for m in (b,p): m.load_state_dict(a.state_dict(),strict=True)
        self.assertEqual(a.parameter_count(),b.parameter_count()); self.assertEqual(a.parameter_count(),p.parameter_count())
        x=torch.randint(0,260,(2,14)); y=x.clone(); y[:,8:]=(y[:,8:]+1)%260
        for m in (a,b,p):
            m.eval(); torch.testing.assert_close(m(x)[:,:8],m(y)[:,:8],atol=1e-5,rtol=1e-5)
            m.train(); m(x).square().mean().backward()
            self.assertTrue(all(v.grad is not None and torch.isfinite(v.grad).all() for v in m.parameters()))
        self.assertFalse(torch.equal(a(x),b(x)))
    def test_generation_and_split(self):
        sets={s:n.assessment(42,s,16) for s in ('dev','exam')}
        rows={s:n.eval_rows(v,6) for s,v in sets.items()}
        rows['train']=[r for stage in range(7) for step in range(1,31) for r in n.training_rows(42,stage,step,8)]
        for split,rs in rows.items():
            for r in rs:
                self.assertTrue(n.allowed(('tag',int(r.prompt[:6])),split))
                self.assertLessEqual(len(n.TOK.prompt(r.prompt))+4,self.c.context)
                if r.family.startswith('copy'): self.assertEqual(r.prompt[-2],r.answer); continue
                key=ast.literal_eval(r.fact); self.assertTrue(n.allowed(key,split)); body=r.prompt[9:]
                if key[0]=='pair':
                    seq,idx=body[:-1].split(' | '); self.assertEqual(seq.split()[int(idx)-1],r.answer)
                else:
                    edges=key[1]
                    if body.startswith('Start'): start,hop=body.split(';')[:2]; start=start.split()[1]; hop=int(hop.split()[0])
                    elif body.startswith('From'): start,hop=body.split()[1],int(body.split()[3][:-1])
                    else:
                        bits=body[:-1].split(' | '); start=bits[1]; hop=int(bits[2]) if len(bits)>2 else 1
                        if r.family.startswith('correction'): self.assertEqual(bits[3].split()[1].strip('.')==r.answer,r.family.endswith('correct_prior'))
                    self.assertEqual(n.follow(edges,start,hop),r.answer)
        for a,b in [('train','dev'),('train','exam'),('dev','exam')]:
            self.assertFalse({r.prompt for r in rows[a]}&{r.prompt for r in rows[b]})
            self.assertFalse({r.fact for r in rows[a] if not r.family.startswith('copy')}&{r.fact for r in rows[b] if not r.family.startswith('copy')})
        self.assertEqual(set(r.answer for r in sets['dev'][0]['canonical']),set(n.SYMBOLS))
    def test_replay_determinism(self):
        for stage in range(7):
            a=n.training_rows(42,stage,123,8); b=n.training_rows(42,stage,123,8)
            self.assertEqual(a,b); self.assertEqual(sum(r.family.startswith(n.LESSONS[stage]+'_') for r in a),6 if stage else 8)
        self.assertNotEqual(n.training_rows(42,3,1,8),n.training_rows(42,3,2,8))
    def test_gate_requires_each_family_and_retention(self):
        by={'copy_canonical':{'correct':8,'total':10},'position_canonical':{'correct':10,'total':10}}
        self.assertFalse(n.decision({'by_family':by},1,.9))
        by['copy_canonical']['correct']=9; self.assertTrue(n.decision({'by_family':by},1,.9)); self.assertFalse(n.decision({'by_family':by},2,.9))
        by={n.LESSONS[s]+'_'+v:{'correct':9,'total':10} for s in range(7) for v in n.variants(s,'dev')}
        self.assertTrue(n.decision({'by_family':by},6,.9)); by['transfer_novel']['correct']=8; self.assertFalse(n.decision({'by_family':by},6,.9))
    def args(self):
        return ['--device','cpu','--small','--stage-steps','2','--max-updates','2','--eval-every','1','--dev-count','2','--exam-count','2','--threads','2']
    def test_resume_and_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'pause'; b=Path(tmp)/'ref'
            with patch.object(n,'decision',return_value=False):
                n.main(self.args()+['--run',str(a),'--stop-after','1']); self.assertTrue((a/n.ARMS[0]/'resume.pt').exists())
                n.main(['--run',str(a),'--resume']); n.main(self.args()+['--run',str(b)])
            for arm in n.ARMS:
                ca=load(a/arm/'selected.pt')['model']; cb=load(b/arm/'selected.pt')['model']; self.assertTrue(all(torch.equal(ca[k],cb[k]) for k in ca))
            r=json.loads((a/'summary.json').read_text()); self.assertEqual(set(r['exams']),set(n.ARMS)); self.assertEqual(r['errors'],{})
            self.assertTrue(all(v['status']=='lesson_budget_exhausted' and v['mastered_lessons']==0 for v in r['outcomes'].values()))
            self.assertTrue(all(v['same_stage_stream'] for v in r['matched_stage_gates'].values())); self.assertTrue(list(Path(tmp).glob('pause_report_*.zip')))
    def test_self_recovery_uses_generated_candidate(self):
        rows=[n.Example('A>B | A | 1:', 'B','transfer_canonical','g1'), n.Example('C>D | C | 1:','D','transfer_canonical','g2'), n.Example('E>F | E | 1:','F','transfer_canonical','g3')]
        first={'correct':1,'predictions':[{'eos':True,'bytes':[66],'text':'B','correct':True},{'eos':True,'bytes':[65],'text':'A','correct':False},{'eos':False,'bytes':[70],'text':'F','correct':False}]}
        def fake(model, batch, device, batch_size):
            if batch==rows: return first
            self.assertEqual([r.prompt for r in batch],['A>B | A | 1 | Guess B. Check:','C>D | C | 1 | Guess A. Check:'])
            return {'correct':1,'predictions':[{'correct':False},{'correct':True}]}
        with patch.object(n,'evaluate',side_effect=fake): result=n.recovery_probe(None,{5:{'canonical':rows}},None,2)
        self.assertEqual(result['invalid_candidates'],1); self.assertEqual(result['transitions']['right_to_wrong'],1); self.assertEqual(result['transitions']['wrong_to_right'],1)
    def test_two_confirmations_and_promotion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'run'; args=self.args()+['--max-updates','4','--run',str(root)]
            with patch.object(n,'decision',return_value=True): n.main(args)
            r=json.loads((root/'summary.json').read_text())
            for o in r['outcomes'].values():
                self.assertEqual(o['mastered_lessons'],2); self.assertEqual([x['promoted'] for x in o['history']],[False,True,False,True]); self.assertEqual(o['status'],'arm_budget_exhausted')

if __name__=='__main__': unittest.main()
