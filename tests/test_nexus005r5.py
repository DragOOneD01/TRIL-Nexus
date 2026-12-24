import unittest, random, dataclasses, torch
import nexus005r5 as r
import nexus005r3 as r3
import nexus005r4 as r4
from nexus.growth.model import GrowthConfig
from nexus.learning import setup

class R5Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=torch.device('cpu'); setup(42,cls.d,2)
        cls.rows=r.dataset(61,'exam',1,set()); cls.pub=list(map(r.public,cls.rows))
        cls.m=r3.HLR(GrowthConfig(width=64,heads=4,layers=8,context=128,ff_mult=2,rank=8)).eval()
    def test_graph_splits(self):
        ban=r.historical(); self.assertEqual(len(ban),14086)
        sets=[]
        for split in ('train','dev','exam'):
            rows=r.dataset(42,split,2,ban,split=='train'); keys={r.gh(x.edges) for x in rows}; self.assertFalse(keys&ban); sets.append(keys)
            for q in rows:
                self.assertEqual(len({a for a,b in q.edges}),len(q.edges)); self.assertEqual(len({b for a,b in q.edges}),len(q.edges))
                self.assertEqual(q.answer,dict(q.edges if q.direction=='forward' else [(b,a) for a,b in q.edges])[q.query])
        self.assertFalse(sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2])
    def test_public_no_label(self):
        q=self.rows[0]; fake=dataclasses.replace(q,answer='Z'); self.assertEqual(r.public(q),r.public(fake)); self.assertFalse(hasattr(r.public(q),'answer'))
    def test_seed_plan(self):
        p=self.pub[:3]; a,b,w=r.trajectory_plan(p,42,8,self.d); c,d,z=r.trajectory_plan(p,42,8,self.d)
        self.assertTrue(torch.equal(a,c) and torch.equal(b,d) and torch.equal(w,z)); self.assertTrue((a[:,0]==-1).all()); self.assertTrue((a[:,1:]>=0).all()); self.assertTrue((a[:,1:]<2).all()); self.assertTrue(((w[:,3:]>.0)&(w[:,3:]<1)).all()); self.assertTrue((a[:,3:]!=b[:,3:]).all()); self.assertFalse(torch.equal(w,r.trajectory_plan(p,7,8,self.d)[2]))
    def test_clean_parity(self):
        rows=self.pub[::19]; base=r4.logits(self.m,rows,self.d); out=r.trajectory_logits(self.m,rows,self.d,42,1,1)[:,0]; torch.testing.assert_close(base,out,rtol=0,atol=0)
    def test_parallel_parity(self):
        rows=self.pub[::19]; base=r.trajectory_logits(self.m,rows,self.d,42,8,1)
        for p in (2,4,8): torch.testing.assert_close(base,r.trajectory_logits(self.m,rows,self.d,42,8,p),rtol=1e-4,atol=1e-4)
    def test_candidate_choice(self):
        scores=[0.]*260; scores[68]=.9; scores[66]=.2; ids=[66,66,68]; conf=[.5,.4,.6]
        self.assertEqual(r.choose(ids,conf,scores,'majority'),66); self.assertEqual(r.choose(ids,conf,scores,'verify'),68); self.assertEqual(r.choose(ids,conf,scores,'confidence'),68)
    def test_verifier_subset(self):
        m=r.Verifier().eval(); p=self.pub[::21]; a,_=r.verify_subset(m,p,[[65,66,67]]*len(p),self.d,8); b,_=r.verify_subset(m,p,[list(r.IDS)]*len(p),self.d,8)
        self.assertLess(max(abs(x[i]-y[i]) for x,y in zip(a,b) for i in [65,66,67]),1e-5)
    def test_summary_accounting(self):
        row=self.rows[0]; correct=ord(row.answer); wrong=ord('Z'); pred={k:[{'ids':[wrong,correct]*4,'confidence':[.5]*8,'top8':[wrong,correct]+list(range(6))}] for k in r.PATHS}; score=[0.]*260; score[correct]=1
        s=r.summarize([row],pred,[score]); x=s['metrics']['all|full_trajectories@8']; self.assertEqual((x['oracle'],x['verify'],x['first'],x['verify_repair'],x['verify_damage']),(1,1,0,1,0))

if __name__=='__main__': unittest.main()
