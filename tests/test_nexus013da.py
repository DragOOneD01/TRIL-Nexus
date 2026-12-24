import io, tarfile, unittest, zipfile
import torch
import nexus013da as n

class LexicalTests(unittest.TestCase):
    def test_bytes(self):
        for w in ['border','boundaries','café','α']:
            self.assertEqual(bytes(x-1 for x in n.word_bytes(w) if x).decode(),w)
        self.assertNotEqual(n.word_bytes('border'),n.word_bytes('boundary'))
    def test_word_limit(self):
        with self.assertRaises(ValueError):n.word_bytes('x'*65)
    def test_parser(self):
        r=n.parse_nouns('  1 copyright\n00000001 05 n 02 dog 0 canine 0 000 | a domestic animal; "a dog"\n')[0]
        self.assertEqual(r['words'],('canine','dog'));self.assertEqual(r['gloss'],'a domestic animal')
    def test_bad_parser(self):
        with self.assertRaises(ValueError):n.parse_nouns('bad')
    def test_archive(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            z.writestr('wordnet/LICENSE','WordNet Release 3.0');z.writestr('wordnet/data.noun','sample')
        self.assertEqual(n.archive_data(b.getvalue())[0],'sample')
    def test_tar(self):
        b=io.BytesIO()
        with tarfile.open(fileobj=b,mode='w:gz') as t:
            for name,data in [('WordNet-3.0/LICENSE',b'WordNet Release 3.0'),('WordNet-3.0/dict/data.noun',b'sample')]:
                m=tarfile.TarInfo(name);m.size=len(data);t.addfile(m,io.BytesIO(data))
        self.assertEqual(n.archive_data(b.getvalue())[0],'sample')
    def test_archive_requires_license(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('data.noun','x')
        with self.assertRaises(ValueError):n.archive_data(b.getvalue())
    def test_splits(self):
        a=n.curriculum(n.fixture(),counts=(8,4,4)); self.assertEqual([len(x) for x in a.values()],[80,40,40]);n.validate(a)
        self.assertEqual(a,n.curriculum(n.fixture(),counts=(8,4,4)))
    def test_leakage(self):
        a=n.curriculum(n.fixture(),counts=(8,4,4));a['exam'][0]=a['train'][0]
        with self.assertRaises(ValueError):n.validate(a)
    def test_mask(self):self.assertEqual(n.mask_gloss('A Dog is a canine animal',('dog','canine')),'a is a animal')
    def test_renaming_and_swap(self):
        rows=n.curriculum(n.fixture(),counts=(8,4,4))['exam'];r=n.renamed(rows,1);s=n.swapped(rows,1)
        self.assertTrue(all(a['word']!=b['word'] and a['label']==b['label'] for a,b in zip(rows,r)))
        self.assertTrue(all(a['word']==b['word'] and a['label']!=b['label'] for a,b in zip(rows,s)))
    def test_gloss_only_invariant(self):
        d=torch.device('cpu'); rows=n.curriculum(n.fixture(),counts=(8,4,4))['exam'];m=n.Lexical('gloss')
        self.assertEqual(n.predict(m,n.tensors(rows,d)),n.predict(m,n.tensors(n.renamed(rows,1),d)))
    def test_calibration(self):
        rows=[{'label':0}]*10; self.assertEqual(n.calibrate(rows,[(1,.99)]*10),1.01)
    def test_training_gradient(self):
        d=torch.device('cpu');rows=n.curriculum(n.fixture(),counts=(8,4,4))['train'][:4];w,g,y=n.tensors(rows,d)
        for arm in n.ARMS:
            m=n.Lexical(arm);loss=torch.nn.functional.cross_entropy(m(w,g),y);loss.backward();self.assertTrue(torch.isfinite(loss))
if __name__=='__main__':unittest.main()
