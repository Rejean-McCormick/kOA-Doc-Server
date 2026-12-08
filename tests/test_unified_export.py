import hashlib, json, tempfile, unittest, zipfile, warnings, threading, time, urllib.request, urllib.error
from pathlib import Path
from koa_docserver.content_classification import classify_row
from koa_docserver.unified_export import (FORMAT, INDEX_FORMAT, ROWS, SUMMARY, UnifiedExports, plan, build, raw_json, sha, CONFIRM)


def row(path,data,kind='document',entity='project:a',container=None,ordinal=None,source=None,hash_value=True):
    import zlib
    r={'path':path,'source_relpath':source or path,'kind':kind,'entity_id':entity,'repository':entity,
       'container':container,'member_index':ordinal,'path_occurrences':1,'bytes':len(data),'sha256':sha(data) if hash_value else None,
       'hash_basis':'captured_bytes' if container else 'capture_manifest','crc32':f'{zlib.crc32(data):08x}'}
    r['classification']=classify_row(r);return r


def indexed(z,rows,manifest,partial=False):
    raw=b''.join(raw_json(r) for r in rows);summary=raw_json({'format':INDEX_FORMAT,'status':'PARTIAL' if partial else 'COMPLETE','rows':len(rows),'rows_sha256':sha(raw),'classification':{'format':'koa.doc-server.content-classification.v1'}})
    z.writestr(ROWS,raw);z.writestr(SUMMARY,summary)
    manifest['navigation_index']={'format':INDEX_FORMAT,'status':'PARTIAL' if partial else 'COMPLETE','rows':len(rows),'files':[{'path':ROWS,'sha256':sha(raw)},{'path':SUMMARY,'sha256':sha(summary)}]}
    z.writestr('DELIVERY_MANIFEST.json' if manifest['format']=='koa.doc-server.smartdump-delivery.v1' else 'MANIFEST.json',raw_json(manifest))


def docs(path,partial=False):
    originals=[('projets/a/README.md',b'# Project A\r\n','project:a','document','README.md'),('projets/b/AGENTS.md',b'# Project B','project:b','document','AGENTS.md'),('wikis/w/Home.md',b'# Wiki','wiki:w','wiki','Home.md'),('projets/a/docs/openapi.json',b'{}','project:a','document','docs/openapi.json')]
    rows=[];files=[]
    with zipfile.ZipFile(path,'w') as z:
        for p,d,e,k,s in originals:
            z.writestr(p,d);rows.append(row(p,d,k,e,source=s));files.append({'archive_path':p,'sha256':sha(d),'bytes':len(d),'entity_id':e,'source_relpath':s,'kind':k})
        z.writestr('EXCLUSIONS.json',b'{"skipped":[]}')
        indexed(z,rows,{'format':'koa.doc-server.structured-ai-export.v1','summary':{'status':'PARTIAL'},'files':files},partial)
    return originals


def smart(path,corrupt=False):
    import io
    inner=io.BytesIO();code=[('README.md',b'# Project A\r\n'),('src/main.py',b'print(1)'),('tests/test_a.py',b'assert True'),('graphs/graph.json',b'{"data":1}'),('data/table.csv',b'a,b'),('x.unknown',b'?'),('SMARTDUMP_INDEX.txt',b'old'),('SMARTDUMP_INDEX.txt',b'new'),('src/MAIN.py',b'print(2)')]
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',UserWarning)
        with zipfile.ZipFile(inner,'w') as z:
            for p,d in code:z.writestr(p,d)
    c='smartdump/code.zip';b=inner.getvalue();idx=b'file metadata';ip='smartdump/inventory.txt';rows=[row(p,d,'snapshot_index' if i==7 else 'code_snapshot',container=c,ordinal=i) for i,(p,d) in enumerate(code)]
    if corrupt:rows[1]['sha256']='0'*64
    rows.append(row(ip,idx,'inventory_index',entity='inventory:data',hash_value=False,source='inventory.txt'))
    files=[{'path':c,'bytes':len(b),'sha256':sha(b)},{'path':ip,'bytes':len(idx),'sha256':sha(idx)}]
    with zipfile.ZipFile(path,'w') as z:
        z.writestr(c,b);z.writestr(ip,idx);indexed(z,rows,{'format':'koa.doc-server.smartdump-delivery.v1','status':'COMPLETE','files':files})
    return code


class UnifiedExportTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.base=Path(t.name);self.out=self.base/'exports';self.out.mkdir();self.root=self.base/'source';self.root.mkdir()
        self.d=self.out/'kOA_IA_TOTAL_STRUCTURE_a.zip';self.s=self.out/'kOA_SMARTDUMP_a.zip';docs(self.d);smart(self.s)
    def compose(self,profile,unknown=False,paths=None):
        paths=paths or [self.d,self.s];p,_,_=plan(paths,profile,unknown);dest=self.out/('result-'+profile+'.zip');r=build(paths,profile,unknown,dest,p['plan_sha256']);return p,dest,r
    def test_profiles(self):
        categories={}
        for p in ('orientation','knowledge','engineering','data','total'):
            m,rr,_=plan([self.d,self.s],p,False);categories[p]={r['classification']['category'] for r in rr if r['selected']};self.assertEqual(m['available_rows'],14)
        self.assertEqual(categories['orientation'],{'DOCUMENTATION','AI_DOCUMENTATION','WIKI'})
        self.assertIn('SOURCE_CODE',categories['engineering']);self.assertNotIn('SEMANTIC_DATA',categories['engineering']);self.assertIn('SEMANTIC_DATA',categories['data']);self.assertNotIn('SOURCE_CODE',categories['knowledge']);self.assertIn('WIKI',categories['knowledge']);self.assertIn('UNKNOWN',categories['total'])
        _,rr,_=plan([self.d,self.s],'engineering',True);self.assertTrue(all(r['selected'] for r in rr if r['classification']['category']=='UNKNOWN'))
    def test_total_exact_bytes_collisions_and_status(self):
        before=[sha(p.read_bytes()) for p in (self.d,self.s)];p,dest,result=self.compose('total');self.assertEqual(p['selected_rows'],14);self.assertEqual(p['source_status'],'PARTIAL');self.assertEqual(result['manifest']['status'],'COMPLETE')
        with zipfile.ZipFile(dest) as z:
            rows=[json.loads(x) for x in z.read('index/FILES.jsonl').splitlines()];self.assertEqual(len(rows),14);self.assertEqual(len({r['output_path'].casefold() for r in rows}),14)
            for r in rows:self.assertEqual(sha(z.read(r['output_path'])),r['output_sha256'])
            coll=[r for r in rows if r['path']=='SMARTDUMP_INDEX.txt'];self.assertEqual({z.read(r['output_path']) for r in coll},{b'old',b'new'})
            self.assertTrue(any(r['output_path'].startswith('collisions/') for r in rows));self.assertEqual(z.read('EXCLUSIONS.jsonl'),b'');self.assertIn('Project A',z.read('AI_CONTEXT.md').decode());self.assertIn('Project B',z.read('AI_CONTEXT.md').decode());self.assertLessEqual(len(z.read('AI_CONTEXT.md').decode()),400000)
            self.assertEqual(sha(z.read('index/FILES.jsonl')),result['manifest']['file_index']['sha256'])
            for e in result['manifest']['evidence']:self.assertEqual(sha(z.read(e['path'])),e['sha256'])
        self.assertEqual(before,[sha(p.read_bytes()) for p in (self.d,self.s)])
    def test_targeted_omissions_and_unknown(self):
        p,dest,r=self.compose('engineering');self.assertGreater(r['manifest']['profile_excluded_rows'],0)
        with zipfile.ZipFile(dest) as z:
            rows=[json.loads(x) for x in z.read('index/FILES.jsonl').splitlines()];excluded=[json.loads(x) for x in z.read('EXCLUSIONS.jsonl').splitlines()]
            self.assertEqual(len(rows)+len(excluded),p['available_rows']);self.assertEqual(len({x['row_id'] for x in rows+excluded}),p['available_rows']);self.assertTrue(all(x['reason']=='PROFILE_NOT_SELECTED' for x in excluded));self.assertTrue(any(x['category']=='SEMANTIC_DATA' for x in excluded));self.assertTrue(any(x['category']=='UNKNOWN' for x in excluded))
    def test_partial_index_and_tampered_payload_fail_closed(self):
        bad=self.out/'kOA_IA_TOTAL_STRUCTURE_bad.zip';docs(bad,True)
        with self.assertRaisesRegex(ValueError,'COMPLETE'):plan([bad],'total')
        bad2=self.out/'kOA_SMARTDUMP_bad.zip';smart(bad2,True);p,_,_=plan([bad2],'total');dest=self.out/'failed.zip'
        with self.assertRaisesRegex(ValueError,'checksum'):build([bad2],'total',False,dest,p['plan_sha256'])
        self.assertFalse(dest.exists());self.assertFalse(list(self.out.glob('.unified-*')))
    def test_plan_changed_and_path_boundary(self):
        p,_,_=plan([self.d],'knowledge');dest=self.out/'changed.zip'
        with self.assertRaisesRegex(ValueError,'changed'):build([self.d],'total',False,dest,p['plan_sha256'])
        u=UnifiedExports(self.out,{},self.root);self.assertEqual(len(u.catalog()['sources']),2)
        with self.assertRaises(ValueError):u.paths({'sources':['../kOA_IA_TOTAL_STRUCTURE_a.zip']})
        with self.assertRaises(ValueError):u.start({'sources':[self.d.name],'profile':'total'})
        with self.assertRaises(ValueError):UnifiedExports(self.root/'exports',{},self.root).catalog()
    def test_async_delivery(self):
        exports={};u=UnifiedExports(self.out,exports,self.root);body={'sources':[self.d.name],'profile':'knowledge','include_unknown':False};preview=u.preview(body)
        job=u.start(dict(body,confirm=CONFIRM,plan_sha256=preview['plan_sha256']));deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            res=u.public(job['id'])
            if res['status']!='RUNNING':break
            time.sleep(.03)
        self.assertEqual(res['status'],'COMPLETE',res);self.assertTrue(exports[job['id']].is_file());self.assertEqual(res['result']['download_url'],'/api/download/'+job['id'])
    def test_http_routes_and_csrf(self):
        from koa_docserver.server import create_server
        server,app=create_server(self.root,self.base/'workspace');self.addCleanup(server.server_close)
        app.export_dir.mkdir(parents=True,exist_ok=True)
        import shutil
        shutil.copyfile(self.d,app.export_dir/self.d.name)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start();self.addCleanup(server.shutdown)
        base=f'http://127.0.0.1:{server.server_port}'
        def get(path):
            with urllib.request.urlopen(base+path,timeout=10) as response:return json.load(response)
        def post(path,body,csrf=True):
            headers={'Content-Type':'application/json'}
            if csrf:headers['X-KOA-CSRF']=app.csrf
            req=urllib.request.Request(base+path,data=raw_json(body),headers=headers)
            with urllib.request.urlopen(req,timeout=10) as response:return json.load(response)
        self.assertEqual(get('/api/export/unified/sources')['sources'][0]['name'],self.d.name)
        body={'sources':[self.d.name],'profile':'knowledge','include_unknown':False}
        try:post('/api/export/unified/preview',body,False);self.fail('CSRF bypass')
        except urllib.error.HTTPError as e:self.assertEqual(e.code,403);e.close()
        pre=post('/api/export/unified/preview',body);job=post('/api/export/unified/build',dict(body,confirm=CONFIRM,plan_sha256=pre['plan_sha256']))
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            result=get('/api/export/unified/jobs/'+job['id'])
            if result['status']!='RUNNING':break
            time.sleep(.03)
        self.assertEqual(result['status'],'COMPLETE',result)
        with urllib.request.urlopen(base+result['result']['download_url'],timeout=10) as response:self.assertEqual(response.read()[:2],b'PK')

if __name__=='__main__':unittest.main()
