import unittest
import torch
import nexus013dalir1 as a
import nexus013dali as old
import acl_controller as tx
class TestALIR1(unittest.TestCase):
    def setUp(self):torch.set_num_threads(1);self.d=torch.device('cpu')
    def test_projection(self):
        g=torch.tensor([-2.,1.]);h=torch.tensor([1.,0.]);self.assertTrue(torch.allclose(a.project(g,h),torch.tensor([0.,1.])));self.assertTrue(torch.equal(a.project(h,h),h));self.assertTrue(torch.equal(a.project(g,h*0),g))
    def test_transaction(self):
        obs,_=old.make_episode(42,'mixed',self.d);m,o,r=old.warmup(obs,42,self.d);t=a.teacher_data(m,obs);s=tx.capture((m,),o,r,self.d);a.repair_update(m,o,r,obs,t,'combined',3,'both');end=tx.capture((m,),o,r,self.d);tx.restore(s,(m,),o,r,self.d);a.repair_update(m,o,r,obs,t,'combined',3,'both');self.assertTrue(tx.identical(end,tx.capture((m,),o,r,self.d)))
    def test_budget_and_commit(self):
        row=a.episode(42,'mixed',self.d,1)
        for p in a.POLICIES:self.assertEqual(row['policies'][p]['details']['updates_attempted'],20)
        for p in a.MODES:
            d=row['policies'][p]['details'];self.assertEqual(len(d['repair_trace']),8);self.assertTrue(d['rollback_exact']);self.assertTrue(not d['commit'] or d['confirmation']['lost']==0)
    def test_no_exam_access(self):
        import inspect
        self.assertNotIn('exam',inspect.signature(a.repair_investigator).parameters)
    def test_targeted_data(self):
        obs,_=old.make_episode(43,'interference',self.d);m,o,r=old.warmup(obs,43,self.d);t=a.teacher_data(m,obs);self.assertEqual(len(t[0]),len(obs.old_train.y));self.assertEqual(t[1].dtype,torch.bool)
if __name__=='__main__':unittest.main()
