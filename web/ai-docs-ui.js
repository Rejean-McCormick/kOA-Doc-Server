'use strict';
let aiDocsState=null;
let aiDocsRepo='';
let aiDocsList=null;
let aiActiveDoc='';
let aiRequestSerial=0;

async function renderAIDocs(){
  try{
    aiDocsState=await getJson('/api/ai-docs');
    $('ai-component-count').textContent=aiDocsState.components;
    $('ai-document-count').textContent=aiDocsState.documents;
    $('ai-installed-count').textContent=aiDocsState.rows.reduce((n,r)=>n+r.installed_identical,0);
    const term=$('ai-search').value.trim().toLocaleLowerCase();
    const rows=aiDocsState.rows.filter(r=>[r.label||r.key,r.key,r.repository_identity||'']
      .some(value=>value.toLocaleLowerCase().includes(term)));
    const previous=aiDocsRepo;
    $('ai-repo').innerHTML=rows.map(r=>`<option value="${escapeHtml(r.key)}">${escapeHtml(r.label||r.key)} · ${r.profile_only?"profile only":escapeHtml(r.docs)+" documents"}</option>`).join('');
    if(rows.some(r=>r.key===previous))$('ai-repo').value=previous;
    else aiDocsRepo=rows[0]?.key||'';
    $('ai-repo').value=aiDocsRepo;
    if(aiDocsRepo)await loadAIDocsProject();
    else{
      $('ai-doc-items').textContent='No project found';
      $('ai-doc-count').textContent='0';
      $('ai-preview-text').textContent='No matches.';
    }
  }catch(e){
    $('ai-source-status').textContent='Error:  '+e.message;
  }
}
async function loadAIDocsProject(){
  const key=aiDocsRepo=$('ai-repo').value;
  if(!key)return;
  const stamp=++aiRequestSerial;
  $('ai-source-status').textContent='Loading project…';
  try{
    const result=await getJson('/api/ai-docs/documents?key='+encodeURIComponent(key));
    if(stamp!==aiRequestSerial||aiDocsRepo!==key)return;
    aiDocsList=result;
    $('ai-doc-count').textContent=result.documents.length;
    $('ai-source-status').textContent=`${result.root?'Repository found: '+result.root:'Local path not confirmed'} · ${result.documents.filter(x=>x.status==='IDENTIQUE').length} identical installed documents · no evidence promoted.`;
    $('ai-doc-items').innerHTML=result.documents.map(d=>`<button type="button" class="doc-item" data-ai-file="${escapeHtml(d.path)}"><span>${escapeHtml(d.path.replace('docs/ai/',''))}</span><small>${escapeHtml(d.status)}</small></button>`).join('');
    $('ai-profile-buttons').innerHTML=result.profile?.available?[
      ['profile','Engineering profile'],['brief','AI navigation brief'],['fr','French profile']
    ].map(([k,name])=>`<button type="button" class="doc-item" data-ai-profile="${k}">${name}</button>`).join(''):'<div class="tiny-muted ai-no-profile">Profile not generated. Run RepoSurveyor explicitly.</div>';
    const first=result.documents.find(x=>x.path===aiActiveDoc)||result.documents[0];
    if(first)await showAIDocument(first.path);
    else{
      aiActiveDoc='';
      $('ai-preview-name').textContent=result.label||key;
      $('ai-preview-text').textContent=result.profile?.available?
        'No bundled AI documents for this C0 project. Select a current profile to read it.':
        'No bundled AI documents or validated current profile for this C0 project.';
      $('ai-preview-meta').textContent='Profile-only project';
    }
  }catch(e){$('ai-source-status').textContent='Error:  '+e.message;}
}
async function showAIDocument(path){
  if(!aiDocsRepo||!aiDocsList)return;
  const stamp=++aiRequestSerial;
  aiActiveDoc=path;
  const origin=$('ai-origin').value;
  $('ai-preview-name').textContent=path;
  $('ai-preview-text').textContent='Loading…';
  document.querySelectorAll('[data-ai-file]').forEach(x=>x.classList.toggle('active',x.dataset.aiFile===path));
  try{
    const r=await getJson('/api/ai-docs/content?key='+encodeURIComponent(aiDocsRepo)+'&path='+encodeURIComponent(path)+'&origin='+encodeURIComponent(origin));
    if(stamp!==aiRequestSerial)return;
    $('ai-preview-text').textContent=r.text;
    $('ai-preview-meta').textContent=`${r.origin==='proposal'?'Proposal':'Installed file'} · ${fmt(r.bytes)} bytes · SHA-256 ${r.sha256.slice(0,16)}…`;
  }catch(e){
    if(stamp!==aiRequestSerial)return;
    $('ai-preview-text').textContent=origin==='local'?`This file is not installed or is protected from reading. Choose “Bundled proposal” to view the intended document.\n${e.message}`:e.message;
    $('ai-preview-meta').textContent='Unavailable';
  }
}
async function showAIProfile(kind){
  const stamp=++aiRequestSerial;
  $('ai-preview-name').textContent=kind==='brief'?'AI_NAVIGATION_BRIEF.md':kind==='fr'?'PROFIL_INGENIERIE.md':'ENGINEERING_PROFILE.md';
  $('ai-preview-text').textContent='Loading local profile…';
  try{
    const r=await getJson('/api/ai-docs/profile?key='+encodeURIComponent(aiDocsRepo)+'&kind='+kind);
    if(stamp!==aiRequestSerial)return;
    $('ai-preview-text').textContent=r.text;
    $('ai-preview-meta').textContent=`Current RepoSurveyor profile · ${fmt(r.bytes)} bytes · not qualified`;
  }catch(e){if(stamp===aiRequestSerial)$('ai-preview-text').textContent='Profile unavailable: '+e.message;}
}
$('ai-repo').addEventListener('change',()=>{aiActiveDoc='';loadAIDocsProject();});
$('ai-origin').addEventListener('change',()=>{if(aiActiveDoc)showAIDocument(aiActiveDoc);});
$('ai-search').addEventListener('input',()=>{renderAIDocs();});
$('ai-refresh').addEventListener('click',()=>renderAIDocs());
$('ai-doc-items').addEventListener('click',e=>{const btn=e.target.closest('[data-ai-file]');if(btn)showAIDocument(btn.dataset.aiFile);});
$('ai-profile-buttons').addEventListener('click',e=>{const btn=e.target.closest('[data-ai-profile]');if(btn)showAIProfile(btn.dataset.aiProfile);});
