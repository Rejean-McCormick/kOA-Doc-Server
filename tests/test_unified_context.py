import io, json, unittest, zipfile
from unittest.mock import patch
from koa_docserver.unified_context import build_profile_context, READ_LIMIT, TOTAL_READ_LIMIT, STRATEGY
from koa_docserver.unified_export import sha


class UnifiedContextTests(unittest.TestCase):
    def fixture(self):
        z=zipfile.ZipFile(io.BytesIO(),'w');self.addCleanup(z.close);rows=[]
        def add(group,path,cat,data):
            rid=f's01-{len(rows)+1:07d}';output='payload/'+rid+'/'+path
            z.writestr(output,data);rows.append({'group_id':group,'source_relpath':path,'output_path':output,'row_id':rid,'input_id':'s01','output_sha256':sha(data),'bytes':len(data),'classification':{'category':cat}})
        add('a','README.md','DOCUMENTATION',b'# Project A')
        add('a','src/main.py','SOURCE_CODE',b'print("engineering")')
        add('a','tests/test_main.py','TEST',b'assert 1')
        add('a','schemas/model.schema.json','SCHEMA',b'{"properties":{"item":{}},"private_value":"DO_NOT_COPY_VALUE"}')
        add('a','graphs/graph.json','SEMANTIC_DATA',b'{"nodes":[],"edges":[],"private":"DO_NOT_COPY_VALUE"}')
        add('a','graphs/huge.json','SEMANTIC_DATA',b'{"big":"'+b'x'*(READ_LIMIT+1)+b'"}')
        add('a','dataset.csv','DATASET',b'do_not_copy_value,value\n1,2\n')
        add('a','events.jsonl','STRUCTURED_DATA',b'{"event":"DO_NOT_COPY_VALUE"}\n')
        add('a','invalid.json','STRUCTURED_DATA',b'not valid json')
        add('b','Home.md','WIKI',b'# Project B')
        add('b','dup.md','DOCUMENTATION',b'# Project B')
        add('c','image.bin','BINARY',b'\x00\xff')
        return z,rows
    def build(self,z,rows,profile,limit=400000,groups=('a','b','c','empty')):
        return build_profile_context(z,rows,{'profile':profile,'source_status':'PARTIAL','coverage':[{'group_id':g,'repository':g} for g in groups]},limit,16000)
    def test_profiles_and_data_structure_without_values(self):
        z,rows=self.fixture();data=[r for r in rows if r['classification']['category'] in ('SCHEMA','SEMANTIC_DATA','DATASET','STRUCTURED_DATA')]
        text,m=self.build(z,data,'data');self.assertIn('DATA',text);self.assertIn('"nodes"',text);self.assertIn('schema properties',text);self.assertIn('First physical line: 2',text);self.assertNotIn('DO_NOT_COPY_VALUE',text);self.assertNotIn('do_not_copy_value',text)
        self.assertGreater(m['sample_kinds']['structure_summary'],0);self.assertEqual(m['profile'],'data');self.assertIn('PARTIAL',text)
        self.assertEqual(next(r for r in m['records'] if 'huge.json' in r['archive_path'])['read_bytes'],0)
        self.assertEqual(next(r for r in m['records'] if 'invalid.json' in r['archive_path'])['sample_kind'],'metadata_only')
        eng=[r for r in rows if r['classification']['category'] in ('SOURCE_CODE','TEST','SCHEMA','DOCUMENTATION','WIKI')];c,em=self.build(z,eng,'engineering');self.assertIn('print("engineering")',c);self.assertNotEqual(c,text)
        self.assertTrue(all(r['archive_path'] in {x['output_path'] for x in eng} for r in em['records']))
    def test_all_profiles_distinct_and_deterministic(self):
        z,rows=self.fixture();result=[self.build(z,rows,p) for p in ('orientation','knowledge','engineering','data','total')];self.assertEqual(len({sha(x[0].encode()) for x in result}),5)
        self.assertEqual(result[-1],self.build(z,list(reversed(rows)),'total'))
        self.assertEqual(result[-1][1]['strategy'],STRATEGY)
    def test_metadata_vs_actual_coverage_and_duplicates(self):
        z,rows=self.fixture();_,m=self.build(z,rows,'total');cov={x['repo_id']:x for x in m['coverage']}
        self.assertEqual(cov['b']['selected_rows'],2);self.assertEqual(cov['b']['archived_sources'],1);self.assertEqual(cov['b']['sampled_sources'],1)
        self.assertEqual(cov['c']['status'],'NOT_REPRESENTED');self.assertEqual(cov['c']['summary_status'],'REPRESENTED');self.assertEqual(cov['c']['metadata_sources'],1)
        self.assertEqual(cov['empty']['summary_status'],'NO_SELECTED_SOURCE');self.assertEqual(cov['empty']['sampled_sources'],0)
        self.assertEqual(sum(v['selected_rows'] for v in cov.values()),len(rows));self.assertEqual(sum(v['selected_bytes'] for v in cov.values()),sum(r['bytes'] for r in rows))
    def test_exact_character_budget_and_read_budget(self):
        z,rows=self.fixture()
        for limit in (0,20,1000,2000,4000,400000):
            c,m=self.build(z,rows,'total',limit);self.assertLessEqual(len(c),limit);self.assertEqual(m['actual_chars'],len(c));self.assertLessEqual(m['read_bytes'],TOTAL_READ_LIMIT)
        with patch('koa_docserver.unified_context.TOTAL_READ_LIMIT',10):
            c,m=self.build(z,rows,'data');self.assertLessEqual(m['read_bytes'],10);self.assertTrue(any(r['reason']=='read_budget' for r in m['records']))
    def test_fairness_and_per_category_diversity(self):
        z,rows=self.fixture();c,m=self.build(z,rows,'total',4000);groups={r['repo_id'] for r in m['records']};self.assertTrue({'a','b','c'}<=groups)
        first=[r['repo_id'] for r in m['records'][:3]];self.assertEqual(len(set(first)),3)
        _,m=self.build(z,rows,'engineering');a=[r['category'] for r in m['records'] if r['repo_id']=='a'];self.assertEqual(a[0],'SOURCE_CODE');self.assertIn('TEST',a);self.assertIn('SCHEMA',a)
    def test_bad_utf8_and_bounded_prefix(self):
        z,rows=self.fixture();r=dict(rows[0],output_path='bad.txt',bytes=4,output_sha256=sha(b'\xffabc'),row_id='bad');z.writestr('bad.txt',b'\xffabc')
        big=b'a'*(READ_LIMIT-1)+'é'.encode()+b'end';p=dict(rows[1],output_path='big.py',bytes=len(big),output_sha256=sha(big),row_id='big');z.writestr('big.py',big)
        c,m=self.build(z,[r,p],'engineering');byid={x['row_id']:x for x in m['records']};self.assertEqual(byid['bad']['sample_kind'],'metadata_only');self.assertEqual(byid['big']['sample_kind'],'text_excerpt');self.assertEqual(byid['big']['read_bytes'],READ_LIMIT);self.assertTrue(byid['big']['truncated'])
    def test_integrated_exports_context_only_and_manifest_hash(self):
        from test_unified_export import docs, smart
        from koa_docserver.unified_export import plan,build
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);d=base/'kOA_IA_TOTAL_STRUCTURE_t.zip';s=base/'kOA_SMARTDUMP_t.zip';docs(d);smart(s);before=[sha(p.read_bytes()) for p in (d,s)]
            for profile in ('orientation','knowledge','engineering','data','total'):
                sel,rr,_=plan([d,s],profile);dest=base/(profile+'.zip');build([d,s],profile,False,dest,sel['plan_sha256'])
                with zipfile.ZipFile(dest) as z:
                    ctx=z.read('AI_CONTEXT.md');m=json.loads(z.read('CONTEXT_MANIFEST.json'));man=json.loads(z.read('MANIFEST.json'));cov=json.loads(z.read('COVERAGE.json'));index=[json.loads(l) for l in z.read('index/FILES.jsonl').splitlines()];self.assertEqual(m['sha256'],sha(ctx));self.assertEqual(man['context']['sha256'],sha(ctx));self.assertEqual(m['coverage'],cov['context']);self.assertEqual({r['row_id'] for r in index},{r['row_id'] for r in rr if r['selected']});self.assertTrue(all(sha(z.read(r['output_path']))==r['output_sha256'] for r in index));self.assertTrue(all(r['archive_path'] in {x['output_path'] for x in index} for r in m['records']))
            self.assertEqual(before,[sha(p.read_bytes()) for p in (d,s)])

if __name__=='__main__':unittest.main()
