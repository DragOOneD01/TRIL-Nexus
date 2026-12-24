import copy, unittest, torch
import nexus013dalir2 as m

class TestALIIntegrated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):torch.set_num_threads(1)
    def test_group_disjoint(self):
        rows=[dict(group=str(i//2),label=i%2) for i in range(20)];a,b=m.split_groups(rows,42,True);self.assertFalse({r['group'] for r in a}&{r['group'] for r in b});self.assertEqual(len(a)+len(b),len(rows))
    def test_class_stratified(self):
        rows=[dict(id=i,label=i%3) for i in range(12)];a,b=m.split_groups(rows,42);self.assertEqual({r['label'] for r in a},{0,1,2});self.assertEqual({r['label'] for r in b},{0,1,2});self.assertFalse({r['id'] for r in a}&{r['id'] for r in b})
    def test_individual_retention(self):
        self.assertEqual(m.delta([0,1,0],[0,0,0],[1,1,0]),dict(n=3,correct=2,lost=1,gained=1))
    def test_diagnosis_graph(self):
        rows=[dict(label=1,gloss='a chair'),dict(label=2,gloss='a hand')];x=torch.zeros(2,3,m.K,m.r4.FEATURES);x[0,-1,1,46]=1
        q=m.diagnosis(rows,[0,0],[[1]+[0]*9]*2,x,{'chair'});self.assertEqual(q['wrong_without_graph'],1);self.assertEqual(q['classes']['1']['wrong_with_graph'],1);self.assertEqual(q['classes']['2']['unknown_wrong']['mean'],1.)
    def test_hooks_reversible(self):
        d=torch.device('cpu');e=m.r1.ConceptEncoder(True);v=m.r4.PrefixVerifier();rows=[dict(gloss='a dog near a chair',label=0),dict(gloss='a chair near a dog',label=1)];t=m.r1.tensorize(rows,d,{});x=torch.randn(2,3,m.K,m.r4.FEATURES);p,a=m.channel_capture(e,v,(t,x),d);_,b=m.channel_capture(e,v,(t,x),d,{'encoder':[0,1]});q,c=m.channel_capture(e,v,(t,x),d);self.assertEqual(p,q);self.assertTrue(torch.equal(a['encoder'],c['encoder']));self.assertTrue(torch.equal(b['encoder'][:,:2],torch.zeros(2,2)));self.assertEqual(a['verifier'].shape,(2,32));self.assertEqual(a['encoder'].shape,(2,96))
    def test_plastic_update_and_transaction(self):
        d=torch.device('cpu');e=m.r1.ConceptEncoder(True);v=m.r4.PrefixVerifier();t=m.r1.tensorize([dict(gloss='a dog near a chair',label=0),dict(gloss='a chair near a dog',label=1)],d,{});x=torch.randn(2,3,m.K,m.r4.FEATURES);ed=m.Education(e,v,(t,x),(t,x),t,copy.deepcopy(e),d,123,4);s=ed.capture();z=ed.update('both',2,[0]);after=ed.capture();self.assertEqual(z['steps'],2);self.assertFalse(m.tx.identical(s['models'][0],after['models'][0]));self.assertFalse(m.tx.identical(s['models'][1],after['models'][1]));self.assertTrue(ed.restore(s));ed.update('both',2,[0]);self.assertTrue(m.tx.identical(after,ed.capture()))
    def test_evidence_drives_proposal(self):
        a={'foundation':{'lost':1},'roles':{'lost':0}};self.assertEqual(m.alternative(a,{'conflict_fraction':.8},0),'both');self.assertEqual(m.alternative(a,{'conflict_fraction':.1},0),'targeted');a['foundation']['lost']=0;self.assertEqual(m.alternative(a,{'conflict_fraction':.8},0),'projected');self.assertEqual(m.alternative(a,{'conflict_fraction':.1},0),'curriculum')
if __name__=='__main__':unittest.main()
