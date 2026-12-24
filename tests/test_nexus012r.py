import unittest
import nexus012r as n

def body(rows):return ('\n'.join('\t'.join(r) for r in rows)+'\n').encode()
CLEAN=[('A','01001','B','01002'),('B','01002','A','01001'),('B','01002','C','01003'),('C','01003','B','01002'),('C','01003','D','01004'),('D','01004','C','01003')]
class RecoveryTests(unittest.TestCase):
    def test_clean(self):
        b=body(CLEAN);r=n.recover(b,False);names,e=n.base.census_parse(b,False);self.assertEqual((r.names,r.edges),(names,e));self.assertFalse(r.quarantine)
    def test_conflict(self):
        b=body(CLEAN+[('C alias','01003','D','01004')]);r=n.recover(b,False);self.assertEqual(set(r.quarantine),{'01003'});self.assertEqual(r.edges,{('01001','01002'),('01002','01001')});self.assertEqual(r.audit['removed_edges'][0]['lines'],[3]);self.assertRaises(ValueError,n.base.census_parse,b,False)
    def test_missing_name(self):
        r=n.recover(body(CLEAN+[('','01003','D','01004')]),False);self.assertEqual(r.quarantine['01003']['reasons'],['missing_name'])
    def test_asymmetry(self):
        r=n.recover(body(CLEAN+[('C','01003','E','01005')]),False);self.assertEqual(set(r.quarantine),{'01003','01005'});self.assertEqual(len(r.edges),2)
    def test_scope(self):
        r=n.recover(body(CLEAN+[('C alias','01003','D','01004')]),False)
        self.assertEqual(n.scope_gate(r,['01001','01002'],'01001','01002')[0],'ok');self.assertEqual(n.scope_gate(r,['01001','01003','01004'],'01001','01004'),('quarantined_scope',None));self.assertEqual(n.scope_gate(r,['01001','01099'],'01001','01099'),('unknown_scope',None));self.assertEqual(n.scope_gate(r,['01001'],'01001','01002'),('invalid_scope',None))
    def test_structure_fail_closed(self):
        for b in (b'a\tb\tc\n',b'\t\tB\t01002\n',body(CLEAN+[('X','oops','B','01002')]),b'<html>bad</html>'):
            with self.assertRaises((ValueError,n.csv.Error)):n.recover(b,False)
    def test_continuation(self):
        r=n.recover(body([('A','01001','B','01002'),('','','C','01003'),('B','01002','A','01001'),('C','01003','A','01001')]),False);self.assertEqual(len(r.edges),4)
    def test_full_budget(self):
        # Full-sized synthetic input with deliberately excessive local damage.
        rows=[]
        for i in range(1,3201):
            a=f'{i:05d}';b=f'{i%3200+1:05d}';rows.extend([(a,a,b,b),(b,b,a,a)]*2)
        for i in range(1,100):rows.append(('alias',f'{i:05d}',f'{i+1:05d}',f'{i+1:05d}'))
        with self.assertRaisesRegex(ValueError,'exceeds budget'):n.recover(body(rows))
if __name__=='__main__':unittest.main()
