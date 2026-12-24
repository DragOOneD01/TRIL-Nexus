import unittest
import torch
import nexus013dar6 as r

class TestCognitiveJEPA(unittest.TestCase):
    def setUp(self):torch.manual_seed(42);torch.set_num_threads(2)
    def test_graph_roles(self):
        rows=[{'triples':[['dog',2,'hammer']]},{'triples':[['hammer',2,'dog']]}]
        x=r.graph_tensor(rows,'cpu');self.assertFalse(torch.equal(x[0],x[1]));self.assertFalse(torch.allclose(*r.GraphView()(x)))
    def test_sigreg_gradient(self):
        z=torch.randn(32,r.Z,requires_grad=True);r.sigreg(z).backward();self.assertTrue(z.grad.isfinite().all());self.assertGreater(float(z.grad.abs().sum()),0)
    def test_contrast_alignment(self):
        z=torch.eye(16);self.assertLess(float(r.contrast(z,z)),float(r.contrast(z,z.roll(1,0))))
    def test_scene_split(self):
        x=r.scene_rows(r.r1.foundation(smoke=True));self.assertFalse({a['group'] for a in x['train']}&{a['group'] for a in x['exam']});self.assertTrue(all(a['group']==b['group'] and a['label']!=b['label'] for a,b in zip(x['exam'][::2],x['exam'][1::2])))
    def test_encoder_matches_foundation(self):
        b=r.r1.ConceptEncoder(True);m=r.Encoder();m.load_state_dict(b.state_dict(),strict=False);b.eval();m.eval();ts=r.r1.tensorize([dict(gloss='a dog beside a chair',label=0)],'cpu',{});self.assertTrue(torch.equal(m.views(ts)[2],b(*ts[:3])))
    def test_no_class_in_graph(self):
        rows=[dict(triples=[['dog',1,'animal']],label=0),dict(triples=[['dog',1,'animal']],label=9)];x=r.graph_tensor(rows,'cpu');self.assertTrue(torch.equal(x[0],x[1]))
    def test_role_metric(self):
        z=torch.eye(4);self.assertEqual(r.role_score({'z':z,'v':z}),1.);self.assertEqual(r.role_score({'z':z,'v':z[[1,0,3,2]]}),0.)
    def test_collapse(self):
        self.assertEqual(r.geometry(torch.zeros(16,64))['effective_rank'],0.)
    def test_calibration(self):
        rows=[{'label':0},{'label':1}];self.assertEqual(r.calibrate(rows,{'pred':[1,1],'confidence':[.8,.99]}),.99)
if __name__=='__main__':unittest.main()
