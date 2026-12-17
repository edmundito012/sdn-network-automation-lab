import ast
import csv
import itertools
from pathlib import Path
import unittest
from controller.logic import allowed, shortest_path

ROOT=Path(__file__).resolve().parents[1]
DENIED={1:{2,3,4,5,6,9,10},2:{1,4,5,6,7,8,9,10},
        4:{1,2,3,6,8,9,10},6:{5}}
PAIRS={(a,b) for a,b in itertools.permutations(range(1,11),2)}

def graph(edges):
    g={}
    for a,b in edges:
        g.setdefault(a,{})[b]=1
        g.setdefault(b,{})[a]=1
    return g

class LogicTests(unittest.TestCase):
    def test_policy_all_pairs(self):
        for a,b in sorted(PAIRS):
            with self.subTest(source=a,destination=b):
                self.assertEqual(allowed(a,b),b not in DENIED.get(a,set()))
        self.assertEqual(sum(allowed(a,b) for a,b in PAIRS),67)

    def test_policy_asymmetric(self):
        self.assertFalse(allowed(1,2))
        self.assertTrue(allowed(3,2))
        self.assertFalse(allowed(0,3))
        self.assertFalse(allowed(3,11))

    def test_tree_path_and_failure(self):
        g=graph((i//2,i) for i in range(2,11))
        self.assertEqual(shortest_path(g,8,7),[8,4,2,1,3,7])
        del g[2][4]; del g[4][2]
        self.assertIsNone(shortest_path(g,8,7))

    def test_spine_failover_and_isolation(self):
        g=graph(itertools.product(range(1,6),range(6,11)))
        self.assertEqual(shortest_path(g,6,10),[6,1,10])
        del g[1][10]; del g[10][1]
        self.assertEqual(shortest_path(g,6,10),[6,2,10])
        for neighbor in list(g[10]):
            del g[neighbor][10]
        g[10].clear()
        self.assertIsNone(shortest_path(g,6,10))

    def test_same_switch_and_directed(self):
        self.assertEqual(shortest_path({},3,3),[3])
        self.assertIsNone(shortest_path({1:{2:1}},2,1))

    def test_archived_evidence(self):
        for p in (ROOT/'results/historical').glob('*.csv'):
            with self.subTest(file=p.name),p.open() as f:
                rows=list(csv.DictReader(f))
                self.assertEqual(len(rows),90)
                pairs={(int(r['Origen'][1:]),int(r['Destino'][1:])) for r in rows}
                self.assertEqual(pairs,PAIRS)
                for r in rows:
                    a,b=int(r['Origen'][1:]),int(r['Destino'][1:])
                    expected='ALLOW' if b not in DENIED.get(a,set()) else 'DROP'
                    self.assertEqual((r['Esperado'],r['Obtenido'],r['Correcto']),
                                     (expected,expected,'True'))

    def test_topology_host_ports_and_link_counts(self):
        # Exercise the original topology build methods without importing Mininet.
        for filename, class_name, expected_links in [
            ('Topologia_arbol.py','TopologiaArbol',19),
            ('Topologia_spine_leaf.py','TopologiaSpineLeaf',35)]:
            class Recorder:
                def __init__(self):
                    self.switches=[]; self.hosts=[]; self.links=[]
                def addSwitch(self,name,**kw):
                    self.switches.append(name); return name
                def addHost(self,name,**kw):
                    self.hosts.append(name); return name
                def addLink(self,a,b):
                    self.links.append((a,b))
            source=ast.parse((ROOT/'topologies'/filename).read_text())
            cls=next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name==class_name)
            build=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='build')
            namespace={}
            exec(compile(ast.Module(body=[build],type_ignores=[]),filename,'exec'),namespace)
            recorder=Recorder()
            namespace['build'](recorder)
            self.assertEqual(len(recorder.switches),10)
            self.assertEqual(len(recorder.hosts),10)
            self.assertEqual(len(recorder.links),expected_links)
            for i in range(1,11):
                host=f'h{i}'
                switch=f's{i}' if filename=='Topologia_arbol.py' else f's{(i-1)//2+6}'
                ports=[link for link in recorder.links if switch in link]
                port=1 if filename=='Topologia_arbol.py' else 6+(i-1)%2
                self.assertEqual(ports[port-1],(host,switch))

    def test_source_syntax(self):
        for sub in ('controller','topologies'):
            for p in (ROOT/sub).glob('*.py'):
                ast.parse(p.read_text(),filename=str(p))

if __name__=='__main__':
    unittest.main()
