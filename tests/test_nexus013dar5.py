import unittest
import torch
import nexus013dar5 as n
class PlasticityTests(unittest.TestCase):
    def test_feature_parity(self):
        d=torch.device('cpu');public,data,teachers=n.r2.fixture();lex=n.r2.Lexicon(public,teachers,set());enc=n.r1.ConceptEncoder(True);base=n.r1.ConceptEncoder(True)
        rec,x,_,_=n.r4.get_prefixes(data['exam'][:3],lex,{},d,True,enc,base,lex.words,13)
        p=torch.tensor([q['direct'] for q in rec])[:,None,:].expand(-1,3,-1)
        self.assertTrue(torch.allclose(n.fuse(x,p),x,atol=1e-6))
    def test_gradient_and_frozen(self):
        enc=n.r1.ConceptEncoder(True);net=n.r4.PrefixVerifier();x=torch.rand(2,3,10,48);t=n.r1.tensorize([dict(gloss='a dog',label=0),dict(gloss='a hammer',label=1)],torch.device('cpu'),{})
        n.trainable(enc,'all');p=n.p_tensor(enc,t);net(n.fuse(x,p[:,None,:].expand(-1,3,-1))).sum().backward();self.assertIsNotNone(enc.word.weight.grad)
        enc.zero_grad();n.trainable(enc,'none');p=n.p_tensor(enc,t);self.assertFalse(p.requires_grad)
    def test_selective(self):
        enc=n.r1.ConceptEncoder(True);n.trainable(enc,'selective');self.assertFalse(enc.word.weight.requires_grad);self.assertTrue(enc.head[0].weight.requires_grad)
    def test_diagnostic(self):
        def row(pred):return dict(heads=[dict(modes={'linked':{'pred':pred}})])
        a=[row({'0':1,'-1':16}),row({'1':2,'-1':16})];q=dict(labels=[0,0],outputs=[dict(adaptive=1),dict(adaptive=1)],records=a,fixed_records=a);r=n.diagnostic(q)['records'];self.assertEqual((r['category_reachable'],r['wrong_with_category'],r['wrong_without_category']),(1,1,1))
    def test_fresh_no_overlap_and_missing(self):
        rows=[]
        for c,code in enumerate(n.wn.CODES[:2]):
            for i in range(32):
                w='q'+chr(97+c)+chr(97+i//26)+chr(97+i%26);rows.append(dict(id=w,words=[w],gloss='a thing '+w[::-1],code=code))
        ban={f:set() for f in ('id','word','gloss')};ban['id'].add(rows[0]['id']);d,_=n.fresh(rows,ban);n.wn.validate(d);self.assertEqual({q['label'] for q in d['exam']},{0,1});self.assertTrue(all(q['id'] not in ban['id'] for rr in d.values() for q in rr));self.assertEqual(len(n.swapped(d['exam'],1)),len(d['exam']))
    def test_retention_loss_detected(self):
        a=dict(group='x',keys=['new'],expected=1,order='base',correct=True,prediction=1);b=dict(a,correct=False,prediction=2);v=n.core_delta({'predictions':[a]},{'predictions':[b]});self.assertFalse(n.retained(v));self.assertEqual(v['new']['lost'],1)
    def test_real_cognitive_gradient(self):
        d=torch.device('cpu');n.setup(42,d);c=n.r6.config(True);core=n.r9.r3.HLR(c);head=n.r7.Head(c.width,'frontier_deep');typed=n.r007.typed_dataset(12,'train',1,set())[:2];old=n.r007.old_rows(33,'train',1,set())[:2];before=core.token.weight.detach().clone();opt=torch.optim.AdamW(list(core.parameters())+list(head.parameters()),lr=1e-4);opt.zero_grad();loss=n.core_step(dict(core=core,head=head),typed,old,[('A','B'),('C','D')],d,22);self.assertTrue(torch.isfinite(torch.tensor(loss)));opt.step();self.assertFalse(torch.equal(before,core.token.weight));self.assertIsNotNone(head.endpoints.weight.grad)
if __name__=='__main__':unittest.main()
