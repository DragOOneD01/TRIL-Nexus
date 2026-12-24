import collections, tempfile, unittest
from pathlib import Path
import torch
import nexus013dar1 as n

class ProgressiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        n.setup(n.SEED,torch.device('cpu'));cls.f=n.foundation();cls.ban={f:set() for f in ('id','word','gloss')}
    def test_foundation(self):
        n.validate_foundation(self.f);self.assertEqual(self.f,n.foundation())
    def test_balanced(self):
        for d in self.f.values():
            for rr in d.values():self.assertEqual(len(set(collections.Counter(r['label'] for r in rr).values())),1)
    def test_pair_leakage(self):
        d=self.f['composition'];self.assertFalse({r['group'] for r in d['train']}&{r['group'] for r in d['exam']})
    def test_reversal(self):
        d=self.f['composition']['exam'];labels=collections.defaultdict(set)
        for r in d:labels[tuple(sorted(n.tokenize(r['gloss'])))].add(r['label'])
        self.assertTrue(any(len(v)==2 for v in labels.values()))
    def test_natural_split(self):
        d,_=n.natural(n.fixture(),self.ban,smoke=True);n.prev.validate(d);self.assertEqual(len(d['exam']),40)
    def test_history_exclusion(self):
        r=n.fixture()[0];ban=dict(self.ban,id={r['id']});d,_=n.natural(n.fixture(),ban,smoke=True);self.assertNotIn(r['id'],{q['id'] for rr in d.values() for q in rr})
    def test_memory_train_only(self):
        d,_=n.natural(n.fixture(),self.ban,smoke=True);m=n.memory_from(d['train']);self.assertFalse(set(m)&{r['word'] for r in d['exam']});self.assertTrue(all(m[w]==j for w,j in n.ANCHOR_MEMORY.items()))
    def test_memory_polysemy_guard(self):
        self.assertNotIn('novel',n.memory_from([{'word':'novel','label':0}],set()))
    def test_open_encoding(self):
        self.assertNotEqual(n.encode('boundaries',{}),n.encode('borders',{}));self.assertNotEqual(n.encode('café',{}),n.encode('cafe',{}))
    def test_memory_features(self):
        self.assertEqual(n.encode('a dog',n.ANCHOR_MEMORY)[2][:2],[0,1]);self.assertEqual(n.encode('a dog',{})[2][:2],[0,0])
    def test_flat_order_invariance(self):
        m=n.ConceptEncoder(False).eval();rr=[dict(gloss='dog not hammer',label=0),dict(gloss='hammer not dog',label=1)];t=n.tensorize(rr,torch.device('cpu'),{})
        with torch.no_grad():y=m(*t[:3]);self.assertTrue(torch.allclose(y[0],y[1],atol=1e-6))
    def test_hierarchy_gradient(self):
        m=n.ConceptEncoder(True);rr=self.f['relations']['train'][:4];x,c,e,y=n.tensorize(rr,torch.device('cpu'),{});loss=torch.nn.functional.cross_entropy(m(x,c,e),y);loss.backward();self.assertTrue(torch.isfinite(loss));self.assertIsNotNone(m.context.linear1.weight.grad)
    def test_mastery(self):
        m={'accuracy':.91,'per_class':{'animal':.79}};self.assertFalse(n.mastered(m,'anchors'));m['per_class']['animal']=.8;self.assertTrue(n.mastered(m,'anchors'))
    def test_stop_on_failure(self):
        # Contradictory labels on identical inputs cannot meet mastery.
        rows=[dict(id=str(j),gloss='a word',label=j) for j in range(n.K)]
        data={'anchors':{s:rows for s in n.SPLITS}};d=torch.device('cpu');ts={'anchors':{s:n.tensorize(rows,d,{}) for s in n.SPLITS}}
        with tempfile.TemporaryDirectory() as td:
            _,progress,_,_=n.train_arm('progressive_flat',data,ts,d,8,8,Path(td)/'arm');self.assertEqual(len(progress),1);self.assertFalse(progress[0]['promoted'])
if __name__=='__main__':unittest.main()
