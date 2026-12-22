"""Portable regression tests against user-provided 40-entry inventory patterns."""
import hashlib
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from koa_docserver.core import Sources
from koa_docserver.wiki_library import LocalWikiLibrary
from koa_docserver.server import create_server

# 40 actual wiki paths, as found by the read-only November 23 discovery.
WIKIS = [
'01-Text_Based_Git/King_Klown/king-klown-canon.wiki',
'01-Text_Based_Git/Kristal_Farms/Kristal_Farms.wiki',
'01-Text_Based_Git/Pi-theory/Pi-Theory.wiki',
'01-Text_Based_Git/Power_Dynamics/Power-Dynamics.wiki',
'01-Text_Based_Git/public-contracts-subsidies-accountability.wiki',
'01-Text_Based_Git/Science_Silk_Road/science-silk-road-koali.wiki',
'02-Experimental/AmeArtificielle/Ame-Artificielle.wiki',
'Ekole/Akor/Akor.wiki','Ekole/Ekole-Pastorale.wiki','Ekole/Ekole.wiki',
'Ekole/Karacter.wiki','Ekole/Kolor.wiki','Ekole/Kompose.wiki','Ekole/Kontexte.wiki',
'Grammatical-Framework/AI-Orchestrated-Experimental-Development.wiki',
'Grammatical-Framework/Ars-Magna-Defluens.wiki',
'Grammatical-Framework/GF_Observatory.wiki',
'Grammatical-Framework/Grammatical-Framework-Albanian.wiki',
'Interaction-Kernel/Daat.wiki',
'Kin_City/Wikis_de_reference/Ekole.wiki',
'Kin_City/Wikis_de_reference/Konnaxion.wiki',
'Kin_City/Wikis_de_reference/Konstellation.wiki',
'Kin_City/Wikis_de_reference/Orgo.wiki',
'kOA_Digital_Ecosystem/kOA_Digital_Ecosystem.wiki',
'kOA-Digital-Ecosystem-GitHub-Audit/kOA-Digital-Ecosystem-GitHub-Audit.wiki',
'Konfid/Konfid.wiki','Konnaxion/Konnaxion.wiki','Konstellation/Konstellation.wiki',
'Kristal/Arketype/Arketype.wiki','Kristal/Kontainer.wiki',
'Kristal/kristal-framework.wiki','Kristal/Kristal-Integration-Pack.wiki',
'Klinik/Klinik.wiki','Orgo/Orgo.wiki',
'SemantiK_Architect/SemantiK_Architect.wiki','SenTient/SenTient.wiki',
'Simdjson/VectorPath-RVV.wiki','Simdjson/VLA-MethodLab.wiki',
'Skope/Skope.wiki','Spek_Semantic-publishing/Spek.wiki',
]
ALIASES = {
 'Ekole/Ekole-Pastorale.wiki':'Ekole/ecole-pastorale',
 'kOA-Digital-Ecosystem-GitHub-Audit/kOA-Digital-Ecosystem-GitHub-Audit.wiki':'kOA-Digital-Ecosystem-GitHub-Audit/kOA-D-E-GitHub-Audit',
 '01-Text_Based_Git/Science_Silk_Road/science-silk-road-koali.wiki':'01-Text_Based_Git/Science_Silk_Road/science_silk_road',
 '01-Text_Based_Git/King_Klown/king-klown-canon.wiki':'01-Text_Based_Git/King_Klown/king-clown-canon',
}
class LocalWikiLibraryTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name)/'mycode'; self.root.mkdir()
        self.data=Path(self.t.name)/'out'
        for path in WIKIS:
            wiki=self.root/path
            wiki.mkdir(parents=True,exist_ok=True)
            (wiki/'Home.md').write_bytes(b'# Home\r\n')
            (wiki/'private-access.md').write_bytes(b'PRIVATE')
            if 'Wikis_de_reference' in path:continue
            base=wiki.name[:-5]
            repo=ALIASES.get(path, str(Path(path).parent/base))
            (self.root/repo).mkdir(parents=True,exist_ok=True)
        (self.root/'Kin_City'/'KinCityV36').mkdir(parents=True,exist_ok=True)
        # Add exact documented checkout roots as well as legacy name variants.
        from koa_docserver.text_based import load_text_based
        from koa_docserver.core import windows_rebase
        projects, wikis, _ = load_text_based(self.root)
        for key, path in wikis.items():
            if windows_rebase(path, self.root).is_dir():
                windows_rebase(projects[key]['local_root'], self.root).mkdir(parents=True, exist_ok=True)
        self.sources=Sources(self.root,self.data)
        self.lib=LocalWikiLibrary(self.sources,self.data/'exports')

    def test_all_40_wikis_discovered_kin_city_not_aliased(self):
        data=self.lib.catalog()
        self.assertEqual(data['count'],40)
        self.assertFalse(data['truncated'])
        self.assertEqual(len({x['id'] for x in data['wikis']}),40)
        references=[x for x in data['wikis'] if x['kind']=='KIN_CITY_REFERENCE']
        self.assertEqual(len(references),4)
        self.assertTrue(all(x['repository_path'].endswith('KinCityV36') for x in references))
        self.assertFalse(any(x['kind']=='KIN_CITY_REFERENCE' for x in data['wikis'] if '/Wikis_de_reference/' not in x['relative_path']))
        self.assertEqual(sum(x['kind']=='SNAPSHOT_ALIAS' for x in data['wikis']),2)
        self.assertEqual(sum(x['kind']=='DECLARED_TEXT_BASED_WIKI' for x in data['wikis']),6)
        self.assertTrue(all(x['repository_path'] for x in data['wikis'] if x['kind']=='DECLARED_TEXT_BASED_WIKI'))
        self.assertEqual(sum(x['name']=='Ekole.wiki' for x in data['wikis']),2)

    def test_kamel_catalog_integrated(self):
        self.assertIn('Kamel',{r['key'] for r in __import__('koa_docserver.ai_docs',fromlist=['AIDocsLibrary']).AIDocsLibrary(self.root).summary()['rows']})
        self.assertIn('localsnapshot/kamel',{x['full_name'].casefold() for x in next(c for c in self.sources.catalog.public()['categories'] if c['id']=='koa:docscope:smartdump-supplementary')['repositories']})

    def test_reads_exact_source_and_rejects_traversal(self):
        data=self.lib.catalog()
        primary=next(x for x in data['wikis'] if x['relative_path']=='Ekole/Ekole.wiki')
        reference=next(x for x in data['wikis'] if x['relative_path']=='Kin_City/Wikis_de_reference/Ekole.wiki')
        self.assertNotEqual(primary['id'],reference['id'])
        self.assertEqual(self.lib.page(primary['id'],'Home.md')['sha256'],hashlib.sha256(b'# Home\r\n').hexdigest())
        for name in ('../Home.md','Home.txt','/absolute.md','..\\x.md'):
            with self.assertRaises((ValueError,FileNotFoundError)):
                self.lib.page(primary['id'],name)
        with self.assertRaises(ValueError):self.lib.pages('../secret')

    def test_export_only_wiki_markdown_skip_sensitive_preserve_crlf(self):
        data=self.lib.catalog()
        ids=[r['id'] for r in data['wikis']]
        result=self.lib.export(ids,max_mb=5)
        with zipfile.ZipFile(result['path']) as zipf:
            manifest=json.loads(zipf.read('MANIFEST.json'))
            self.assertEqual(manifest['summary']['included_pages'],40)
            self.assertEqual(manifest['summary']['skipped_pages'],40)
            self.assertEqual({e['reason'] for e in manifest['skipped']},{'SENSITIVE_NAME'})
            self.assertTrue(all(row['archive_path'].startswith('WIKIS/') for row in manifest['files']))
            for info in manifest['files']:
                raw=zipf.read(info['archive_path'])
                self.assertEqual(raw,b'# Home\r\n')
                self.assertEqual(info['sha256'],hashlib.sha256(raw).hexdigest())
            self.assertFalse(any('private-access.md' in name for name in zipf.namelist()))
        self.assertEqual(len(list(self.root.rglob('*.zip'))),0)

    def test_http_csrf_and_download(self):
        server,app=create_server(self.root,self.data,0)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        self.addCleanup(lambda:(server.shutdown(),server.server_close(),t.join(3)))
        base=f'http://127.0.0.1:{server.server_port}'
        with urllib.request.urlopen(base+'/api/wikis/local-catalog',timeout=6) as response:
            doc=json.load(response)
        self.assertEqual(doc['count'],40)
        wid=doc['wikis'][0]['id']
        with urllib.request.urlopen(base+'/api/wikis/local-page?id='+wid+'&name=Home.md',timeout=6) as response:
            self.assertIn('Home',json.load(response)['text'])
        payload=json.dumps({'ids':[wid],'max_mb':5,'confirm':'EXPORT LOCAL WIKIS'}).encode()
        req=urllib.request.Request(base+'/api/wikis/local-export',data=payload,headers={'Content-Type':'application/json'},method='POST')
        with self.assertRaises(urllib.error.HTTPError) as ctx:urllib.request.urlopen(req,timeout=6)
        self.assertEqual(ctx.exception.code,403)
        req.add_header('X-KOA-CSRF',app.csrf)
        with urllib.request.urlopen(req,timeout=8) as response:
            res=json.load(response)
        self.assertEqual(res['summary']['included_pages'],1)
        with urllib.request.urlopen(base+res['download_url'],timeout=8) as response:
            self.assertEqual(response.status,200)
            self.assertEqual(hashlib.sha256(response.read()).hexdigest(),res['sha256'])

if __name__=='__main__':unittest.main()
