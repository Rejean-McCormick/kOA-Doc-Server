"""Simple UI and exact C0-selected delivery; no real Git operations in these fixtures."""
import io, json, tempfile, time, unittest, zipfile
from pathlib import Path
from koa_docserver.core import Sources, PROJECT
from koa_docserver.c0_scope import C0, official_code_scope, selected_code_scope
from koa_docserver.smartdump_delivery import SmartDumpDelivery, CONFIRM
from koa_docserver.structured_export import build_structured_export
from koa_docserver.wiki_library import LocalWikiLibrary

class SimpleExportTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root=Path(t.name)/'mycode'; self.root.mkdir(); self.out=Path(t.name)/'out'
        self.sources=Sources(self.root); self.lib=LocalWikiLibrary(self.sources,self.out)
        self.names=['Rejean-McCormick/Akor','Rejean-McCormick/Ekole']
        self.ids=[next(k for k,v in self.sources.catalog.repo_by_id.items() if v['full_name']==n) for n in self.names]
        self.paths=[self.sources.registry.candidates(n)[0] for n in self.names]
        for i,p in enumerate(self.paths):
            p.mkdir(parents=True,exist_ok=True); (p/'README.md').write_text(f'Doc {i}'); (p/f'code{i}.py').write_text(f'print({i})')
            wiki=p.with_name(p.name+'.wiki');wiki.mkdir();(wiki/f'Home{i}.md').write_text(f'Wiki {i}')
        # A declared child has no .git directory: it must still not leak into the parent's native scan.
        self.child=self.paths[0]/'nested';self.child.mkdir();(self.child/'unselected.py').write_text('not selected')
        rows=[{'github_repo':n,'local_root':'C:/mycode/'+p.relative_to(self.root).as_posix()} for n,p in zip(self.names,self.paths)]
        rows.append({'github_repo':'owner/nested','local_root':'C:/mycode/'+self.child.relative_to(self.root).as_posix()})
        c0=self.root/C0;c0.mkdir(parents=True);(c0/'repositories.json').write_text(json.dumps(rows))
        self.exports={};self.manager=SmartDumpDelivery(self.sources,self.lib,self.out,self.exports)
    def preview(self,ids):return self.manager.preview({'profile':'Profil_Reprise_kOA','repositories':ids})
    def run_selected(self,ids,wikis,docs=True):
        p=self.preview(ids);body={'confirm':CONFIRM,'profile':p['profile'],'repositories':ids,'fingerprints':p['fingerprints'],'plan_sha256':p['plan_sha256'],'mode':'code','documents':'profile' if docs else 'none','include_wikis':wikis,'max_mb':256}
        j=self.manager.start(body);deadline=time.monotonic()+30
        while j['status']=='RUNNING' and time.monotonic()<deadline:
            time.sleep(.05);j=self.manager.public(j['id'])
        self.assertIn(j['status'],('COMPLETE','PARTIAL'),j)
        return zipfile.ZipFile(self.exports[j['id']])
    def test_selected_plan_exact_and_legacy_unchanged(self):
        full=official_code_scope(self.root)
        p=self.preview([self.ids[0]])['plan'];self.assertEqual([r['repository'] for r in p['code']],[self.names[0]])
        self.assertEqual(p['inventory'],[]);self.assertEqual(p['missing'],[])
        self.assertEqual(p['authority'],full['authority'])
        self.assertEqual(self.manager.preview({'profile':'Profil_Reprise_kOA'})['plan']['code'],full['code'])
    def test_unavailable_optional_volume_is_reported_as_missing(self):
        from unittest.mock import patch
        from MULTiSmartDump.Profil_Reprise_kOA import reprise
        unavailable = OSError('simulated disconnected Windows volume')
        unavailable.winerror = 433
        entries = [{'id':'offline','paths':['offline']},
                   {'id':'fallback','paths':['offline',str(self.root)]}]
        def resolve(raw):
            if raw == 'offline': raise unavailable
            return Path(raw)
        with patch.object(reprise,'expand',side_effect=resolve):
            found, missing = reprise.resolve_roots(entries)
        self.assertEqual(found,[('fallback',self.root)])
        self.assertEqual(missing,[entries[0]])
        with patch.object(reprise,'expand',side_effect=PermissionError('denied')):
            with self.assertRaises(PermissionError): reprise.resolve_roots(entries)

    def test_invalid_selection_and_unregistered_identity(self):
        for ids in ([],['unknown'],[self.ids[0]]*2):
            with self.assertRaises(ValueError):self.preview(ids)
        p=selected_code_scope(official_code_scope(self.root),['owner/not-declared'])
        self.assertEqual(p['code'],[]);self.assertEqual(p['missing'][0]['reason'],'NO_AUTHORIZED_C0_ROOT')
    def test_docs_only(self):
        r=build_structured_export({'confirm':'EXPORT TOTAL STRUCTURE','scope':'selected','repositories':[self.ids[0]],'include_wikis':False,'max_mb':256},self.sources,self.lib,self.out)
        with zipfile.ZipFile(r['path']) as z:
            m=json.loads(z.read('MANIFEST.json'));self.assertEqual({x['entity_id'] for x in m['files']},{self.ids[0]});self.assertEqual(m['summary']['wiki_pages_included'],0);self.assertNotIn('code0.py',{x['source_relpath'] for x in m['files']})
    def test_selected_native_code_and_optional_wikis(self):
        for include in (False,True):
            with self.subTest(wikis=include),self.run_selected([self.ids[0]],include) as z:
                m=json.loads(z.read('DELIVERY_MANIFEST.json'));self.assertEqual(m['selected_catalog_ids'],[self.ids[0]]);self.assertEqual(m['code_unavailable'],[])
                report=json.loads(z.read('smartdump/REPRISE_MANIFEST.json'));self.assertEqual(len(report['artifacts']),1)
                with zipfile.ZipFile(io.BytesIO(z.read('smartdump/'+report['artifacts'][0]['zip']))) as code:
                    self.assertIn('code0.py',code.namelist());self.assertNotIn('code1.py',code.namelist());self.assertFalse(any('unselected.py' in n for n in code.namelist()))
                docs=next(n for n in z.namelist() if n.startswith('documentation/'))
                with zipfile.ZipFile(io.BytesIO(z.read(docs))) as d:
                    rows=json.loads(d.read('MANIFEST.json'))['files'];self.assertEqual({r['entity_id'] for r in rows if r['kind']=='document'},{self.ids[0]})
                    wiki=[r['source_relpath'] for r in rows if r['kind']=='wiki'];self.assertEqual(wiki,['Home0.md'] if include else [])
    def test_simple_structured_combinations(self):
        for docs,wikis in ((True,False),(False,True),(True,True)):
            with self.subTest(docs=docs,wikis=wikis):
                req={'confirm':'EXPORT TOTAL STRUCTURE','scope':'selected','repositories':[self.ids[0]],
                     'include_documents':docs,'include_wikis':wikis,'wiki_scope':'selected','max_mb':256}
                r=build_structured_export(req,self.sources,self.lib,self.out)
                with zipfile.ZipFile(r['path']) as z:
                    m=json.loads(z.read('MANIFEST.json')); rows=m['files']
                    self.assertEqual(m['selection']['include_documents'],docs)
                    self.assertEqual(m['selection']['include_wikis'],wikis)
                    self.assertEqual([r['source_relpath'] for r in rows if r['kind']=='document'],['README.md'] if docs else [])
                    self.assertEqual([r['source_relpath'] for r in rows if r['kind']=='wiki'],['Home0.md'] if wikis else [])
                    self.assertFalse(any(n.startswith('projets/') for n in z.namelist()) and not docs)
                    self.assertIn('navigation/FILE_INDEX.json',z.namelist())
        with self.assertRaises(ValueError):
            build_structured_export(dict(req,include_documents=False,include_wikis=False),self.sources,self.lib,self.out)
    def test_code_without_structured_docs(self):
        for wikis in (False,True):
            with self.subTest(wikis=wikis),self.run_selected([self.ids[0]],wikis,docs=False) as z:
                m=json.loads(z.read('DELIVERY_MANIFEST.json'))
                self.assertEqual(m['selected_catalog_ids'],[self.ids[0]])
                self.assertFalse(m['document_options']['include_documents'])
                self.assertEqual(m['document_options']['applied'],wikis)
                report=json.loads(z.read('smartdump/REPRISE_MANIFEST.json'))
                with zipfile.ZipFile(io.BytesIO(z.read('smartdump/'+report['artifacts'][0]['zip']))) as code:
                    self.assertIn('code0.py',code.namelist())
                    self.assertNotIn('code1.py',code.namelist())
                docs=[n for n in z.namelist() if n.startswith('documentation/')]
                self.assertEqual(len(docs),int(wikis))
                if wikis:
                    with zipfile.ZipFile(io.BytesIO(z.read(docs[0]))) as d:
                        rows=json.loads(d.read('MANIFEST.json'))['files']
                        self.assertEqual([(r['kind'],r['source_relpath']) for r in rows],[('wiki','Home0.md')])
                        self.assertEqual(m['document_summary']['documents_included'],0)
                else:
                    self.assertIsNone(m['document_summary'])
    def test_missing_code_does_not_lose_docs(self):
        # Keep an existing documentary root but remove its declaration from C0.
        reg=self.root/C0/'repositories.json';rows=json.loads(reg.read_text());reg.write_text(json.dumps(rows[1:]))
        with self.run_selected([self.ids[0]],False) as z:
            m=json.loads(z.read('DELIVERY_MANIFEST.json'));self.assertEqual(m['status'],'PARTIAL');self.assertEqual(m['code_unavailable'][0]['repository'],self.names[0]);self.assertEqual(m['document_summary']['documents_included'],1)
    def test_ui_advanced_collapsed_and_existing_ids(self):
        html=(PROJECT/'web/index.html').read_text();self.assertIn('<details id="advanced-export-panel" class="advanced-export-panel">',html)
        advanced=html.split('<details id="advanced-export-panel"',1)[1].split('</details>',1)[0]
        for name in ('btn-export','unified-export-panel','structured-export-panel','smartdump-delivery-panel','btn-kompiler-run'):
            self.assertIn(f'id="{name}"',advanced)
        simple=html.split('id="simple-export-panel"',1)[1].split('<details',1)[0]
        for value in ('docs','code','wikis'):
            self.assertIn(f'type="checkbox" name="simple-content" value="{value}"',simple)
        self.assertEqual(simple.count('name="simple-content"'),3)
        self.assertIn('value="docs" checked',simple)
        self.assertNotIn('type="radio" name="simple-content"',simple)
        self.assertIn('id="simple-build"',simple)
        self.assertNotIn('id="btn-export"',simple)
    def test_selected_http_csrf_and_download(self):
        import threading, urllib.request, urllib.error
        from koa_docserver.server import create_server
        server,app=create_server(self.root,self.out.parent/'http-data',0)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(lambda:(server.shutdown(),server.server_close(),thread.join(timeout=3)))
        base=f'http://127.0.0.1:{server.server_port}'
        def post(path,body,csrf=True):
            headers={'Content-Type':'application/json'}
            if csrf:headers['X-KOA-CSRF']=app.csrf
            with urllib.request.urlopen(urllib.request.Request(base+path,data=json.dumps(body).encode(),headers=headers),timeout=10) as r:return json.load(r)
        def get(path):
            with urllib.request.urlopen(base+path,timeout=10) as r:return r.read()
        body={'profile':'Profil_Reprise_kOA','repositories':[self.ids[0]]}
        with self.assertRaises(urllib.error.HTTPError) as ctx:post('/api/smartdump/preview',body,False)
        self.assertEqual(ctx.exception.code,403);ctx.exception.close()
        pre=post('/api/smartdump/preview',body)
        req=dict(body,confirm=CONFIRM,fingerprints=pre['fingerprints'],plan_sha256=pre['plan_sha256'],mode='code',documents='profile',include_wikis=True,max_mb=256)
        job=post('/api/smartdump/delivery',req)
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            result=json.loads(get('/api/smartdump/jobs/'+job['id']))
            if result['status']!='RUNNING':break
            time.sleep(.1)
        self.assertEqual(result['status'],'COMPLETE',result)
        with zipfile.ZipFile(io.BytesIO(get(result['result']['download_url']))) as z:
            m=json.loads(z.read('DELIVERY_MANIFEST.json'));self.assertEqual(m['selected_catalog_ids'],[self.ids[0]]);self.assertEqual(m['document_summary']['wiki_pages_included'],1)
