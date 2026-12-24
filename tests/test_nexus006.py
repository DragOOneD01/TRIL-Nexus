import unittest
import torch
import nexus006 as n
class HaltingTests(unittest.TestCase):
    def setUp(self):
        self.d=torch.device('cpu'); self.adj=torch.zeros(3,n.N,n.N); self.adj[:,0,1]=1; self.adj[:,1,2]=1
        self.data=(self.adj,torch.tensor([0,0,0]),torch.tensor([0,2,3])); self.c=n.Controller()
    def test_fixed_parity(self):
        p,t,_,_=n.rollout(self.data,'fixed',self.c,(1.,0.),15,self.d)
        self.assertEqual(p.tolist(),[0,2,n.U]); self.assertEqual(t.tolist(),[15]*3)
        expected=n.r.distribution(n.r.frontiers(self.adj,self.data[1],15),self.data[2]).argmax(-1)
        self.assertTrue(torch.equal(p,expected))
    def test_heuristic_early_stop(self):
        p,t,_,_=n.rollout(self.data,'heuristic',self.c,(.99,0.),15,self.d)
        self.assertEqual(p.tolist(),[0,2,n.U]); self.assertEqual(t.tolist(),[0,2,3])
    def test_short_budget_abstains(self):
        for mode,th in [('fixed',(1.,0.)),('heuristic',(.99,0.)),('learned',(1.01,1.01))]:
            p,t,_,_=n.rollout(self.data,mode,self.c,th,1,self.d)
            self.assertEqual(p[1:].tolist(),[-1,-1]); self.assertTrue((t<=1).all())
    def test_learned_disabled_full_fallback(self):
        p,t,_,_=n.rollout(self.data,'learned',self.c,(1.01,1.01),15,self.d)
        self.assertEqual(p.tolist(),[0,2,n.U]);self.assertEqual(t.tolist(),[15]*3)
    def test_compaction_actual_operations(self):
        from unittest.mock import patch
        seen=[]; original=n.advance
        def counted(x,a): seen.append(len(x));return original(x,a)
        with patch.object(n,'advance',counted):
            _,t,_,_=n.rollout(self.data,'heuristic',self.c,(.99,0.),15,self.d)
        self.assertEqual(seen,[2,2,1]);self.assertEqual(sum(seen),int(t.sum()))
    def test_prefix_and_labels(self):
        rows=[n.r.Task('g',(('A','B'),('B','C')),'A',g,'chain',3,'base',n.r.teacher((('A','B'),('B','C')),'A')[n.r.SYMBOLS.index(g)],n.r.teacher((('A','B'),('B','C')),'A')) for g in 'ACD']
        y=n.targets(rows,3,self.d);self.assertEqual(y.tolist(),[[1,1,1,1],[0,0,1,1],[0,0,0,2]])
        f,p,a=n.prefixes(self.data,3,self.d);self.assertEqual(tuple(f.shape),(3,4,12));self.assertEqual(a[:,-1].tolist(),[0,2,n.U]);self.assertTrue(torch.isfinite(f).all())
    def test_splits(self):
        rows=[n.dataset(80627+i,k,2,set()) for i,k in enumerate(('train','dev','exam'))];sets=[{n.r.r6.r5.gh(q.edges) for q in rr} for rr in rows]
        self.assertFalse(sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2]);self.assertTrue(any(q.distance==15 for q in rows[2]));self.assertTrue(all(q.distance<=7 or q.distance==n.U for q in rows[0]))
    def test_label_exclusion(self):
        rows=n.dataset(80627,'train',1,set())
        with self.assertRaises(TypeError):n.transitions(None,rows,None,self.d,8)
    def test_permutation_invariance(self):
        p=torch.randperm(n.N);inv=p.argsort();adj,s,g=self.data;data=(adj[:,p][:,:,p],inv[s],inv[g]);x=n.rollout(self.data,'learned',self.c,(.5,.5),15,self.d);y=n.rollout(data,'learned',self.c,(.5,.5),15,self.d)
        self.assertTrue(torch.equal(x[0],y[0]));self.assertTrue(torch.equal(x[1],y[1]))
if __name__=='__main__':unittest.main()
