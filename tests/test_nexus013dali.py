import unittest
import torch
import nexus013dali as a
import acl_controller as tx
class TestALI(unittest.TestCase):
    def setUp(self):torch.set_num_threads(1);self.d=torch.device('cpu')
    def test_splits(self):
        obs,exam=a.make_episode(42,'mixed',self.d)
        for b in (obs.new_train,obs.new_diag,obs.new_confirm):
            self.assertFalse(torch.any(torch.all(b.raw[:,None]==exam[1].raw[None,:],dim=-1)))
        self.assertEqual(len(obs.audit.y),128);self.assertEqual(float(obs.new_train.x[:,1].abs().sum()),0.)
    def test_label_audit(self):
        o,_=a.make_episode(42,'label_noise',self.d);self.assertGreater(float((o.audit.y!=o.audit_observed).float().mean()),.5)
        o,_=a.make_episode(42,'healthy',self.d);self.assertEqual(float((o.audit.y!=o.audit_observed).float().mean()),0.)
    def test_rollback(self):
        o,_=a.make_episode(42,'mixed',self.d);m,opt,r=a.warmup(o,42,self.d);s=tx.capture((m,),opt,r,self.d);a.update(m,opt,o,r,'combined',3);after=tx.capture((m,),opt,r,self.d);tx.restore(s,(m,),opt,r,self.d);self.assertTrue(tx.identical(s,tx.capture((m,),opt,r,self.d)));a.update(m,opt,o,r,'combined',3);self.assertTrue(tx.identical(after,tx.capture((m,),opt,r,self.d)))
    def test_budget(self):
        r=a.episode(42,'missing_view',self.d,2)
        self.assertTrue(all(v['details']['updates_attempted']==2*a.BUDGET_BLOCKS for v in r['policies'].values()));self.assertTrue(r['policies']['ali']['details']['rollback_exact'])
    def test_hypothesis_not_oracle(self):
        m={'new':.5,'loss_rate':0.};p={k:dict(m) for k in a.PROBES};self.assertEqual(a.assess(p,{'audit_disagreement':.9,'view_difference':.1,'gradient_cosine':-.8}),[])
        p['audit']['new']=.8;self.assertIn('label_noise',a.assess(p,{'audit_disagreement':.9,'view_difference':0.,'gradient_cosine':0.}))
if __name__=='__main__':unittest.main()
