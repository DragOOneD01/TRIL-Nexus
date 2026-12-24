import unittest
import torch
import nexus013dar7 as r

class TestHierarchicalConcept(unittest.TestCase):
    def setUp(self):torch.manual_seed(42);torch.set_num_threads(2)
    def test_pool_batch_padding(self):
        x=torch.randn(1,3,5);m=torch.ones(1,3,dtype=torch.bool);a,b=r.pool(x,m,4);xx=torch.cat((x,torch.randn(1,4,5)),1);mm=torch.cat((m,torch.zeros(1,4,dtype=torch.bool)),1);c,d=r.pool(xx,mm,4);self.assertTrue(torch.equal(a,c));self.assertTrue(torch.equal(b,d))
    def test_quantized_forward_and_gradient(self):
        x=torch.randn(2,3,4,requires_grad=True);b=torch.randn(8,4,requires_grad=True);m=torch.ones(2,3,dtype=torch.bool);q,ids,l=r.quantize(x,b,m);self.assertTrue(torch.allclose(q,b[ids],atol=1e-6));(q.square().mean()+l).backward();self.assertGreater(float(x.grad.abs().sum()),0);self.assertGreater(float(b.grad.abs().sum()),0)
    def test_levels_and_corruption(self):
        m=r.Model().eval();t=r.r1.tensorize([dict(gloss='the dog beside a chair',label=0)],'cpu',{});a=m.forward_hierarchy(t,True);b=m.forward_hierarchy(t,True,True);self.assertEqual([x.shape[1] for x in a['codes']],list(r.LEVELS));self.assertTrue(torch.equal((a['codes'][0]+1)%r.CODES,b['codes'][0]))
    def test_initial_foundation_identical(self):
        b=r.r1.ConceptEncoder(True).eval();m=r.Model().eval();m.load_state_dict(b.state_dict(),strict=False);t=r.r1.tensorize([dict(gloss='the dog beside a chair',label=0)],'cpu',{});self.assertTrue(torch.equal(b(*t[:3]),m.forward_hierarchy(t,True)['logits'][-1]))
    def test_scene_groups(self):
        f=r.r1.foundation(smoke=True);sc=r.scenes(f,True);old={x['group'] for rr in f['relations'].values() for x in rr};g=[{x['group'] for x in sc[s]} for s in r.r1.SPLITS];self.assertTrue(all(g));self.assertFalse(old&set.union(*g));self.assertFalse(g[0]&g[1] or g[0]&g[2] or g[1]&g[2]);self.assertTrue(all(a['group']==b['group'] and a['label']!=b['label'] for rr in sc.values() for a,b in zip(rr[::2],rr[1::2])))
    def test_recovery_counts(self):
        rows=[{'label':0},{'label':1},{'label':2}];a={'pred':[0,1,2],'prefix':[[0,1,2]]};b={'pred':[0,0,2],'prefix':[[1,1,0],[0,0,2]]};q=r.recovery(a,b,rows);self.assertEqual(q['fine_recovered'],2);self.assertEqual(q['fine_lost'],1);self.assertEqual(q['clean_correct_lost'],1)
    def test_history_exclusion(self):self.assertIn('NEXUS-013DAR6',r.HIST)
    def test_train_book_init(self):
        m=r.Model().eval();t=r.r1.tensorize([dict(gloss='a dog beside a chair',label=0),dict(gloss='water',label=9)],'cpu',{});old=m.books[0].detach().clone();r.initialize_books(m,t);self.assertFalse(torch.equal(old,m.books[0]));self.assertTrue(torch.isfinite(m.books[0]).all())
if __name__=='__main__':unittest.main()
