import hashlib, json, tempfile, unittest, zipfile, warnings
from pathlib import Path
from unittest.mock import patch
from koa_docserver.file_index import FileIndex, delivery_index, ROWS, SUMMARY
from koa_docserver.core import Sources
from koa_docserver.exporter import build_export
from koa_docserver.structured_export import build_structured_export
from koa_docserver.wiki_library import LocalWikiLibrary


def checked(z, manifest_name='MANIFEST.json'):
    m=json.loads(z.read(manifest_name)); d=m['navigation_index']
    for f in d['files']:
        assert hashlib.sha256(z.read(f['path'])).hexdigest()==f['sha256']
    rows=[json.loads(line) for line in z.read(ROWS).splitlines()]
    summary=json.loads(z.read(SUMMARY))
    assert len(rows)==summary['rows']==d['rows']
    return rows,summary

class FileIndexTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.base=Path(t.name)
        root=self.base/'mycode';root.mkdir();self.s=Sources(root);self.out=self.base/'exports'
        self.rid=next(k for k,v in self.s.catalog.repo_by_id.items() if v['full_name']=='Rejean-McCormick/Akor')
        repo=self.s.registry.candidates('Rejean-McCormick/Akor')[0];repo.mkdir(parents=True)
        (repo/'README.md').write_bytes(b'# Example\r\n');(repo/'private-access.md').write_bytes(b'secret')
        self.lib=LocalWikiLibrary(self.s,self.out)

    def test_document_profiles_and_context(self):
        for profile in ('essential','technical','full'):
            for ctx in (False,True):
                res=build_export({'repositories':[self.rid],'profile':profile,'max_mb':5,'context':ctx},self.s,self.out)
                with zipfile.ZipFile(res['path']) as z:
                    rows,s=checked(z);self.assertEqual(s['status'],'COMPLETE');self.assertEqual(len(rows),1)
                    r=rows[0];self.assertIsNone(r['container']);self.assertEqual(r['entity_id'],self.rid)
                    self.assertEqual(r['sha256'],hashlib.sha256(z.read(r['path'])).hexdigest())
                    self.assertEqual(r['hash_basis'],'capture_manifest');self.assertNotIn('private-access',z.read(ROWS).decode())
                    self.assertEqual('CONTEXT.md' in z.namelist(),ctx)

    def test_structured_and_standalone_wiki(self):
        w=self.s.root/'Ekole'/'Akor'/'Akor.wiki';w.mkdir(parents=True);(w/'Home.md').write_bytes(b'# Wiki')
        res=build_structured_export({'confirm':'EXPORT TOTAL STRUCTURE','scope':'selected','repositories':[self.rid],'include_wikis':True,'max_mb':256},self.s,self.lib,self.out)
        with zipfile.ZipFile(res['path']) as z:
            rows,s=checked(z);self.assertEqual({r['kind'] for r in rows},{'document','wiki'});self.assertEqual(s['status'],'COMPLETE')
            self.assertEqual(len({r['entity_id'] for r in rows}),2)
            self.assertIn('INDEX_GLOBAL.json',z.namelist())
        ids=[x['id'] for x in self.lib.catalog()['wikis']]
        res=self.lib.export(ids,max_mb=5)
        with zipfile.ZipFile(res['path']) as z:
            rows,s=checked(z);self.assertEqual(len(rows),1);self.assertEqual(rows[0]['kind'],'wiki')

    def test_nested_exact_hash_duplicates_and_inventory(self):
        doc=build_structured_export({'confirm':'EXPORT TOTAL STRUCTURE','scope':'selected','repositories':[self.rid],'include_wikis':False,'max_mb':256},self.s,self.lib,self.out)
        snapshot=self.base/'code.zip'; inv=self.base/'inventory.txt'; inv.write_text('metadata only')
        with zipfile.ZipFile(snapshot,'w') as z:
            z.writestr('README.md',b'# Example\r\n');z.writestr('src/app.py',b'print(1)');z.writestr('SMARTDUMP_INDEX.txt','native')
        files=[('smartdump/code.zip',snapshot),('smartdump/inventory.txt',inv),('documentation/doc.zip',Path(doc['path']))]
        artifacts=[{'root':'C:\\x','zip':'code.zip'},{'root':'D:\\data','index':'inventory.txt','zip':None}]
        plan={'code':[{'root':'c:\\X','repository':'Rejean-McCormick/Akor','id':'Akor'}],'inventory':[{'root':'D:\\data','id':'Data'}]}
        p=self.base/'outer.zip'
        with zipfile.ZipFile(p,'w') as z:
            for a,f in files:z.write(f,a)
            d=delivery_index(z,files,artifacts,plan,{'rejean-mccormick/akor':self.rid});z.writestr('DELIVERY_MANIFEST.json',json.dumps({'navigation_index':d}))
        with zipfile.ZipFile(p) as z:
            rows,s=checked(z,'DELIVERY_MANIFEST.json');self.assertEqual(s['status'],'COMPLETE');self.assertEqual(s['duplicates']['extra_occurrences'],1)
            self.assertEqual(s['kinds']['inventory_index'],1)
            for r in rows:
                if r['container']:
                    import io
                    with zipfile.ZipFile(io.BytesIO(z.read(r['container']))) as inner:
                        self.assertEqual(hashlib.sha256(inner.read(inner.infolist()[r['member_index']]) if r['member_index'] is not None else inner.read(r['path'])).hexdigest(),r['sha256'])
                else:self.assertIn(r['path'],z.namelist());self.assertIsNone(r['sha256'])
            self.assertEqual({r['entity_id'] for r in rows if r['kind'] in ('code_snapshot','document')},{self.rid})

    def test_unsafe_ambiguous_and_hash_limit(self):
        inner=self.base/'inner.zip'
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',UserWarning)
            with zipfile.ZipFile(inner,'w') as z:
                z.writestr('../escape','x');z.writestr('repeat','x');z.writestr('repeat','y');z.writestr('safe','xyz')
        index=FileIndex()
        with zipfile.ZipFile(inner) as z,patch('koa_docserver.file_index.MAX_HASH_BYTES',2):
            index.snapshot(z,'smartdump/inner.zip','code_snapshot',None,None)
        self.assertEqual(len(index.rows),3)
        self.assertEqual([r['member_index'] for r in index.rows],[1,2,3])
        self.assertEqual([r['sha256'] for r in index.rows[:2]],[hashlib.sha256(b'x').hexdigest(),hashlib.sha256(b'y').hexdigest()])
        self.assertIsNone(index.rows[-1]['sha256'])
        self.assertEqual(index.warnings,{'REPEATED_MEMBER_PATH':2})
        self.assertEqual(index.issues,{'UNSAFE_MEMBER_PATH':1,'HASH_BUDGET_EXCEEDED':1})

    def test_invalid_snapshot_keeps_legacy_artifact(self):
        bad=self.base/'bad.zip';bad.write_bytes(b'not zip');p=self.base/'out.zip'
        with zipfile.ZipFile(p,'w') as z:
            z.write(bad,'smartdump/bad.zip')
            d=delivery_index(z,[('smartdump/bad.zip',bad)],[{'zip':'bad.zip'}],{},{});z.writestr('DELIVERY_MANIFEST.json',json.dumps({'navigation_index':d}))
        with zipfile.ZipFile(p) as z:
            rows,s=checked(z,'DELIVERY_MANIFEST.json');self.assertEqual(s['status'],'PARTIAL');self.assertEqual(s['issues'],{'SNAPSHOT_INDEX_FAILED':1});self.assertEqual(z.read('smartdump/bad.zip'),b'not zip')

if __name__=='__main__':unittest.main()
