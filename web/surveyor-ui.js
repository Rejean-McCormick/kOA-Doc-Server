"use strict";
let surveyorTimer=null;
let surveyorCurrentJob=null;
function renderSurveyor(){
  if(!app.state)return;
  const status=app.state.surveyor||{};
  $('surveyor-badge').textContent=status.available?'RepoSurveyor detected':'RepoSurveyor unavailable';
  $('surveyor-badge').className='small-pill '+(status.available?'ok':'warn');
  $('btn-surveyor-run').disabled=!status.available;
  const box=$('surveyor-repo');
  const rows=uniqueRepos().filter(r=>app.state.repositories[r.id]?.present);
  const previous=box.value;
  box.innerHTML=rows.map(r=>`<option value="${escapeHtml(r.id)}">${escapeHtml(repoName(r))}</option>`).join('');
  if(rows.some(r=>r.id===previous))box.value=previous;
  const dump=app.state.smartdump||{};
  $('smartdump-summary').textContent=`${dump.projects||0} declared projects · ${dump.source_archive||'unspecified source'} · local paths are checked only when the server starts.`;
}
async function showSurveyorReport(kind){
  if(!surveyorCurrentJob)return;
  $('surveyor-report-title').textContent=kind==='profile'?'ENGINEERING_PROFILE.md':'AI_NAVIGATION_BRIEF.md';
  $('surveyor-report-text').textContent='Loading report…';
  $('surveyor-show-profile').classList.toggle('active',kind==='profile');
  $('surveyor-show-brief').classList.toggle('active',kind==='brief');
  try{
    const data=await getJson(`/api/survey/jobs/${encodeURIComponent(surveyorCurrentJob.id)}/content?kind=${encodeURIComponent(kind)}`);
    if(surveyorCurrentJob?.id!==data.job && data.job){return;}
    $('surveyor-report-text').textContent=data.text;
    $('surveyor-report-meta').textContent=`${fmt(data.size)} bytes · SHA-256 ${data.sha256.slice(0,14)}… · not qualified`;
  }catch(e){$('surveyor-report-text').textContent='Error:  '+e.message;}
}
async function startSurveyor(){
  const repo=$('surveyor-repo').value;
  if(!repo)return toast('Select an available repository.');
  if(!confirm('Survey this repository with RepoSurveyor? Local code will be read and reports will be stored outside the repository. No AGENTS.md or profile will be installed in the project.'))return;
  const button=$('btn-surveyor-run'),out=$('surveyor-result');
  button.disabled=true;out.textContent='RepoSurveyor survey running…';
  $('surveyor-reports').classList.add('hidden');
  try{
    const job=await postJson('/api/survey/run',{repo,confirm:'EXAMINER REPOSURVEYOR'});
    clearInterval(surveyorTimer);
    const check=async()=>{
      const r=await getJson('/api/survey/jobs/'+encodeURIComponent(job.id));
      if(r.status==='RUNNING'){out.textContent='Local survey running for '+r.repo+'…';return false;}
      clearInterval(surveyorTimer);button.disabled=false;
      if(r.status==='SUCCESS'){
        const c=r.summary?.counts||{};
        out.textContent=`Profile and brief available for ${r.repo}.\nActive files: ${fmt(c.active_files)} · observed files: ${fmt(c.observed_files)}\nNo repository changes or qualification.`;
        surveyorCurrentJob=r;
        $('surveyor-download').href=localDownloadUrl(r.download_url);
        $('surveyor-reports').classList.remove('hidden');
        await showSurveyorReport('profile');
      }else out.textContent='Error:  '+(r.error||r.status);
      return true;
    };
    const finished=await check();
    if(!finished)surveyorTimer=setInterval(async()=>{try{await check();}catch(e){clearInterval(surveyorTimer);button.disabled=false;out.textContent=e.message;}},3000);
  }catch(e){button.disabled=false;out.textContent='Error:  '+e.message;}
}
$('btn-surveyor-run').addEventListener('click',startSurveyor);
$('surveyor-show-profile').addEventListener('click',()=>showSurveyorReport('profile'));
$('surveyor-show-brief').addEventListener('click',()=>showSurveyorReport('brief'));
