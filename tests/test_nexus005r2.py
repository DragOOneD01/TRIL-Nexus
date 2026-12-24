import json
from pathlib import Path
import random
import tempfile
import unittest
from dataclasses import asdict
import torch
import nexus005r2 as r
import nexus005r as school
from nexus.config import digest
from nexus.growth.model import GrowthConfig
from nexus004 import cpu_state
from nexus.data import TOK
from nexus.curriculum import Example

D=torch.device('cpu')
C=GrowthConfig(width=64,heads=4,layers=8,context=128,ff_mult=2,rank=8)
BAN=frozenset(json.loads((r.ROOT/'nexus005r2_previous_graphs.json').read_text())['hashes'])

class BindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): torch.set_num_threads(2)

    def test_graph_split_and_interventions(self):
        all_keys={}
        for split in ('train','dev','exam'):
            keys=set()
            for i in range(40):
                g=r.make_group(random.Random(i),split,str(i),BAN,2+i%2)
                self.assertEqual(len({q.prompt for q in g}),6)
                for q in g:
                    key=r.graph_key(q.edges); keys.add(key)
                    self.assertTrue(school.allowed(key,split)); self.assertNotIn(digest(repr(key)),BAN)
                    self.assertEqual(q.answer,dict(q.edges)[q.query]); self.assertEqual(len(set(x for e in q.edges for x in e)),2*len(q.edges))
                a,b,c,d,e,f=g
                self.assertNotEqual(a.answer,b.answer); self.assertEqual(a.edges,b.edges)
                self.assertEqual(c.answer,a.answer); self.assertEqual(d.answer,b.answer)
                self.assertEqual(set(a.edges),set(c.edges)); self.assertNotEqual(a.edges,c.edges)
                self.assertTrue(set(a.edges)<set(e.edges)); self.assertEqual(e.answer,a.answer)
                self.assertEqual(a.query,f.query); self.assertNotEqual(a.answer,f.answer)
                self.assertEqual(len(set(a.edges)-set(f.edges)),1)
            all_keys[split]=keys
        self.assertFalse(all_keys['train']&all_keys['dev'] or all_keys['train']&all_keys['exam'] or all_keys['dev']&all_keys['exam'])

    def test_assessment_and_stream(self):
        dev,_=r.assessment(42,'dev',32,BAN); exam,novel=r.assessment(42,'exam',64,BAN)
        self.assertEqual((len(dev),len(exam),len(novel)),(192,384,384))
        self.assertEqual(len({q.prompt for q in dev+exam+novel}),960)
        self.assertEqual([q.answer for q in exam],[q.answer for q in novel])
        self.assertEqual(len({r.graph_key(q.edges) for q in exam}),64*3)
        a,b=r.train_rows(42,1,BAN); c,d=r.train_rows(42,1,BAN)
        self.assertEqual((a,b),(c,d)); self.assertEqual(len(b),2)
        self.assertEqual([q.row().prompt for q in a],[q.row(True).prompt for q in a])

    def test_margin_and_gradient(self):
        q=r.make_group(random.Random(2),'train','x',BAN)[0]; rows=[q.row()]; pos=len(TOK.prompt(q.prompt))-1
        v=torch.zeros(1,pos+1,260,requires_grad=True)
        loss=r.contrastive_loss(v,[q],rows,1.); self.assertEqual(loss.item(),1.)
        loss.backward(); self.assertLess(v.grad[0,pos,ord(q.answer)].item(),0.)
        for a,b in q.edges:
            if a!=q.query: self.assertGreater(v.grad[0,pos,ord(b)].item(),0.)
        v2=v.detach().clone(); v2[0,pos,ord(q.answer)]=2.; self.assertEqual(r.contrastive_loss(v2,[q],rows,1.).item(),0.)

    def test_scoring_and_pairs(self):
        qs=r.make_group(random.Random(7),'exam','x',BAN); pred=lambda text,eos=True:{'text':text,'bytes':list(text.encode()),'eos':eos}
        good=[r.score(q,pred(q.evidence+';'+q.answer),True) for q in qs]
        res=r.summarize(good); self.assertEqual(res['correct'],6); self.assertEqual(res['paired']['all_six_correct']['correct'],1)
        q=qs[0]; self.assertFalse(r.score(q,pred(q.answer,False),False)['correct'])
        self.assertFalse(r.score(q,pred(q.answer),True)['correct'])
        wrong_evidence=r.score(q,pred('Z>Z;'+q.answer),True) # Z outside trained alphabet -> malformed
        self.assertFalse(wrong_evidence['correct'])
        wrong_evidence=r.score(q,pred(qs[1].evidence+';'+q.answer),True)
        self.assertTrue(wrong_evidence['correct']); self.assertFalse(wrong_evidence['joint_correct'])
        bad=[dict(p) for p in good]; bad[0]['correct']=False
        self.assertEqual(r.summarize(bad)['paired']['all_six_correct']['correct'],0)
        retention={'by_family':{school.LESSONS[i]+'_canonical':{'correct':10,'total':10} for i in range(3)}}
        self.assertTrue(r.gate(res,retention,.9,True)); self.assertFalse(r.gate(r.summarize(bad),retention,.9,True))

    def test_matched_updates_resume_and_report(self):
        r.setup(42,D,2); initial=cpu_state(school.make_model('sequential_binary',C)); prior=school.assessment(42,'dev',2); dev,_=r.assessment(42,'dev',2,BAN)
        cfg={'seed':42,'threads':2,'lr':3e-4,'foundation_steps':2,'steps':2,'eval_every':1,'eval_batch':8,'contrast_weight':.5,'margin':1.,'run_hash':'test'}
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            a,b=Path(a),Path(b)
            x=r.phase(a,'contrastive',C,cfg,D,initial,prior,dev,BAN,None)
            self.assertIsNone(r.phase(b,'contrastive',C,cfg,D,initial,prior,dev,BAN,1))
            y=r.phase(b,'contrastive',C,cfg,D,initial,prior,dev,BAN,None)
            for k,v in r.load(a/'contrastive'/'selected.pt')['model'].items(): self.assertTrue(torch.equal(v,r.load(b/'contrastive'/'selected.pt')['model'][k]),k)
            self.assertEqual(x['stream_hash'],y['stream_hash']); self.assertEqual(x['history'],y['history'])
            for arm in ('conventional','explicit'):
                z=r.phase(a,arm,C,cfg,D,initial,prior,dev,BAN,None)
                self.assertEqual(z['stream_hash'],x['stream_hash']); self.assertEqual(z['examples'],x['examples'])
                self.assertEqual(z['target_tokens'],80 if arm=='explicit' else 32)
            f=r.phase(a,'foundation',C,cfg,D,initial,prior,dev,BAN,None)
            self.assertIn(f['status'],('foundation_budget_exhausted','mastered'))

if __name__=='__main__': unittest.main()
