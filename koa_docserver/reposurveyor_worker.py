"""Isolated opt-in call to the owner's installed RepoSurveyor code.

This runner writes exclusively to a Doc Server-owned output directory.
It never installs ENGINEERING_PROFILE.md into the surveyed repository.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument('--engine', type=Path, required=True)
    p.add_argument('--project', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    engine, project, out = args.engine.resolve(), args.project.resolve(), args.out.resolve()
    if not (engine / 'reposurveyor' / 'survey.py').is_file() or project.is_symlink():
        raise RuntimeError('RepoSurveyor ou racine de projet non admissible')
    if project == out or project in out.parents or out in project.parents:
        raise RuntimeError('La sortie doit etre situee hors du depot')
    sys.path.insert(0, str(engine))
    from reposurveyor.survey import survey_project
    from reposurveyor.profile import render_profile
    from reposurveyor.navigation import build_navigation_brief
    from reposurveyor.validate import validate_navigation

    facts = survey_project(project, out)
    (out / 'ENGINEERING_PROFILE.md').write_text(render_profile(facts), encoding='utf8')
    brief = build_navigation_brief(project, facts, out / 'AI_NAVIGATION_BRIEF.md')
    errors, warnings = validate_navigation(project, facts)
    summary = {
        'format': 'koa.doc-server.reposurveyor-observation.v1',
        'engine': 'RepoSurveyor v1.x — installed owner implementation',
        'project_name': facts.get('project_name'),
        'project_path': str(project), 'fingerprint': facts.get('fingerprint'),
        'generated_at': facts.get('generated_at'),
        'counts': facts.get('counts', {}), 'scope': facts.get('scope', {}),
        'tool_status': facts.get('tool_status', {}),
        'authority_candidates': [c.get('path') for c in facts.get('authority_candidates',[])[:15]],
        'brief': brief, 'navigation_validation': {'errors':errors[:30], 'warnings':warnings[:30]},
        'evidence_level':'OBSERVATION_LOCALE_NON_QUALIFIEE', 'promoted':False,
        'not_maturity_score':True, 'not_security_scan':True,
        'does_not_install_navigation':True,
    }
    (out / 'SURVEY_SUMMARY.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(json.dumps({'status':'SUCCESS','summary':summary},ensure_ascii=False))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
