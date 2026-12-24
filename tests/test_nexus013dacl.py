import unittest,random
import torch
import acl_controller as c
import nexus013dacl as a

class TestACL(unittest.TestCase):
    def setUp(self):torch.manual_seed(42);torch.set_num_threads(2)
    def test_exact_transaction(self):
        d=torch.device('cpu');m=torch.nn.Linear(4,2);v=torch.nn.Linear(2,2);o=torch.optim.AdamW(list(m.parameters())+list(v.parameters()),lr=.01);rng=random.Random(4)
        def step():
            o.zero_grad();v(m(torch.randn(5,4))).square().mean().backward();o.step();rng.random();random.random()
        step();snap=c.capture((m,v),o,rng,d);step();after=c.capture((m,v),o,rng,d);self.assertFalse(c.identical(snap,after));c.restore(snap,(m,v),o,rng,d);self.assertTrue(c.identical(snap,c.capture((m,v),o,rng,d)));step();self.assertTrue(c.identical(after,c.capture((m,v),o,rng,d)))
    def test_policy(self):
        p=c.Policy();p.reject(['retention']);self.assertEqual(p.lr,.0001);self.assertEqual(p.replay,1.5);p.reject(['accuracy']);self.assertEqual(p.lr,.00005);p.accept();self.assertEqual(p.consecutive,0)
    def test_gates(self):
        base=dict(accuracy=.8,roles=.7,retention={'lost':0,'legacy_lost':0},code_usage=[60,60,60]);self.assertEqual(c.reasons(base,base,[60]*3),[]);bad=dict(base,accuracy=.77,roles=.66,retention={'lost':1,'legacy_lost':0},code_usage=[10,60,60]);self.assertEqual(c.reasons(base,bad,[60]*3),['retention','accuracy','roles','code_usage'])
    def test_hybrid_gradient(self):
        m=a.Model();x=a.r1.tensorize([dict(gloss='dog beside chair',label=0),dict(gloss='water',label=9)],'cpu',{});y=a.r1.tensorize([dict(gloss='chair beside dog',label=0),dict(gloss='liquid water',label=9)],'cpu',{});p=m.forward_hierarchy(x,True);q=m.forward_hierarchy(y,True);loss=a.r6.align(p['latents'][-1].mean(1),q['latents'][-1].mean(1));loss.backward();self.assertGreater(float(m.project_code.weight.grad.abs().sum()),0.)
    def test_scene_pairs_exclusion(self):
        f=a.r1.foundation(smoke=True);sc=a.scenes(f,True);blocked={r['group'] for rr in sc.values() for r in rr};new=a.scenes(f,True,blocked);self.assertFalse(blocked&{r['group'] for rr in new.values() for r in rr});self.assertTrue(all((r['group'],r['label'])==(rr[i^2]['group'],rr[i^2]['label']) for rr in new.values() for i,r in enumerate(rr)))
    def test_real_scene_budget_after_r7(self):
        import nexus013dar7 as r7
        f=a.r1.foundation();previous=r7.scenes(f)
        blocked={r['group'] for rr in previous.values() for r in rr}
        blocked.update(r['group'] for rr in f['relations'].values() for r in rr)
        sc=a.scenes(f,False,blocked)
        self.assertEqual({s:len(rr) for s,rr in sc.items()},{'train':1080,'dev':540,'exam':540})
        seen=set(blocked)
        for s,rr in sc.items():
            groups={r['group'] for r in rr}
            self.assertFalse(groups & seen);seen.update(groups)
            self.assertEqual(set(r['label'] for r in rr),set(range(a.K)))
            self.assertTrue(all((r['group'],r['label'])==(rr[i^2]['group'],rr[i^2]['label']) for i,r in enumerate(rr)))
    def test_scene_exhaustion_fails_closed(self):
        import itertools
        f=a.r1.foundation();blocked={'|'.join(sorted((x,y))) for i,j in itertools.combinations(range(a.K),2) for x,y in itertools.product(a.r1.ANCHORS[i],a.r1.ANCHORS[j])}
        with self.assertRaisesRegex(ValueError,'insufficient independent scene groups'):a.scenes(f,False,blocked)
    def test_view_fallback(self):
        r={'id':'id','word':'horse','gloss':'a domesticated animal','label':0};v=a.name_view(r,{'id':{'words':['x '*1000]}});self.assertEqual(v['gloss'],'horse')
    def test_history(self):self.assertIn('NEXUS-013DAR7',a.HIST)
if __name__=='__main__':unittest.main()
