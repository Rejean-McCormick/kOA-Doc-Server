"""Full structured export regression, Windows-agnostic fixtures."""
from __future__ import annotations
import hashlib
import json
import tempfile
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from koa_docserver.core import Sources
from koa_docserver.structured_export import (build_structured_export, check_request,
                                              StructuredExportManager)
from koa_docserver.wiki_library import LocalWikiLibrary


class StructuredExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'mycode'; self.root.mkdir()
        self.out=Path(self.tmp.name)/'data'/'exports'
        self.sources=Sources(self.root)
        self.lib=LocalWikiLibrary(self.sources,self.out)
        self.akor=next(rid for rid,e in self.sources.catalog.repo_by_id.items()
                       if e['full_name']=='Rejean-McCormick/Akor')
        path=self.sources.registry.candidates('Rejean-McCormick/Akor')[0]
        path.mkdir(parents=True)
        self.repo=path
        (self.repo/'docs').mkdir()

    def request(self,**kw):
        return {'confirm':'EXPORT TOTAL STRUCTURE','scope':'selected',
                'repositories':[self.akor],'include_wikis':False,'max_mb':256} | kw

    def export(self,**kw):
        result=build_structured_export(self.request(**kw),self.sources,self.lib,self.out)
        return result,zipfile.ZipFile(result['path'])

    def test_original_bytes_and_navigation_and_kamel(self):
        (self.repo/'README.md').write_text('# Root README')
        p=self.repo/'docs'/'ARCHITECTURE.md';p.write_bytes(b'# ARCHITECTURE\r\nWiki **fichier**\r\n')
        res,z=self.export()
        self.addCleanup(z.close)
        manifest=json.loads(z.read('MANIFEST.json'))
        record=next(x for x in manifest['files'] if x['source_relpath']=='docs/ARCHITECTURE.md')
        self.assertEqual(z.read(record['archive_path']),p.read_bytes())
        self.assertEqual(record['sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual(manifest['summary']['status'],'COMPLETE')
        self.assertIn('README.md',{x['source_relpath'] for x in manifest['files']})
        self.assertEqual(manifest['summary']['context_truncated'],False)
        self.assertIn('START_HERE.md',z.namelist())
        self.assertIn('INDEX_GLOBAL.json',z.namelist())
        self.assertIn('TABLE_DES_MATIERES.md',z.namelist())
        prefix=record['archive_path'].split('/documents/')[0]
        index=z.read(prefix+'/navigation/001.md').decode()
        self.assertIn('../documents/docs/ARCHITECTURE.md',index)
        self.assertNotIn('CONTEXT.md',z.namelist())
        self.assertIn('LocalSnapshot/Kamel',{x['full_name'] for x in self.sources.catalog.repo_by_id.values()})

    def test_more_than_five_thousand_files_no_truncation(self):
        docs=self.repo/'docs'
        for i in range(5012):
            (docs/f'doc_{i:05d}.md').write_bytes(f'# Doc {i}\n'.encode())
        res,z=self.export()
        self.addCleanup(z.close)
        manifest=json.loads(z.read('MANIFEST.json'))
        self.assertEqual(manifest['summary']['documents_included'],5012)
        self.assertEqual(manifest['summary']['status'],'COMPLETE')
        self.assertEqual(manifest['summary']['skipped_files'],0)
        self.assertGreater(len([n for n in z.namelist() if '/navigation/' in n]),50)
        self.assertEqual(len(manifest['files']),5012)

    def test_sensitive_name_and_budget_cause_explicit_partial(self):
        docs=self.repo/'docs'
        (docs/'private-access.md').write_text('PRIVATE SHOULD NOT LEAK')
        (docs/'safe.md').write_text('# SAFE')
        (docs/'oversized.md').write_bytes(b'X'*(16*1024*1024+1))
        res,z=self.export()
        self.addCleanup(z.close)
        m=json.loads(z.read('MANIFEST.json'))
        x=json.loads(z.read('EXCLUSIONS.json'))
        self.assertEqual(m['summary']['status'],'PARTIAL')
        self.assertIn('OVERSIZE_16_MIB',{v['reason'] for v in x['skipped']})
        self.assertIn('SENSITIVE_NAME_OR_PATH',{v['reason'] for v in x['skipped']})
        self.assertNotIn('PRIVATE SHOULD NOT LEAK',str(z.namelist()))
        self.assertNotIn('private-access.md',str(x))
        self.assertTrue(any(v['source_relpath']=='docs/safe.md' for v in m['files']))

    def test_wiki_kincity_has_independent_identity(self):
        kin=self.root/'Kin_City'/'Wikis_de_reference'/'Ekole.wiki';kin.mkdir(parents=True)
        (kin/'Home.md').write_text('# KinCity reference\n[[ADR]]\n')
        (kin/'ADR.md').write_text('# KinCity only')
        main=self.root/'Ekole'/'Ekole.wiki';main.mkdir(parents=True)
        (main/'Home.md').write_text('# Ekole owner wiki')
        req=self.request(include_wikis=True)
        result=build_structured_export(req,self.sources,self.lib,self.out)
        with zipfile.ZipFile(result['path']) as z:
            idx=json.loads(z.read('INDEX_GLOBAL.json'))
            self.assertEqual(len(idx['wikis']),2)
            kinds={r['kind'] for r in idx['wikis']}
            self.assertIn('KIN_CITY_REFERENCE',kinds)
            links=json.loads(z.read('navigation/WIKI_LINKS.json'))
            self.assertEqual(links['count'],1)
            self.assertEqual(len({r['id'] for r in idx['wikis']}),2)
            self.assertEqual(len([x for x in z.namelist() if '/pages/Home.md' in x]),2)

    def test_missing_projects_are_declared_not_silently_ignored(self):
        req=self.request(scope='all',repositories=[])
        # selected-only args must not be merged when testing all
        req['scope']='all';req['repositories']=[]
        result=build_structured_export(req,self.sources,self.lib,self.out)
        with zipfile.ZipFile(result['path']) as z:
            m=json.loads(z.read('MANIFEST.json'))
            self.assertEqual(m['summary']['status'],'PARTIAL')
            self.assertGreater(m['summary']['missing_sources'],0)
            self.assertEqual(len(json.loads(z.read('INDEX_GLOBAL.json'))['projects']),len(self.sources.catalog.repo_by_id))

    def test_http_csrf_async_export_and_download(self):
        import threading
        from koa_docserver.server import create_server
        (self.repo/'docs'/'Home.md').write_bytes(b'# Home')
        server,app=create_server(self.root,Path(self.tmp.name)/'data',0)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(lambda:(server.shutdown(),server.server_close(),thread.join(timeout=3)))
        base=f'http://127.0.0.1:{server.server_port}'
        body=json.dumps(self.request()).encode()
        unauth=urllib.request.Request(base+'/api/export/structured',data=body,
              headers={'Content-Type':'application/json'},method='POST')
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(unauth,timeout=10)
        self.assertEqual(ctx.exception.code,403)
        ctx.exception.close()
        auth=urllib.request.Request(base+'/api/export/structured',data=body,
              headers={'Content-Type':'application/json','X-KOA-CSRF':app.csrf},method='POST')
        with urllib.request.urlopen(auth,timeout=10) as response:
            self.assertEqual(response.status,202)
            job=json.loads(response.read())
        for _ in range(150):
            with urllib.request.urlopen(base+'/api/export/structured/'+job['id'],timeout=10) as response:
                state=json.loads(response.read())
            if state['status']!='RUNNING':break
            time.sleep(.05)
        self.assertEqual(state['status'],'COMPLETE',state.get('error'))
        with urllib.request.urlopen(base+state['result']['download_url'],timeout=10) as response:
            raw=response.read()
        with zipfile.ZipFile(__import__('io').BytesIO(raw)) as z:
            self.assertIn('START_HERE.md',z.namelist())
            self.assertEqual(json.loads(z.read('MANIFEST.json'))['summary']['documents_included'],1)

    def test_no_source_writes_and_bad_request_rejected(self):
        file=self.repo/'docs'/'Home.md';file.write_bytes(b'# home\n')
        before=hashlib.sha256(file.read_bytes()).hexdigest()
        self.export()[1].close()
        self.assertEqual(before,hashlib.sha256(file.read_bytes()).hexdigest())
        for bad in ({'confirm':'no'}, {'confirm':'EXPORT TOTAL STRUCTURE','scope':'nonsense'},
                    {'confirm':'EXPORT TOTAL STRUCTURE','scope':'selected','repositories':[]},
                    {'confirm':'EXPORT TOTAL STRUCTURE','max_mb':50}):
            with self.assertRaises(ValueError):check_request(bad,self.sources)

    def test_async_job_progress_and_url(self):
        (self.repo/'docs'/'home.md').write_text('# Home')
        exports={}
        manager=StructuredExportManager(self.sources,self.lib,self.out,exports)
        job=manager.start(self.request())
        for _ in range(200):
            row=manager.public(job['id'])
            if row['status']!='RUNNING':break
            time.sleep(.04)
        self.assertEqual(row['status'],'COMPLETE',row.get('error'))
        self.assertEqual(row['result']['summary']['files_included'],1)
        self.assertIn(row['result']['ticket'],exports)
        self.assertTrue(exports[row['result']['ticket']].is_file())
        with self.assertRaises(FileNotFoundError):manager.public('e'*8+'-eeee-eeee-eeee-'+'e'*12)

if __name__=='__main__':unittest.main()
