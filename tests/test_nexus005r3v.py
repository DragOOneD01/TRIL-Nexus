import unittest
from dataclasses import replace
import torch
import nexus005r3v as v
import nexus005r3 as r3
import nexus005r2 as r2
from nexus.learning import setup
from nexus.growth.model import GrowthConfig

class ValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ban=v.historical_ban(); cls.d=torch.device('cpu'); setup(7,cls.d,2)
        cls.rows=v.stress_rows(7,2,range(2,9),cls.ban)
        cls.m=r3.HLR(GrowthConfig(width=32,heads=4,layers=8,context=128,ff_mult=2,rank=8)).eval()
    def test_graphs(self):
        self.assertEqual(len(self.rows),140)
        self.assertEqual(len(set(map(v.graph_hash,self.rows))),14)
        for q in self.rows:
            self.assertTrue(r2.graph_ok(q.edges,'exam',self.ban))
            self.assertEqual(q.answer,dict(q.edges)[q.query])
            self.assertEqual(len({n for e in q.edges for n in e}),2*len(q.edges))
    def test_clean_no_answer_access(self):
        rows=self.rows[:4]+self.rows[-4:]; inputs=r3.pack_inputs(rows,'hierarchical',self.d)
        other=r3.pack_inputs([replace(q,answer='Z') for q in rows],'hierarchical',self.d)
        for a,b in zip(inputs,other): self.assertTrue(torch.equal(a,b))
        with torch.no_grad():
            a,w=v.forward(self.m,inputs,'clean'); b,z=self.m.forward_task(inputs,'hierarchical')
            self.assertTrue(torch.equal(a,b))
            for i,j in zip(w,z): self.assertTrue(torch.equal(i,j))
    def test_interventions(self):
        rows=self.rows[:4]+self.rows[-4:]; inputs=r3.pack_inputs(rows,'hierarchical',self.d); slots=v.wrong_slots(rows,7,self.d)
        self.assertTrue(all(q.edges[int(s)][0]!=q.query for q,s in zip(rows,slots)))
        with torch.no_grad():
            for mode in v.MODES:
                logits,w=v.forward(self.m,inputs,mode,slots)
                self.assertTrue(torch.isfinite(logits).all())
                if mode in ('fine_uniform','uniform_both'):
                    expected=inputs[1].float()/inputs[1].sum(-1,keepdim=True)
                    torch.testing.assert_close(w[1],expected)
            a,_=v.forward(self.m,inputs,'wrong',slots); b,_=self.m.forward_task(inputs,'hierarchical',slots)
            self.assertTrue(torch.equal(a,b))
    def test_summary_and_batch_independent_injection(self):
        rows=self.rows[:8]; a=v.stress_eval(self.m,rows,'hierarchical','wrong',self.d,3,7); b=v.stress_eval(self.m,rows,'hierarchical','wrong',self.d,8,7)
        self.assertEqual([x['injected_slot'] for x in a['predictions']],[x['injected_slot'] for x in b['predictions']])
        self.assertEqual(a['total'],8); self.assertEqual(a['by_size']['2']['all_queries_both_orders']['total'],2)
        t=v.transitions(a['predictions'],b['predictions']); self.assertEqual(sum(t['2'].values()),8)

if __name__=='__main__': unittest.main()
