import unittest
from unittest.mock import patch
from dataclasses import replace
from types import SimpleNamespace
import torch
import nexus009 as n

class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ban=n.historical()
        cls.rows,cls.used=n.mixed_dataset(123,1,cls.ban)
        cls.d=torch.device('cpu')
    def test_graph_history_and_replicas(self):
        self.assertEqual(len(self.rows),32)
        groups={q.group:q for q in self.rows}
        hashes=set()
        for q in groups.values():
            keys=n.graph_keys(q.typed)|{n.r5.gh(q.graph)}
            self.assertEqual(len(keys),4);self.assertFalse(keys&self.ban);self.assertFalse(keys&hashes);hashes.update(keys)
        self.assertEqual(self.used,self.ban|hashes)
        other,used=n.mixed_dataset(124,1,self.used)
        self.assertFalse((used-self.used)&hashes);self.assertEqual(len(used)-len(self.used),32)
    def test_teacher_and_order_pairs(self):
        for i in range(0,len(self.rows),2):
            a,b=self.rows[i:i+2]
            self.assertEqual(a.typed,b.typed[::-1]);self.assertEqual(a.graph,b.graph[::-1]);self.assertEqual(a.expected_trace,b.expected_trace)
            self.assertEqual(n.teacher_trace(a.typed,a.start,a.operations),a.expected_trace)
            self.assertEqual(n.r7.teacher(a.graph,a.expected_trace[-1])[n.IDX[a.goal]],a.distance)
            self.assertEqual({x[0] for x in a.operations},{'R','S'})
        self.assertEqual(sum(q.distance==n.r7.UNREACH for q in self.rows),16)
    def test_public_boundary(self):
        q=self.rows[0];p=n.public(q)
        self.assertFalse(hasattr(p,'expected_trace'));self.assertFalse(hasattr(p,'distance'))
        with self.assertRaises(TypeError):n.initial(None,[q],'clean',0,self.d,2)
        with self.assertRaises(TypeError):n.repair(None,None,[q],[[0]*len(q.operations)],'top4',2,0,self.d,2)
        with self.assertRaises(TypeError):n.route(None,None,None,[q],[],'fixed',15,(.5,.5),self.d,2)
    def test_committed_error_drives_next_step(self):
        q=n.public(self.rows[0]);observed=[]
        def proposer(_,jobs,d,bs):
            observed.extend((i,cur) for _,i,cur in jobs);return [list(range(n.N)) for _ in jobs]
        with patch.object(n,'propose',proposer):
            traces,inj=n.initial(None,[q],'double',42,self.d,4)
        self.assertEqual(len(inj[0]),2)
        for step,cur in observed[1:]:self.assertEqual(cur,n.SYMBOLS[traces[0][step-1]])
        self.assertTrue(all(x['proposal']!=x['committed'] for x in inj[0]))
    def fixture(self):
        q=n.Input('fixture',(('R','A','B'),('S','B','C'),('R','C','D')),(('D','E'),),'A',(('R','forward'),('S','forward'),('R','forward')),'E','disjoint',8,'base')
        expected=[1,2,3];initial=[1,8,9]
        def proposer(_,jobs,d,bs):
            result=[]
            for _,i,cur in jobs:
                self.assertEqual(cur,'ABC'[i]);gold=expected[i]; wrong=(gold+7)%n.N;result.append([wrong,gold]+[x for x in range(n.N) if x not in (wrong,gold)])
            return result
        def verifier(_,jobs,cands,d,bs):
            return [[10. if x==expected[i] and cur=='ABC'[i] else -10. for x in cand] for (_,i,cur),cand in zip(jobs,cands)]
        return q,expected,initial,proposer,verifier
    def test_rollback_top4_and_budget(self):
        q,expected,initial,prop,ver=self.fixture()
        with patch.object(n,'propose',prop),patch.object(n,'verify',ver):
            top4=n.repair(None,None,[q],[initial],'top4',2,0,self.d,4)[0]
            top1=n.repair(None,None,[q],[initial],'top1',2,0,self.d,4)[0]
            limited=n.repair(None,None,[q],[initial],'top4',1,0,self.d,4)[0]
            clean=n.repair(None,None,[q],[expected],'top4',2,0,self.d,4)[0]
        self.assertEqual(top4['trace'],expected);self.assertEqual(top4['first_reject'],1);self.assertEqual(top4['repair_steps'],2);self.assertEqual(top4['verifier_scores'],10)
        self.assertEqual(top1['trace'],[1]);self.assertEqual(limited['trace'],[1,2]);self.assertEqual(clean['trace'],expected);self.assertEqual(clean['repair_steps'],0)
    def test_route_uses_repaired_endpoint_only(self):
        q,expected,*_=self.fixture();seen=[]
        def encode(core,rows,d,bs):seen.extend(r.start for r in rows);return {}
        def transitions(head,rows,cache,d,bs):return (torch.zeros(len(rows),16,16),torch.zeros(len(rows),dtype=torch.long),torch.zeros(len(rows),dtype=torch.long))
        def rollout(data,mode,controller,threshold,budget,d):return torch.tensor([1]),torch.tensor([1]),torch.tensor([1]),1
        with patch.object(n.r7,'encode',encode),patch.object(n.r006,'transitions',transitions),patch.object(n.r006,'rollout',rollout):
            p,steps,_,_=n.route(None,None,None,[q,q],[{'trace':expected},{'trace':[1]}],'learned',7,(.5,.5),self.d,4)
        self.assertEqual(seen,['D']);self.assertEqual(p,[1,n.r006.ABSTAIN]);self.assertEqual(steps,[1,0])
    def test_no_training_or_model_mutation(self):
        n.setup(17,self.d);m,_,_=n.load_models(SimpleNamespace(small=True,audit_only=True),self.d)
        before={k:{p:t.clone() for p,t in v.state_dict().items()} for k,v in m.items()};q=n.public(self.rows[0]);trace,_=n.initial(m['core'],[q],'clean',17,self.d,4)
        r=n.repair(m['core'],m['verifier'],[q],trace,'top4',2,0,self.d,4)
        n.route(m['core'],m['head'],m['controller'],[q],r,'learned',7,(.5,.5),self.d,4)
        for k,v in m.items():
            self.assertFalse(v.training);self.assertTrue(all(not p.requires_grad for p in v.parameters()));self.assertTrue(all(torch.equal(t,before[k][p]) for p,t in v.state_dict().items()))

if __name__=='__main__':unittest.main()
