'use strict';
const $ = (id) => document.getElementById(id);
const app = {state:null,selected:new Set(),search:'',tab:'explorer',documentsRepo:'',documentsProfile:'technical',documentsFilter:'',docs:[],activeDoc:'',guide:'overview',jobTimer:null};
const tabInfo={
 explorer:["ECOSYSTEM LIBRARY","Your documentation, organized.","Select repositories and prepare traceable documentation for AI workflows.","Explorer"],
 documents:["ATTRIBUTED READING","Your sources, at a glance.","Read repository documents without altering the source.","Documents"],
 exports:["EXPORTS & CONTEXT PACKS","Context with provenance.","Build compact, provenance-aware archives for your AI workflow.","Exports & AI packs"],
 diagnostics:["OBSERVATIONS & EVIDENCE","Measure without conflating.","Diagnostics record observations; evidence and maturity decisions remain separate.","Diagnostics"],
 standard:["SEMANTIC STANDARD","Framework, without lock-in.","An optional path to Kristal v11.0.0-draft.4 for historical content.","Standard Kristal"],
 sources:["DOCUMENT INVENTORY","Known sources, clear provenance.","Every repository and document retains its owner and provenance.","Local sources"],
 surveyor:["AI NAVIGATION & METRICS","A reading map for each repository.","RepoSurveyor produces an engineering profile and navigation brief, not a maturity score.","RepoSurveyor"],
 wikis:["LOCAL WIKIS & MIRRORS","Knowledge, from source to reader.","Discover wiki checkouts, read pages and prepare documentation mirrors.","Wikis"],
 "ai-docs":["CUMULATIVE AI DOCUMENTATION","AI guidance, by project.","Read bundled proposals, local files and current profiles while preserving ownership.","AI documentation"],
 guide:["REFERENCE MANUAL","Documentation with clear boundaries.","Selection rules, Framework compatibility, contracts, diagnostics and security.","Documentation"]
};
function displayCategory(label){return ({'Encyclopédie':'Encyclopedia','Analyse et diagnostics':'Analysis & diagnostics','École':'Education','École — Pastorale':'Education — Pastoral','Coordination et documentation kOA':'kOA coordination & documentation','Portefeuille officiel kOA':'Official kOA portfolio','Projets supplémentaires · SmartDump':'Additional projects · SmartDump'})[label]||label;}
const catIcon=['◈','⬡','◴','✦','✧','▣','▦','◫'];
const wideCategoryIds=new Set(['koa:docscope:portefeuille-c0','koa:docscope:konnaxion-orgo','koa:docscope:text-based-git']);
function localDownloadUrl(value){
    const url=String(value??'');
    if(!/^\/api\/(?:download|survey\/download)\/[A-Za-z0-9_-]+$(?![\s\S])/.test(url))throw new Error('Invalid download URL');
    return url;
}
function escapeHtml(text){return String(text??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));}
function fmt(n){return Intl.NumberFormat('en-CA').format(Number(n)||0);}
function toast(message){const el=$('toast');el.textContent=message;el.classList.add('show');clearTimeout(toast.timer);toast.timer=setTimeout(()=>el.classList.remove('show'),5100);}
async function getJson(url){const response=await fetch(url,{cache:'no-store'});const data=await response.json();if(!response.ok)throw new Error(data.error||`HTTP error ${response.status}`);return data;}
async function postJson(url,data){const response=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-KOA-CSRF':app.state.csrf},body:JSON.stringify(data)});const answer=await response.json();if(!response.ok)throw new Error(answer.error||`HTTP error ${response.status}`);return answer;}
function repoName(entry){return entry.display_name || entry.full_name.split('/').slice(-1)[0];}
function uniqueRepos(){return Object.values(app.state.catalog.categories.flatMap(c=>c.repositories).reduce((o,r)=>(o[r.id]=r,o),{})).sort((a,b)=>a.full_name.localeCompare(b.full_name,'en'));}
function selectedCategories(){return explorerCategories().filter(c=>c.repositories.some(r=>app.selected.has(r.id))).map(c=>c.id);}
function metrics(){const all=uniqueRepos(),available=all.filter(r=>app.state.repositories[r.id]?.present).length;$('metric-repos').textContent=fmt(all.length);$('metric-groups').textContent=fmt(explorerCategories().length);$('metric-local').textContent=fmt(available);$('metric-picked').textContent=fmt(app.selected.size);$('selection-summary-count').textContent=fmt(app.selected.size);$('export-repo-count').textContent=fmt(app.selected.size);$('nav-cat-count').textContent=explorerCategories().length;$('btn-pick-all').textContent=app.selected.size===all.length?'All selected':'Select all';}
function renderExplorer(){if(!app.state)return;const filter=$('repo-search').value.trim().toLowerCase();const out=[];explorerCategories().forEach((cat,i)=>{const repos=cat.repositories.filter(r=>!filter||cat.label.toLowerCase().includes(filter)||displayCategory(cat.label).toLowerCase().includes(filter)||repoName(r).toLowerCase().includes(filter));if(!repos.length&&(cat.repositories.length||(filter&&!displayCategory(cat.label).toLowerCase().includes(filter)&&!cat.label.toLowerCase().includes(filter))))return;const n=cat.repositories.filter(r=>app.selected.has(r.id)).length;const full=cat.repositories.length>0&&n===cat.repositories.length;out.push(`<article class="category-card ${full?'full':''} ${(wideCategoryIds.has(cat.id)||cat.repositories.length>20||cat.id==='koa:explorer:ungrouped')?'category-wide':''}"><div class="cat-head"><div class="cat-icon">${catIcon[i%catIcon.length]}</div><div class="cat-name-wrap"><div class="cat-name">${escapeHtml(displayCategory(cat.label))}</div><div class="cat-sub">${n}/${cat.repositories.length} repositories selected</div></div><button class="cat-toggle" data-category="${escapeHtml(cat.id)}" ${cat.repositories.length?'':'disabled'}>${full?'Deselect':'Select all'}</button></div><div class="cat-items">${repos.map(r=>{const s=app.selected.has(r.id),available=app.state.repositories[r.id]?.present;return `<label class="repo-chip ${s?'selected':''} ${!available?'unavailable':''}" title="${escapeHtml(r.full_name)}"><input type="checkbox" data-repo="${escapeHtml(r.id)}" ${s?'checked':''}><span class="chip-dot ${available?'present':''}"></span><span>${escapeHtml(repoName(r))}</span></label>`}).join('')}</div></article>`)});$('categories').innerHTML=out.join('')||'<div class="empty">No matching domain or repository.</div>';metrics();}
function renderSelection(){if(!app.state)return;metrics();renderSimpleSelection();const selected=uniqueRepos().filter(r=>app.selected.has(r.id));$('selected-repos-preview').innerHTML=selected.length?selected.slice(0,35).map(r=>`<span>${escapeHtml(repoName(r))}</span>`).join('')+(selected.length>35?`<span>+ ${selected.length-35} more</span>`:''):'<div class="tiny-muted">No repositories selected. Return to Explorer.</div>';}
function setTab(tab){if(!tabInfo[tab])return;if(tab!=='explorer'&&groupDraft!==null){if(groupSaving||!confirm('Discard unsaved group changes?'))return;closeGroupEditor();}app.tab=tab;document.querySelectorAll('.nav-item[data-tab]').forEach(el=>el.classList.toggle('active',el.dataset.tab===tab));document.querySelectorAll('.page-section').forEach(section=>section.classList.toggle('hidden',section.id!==`page-${tab}`));const [eyebrow,title,subtitle,crumb]=tabInfo[tab];$('page-eyebrow').textContent=eyebrow;$('page-title').textContent=title;$('page-subtitle').textContent=subtitle;$('crumb-current').textContent=crumb;if(tab==='exports')renderSelection();if(tab==='documents')populateDocuments();if(tab==='diagnostics')loadDiagnostics();if(tab==='standard')renderFramework();if(tab==='sources')renderSources();if(tab==='surveyor')renderSurveyor();if(tab==='wikis')renderWikis();if(tab==='ai-docs')renderAIDocs();if(tab==='guide')loadGuide();window.scrollTo({top:0,behavior:'auto'});}
function populateDocuments(){if(!app.state)return;const entries=uniqueRepos().sort((a,b)=>Number(app.state.repositories[b.id]?.present)-Number(app.state.repositories[a.id]?.present)||repoName(a).localeCompare(repoName(b),'en'));const select=$('documents-repo');if(select.options.length!==entries.length){select.innerHTML=entries.map(r=>`<option value="${escapeHtml(r.id)}">${app.state.repositories[r.id]?.present?'':'[Missing] '}${escapeHtml(repoName(r))}</option>`).join('');}if(!app.documentsRepo||!entries.some(r=>r.id===app.documentsRepo))app.documentsRepo=entries[0]?.id||'';select.value=app.documentsRepo;$('documents-profile').value=app.documentsProfile;loadDocuments();}
async function loadDocuments(){if(!app.documentsRepo)return;const query=encodeURIComponent(app.documentsFilter),rid=encodeURIComponent(app.documentsRepo),profile=encodeURIComponent(app.documentsProfile);$('docs-items').innerHTML='<div class="loading-panel">Searching documents…</div>';$('docs-count').textContent='…';try{const response=await getJson(`/api/documents?repo=${rid}&profile=${profile}&q=${query}`);app.docs=response.documents;$('docs-count').textContent=response.total;$('docs-items').innerHTML=app.docs.length?app.docs.map(d=>`<button class="doc-item ${app.activeDoc===d.path?'active':''}" data-doc="${escapeHtml(d.path)}">${escapeHtml(d.path)}<small>${fmt(d.size)} bytes</small></button>`).join(''):'<div class="empty">No eligible documents for this repository/profile.</div>';$('preview-name').textContent='Choose a document';$('preview-text').textContent=response.truncated?'More than 400 documents: narrow your search.':'Select a document on the left.';if(app.docs.length&&app.docs.length<30){await showDocument(app.docs[0].path);}}catch(e){$('docs-items').innerHTML=`<div class="empty">${escapeHtml(e.message)}</div>`;$('docs-count').textContent='0';}}
async function showDocument(path){app.activeDoc=path;document.querySelectorAll('[data-doc]').forEach(el=>el.classList.toggle('active',el.dataset.doc===path));$('preview-name').textContent=path;$('preview-text').textContent='Loading…';try{const d=await getJson(`/api/document?repo=${encodeURIComponent(app.documentsRepo)}&profile=${encodeURIComponent(app.documentsProfile)}&path=${encodeURIComponent(path)}`);$('preview-text').textContent=d.text+(d.truncated?'\n\n[PREVIEW TRUNCATED]':'');$('preview-size').textContent=`${fmt(d.size)} bytes · SHA ${d.sha256.slice(0,12)}…`;}catch(e){$('preview-text').textContent=`Unable to read: ${e.message}`;}}
async function doExport(){if(!app.selected.size){toast('Select at least one repository.');setTab('explorer');return;}const button=$('btn-export');button.disabled=true;button.textContent='Building ZIP…';$('export-result').classList.add('hidden');try{const result=await postJson('/api/export',{repositories:[...app.selected],categories:selectedCategories(),explorer_groups_revision:app.state.explorer_groups.revision,profile:$('export-profile').value,compression:$('export-compression').value,context:document.querySelector('[name="export-type"]:checked').value==='context',max_mb:Number($('export-budget').value),include_wikis:$('export-wikis').checked,include_history:$('export-history').checked});const panel=$('export-result');panel.className='result-panel';panel.innerHTML=`<strong>${result.summary.status==='PARTIAL'?'Partial export complete':'Export complete'} · ${fmt(result.summary.included_files)} documents</strong><div>${fmt(result.summary.included_bytes)} bytes · ${fmt(result.summary.missing_repositories)} missing repositories · ${fmt(result.summary.skipped_files)} skipped files · ${fmt(result.summary.scope_excluded_directories||0)} historical directories and ${fmt(result.summary.scope_excluded_files||0)} files out of scope${result.summary.missing_wiki_checkouts?' · '+fmt(result.summary.missing_wiki_checkouts)+' missing wiki checkouts':''}${result.summary.included_wiki_pages?' · '+fmt(result.summary.included_wiki_pages)+' wiki pages included':''}${result.summary.context_projects_selected!==undefined?' · Context: '+fmt(result.summary.context_projects_represented)+' / '+fmt(result.summary.context_projects_selected)+' projects':''}${result.summary.context_truncated?' · AI context truncated to fit the budget':''}${result.summary.archive_status?' · Source archive: '+escapeHtml(result.summary.archive_status):''}</div><p><a href="${escapeHtml(localDownloadUrl(result.download_url))}" download="${escapeHtml(result.filename)}">Download ${escapeHtml(result.filename)} ↓</a></p><small>SHA-256 : ${escapeHtml(result.sha256)}</small>`;toast('ZIP created. Review the manifest for exclusions.');}catch(e){const panel=$('export-result');panel.className='result-panel error';panel.textContent=`Export failed: ${e.message}`;toast(e.message);}finally{button.disabled=false;button.innerHTML='Build ZIP <span>→</span>';}}
async function loadDiagnostics(){const target=$('diagnostics-content');target.innerHTML='<div class="loading-panel">Reading native reports…</div>';try{const result=await getJson('/api/diagnostics');const diag=result.koadiag.latest,audit=result.github_audit;let html=`<article class="diag-card"><h3>kOA-Diag · Ecosystem</h3><div class="diag-key">Latest recorded observation</div><div class="diag-big">${escapeHtml(diag?.verdict||'MISSING')}</div><div class="diag-meta">${diag?`Run ${escapeHtml(diag.run_id||'—')}<br>Suite ${escapeHtml(diag.suite_version||'—')} · ${escapeHtml(diag.ended_at||'Unknown date')}`:'No summary.json found at the native path.'}</div><div class="diag-attributes"><div>Repositories detected<strong>${fmt(diag?.inventory?.present??0)} / ${fmt(diag?.inventory?.declared??0)}</strong></div><div>Skipped files<strong>${fmt(diag?.inventory?.oversized_files??0)}</strong></div><div>Required boundaries proven<strong>${fmt(diag?.boundaries?.required_proven??0)} / ${fmt(diag?.boundaries?.required??0)}</strong></div><div>Evidence status<strong>Not promoted</strong></div></div></article>`;const newest=audit.snapshots?.at(-1);html+=`<article class="diag-card"><h3>GitHub Audit · Observations</h3><div class="diag-key">Available aggregates</div><div class="diag-big">${escapeHtml(newest?.mode||'ABSENT')}</div><div class="diag-meta">${audit.installed?'Repository found locally':'Repository not located'}<br>Latest snapshot: ${escapeHtml(newest?.at||'—')}</div><div class="diag-attributes"><div>Repositories declared in report<strong>${fmt(newest?.declared??0)}</strong></div><div>Repositories inspected<strong>${fmt(newest?.scanned??newest?.observed??0)}</strong></div><div>Snapshots read<strong>${fmt(audit.snapshots?.length||0)}</strong></div><div>Qualification<strong>Not established</strong></div></div></article>`;target.innerHTML=html;}catch(e){target.innerHTML=`<div class="empty">${escapeHtml(e.message)}</div>`;}}
async function startDiagnostic(){if(!confirm('Run kOA-Diag locally and write a new report in its native directory? No network access or evidence promotion. Continue?'))return;const button=$('btn-run-diag');button.disabled=true;try{const data=await postJson('/api/diagnostics/run',{confirm:'EXECUTER DIAGNOSTIC'});$('diag-run-result').textContent=`Run started: ${data.id}\nReading run status…`;clearInterval(app.jobTimer);app.jobTimer=setInterval(async()=>{try{const result=await getJson(`/api/jobs/${data.id}`);$('diag-run-result').textContent=`Status: ${result.status}\nExit code: ${result.return_code??'running'}\n${result.log_tail||result.error||''}`;if(result.status!=='RUNNING'){clearInterval(app.jobTimer);button.disabled=false;loadDiagnostics();}}catch(e){clearInterval(app.jobTimer);button.disabled=false;$('diag-run-result').textContent=e.message;}},2500);}catch(e){button.disabled=false;$('diag-run-result').textContent='Failed: '+e.message;}}
function renderFramework(){if(!app.state)return;const fw=app.state.framework;const s=fw.status;const display={DISPONIBLE:'Available · not qualified',ABSENT:'Framework not found · legacy mode',VERSION_DIFFERENTE:'Different version · nonblocking',INCOMPLET:'Partial installation · nonblocking'};$('standard-status').textContent=display[s]||s;const cards=[{title:'Local Framework',value:fw.observed_version||'Not installed',detail:'Declared version, not evidence of compliance.'},{title:'v11 schemas',value:fw.schemas_v11_present?'Present':'Not found',detail:'Schema presence does not validate their contents.'},{title:'Integration Pack',value:fw.integration_pack?.observed_version||'Not installed',detail:fw.integration_pack?.pin_declared?'Contract pin declared.':'No v11 pin found.'}];$('framework-details').innerHTML=cards.map(c=>`<div class="framework-card"><div class="tiny-muted">${escapeHtml(c.title)}</div><strong>${escapeHtml(c.value)}</strong><p>${escapeHtml(c.detail)}</p></div>`).join('');}
function renderSources(){if(!app.state)return;const list=uniqueRepos(),present=list.filter(r=>app.state.repositories[r.id]?.present).length;$('source-summary').innerHTML=`<div class="stat"><div class="stat-value">${list.length}</div><div class="stat-label">Distinct repositories</div></div><div class="stat"><div class="stat-value">${present}</div><div class="stat-label">Accessible repositories</div></div><div class="stat"><div class="stat-value">${list.length-present}</div><div class="stat-label">Missing or unconfigured</div></div><div class="stat"><div class="stat-value">${fmt(app.state.smartdump?.projects||0)}</div><div class="stat-label">SmartDump projects</div></div>`;const term=$('source-search').value.toLowerCase().trim(),absent=$('source-only-absent').checked;const rows=list.filter(r=>{const s=app.state.repositories[r.id];return(!absent||!s?.present)&&(!term||r.full_name.toLowerCase().includes(term)||(s?.location||'').toLowerCase().includes(term));});$('sources-rows').innerHTML=rows.map(r=>{const s=app.state.repositories[r.id],ok=s?.present;return`<tr><td>${escapeHtml(repoName(r))}</td><td><span class="${ok?'status-green':'status-amber'}">● ${ok?'Present':'Not found'}</span>${r.code_scope==='NOT_REGISTERED_C0'?' <small>· Outside C0 code scope</small>':r.code_scope==='C0_ROOT_UNKNOWN'?' <small>· C0 root unknown</small>':''}</td><td>${escapeHtml(s?.location||s?.effective_declared_location||s?.declared_location||'—')}</td></tr>`}).join('')||'<tr><td colspan="3">No results.</td></tr>';}
async function loadGuide(){document.querySelectorAll('[data-guide]').forEach(el=>el.classList.toggle('active',el.dataset.guide===app.guide));$('guide-text').textContent='Loading…';try{const data=await getJson(`/api/guide?id=${encodeURIComponent(app.guide)}`);$('guide-text').textContent=data.text;}catch(e){$('guide-text').textContent=e.message;}}
async function refreshState(){const state=await getJson('/api/state');app.state=state;syncGroupView();app.selected=new Set([...app.selected].map(x=>state.catalog?.id_aliases?.[x]||x).filter(x=>state.repositories[x]));renderExplorer();renderSelection();if(app.tab==='sources')renderSources();if(app.tab==='standard')renderFramework();if(app.tab==='surveyor')renderSurveyor();if(app.tab==='wikis')renderWikis();if(app.tab==='ai-docs')renderAIDocs();$('kompiler-badge').textContent=state.kompiler.installed?'Kompiler detected':'Kompiler unavailable';$('kompiler-badge').className='small-pill '+(state.kompiler.installed?'ok':'warn');}
async function capabilities(){const el=$('kompiler-result');el.textContent='Querying native capabilities…';try{const r=await postJson('/api/kompiler/capabilities',{confirm:'CAPACITES KOMPILER'});el.textContent=`Code: ${r.return_code}\n${r.output||r.error}`;}catch(e){el.textContent='Error:  '+e.message;}}
async function runKompiler(){const el=$('kompiler-result');let query;try{query=JSON.parse($('kompiler-query').value);}catch(e){el.textContent='The request is not valid JSON.';return;}if(!confirm('Kompiler will validate and run this read-only request using its configured adapters. Some adapters may access external data sources. Continue?'))return;el.textContent='Validating and running native Kompiler…';try{const r=await postJson('/api/kompiler/run',{confirm:'EXECUTER LECTURE KOMPILER',query});el.textContent=`Status: ${r.status}\n${r.output_path||''}\n\n${r.output_preview||r.validation_output||r.error||''}`;toast(r.status==='SUCCESS'?'Kompiler Context Pack created.':`Kompiler : ${r.status}`);}catch(e){el.textContent='Error:  '+e.message;}}
function initEvents(){document.querySelectorAll('[data-tab]').forEach(el=>el.addEventListener('click',event=>{if(el.tagName==='A')return;setTab(el.dataset.tab);}));$('btn-go-export').addEventListener('click',()=>setTab('exports'));$('btn-pick-all').addEventListener('click',()=>{uniqueRepos().forEach(r=>app.selected.add(r.id));renderExplorer();renderSelection();});$('btn-clear-all').addEventListener('click',()=>{app.selected.clear();renderExplorer();renderSelection();});$('repo-search').addEventListener('input',renderExplorer);$('categories').addEventListener('click',event=>{const btn=event.target.closest('[data-category]');if(!btn)return;const cat=explorerCategories().find(c=>c.id===btn.dataset.category);if(!cat)return;const full=cat.repositories.every(r=>app.selected.has(r.id));cat.repositories.forEach(r=>full?app.selected.delete(r.id):app.selected.add(r.id));renderExplorer();renderSelection();});$('categories').addEventListener('change',event=>{const input=event.target.closest('[data-repo]');if(!input)return;if(input.checked)app.selected.add(input.dataset.repo);else app.selected.delete(input.dataset.repo);renderExplorer();renderSelection();});$('documents-repo').addEventListener('change',event=>{app.documentsRepo=event.target.value;app.activeDoc='';loadDocuments();});$('documents-profile').addEventListener('change',event=>{app.documentsProfile=event.target.value;app.activeDoc='';loadDocuments();});let queryTimer;$('documents-query').addEventListener('input',event=>{app.documentsFilter=event.target.value;clearTimeout(queryTimer);queryTimer=setTimeout(loadDocuments,220);});$('docs-items').addEventListener('click',event=>{const btn=event.target.closest('[data-doc]');if(btn)showDocument(btn.dataset.doc);});document.querySelectorAll('[name="export-type"]').forEach(el=>el.addEventListener('change',()=>{document.querySelectorAll('.choice-card').forEach(c=>c.classList.toggle('selected',c.querySelector('input').checked));}));$('btn-export').addEventListener('click',doExport);$('btn-refresh-diag').addEventListener('click',loadDiagnostics);$('btn-run-diag').addEventListener('click',startDiagnostic);$('btn-kompiler-capabilities').addEventListener('click',capabilities);$('btn-kompiler-run').addEventListener('click',runKompiler);$('btn-standard-doc').addEventListener('click',()=>{app.guide='framework';setTab('guide');});$('btn-refresh-sources').addEventListener('click',async()=>{try{await refreshState();toast('Local sources refreshed.');}catch(e){toast(e.message);}});$('source-search').addEventListener('input',renderSources);$('source-only-absent').addEventListener('change',renderSources);document.querySelectorAll('[data-guide]').forEach(btn=>btn.addEventListener('click',()=>{app.guide=btn.dataset.guide;loadGuide();}));}
// Simple export: one selection shared with Explorer, existing export engines only.
let simpleRunning = false;
const simpleContent = () => new Set([...document.querySelectorAll('[name="simple-content"]:checked')].map(el=>el.value));
function renderSimpleSelection(){
    if(!app.state)return;
    const filter=$('simple-search').value.trim().toLowerCase();
    $('simple-selected-count').textContent=fmt(app.selected.size)+' application(s) sélectionnée(s)';
    $('simple-repositories').innerHTML=uniqueRepos().filter(r=>r.full_name.toLowerCase().includes(filter)||repoName(r).toLowerCase().includes(filter)).map(r=>
      `<label class="repo-chip ${app.selected.has(r.id)?'selected':''}" title="${escapeHtml(r.full_name)}"><input type="checkbox" data-simple-repo="${escapeHtml(r.id)}" ${app.selected.has(r.id)?'checked':''}><span class="chip-dot ${app.state.repositories[r.id]?.present?'present':''}"></span><span>${escapeHtml(repoName(r))}</span></label>`).join('')||'<p>Aucune application correspondante.</p>';
    $('simple-build').disabled=simpleRunning||!app.selected.size||!simpleContent().size;
    document.querySelectorAll('[name="simple-content"]').forEach(el=>el.disabled=simpleRunning);
}
function simpleSelectionChanged(){renderExplorer();renderSelection();}
$('simple-search').addEventListener('input',renderSimpleSelection);
document.querySelectorAll('[name="simple-content"]').forEach(el=>el.addEventListener('change',renderSimpleSelection));
$('simple-all').addEventListener('click',()=>{uniqueRepos().forEach(r=>app.selected.add(r.id));simpleSelectionChanged();});
$('simple-clear').addEventListener('click',()=>{app.selected.clear();simpleSelectionChanged();});
$('simple-repositories').addEventListener('change',event=>{
    const el=event.target.closest('[data-simple-repo]');if(!el)return;
    if(el.checked)app.selected.add(el.dataset.simpleRepo);else app.selected.delete(el.dataset.simpleRepo);
    simpleSelectionChanged();
});
async function pollSimpleJob(path, panel){
    let failures=0;
    for(;;){
        let state;
        try{state=await getJson(path);failures=0;}
        catch(e){panel.textContent='Suivi temporairement indisponible : '+e.message;
            if(++failures>=5)throw new Error('Suivi interrompu ; la tâche peut encore être active. Vérifier le dossier exports avant de relancer.');
            await new Promise(resolve=>setTimeout(resolve,2000));continue;}
        if(state.status==='FAILED')throw new Error(state.error||'Compilation échouée');
        if(state.status==='COMPLETE'||state.status==='PARTIAL')return state;
        if(state.status!=='RUNNING')throw new Error('Statut inattendu : '+state.status);
        panel.textContent=[state.phase||'Compilation',state.current||'',state.included_files!==undefined?fmt(state.included_files)+' fichiers':''].filter(Boolean).join(' — ');
        await new Promise(resolve=>setTimeout(resolve,1500));
    }
}
function confirmSimpleCodeOmissions(missing){
    if(!missing.length)return Promise.resolve(true);
    const dialog=$('simple-code-omissions');
    const groups=[
        ['simple-code-outside', 'simple-code-outside-count', missing.filter(r=>r.reason==='NO_AUTHORIZED_C0_ROOT')],
        ['simple-code-unavailable', 'simple-code-unavailable-count', missing.filter(r=>r.reason!=='NO_AUTHORIZED_C0_ROOT')]
    ];
    for(const [listId,countId,rows] of groups){
        $(countId).textContent=rows.length;
        const list=$(listId);
        list.replaceChildren();
        if(!rows.length){
            const item=document.createElement('li');item.textContent='Aucun';list.append(item);
        }else{
            for(const row of [...rows].sort((a,b)=>a.repository.localeCompare(b.repository,'fr',{sensitivity:'base'}))){
                const item=document.createElement('li');
                item.textContent=row.repository+(row.reason==='LOCAL_ROOT_UNKNOWN'?' — racine locale non déclarée':
                    row.reason==='LOCAL_CODE_GIT_SCOPE_CHANGED'?' — périmètre Git modifié, réconciliation C0 nécessaire':'');
                list.append(item);
            }
        }
    }
    $('simple-code-omissions-lists').scrollTop=0;
    dialog.returnValue='';
    return new Promise(resolve=>{
        dialog.addEventListener('close',()=>resolve(dialog.returnValue==='continue'),{once:true});
        dialog.showModal();
    });
}
$('simple-build').addEventListener('click',async()=>{
    if(simpleRunning||!app.selected.size)return;
    const repositories=[...app.selected].sort(),content=simpleContent();
    if(!content.size)return;
    const docs=content.has('docs'),wikis=content.has('wikis'),code=content.has('code');
    const panel=$('simple-result');
    if(!confirm('Compiler '+repositories.length+' application(s) en lecture seule ?'))return;
    simpleRunning=true;renderSimpleSelection();panel.textContent='Préparation…';
    try{
        let job,state;
        if(!code){
            job=await postJson('/api/export/structured',{confirm:'EXPORT TOTAL STRUCTURE',scope:'selected',repositories,include_documents:docs,include_wikis:wikis,wiki_scope:'selected',include_history:false,max_mb:2048});
            state=await pollSimpleJob('/api/export/structured/'+encodeURIComponent(job.id),panel);
        }else{
            const preview=await postJson('/api/smartdump/preview',{profile:'Profil_Reprise_kOA',repositories,documents:docs?'profile':'none',include_wikis:wikis});
            const missing=preview.plan.missing||[];
            if(!await confirmSimpleCodeOmissions(missing)){panel.textContent='Compilation annulée.';return;}
            job=await postJson('/api/smartdump/delivery',{confirm:'BUILD SMARTDUMP DELIVERY',profile:preview.profile,repositories,fingerprints:preview.fingerprints,plan_sha256:preview.plan_sha256,mode:'code',documents:docs?'profile':'none',include_wikis:wikis,include_history:false,max_mb:2048});
            state=await pollSimpleJob('/api/smartdump/jobs/'+encodeURIComponent(job.id),panel);
        }
        const r=state.result, m=r.manifest||r.summary||{};
        panel.textContent=state.status==='PARTIAL'?'ZIP créé — PARTIAL : consulter les omissions et exclusions.':'ZIP créé — COMPLETE dans le périmètre demandé.';
        const a=document.createElement('a');a.href=localDownloadUrl(r.download_url);a.download=r.filename;a.textContent='Télécharger '+r.filename;
        const line=document.createElement('p');line.textContent='SHA-256 : '+r.sha256;
        if(m.navigation_index){const nav=document.createElement('p');nav.textContent='Index : '+m.navigation_index.status;panel.append(nav);}
        panel.append(document.createElement('br'),a,line);
    }catch(e){panel.textContent='Compilation : '+e.message;}
    finally{simpleRunning=false;renderSimpleSelection();}
});
// Explorer groups are user-owned views of the immutable catalogue.
let groupDraft=null, groupRevision=null, groupDefaults=null, groupSaving=false, groupModal=null;
const copyGroups=groups=>groups.map(g=>({id:g.id,label:g.label,repository_ids:[...g.repository_ids]}));
function explorerCategories(){
    if(!app.state)return [];
    const view=app.state.explorer_groups;
    if(!view)return app.state.catalog.categories;
    const repos=new Map(uniqueRepos().map(r=>[r.id,r]));
    const groups=[...view.groups];
    if(view.ungrouped.length)groups.push({id:'koa:explorer:ungrouped',label:'Ungrouped repositories',repository_ids:view.ungrouped});
    return groups.map(g=>({...g,repositories:g.repository_ids.map(id=>repos.get(id)).filter(Boolean)}));
}
function syncGroupView(){
    $('btn-edit-groups').disabled=!app.state?.explorer_groups||groupDraft!==null;
    $('group-warning').textContent=app.state?.explorer_groups?.warning||'';
}
function setGroupEditing(active){
    $('group-editor').classList.toggle('hidden',!active);
    $('categories').classList.toggle('hidden',active);
    for(const id of ['btn-edit-groups','btn-pick-all','btn-clear-all','repo-search','btn-go-export'])$(id).disabled=active;
}
function closeGroupEditor(){
    if($('group-dialog').open)$('group-dialog').close();
    groupModal=null;groupDraft=null;groupRevision=null;groupDefaults=null;
    $('group-edit-error').textContent='';setGroupEditing(false);syncGroupView();renderExplorer();renderSelection();
}
function renderGroupDraft(){
    const repos=new Map(uniqueRepos().map(r=>[r.id,r]));
    const assigned=new Set(groupDraft.flatMap(g=>g.repository_ids));
    $('group-edit-summary').textContent=`${groupDraft.length} groups · ${assigned.size} grouped repositories · ${repos.size-assigned.size} ungrouped · not yet saved`;
    $('group-edit-cards').innerHTML=groupDraft.map(g=>`<article class="category-card category-wide group-edit-card"><div class="cat-head"><div class="cat-name-wrap"><div class="cat-name">${escapeHtml(displayCategory(g.label))}</div><div class="cat-sub">${g.repository_ids.length} repositories</div></div><div class="group-actions"><button type="button" class="btn btn-light" data-group-edit="${escapeHtml(g.id)}">Edit / add repositories</button><button type="button" class="btn btn-ghost group-danger" data-group-delete="${escapeHtml(g.id)}">Delete group</button></div></div><div class="cat-items">${g.repository_ids.map(id=>`<span class="group-member"><span>${escapeHtml(repoName(repos.get(id)||{full_name:id}))}</span><button type="button" data-group-member="${escapeHtml(id)}" data-member-group="${escapeHtml(g.id)}" aria-label="Remove ${escapeHtml(repoName(repos.get(id)||{full_name:id}))} from ${escapeHtml(displayCategory(g.label))}" title="Remove from group">×</button></span>`).join('')||'<span class="tiny-muted">Empty group — add repositories to get started.</span>'}</div></article>`).join('')||'<div class="empty">No groups. Create a group or restore defaults.</div>';
}
function startGroupEditor(){
    const view=app.state?.explorer_groups;if(!view||groupDraft!==null)return;
    groupDraft=copyGroups(view.groups);groupDefaults=copyGroups(view.defaults);groupRevision=view.revision;
    $('group-edit-error').textContent='';setGroupEditing(true);renderGroupDraft();$('group-new').focus();
}
function matchingGroupRepos(){const q=$('group-repo-search').value.trim().toLowerCase();return uniqueRepos().filter(r=>r.full_name.toLowerCase().includes(q));}
function renderGroupPicker(){
    $('group-picker-count').textContent=`${groupModal.ids.size} selected`;
    $('group-picker').innerHTML=matchingGroupRepos().map(r=>`<label class="group-picker-row"><input type="checkbox" data-group-pick="${escapeHtml(r.id)}" ${groupModal.ids.has(r.id)?'checked':''}><span>${escapeHtml(repoName(r))}<small>${escapeHtml(r.full_name)}</small></span></label>`).join('')||'<div class="empty">No matching repositories.</div>';
}
function openGroupDialog(id=null){
    if(groupSaving)return;
    const g=groupDraft.find(g=>g.id===id);
    groupModal={id:g?.id||null,ids:new Set(g?.repository_ids||[])};
    $('group-dialog-title').textContent=g?'Edit group':'New group';$('group-name').value=g?.label||'';
    $('group-repo-search').value='';renderGroupPicker();$('group-dialog').showModal();$('group-name').focus();
}
async function saveGroupDraft(){
    if(groupSaving||groupDraft===null)return;groupSaving=true;
    const controls=$('group-editor').querySelectorAll('button');controls.forEach(b=>b.disabled=true);
    $('group-edit-error').textContent='';$('group-save').textContent='Saving…';
    try{
        const view=await postJson('/api/explorer/groups',{revision:groupRevision,groups:groupDraft});
        app.state.explorer_groups=view;closeGroupEditor();toast('Explorer groups saved.');$('btn-edit-groups').focus();
    }catch(e){$('group-edit-error').textContent=e.message;}
    finally{groupSaving=false;controls.forEach(b=>b.disabled=false);$('group-save').textContent='Save changes';}
}
function initGroupEditor(){
    $('btn-edit-groups').addEventListener('click',startGroupEditor);
    $('group-new').addEventListener('click',()=>openGroupDialog());
    $('group-cancel').addEventListener('click',()=>{if(groupSaving)return;closeGroupEditor();$('btn-edit-groups').focus();});
    $('group-reset').addEventListener('click',()=>{if(confirm('Restore the original groups in this draft? Save changes to confirm.')){groupDraft=copyGroups(groupDefaults);renderGroupDraft();}});
    $('group-save').addEventListener('click',saveGroupDraft);
    $('group-edit-cards').addEventListener('click',event=>{
        if(groupSaving||!groupDraft)return;
        const edit=event.target.closest('[data-group-edit]'),del=event.target.closest('[data-group-delete]'),member=event.target.closest('[data-group-member]');
        if(edit)openGroupDialog(edit.dataset.groupEdit);
        else if(del){const g=groupDraft.find(g=>g.id===del.dataset.groupDelete);if(g&&confirm(`Delete group “${displayCategory(g.label)}”? Repositories will remain in the catalogue.`)){groupDraft=groupDraft.filter(x=>x.id!==g.id);renderGroupDraft();}}
        else if(member){const g=groupDraft.find(g=>g.id===member.dataset.memberGroup);if(g){g.repository_ids=g.repository_ids.filter(r=>r!==member.dataset.groupMember);renderGroupDraft();}}
    });
    $('group-repo-search').addEventListener('input',renderGroupPicker);
    $('group-picker').addEventListener('change',event=>{const b=event.target.closest('[data-group-pick]');if(!b)return;b.checked?groupModal.ids.add(b.dataset.groupPick):groupModal.ids.delete(b.dataset.groupPick);$('group-picker-count').textContent=`${groupModal.ids.size} selected`;});
    $('group-picker-all').addEventListener('click',()=>{matchingGroupRepos().forEach(r=>groupModal.ids.add(r.id));renderGroupPicker();});
    $('group-picker-none').addEventListener('click',()=>{matchingGroupRepos().forEach(r=>groupModal.ids.delete(r.id));renderGroupPicker();});
    for(const id of ['group-dialog-close','group-dialog-cancel'])$(id).addEventListener('click',()=>$('group-dialog').close());
    $('group-dialog').addEventListener('close',()=>{groupModal=null;});
    $('group-dialog-form').addEventListener('submit',event=>{
        event.preventDefault();if(!groupModal)return;
        const label=$('group-name').value.trim();if(!label){$('group-name').focus();return;}
        const g=groupDraft.find(g=>g.id===groupModal.id);
        if(g){g.label=label;g.repository_ids=[...groupModal.ids];}
        else{if(groupDraft.length>=100){toast('Maximum 100 groups.');return;}groupDraft.push({id:'koa:explorer:custom:'+crypto.randomUUID().replace(/-/g,''),label,repository_ids:[...groupModal.ids]});}
        $('group-dialog').close();renderGroupDraft();
    });
    window.addEventListener('beforeunload',event=>{if(groupDraft!==null){event.preventDefault();event.returnValue='';}});
}

(async function start(){initEvents();initGroupEditor();try{await refreshState();setTab('explorer');}catch(e){$('categories').innerHTML=`<div class="empty">The server could not load the catalog: ${escapeHtml(e.message)}. Check the server console.</div>`;toast(e.message);}})();
