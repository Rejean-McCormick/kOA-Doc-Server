"use strict";
let wikiLoaded=false;
let wikiCurrentRepo='';
let wikiCurrentOrigin='local';
let wikiCurrentPages=[];

async function renderWikis(){
  if(!app.state)return;
  const options=uniqueRepos();
  const dropdown=$('wiki-repo');
  const prev=dropdown.value || wikiCurrentRepo;
  dropdown.innerHTML=options.map(x=>`<option value="${escapeHtml(x.id)}">${app.state.repositories[x.id]?.present?'':'[missing] '}${escapeHtml(repoName(x))}</option>`).join('');
  const central=options.find(x=>x.full_name.toLowerCase()==='rejean-mccormick/koa-digital-ecosystem');
  const detected=new Set((app.state.wikis?.repositories_with_wiki||[]).map(x=>x.repo));
  if(options.some(x=>x.id===prev))dropdown.value=prev;
  else if(detected.size)dropdown.value=[...detected][0];
  else if(central)dropdown.value=central.id;
  wikiCurrentRepo=dropdown.value;
  if(!wikiLoaded){wikiLoaded=true;await refreshWikiStatus();}
  else await loadWikiPages();
}

async function refreshWikiStatus(){
  try{
    const status=await getJson('/api/wikis');
    app.state.wikis=status;
    $('wiki-total').textContent=fmt(status.checkout_count);
    $('wiki-portal-state').textContent=status.portal?.present?'Available':'Not detected';
    await loadWikiPages();
  }catch(e){$('wiki-source-status').textContent='Wiki reader error: '+e.message;}
}

async function loadWikiPages(){
  wikiCurrentRepo=$('wiki-repo').value;
  wikiCurrentOrigin=$('wiki-origin').value;
  $('wiki-page-items').textContent='Loading…';
  $('wiki-preview-name').textContent='Select a page';
  $('wiki-preview-text').textContent='Pages are read from local checkouts without network access.';
  $('wiki-preview-meta').textContent='';
  if(!wikiCurrentRepo)return;
  try{
    const d=await getJson('/api/wikis/pages?repo='+encodeURIComponent(wikiCurrentRepo)+'&origin='+encodeURIComponent(wikiCurrentOrigin));
    wikiCurrentPages=d.pages||[];
    $('wiki-count').textContent=fmt(d.total);
    $('wiki-source-status').textContent=d.available?d.location:'No checkout available for this repository and view. A GitHub Wiki may still exist online.';
    const list=$('wiki-page-items');list.innerHTML='';
    if(!wikiCurrentPages.length){list.textContent='No local wiki pages detected.';return;}
    for(const item of wikiCurrentPages){
      const btn=document.createElement('button');btn.className='doc-item';btn.type='button';btn.disabled=!item.available;
      btn.textContent=item.name+(item.available?'':' (too large)');btn.dataset.wikiPage=item.name;
      list.appendChild(btn);
    }
  }catch(e){$('wiki-page-items').textContent='Error:  '+e.message;}
}

async function showWikiPage(name){
  $('wiki-preview-name').textContent=name;
  $('wiki-preview-text').textContent='Reading…';
  try{
    const d=await getJson('/api/wikis/page?repo='+encodeURIComponent(wikiCurrentRepo)+'&origin='+encodeURIComponent(wikiCurrentOrigin)+'&name='+encodeURIComponent(name));
    $('wiki-preview-text').textContent=d.text;
    $('wiki-preview-meta').textContent=`${fmt(d.size)} bytes · SHA-256 ${d.sha256.slice(0,14)}… · non-authoritative view`;
  }catch(e){$('wiki-preview-text').textContent='Error:  '+e.message;}
}

async function saveWikiLocation(){
  const path=$('wiki-path-input').value.trim();
  if(!path)return toast('Enter the wiki checkout path.');
  if(!confirm('Register this local wiki path? Only the private Doc Server registry will change.'))return;
  $('wiki-path-result').textContent='Checking path…';
  try{
    const result=await postJson('/api/wikis/register',{repo:$('wiki-repo').value,path,confirm:'ENREGISTRER WIKI'});
    $('wiki-path-result').textContent=`Checkout recognized: ${result.total} pages.\n${result.location}`;
    $('wiki-origin').value='local';
    await refreshWikiStatus();
  }catch(e){$('wiki-path-result').textContent='Error:  '+e.message;}
}

async function prepareC0Wiki(){
  if(!confirm('Prepare C0 wiki pages with the owner script? Output stays in Doc Server data. No repository or GitHub Wiki is modified.'))return;
  const btn=$('wiki-prepare');btn.disabled=true;
  $('wiki-prepare-result').textContent='Validating and generating pages locally…';
  try{
    const result=await postJson('/api/wikis/prepare-c0',{confirm:'PREPARER MIROIR C0'});
    $('wiki-prepare-result').textContent=`${result.status} — ${result.pages} pages prepared.\n${result.path}\nGitHub publication: NO.`;
    const central=uniqueRepos().find(x=>x.full_name.toLowerCase()==='rejean-mccormick/koa-digital-ecosystem');
    if(central)$('wiki-repo').value=central.id;
    $('wiki-origin').value='generated';
    await refreshWikiStatus();
  }catch(e){$('wiki-prepare-result').textContent='Preparation failed: '+e.message;}
  finally{btn.disabled=false;}
}

$('wiki-repo').addEventListener('change',loadWikiPages);
$('wiki-origin').addEventListener('change',loadWikiPages);
$('wiki-page-items').addEventListener('click',e=>{const btn=e.target.closest('[data-wiki-page]');if(btn)showWikiPage(btn.dataset.wikiPage);});
$('wiki-refresh').addEventListener('click',refreshWikiStatus);
$('wiki-save-path').addEventListener('click',saveWikiLocation);
$('wiki-prepare').addEventListener('click',prepareC0Wiki);
