import unittest
import torch
import nexus014b as b

class LexicalTests(unittest.TestCase):
    def test_curriculum(self):
        x=b.curriculum();self.assertEqual([len(x[k]) for k in ('train','dev','exam')],[160,80,160]);self.assertEqual(len({r['gloss'] for v in x.values() for r in v}),400)
        for rows in x.values():
            self.assertEqual({r['identity'] for r in rows},set(range(80)))
            self.assertTrue(all(r['word'] not in b.r1.tokenize(r['gloss']) for r in rows))
    def test_global_and_oracle(self):
        rows=b.curriculum()['dev'];s=torch.zeros(80,80);y=torch.tensor([r['identity'] for r in rows]);s[torch.arange(80),y]=2
        q=b.score(rows,s,[r['label'] for r in rows]);self.assertEqual(q['correct'],80);self.assertEqual(q['same_correct'],80)
        s[0,8]=3;q=b.score(rows,s,[r['label'] for r in rows]);self.assertEqual(q['correct'],79);self.assertEqual(q['same_correct'],80)
    def test_pair_swap(self):
        rows=b.curriculum()['exam'];s=torch.zeros(160,80);y=torch.tensor([r['identity'] for r in rows]);s[torch.arange(160),y]=1
        q=b.counterfactual(rows,s);self.assertEqual(q['n'],560);self.assertEqual(q['correct'],560)
        self.assertEqual(b.counterfactual(rows,torch.zeros_like(s))['correct'],0)
    def test_selection_rejects_loss(self):
        q=dict(accuracy=1.,same_accuracy=1.,counterfactual=dict(accuracy=1.),category_correct=80)
        self.assertLess(b.key(q,{'x':{'lost':1}}),b.key(q,{'x':{'lost':0}}))
    def test_native_gradient(self):
        d=torch.device('cpu');torch.set_num_threads(2);m=b.r1.ConceptEncoder(True);rr=b.curriculum()['train'][:8];t=b.tensor(rr,d);p=b.tensor([dict(gloss=w,label=b.CATS[i]) for i,w in enumerate(b.WORDS)],d);_,v=b.encode(m,t);_,q=b.encode(m,p);torch.nn.functional.cross_entropy(v@q.T,b.labels(rr,d)).backward();self.assertGreater(float(m.word.weight.grad.abs().sum()),0.)
    def test_activation_hooks_removed(self):
        d=torch.device('cpu');torch.set_num_threads(2);m=b.r1.ConceptEncoder(True);t=b.tensor(b.curriculum()['dev'][:8],d);x=b.activation_snapshot(m,t);self.assertEqual(set(x),{'project','context_ff','context','head'});self.assertEqual(x['head'].shape,(8,96));self.assertEqual(len(m.head[2]._forward_hooks),0)

if __name__=='__main__':unittest.main()
