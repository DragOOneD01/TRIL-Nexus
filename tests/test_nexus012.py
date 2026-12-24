import unittest, random
from unittest.mock import patch
import torch
import nexus012 as n

class ExternalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        n.sem.setup(7,torch.device('cpu'));cls.d=torch.device('cpu');cls.roster=n.sem.names(random.Random(9),'exam');cls.rows,_=n.r9.mixed_dataset(7,1,set())
    def test_html(self):
        self.assertEqual(n.paragraphs(n.html_doc(['x & y.','z.'])),['x & y.','z.'])
        for s in ('<article><p>x</p><script>bad</script></article>','<article><p onclick="x">x</p></article>','<article><p>x</article>','<article><p>x</p></article><article><p>x</p></article>','<article><p><a>x</a></p></article>'):
            with self.assertRaises(ValueError):n.paragraphs(s)
    def test_revision(self):
        a=n.Source('a',1,'x');b=n.Source('a',2,'y');self.assertEqual(n.source_latest([b,a,a]),[b]);self.assertRaises(ValueError,n.source_latest,[a,n.Source('a',1,'z')])
    def test_merge_and_conflict(self):
        a,b,c=self.roster[:3];docs=[n.Source('one',1,n.html_doc([f'{a} supervises {b}.'])),n.Source('two',1,n.html_doc([f'{b} is supervised by {a}.']))]
        def pred(model,rows,d,threshold):return [('R21' if 'by' in q.text else 'R12',1.) for q in rows]
        with patch.object(n.sem,'predict',pred):
            info=n.ingest(None,docs,self.roster,self.d);self.assertEqual(info['status'],'ok');self.assertEqual(len(info['facts']),1);self.assertEqual(len(info['facts'][0]['evidence']),2)
            docs.append(n.Source('three',1,n.html_doc([f'{a} supervises {c}.'])));self.assertEqual(n.ingest(None,docs,self.roster,self.d)['status'],'conflict')
            docs.append(n.Source('three',2,n.html_doc([f'{a} supervises {b}.'])));self.assertEqual(n.ingest(None,docs,self.roster,self.d)['status'],'ok')
    def test_query_from_source_rejected(self):
        a=self.roster[0];docs=[n.Source('one',1,n.html_doc([f'start with {a}.']))]
        with patch.object(n.sem,'predict',return_value=[('start',1.)]):self.assertEqual(n.ingest(None,docs,self.roster,self.d)['status'],'reject')
    def test_census(self):
        data=b'"A County, AL"\t01001\t"A County, AL"\t01001\n\t\t"B County, AL"\t01003\n"B County, AL"\t01003\t"A County, AL"\t01001\n'
        names,e=n.census_parse(data,False);self.assertEqual(e,{('01001','01003'),('01003','01001')});self.assertEqual(len(names),2)
        with self.assertRaises(ValueError):n.census_parse(data)
        with self.assertRaises(ValueError):n.census_parse(data.splitlines()[1],False)
        with self.assertRaises(ValueError):n.census_parse(b'<html>error</html>',False)
    def test_dns_private(self):
        with patch.object(n.socket,'getaddrinfo',return_value=[(n.socket.AF_INET,n.socket.SOCK_STREAM,6,'',('127.0.0.1',443))]):
            with self.assertRaises(ValueError):n.PublicHTTPS(n.HOST,443,timeout=1,context=n.ssl.create_default_context()).connect()
    def test_graph_selection(self):
        names={};e=set()
        for state in range(1,11):
            nodes=[f'{state:02d}{i:03d}' for i in range(1,21)];names.update({x:x for x in nodes})
            for a,b in zip(nodes,nodes[1:]):e.update(((a,b),(b,a)))
        graphs=n.county_graphs(names,e,42);self.assertEqual(len(graphs),6);used=set()
        for gid,m,es in graphs:
            self.assertFalse(used&set(m));used.update(m);self.assertEqual(len(set(m.values())),len(m));self.assertTrue(all((b,a) in es for a,b in es));self.assertEqual(len(es),2*(len(m)-(2 if gid.endswith('_1') else 1)))
    def test_history(self):
        self.assertGreater(len(n.history()),25602)

if __name__=='__main__':unittest.main()
