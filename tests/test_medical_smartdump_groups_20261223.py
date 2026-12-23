"""Operator retirement and exact dated working selection."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from koa_docserver.core import Catalog, Registry, Sources, DATA
from koa_docserver.c0_scope import C0, load_c0_declarations
from koa_docserver.explorer_groups import FORMAT

MEDICAL='koa:docscope:medical'
DUMP='koa:docscope:smartdump-20261223'
RETIRED={'Rejean-McCormick/MediKristal','Rejean-McCormick/MediKristal-LevelUpDiag-',
         'LocalSnapshot/MediKristal','LocalSnapshot/LevelUpDiag-MediKristal','LocalSnapshot/MediKristal-LevelUpDiag-'}
EXPECTED=set('''Akor Daat diK Ekole Ekole-Pastorale Ekole-Quebec EncyKlopedia Iconik Interaction-Kernel Karacter Klinik kOA-Digital-Ecosystem kOA-Linux-Koali Koali-Spaces Kolor Kompose Konductor Konfid Konnaxion Konnaxion-Capsule-Manager Konnaxion-Worlds KonnaxionDiag Konstellation Kontexte Kristal-Authoring-Kit Kristal-Framework Kristal-Integration-Pack Kristal-Manager Kristalizer LevelUpDiag-Orgo Mediatheque Orgo Orgo-Worlds SemantiK-Architect SemantiK_Runtime_Orchestrator SenTient Skope Spek UCKK-Assets Kin-City Katalyse LattiK Khorus Kamel Inkuisite Kor KorDiag UCKK KeyFlow Pathos kOA-Workflow kOA-Wormhole kOA-Audit kOA-Graph'''.split())
EXPECTED={'Rejean-McCormick/'+n for n in EXPECTED}|{'LocalSnapshot/Konnaxion-Universe-Worlds-Manager'}

class MedicalSmartDumpGroupsTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'portfolio';self.root.mkdir()
        self.state=Path(tmp.name)/'state';self.state.mkdir()

    def test_exact_group_and_retirement_offline(self):
        snapshots={n.casefold():{'full_name':n,'snapshot_key':n.split('/')[-1],'local_root':'C:/mycode/Retired/'+str(i)} for i,n in enumerate(RETIRED)}
        s=Catalog(self.root,snapshots)
        groups={c['id']:c for c in s.public()['categories']}
        self.assertEqual({r['full_name'] for r in groups[DUMP]['repositories']},EXPECTED)
        self.assertEqual(len(groups[DUMP]['repositories']),55)
        self.assertEqual({r['full_name'].split('/')[-1] for r in groups[MEDICAL]['repositories']},{'Klinik','Pathos','Klinik-Pathos-Diag'})
        self.assertTrue(RETIRED.isdisjoint({r['full_name'] for r in s.repo_by_id.values()}))
        for n in RETIRED:self.assertEqual(Registry(self.root,snapshot_index=snapshots).candidates(n),[])

    def test_live_code_authority_filters_archives_and_preserves_group(self):
        base=self.root/C0;base.mkdir(parents=True)
        policy=json.loads((DATA/'documentary-sources.v1.json').read_text())
        (base/'documentary-sources.v1.json').write_text(json.dumps(policy))
        rows=[{'github_repo':n,'local_root':'C:/mycode/Source/'+str(i)} for i,n in enumerate(sorted(RETIRED|EXPECTED)) if not n.startswith('LocalSnapshot/')]
        (base/'repositories.json').write_text(json.dumps(rows))
        code,_=load_c0_declarations(self.root)
        self.assertTrue(RETIRED.isdisjoint({r['github_repo'] for _,r in code}))
        s=Catalog(self.root)
        g=next(c for c in s.public()['categories'] if c['id']==DUMP)
        self.assertEqual({r['full_name'] for r in g['repositories']},EXPECTED)

    def test_existing_medical_group_gets_pathos_without_reset(self):
        s=Sources(self.root,self.state);store=s.explorer_groups
        rid=next(k for k,v in s.catalog.repo_by_id.items() if v['full_name']=='Rejean-McCormick/Klinik')
        other=next(k for k,v in s.catalog.repo_by_id.items() if v['full_name']=='Rejean-McCormick/Akor')
        group={'id':'koa:explorer:custom:'+'a'*32,'label':'Médical','repository_ids':[rid,other]}
        custom={'id':'koa:explorer:custom:'+'b'*32,'label':'Other','repository_ids':[other]}
        store.path.write_text(json.dumps({'format':FORMAT,'groups':[group,custom]}))
        v=store.public()
        self.assertEqual(v['groups'][1],custom)
        self.assertIn(DUMP,[g['id'] for g in v['groups']])
        names={s.catalog.repo_by_id[k]['full_name'].split('/')[-1] for k in v['groups'][0]['repository_ids']}
        self.assertEqual(names,{'Klinik','Pathos','Klinik-Pathos-Diag','Akor'})
        self.assertNotIn(MEDICAL,[g['id'] for g in v['groups']])
        saved=store.save({'revision':v['revision'],'groups':[custom]})
        self.assertEqual(saved['groups'],[custom])
