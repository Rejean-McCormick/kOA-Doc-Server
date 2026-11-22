import hashlib
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from koa_docserver.ai_docs import AIDocsLibrary
from koa_docserver.server import create_server


class CumulativeAIDocsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'mycode'; self.root.mkdir()
        self.current=Path(self.tmp.name)/'profiles-current'
        self.lib=AIDocsLibrary(self.root,current_root=self.current)

    def test_cumulative_package_completeness(self):
        summary=self.lib.summary()
        self.assertEqual(summary['components'],85)
        self.assertEqual(summary['documents'],246)
        self.assertFalse(summary['framework_v11_required'])
        self.assertEqual(sum(x['docs'] for x in summary['rows']),246)
        self.assertTrue(all(not x['present'] for x in summary['rows']))

    def test_preview_without_installing(self):
        k='Kompiler'
        docs=self.lib.documents(k)
        self.assertTrue(any(x['path']=='docs/ai/OPERATIONS.md' for x in docs['documents']))
        text=self.lib.content(k,'docs/ai/OPERATIONS.md')
        self.assertIn('Context Packs',text['text'])
        self.assertEqual(text['origin'],'proposal')
        self.assertEqual(text['sha256'],text['expected_sha256'])
        self.assertFalse((self.root/'Kristal'/'Kompiler').exists())

    def test_installed_content_and_conflict(self):
        p=self.root/'Kristal'/'Kompiler';p.mkdir(parents=True)
        relative='docs/ai/INDEX.md'
        source=self.lib.content('Kompiler',relative)
        target=p/relative;target.parent.mkdir(parents=True)
        target.write_bytes(source['text'].encode('utf8'))  # preserve LF bytes on Windows
        self.assertEqual(next(x for x in self.lib.documents('Kompiler')['documents'] if x['path']==relative)['status'],'IDENTIQUE')
        target.write_text('# Edited by the owner\n',encoding='utf8')
        self.assertEqual(next(x for x in self.lib.documents('Kompiler')['documents'] if x['path']==relative)['status'],'DIFFERENT')
        self.assertIn('Edited by the owner',self.lib.content('Kompiler',relative,'local')['text'])
        self.assertEqual(self.lib.content('Kompiler',relative,'proposal')['sha256'],source['sha256'])

    def test_path_and_non_manifest_access_refused(self):
        for rel in ('../../README.md','docs/ai/../../../sensitive.md','docs/ai/SECRET.md','AGENTS.md/../../x'):
            with self.assertRaises(FileNotFoundError):self.lib.content('Kompiler',rel)
        with self.assertRaises(ValueError):self.lib.content('Kompiler','docs/ai/INDEX.md','../../actual')
        with self.assertRaises(FileNotFoundError):self.lib.documents('Unknown')
        with self.assertRaises(ValueError):self.lib.profile_content('Kompiler','../passwords')

    def test_profile_current_reading_requires_matching_hashes(self):
        p=self.current/'Kompiler';p.mkdir(parents=True)
        vals={'ENGINEERING_PROFILE.md':'# Technical profile\n','AI_NAVIGATION_BRIEF.md':'# Brief\n','PROFIL_INGENIERIE.md':'# Technical profile\n','survey.json':'{}\n'}
        for name,text in vals.items():(p/name).write_bytes(text.encode('utf8'))  # no CRLF rewriting
        m={'format':'koa.docs-ai.profile-current.v1','key':'Kompiler','created_at':'test','files':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in vals.items()}}
        (p/'CURRENT_PROFILE.json').write_text(json.dumps(m),encoding='utf8')
        self.assertTrue(self.lib.profile_status('Kompiler')['available'])
        self.assertIn('Technical profile',self.lib.profile_content('Kompiler','profile')['text'])
        (p/'ENGINEERING_PROFILE.md').write_text('tampered',encoding='utf8')
        self.assertFalse(self.lib.profile_status('Kompiler')['available'])
        with self.assertRaises(FileNotFoundError):self.lib.profile_content('Kompiler','profile')

    def test_new_routes_read_only(self):
        http,app=create_server(self.root,Path(self.tmp.name)/'data')
        t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
        self.addCleanup(http.server_close);self.addCleanup(http.shutdown)
        base=f'http://127.0.0.1:{http.server_port}'
        for route,expected in [('/api/ai-docs','components'),('/api/ai-docs/documents?key=Kompiler','documents'),('/api/ai-docs/content?key=Kompiler&path=docs%2Fai%2FINDEX.md','text')]:
            with urllib.request.urlopen(base+route) as f:doc=json.load(f)
            self.assertIn(expected,doc)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(base+'/api/ai-docs/content?key=Kompiler&path=../../secrets')
        self.assertEqual(ctx.exception.code,404)

if __name__=='__main__':unittest.main()
