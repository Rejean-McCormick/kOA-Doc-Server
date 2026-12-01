"""Opt-in RepoSurveyor connector, with no writes to the user's repos."""
from __future__ import annotations
import hashlib
import json
import re
import subprocess
from .process_windows import quiet_process_kwargs
import sys
import threading
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from .core import PROJECT, Sources, within, hidden_project


def surveyor_status(sources: Sources) -> dict:
    """Locate the *installed* owner engine, not just its SmartDump vestibule.

    SmartDump declares C:/mycode/RepoSurveyor, while the distributed
    RepoSurveyor 1.0 ZIP installs code under RepoSurveyor_v1.0/. This is a
    bounded search of two explicit layouts, never a recursive discovery.
    """
    root = sources.root.resolve()
    declared = sources.registry.resolve('LocalSnapshot/RepoSurveyor')
    candidates = []
    for parent in (declared, sources.root / 'RepoSurveyor'):
        if parent is None or parent.is_symlink():
            continue
        candidates.extend((parent, parent / 'RepoSurveyor_v1.0'))
    engine = None
    seen = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        try:
            if not candidate.is_dir() or candidate.is_symlink():
                continue
            location = candidate.resolve(strict=True)
            if not location.is_relative_to(root):
                continue
            package = candidate / 'reposurveyor'
            entry = package / 'survey.py'
            if package.is_symlink() or entry.is_symlink():
                continue
            if entry.is_file() and within(entry, candidate):
                engine = location
                break
        except (OSError, RuntimeError, ValueError):
            continue
    return {
        'available':engine is not None,
        'path':str(engine) if engine else None,
        'mode':'LECTURE_LOCALE_OPT_IN',
        'engine_owner':'RepoSurveyor',
        'features':['ENGINEERING_PROFILE.md','AI_NAVIGATION_BRIEF.md','survey.json'],
        'not_a_maturity_score':True, 'not_a_diagnostic':True,
        'writes_to_owner_repo':False, 'qualification':'NOT_ESTABLISHED',
        'note':'Engineering metrics and navigation brief, not a Git audit, secrets audit, or certification.',
    }


class SurveyRunner:
    def __init__(self, sources: Sources, output_dir: Path):
        self.sources=sources
        self.output_dir=Path(output_dir)
        self.jobs:dict[str,dict]={}
        self.files:dict[str,Path]={}
        self.lock=threading.Lock()

    def start(self, repo_id: str) -> dict:
        if not isinstance(repo_id,str) or repo_id not in self.sources.catalog.repo_by_id:
            raise ValueError('Repository is not selectable')
        row=self.sources.catalog.repo_by_id[repo_id]
        if hidden_project(row['full_name']):
            raise ValueError('Repository is not selectable')
        root=self.sources.registry.resolve(row['full_name'])
        if not root or root.is_symlink() or not root.is_dir() or not root.resolve().is_relative_to(self.sources.root.resolve()):
            raise FileNotFoundError('Racine locale non disponible ou non admissible')
        status=surveyor_status(self.sources)
        if not status['available']:
            raise FileNotFoundError('Local RepoSurveyor installation not found')
        engine=Path(status['path'])
        ticket=str(uuid.uuid4())
        with self.lock:
            if any(x['status']=='RUNNING' for x in self.jobs.values()):
                raise RuntimeError('A RepoSurveyor scan is already running')
            job={'id':ticket, 'repo':row['full_name'], 'status':'RUNNING',
                 'started_at':datetime.now(timezone.utc).isoformat(),
                 'summary':None, 'error':None, 'download_url':None}
            self.jobs[ticket]=job
        threading.Thread(target=self._work,args=(ticket,engine,root),daemon=True).start()
        return self.public(ticket)

    def _work(self, ticket: str, engine: Path, root: Path) -> None:
        folder=self.output_dir / ticket
        try:
            folder.mkdir(parents=True,exist_ok=False)
            worker=PROJECT / 'koa_docserver' / 'reposurveyor_worker.py'
            cmd=[sys.executable, str(worker), '--engine', str(engine), '--project', str(root), '--out', str(folder)]
            proc=subprocess.run(cmd, **quiet_process_kwargs(),capture_output=True,text=True,encoding='utf8',errors='replace',
                                timeout=600, shell=False)
            if proc.returncode:
                raise RuntimeError('RepoSurveyor code '+str(proc.returncode)+': '+proc.stderr[-450:])
            summary=json.loads((folder/'SURVEY_SUMMARY.json').read_text(encoding='utf8'))
            archive=self.output_dir / (ticket+'.zip')
            with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
                for name in ('SURVEY_SUMMARY.json','ENGINEERING_PROFILE.md','AI_NAVIGATION_BRIEF.md','survey.json'):
                    file=folder/name
                    if file.is_file():z.write(file,name)
            with self.lock:
                self.files[ticket]=archive
                self.jobs[ticket].update(status='SUCCESS',summary={
                    'project_name':summary.get('project_name'),
                    'fingerprint':summary.get('fingerprint'),
                    'generated_at':summary.get('generated_at'),
                    'counts':summary.get('counts'),
                    'navigation_validation':summary.get('navigation_validation'),
                    'not_maturity_score':True},
                    download_url='/api/survey/download/'+ticket,
                    profile_url='/api/survey/jobs/'+ticket+'/content?kind=profile',
                    brief_url='/api/survey/jobs/'+ticket+'/content?kind=brief')
        except Exception as exc:
            with self.lock:
                self.jobs[ticket].update(status='FAILED',error=f'{type(exc).__name__}: {str(exc)[:400]}')

    def public(self,ticket:str) -> dict:
        if not re.fullmatch(r'[0-9a-f-]{36}', ticket):
            raise FileNotFoundError('Survey inconnu')
        with self.lock:
            if ticket not in self.jobs:
                raise FileNotFoundError('Survey inconnu')
            return dict(self.jobs[ticket])

    def content(self, ticket: str, kind: str) -> dict:
        """Return only the two generated Markdown reports from the active session.

        No historical index is kept. Arbitrary file names and paths are refused.
        """
        names = {'profile': 'ENGINEERING_PROFILE.md', 'brief': 'AI_NAVIGATION_BRIEF.md'}
        if kind not in names:
            raise ValueError('Rapport RepoSurveyor inconnu')
        job = self.public(ticket)
        if job['status'] != 'SUCCESS':
            raise FileNotFoundError('RepoSurveyor result is not available yet')
        folder = self.output_dir / ticket
        path = folder / names[kind]
        if path.is_symlink() or not path.is_file() or not within(path, folder):
            raise FileNotFoundError('Rapport RepoSurveyor absent')
        if path.stat().st_size > 1_000_000:
            raise ValueError('Rapport RepoSurveyor trop volumineux')
        raw = path.read_bytes()
        if b'\x00' in raw[:4096]:
            raise ValueError('Rapport non textuel')
        return {'name': names[kind], 'kind': kind, 'text': raw.decode('utf-8-sig', errors='replace'),
                'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                'qualification': 'NOT_ESTABLISHED', 'promoted': False}

    def archive(self,ticket:str)->Path:
        self.public(ticket)
        with self.lock:
            file=self.files.get(ticket)
        if file is None or not file.is_file() or file.parent.resolve()!=self.output_dir.resolve():
            raise FileNotFoundError('No downloadable result')
        return file
