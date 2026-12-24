import unittest
import torch
from dataclasses import replace
import nexus007 as n

class TestBond(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=torch.device('cpu'); n.setup(17,cls.d,threads=2)
        cls.c=n.r6.config(True)
    def test_typed_graph_and_disjoint(self):
        a=n.typed_dataset(12,'train',2,set()); b=n.typed_dataset(13,'exam',2,set(map(n.gh,a)))
        self.assertFalse(set(map(n.gh,a))&set(map(n.gh,b)))
        for q in a+b:
            if q.direction=='forward': ans=[y for t,x,y in q.edges if t==q.relation and x==q.query];alt=[y for t,x,y in q.edges if t!=q.relation and x==q.query]
            else: ans=[x for t,x,y in q.edges if t==q.relation and y==q.query];alt=[x for t,x,y in q.edges if t!=q.relation and y==q.query]
            self.assertEqual(ans,[q.answer]);self.assertEqual(len(alt),1);self.assertNotEqual(ans,alt)
    def test_public_and_labels(self):
        q=n.typed_dataset(12,'dev',1,set())[0]; x,m=n.pack([n.public(q)],self.d);x2,m2=n.pack([n.public(replace(q,answer='Z'))],self.d)
        self.assertTrue(torch.equal(x,x2));self.assertTrue(torch.equal(m,m2));self.assertEqual(x[0,-1,4].item(),ord(q.relation))
        with self.assertRaises(TypeError): n.pack([q],self.d)
    def test_protected_interface(self):
        m=n.r3.HLR(self.c);n.protect(m); names=n.encoder_names(m);before=n.cpu_state(m);q=n.typed_dataset(13,'train',1,set())[:4];opt=torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=.001)
        logits=n.typed_logits(m,list(map(n.public,q)),self.d);torch.nn.functional.cross_entropy(logits,torch.tensor([ord(r.answer) for r in q])).backward();opt.step()
        after=n.cpu_state(m)
        self.assertTrue(all(torch.equal(before[k],after[k]) for k in names));self.assertTrue(any(not torch.equal(before[k],after[k]) for k in before if k not in names))
        rr=n.prev.dataset(55,'dev',1,set())[:4];pub=list(map(n.r7.public,rr));teacher=n.r3.HLR(self.c);teacher.load_state_dict(before)
        a=n.r7.encode(teacher,pub,self.d,4);b=n.r7.encode(m,pub,self.d,4)
        self.assertTrue(all(torch.equal(a[k],b[k]) for k in a))
    def test_distillation_mask(self):
        student=torch.randn(2,3,7,requires_grad=True);teacher=torch.randn_like(student);mask=torch.tensor([[True,False,False],[True,True,False]])
        loss=n.kd_loss(student,teacher,mask);self.assertGreaterEqual(loss.item(),0);loss.backward();self.assertEqual(student.grad[~mask].abs().sum().item(),0.)
        self.assertAlmostEqual(n.kd_loss(teacher,teacher,mask).item(),0.,places=5)
    def test_per_case_retention(self):
        def p(correct,pred,abst=False): return dict(group='g',keys=['graph_learned_3'],expected=1,order='base',correct=correct,prediction=pred,abstained=abst,trace_correct=None)
        a={'predictions':[p(True,1),p(False,-1,True),p(False,-1,True)]};b={'predictions':[p(False,2),p(True,1),p(False,2)]}
        c=n.compare(a,b)['graph_learned_3'];self.assertEqual((c['lost'],c['gained'],c['new_wrong']),(1,1,2))
    def test_replay_deterministic(self):
        old=n.old_rows(21,'train',1,set());a=n.sample(old,17,5,4,True);b=n.sample(old,17,5,4,True);self.assertEqual(a,b);self.assertEqual([q.hops==1 for q in a],[True,False,True,False])
    def test_dataset_global_separation(self):
        data=n.datasets(31,1,1,set()); sets=[]
        for s in data.values():
            groups=[set(map(n.gh,s['typed'])),{n.r5.gh(q.edges) for q in s['old']},{n.r5.gh(q.edges) for q in s['graph']}]
            for g in groups:
                self.assertTrue(all(not g&prev for prev in sets));sets.append(g)
if __name__=='__main__': unittest.main()
